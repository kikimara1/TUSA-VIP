import base64
import io
from pathlib import Path
import tempfile
import unittest
import server
from unittest.mock import patch

from PIL import Image

from server import create_app, DAY, now


class SiteTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = create_app(dict(DATABASE=Path(tmp.name)/'test.sqlite', DEMO=False, TESTING=True, ADMIN_2FA=False,
                                   PUBLIC='https://example.org', SHOP='mock', KEY='mock', TEST_SHOP=True,
                                   PRICE=499))
        self.user = self.app.test_client()
        self.guest = self.app.test_client()
        self.payload = dict(email='user@example.org', password='demo-user-password', adult=True, name='Аня',terms=True,privacy=True,legalRevision=server.LEGAL_REV)
        self.event = dict(title='Ночь', city='Москва', place='Лофт', date=now()+DAY, cap=1,capacity=5000,responsible=True,
                          genre='Техно', description='Танцы', art=0)
        self.post(self.user,'register',self.payload)

    def post(self, client, action, data=None, expected=200):
        response = client.post('/api/'+action,json=data or {},headers={'X-Tusa':'2'})
        self.assertEqual(response.status_code,expected,response.data[:200])
        return response.get_json()

    def state(self,client):
        return client.get('/api').get_json()

    def administrator(self):
        result = self.app.test_cli_runner().invoke(args=['create-admin','admin@example.org'],
                                                   input='administrator-test\nadministrator-test\n')
        self.assertEqual(result.exit_code,0,result.output)
        client = self.app.test_client()
        self.post(client,'login',dict(email='admin@example.org',password='administrator-test'))
        return client

    def pay(self, remote='test-1'):
        with patch('server.gateway',return_value=dict(id=remote,test=True,confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.user,'pay')
            self.post(self.user,'pay')
            self.assertEqual(create.call_count,1)
            return dict(id=remote,metadata=create.call_args.kwargs['json']['metadata'],
                        amount=dict(currency='RUB',value='499.00'),status='succeeded',paid=True,test=True)

    def test_login_after_restart(self):
        import sqlite3
        from werkzeug.security import check_password_hash
        uid = self.state(self.user)['me']['id']
        cookie = self.app.config['SESSION_COOKIE_NAME']
        previous = self.user.get_cookie(cookie).value
        self.post(self.user, 'logout')
        path = self.app.config['DATABASE']
        import vault
        db = vault.connect(path,self.app.config['DB_KEY'])
        try:
            stored = db.execute('SELECT password FROM users WHERE id=?', (uid,)).fetchone()[0]
            self.assertNotEqual(stored, self.payload['password'])
            self.assertTrue(check_password_hash(stored, self.payload['password']))
        finally:
            db.close()
        restarted = create_app(dict(DATABASE=path, TESTING=True, DEMO=False, TEST_SHOP=True))
        client = restarted.test_client()
        client.set_cookie(cookie, previous)
        self.assertIsNone(self.state(client)['me'])
        self.post(client, 'login', dict(self.payload, password='wrong-password'), 401)
        self.assertIsNone(self.state(client)['me'])
        self.post(client, 'login', self.payload)
        self.assertEqual(self.state(client)['me']['id'], uid)

    def test_profile_login(self):
        self.post(self.user,'logout')
        self.assertIsNone(self.state(self.user)['me'])
        self.post(self.user,'login',self.payload)
        profile = dict(color='#f00abc',cover=2,name='Анна',bio='Рок',city='Омск')
        self.post(self.user,'profile',dict(**profile,avatar='bad'),400)
        raw=io.BytesIO()
        Image.new('RGB',(16,16)).save(raw,'PNG')
        self.post(self.user,'profile',dict(**profile,avatar=base64.b64encode(raw.getvalue()).decode()))
        me=self.state(self.user)['me']
        self.assertEqual(me['name'],'Анна')
        self.assertEqual(self.user.get('/avatar/'+str(me['id'])).mimetype,'image/webp')
        self.post(self.user,'password',dict(old=self.payload['password'],password='new-test-password'))
        self.post(self.user,'logout')
        self.post(self.user,'login',self.payload,401)
        self.post(self.user,'login',dict(self.payload,password='new-test-password'))

    def test_ticket(self):
        admin=self.administrator()
        paid=self.pay()
        with patch('server.gateway',return_value=paid):
            self.post(self.user,'verify')
        self.post(self.user,'create',dict(self.event,price=750))
        self.post(admin,'approve',dict(id=1,checked=True))
        self.post(self.guest,'register',dict(self.payload,email='buyer@example.org'))
        self.post(self.guest,'join',dict(id=1),409)
        with patch('server.gateway',return_value=dict(test=True,id='ticket',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.guest,'pay',dict(event=1,price=1))
            payload=create.call_args.kwargs['json']
            self.assertEqual(payload['amount']['value'],'750.00')
        self.post(admin,'pay',dict(event=1),409)
        with patch('server.gateway',return_value=dict(payload,test=True,id='ticket',status='succeeded',paid=True)):
            self.post(self.guest,'verify',dict(event=1))
            self.post(self.guest,'verify',dict(event=1))
        state=self.state(self.guest)
        self.assertTrue(state['events'][0]['ticket'])
        self.assertFalse(state['me']['until'])
        self.assertEqual(state['events'][0]['remaining'],0)

    def test_paid_access(self):
        self.post(self.guest,'create',self.event,401)
        self.post(self.user,'create',self.event,403)
        self.post(self.user,'approve',dict(id=1),403)
        result=self.pay()
        self.post(self.user,'create',self.event,403)
        for changes in [dict(test=False),dict(amount={'value':'1.00','currency':'RUB'}),dict(metadata={})]:
            with patch('server.gateway',return_value=dict(result,**changes)):
                self.post(self.user,'verify',expected=409)
        self.assertFalse(self.state(self.user)['me']['until'])
        with patch('server.gateway',return_value=result):
            self.post(self.user,'verify')
            expiry=self.state(self.user)['me']['until']
            self.assertGreater(expiry,now()+29*DAY)
            self.post(self.user,'verify')
            self.assertEqual(expiry,self.state(self.user)['me']['until'])
        renewal=self.pay('test-2')
        with patch('server.gateway',return_value=renewal):
            for _ in range(2):
                response=self.guest.post('/payments/webhook',json={'object':{'id':'test-2'}})
                self.assertEqual(response.status_code,200)
        self.assertEqual(expiry+30*DAY,self.state(self.user)['me']['until'])
        with patch('server.now',return_value=expiry+31*DAY):
            self.post(self.user,'create',self.event,401)
            self.post(self.user,'login',self.payload)
            self.post(self.user,'create',self.event,403)

    def test_moderation_and_capacity(self):
        admin=self.administrator()
        paid=self.pay()
        with patch('server.gateway',return_value=paid):
            self.post(self.user,'verify')
        self.post(self.user,'create',dict(self.event,cap=0),400)
        self.post(self.user,'create',self.event)
        self.assertFalse(self.state(self.guest)['events'])
        event=dict(id=self.state(admin)['events'][0]['id'])
        self.post(self.user,'approve',event,403)
        self.post(admin,'approve',dict(event,checked=True))
        self.post(self.guest,'register',dict(self.payload,email='guest@example.org'))
        self.post(self.guest,'like',event)
        self.post(self.guest,'join',event)
        self.assertEqual(self.guest.get('/api/guests/'+str(event['id'])).status_code,403)
        self.assertEqual(self.user.get('/api/guests/'+str(event['id'])).get_json()['guests'],[{'name':'Аня','used':0,'status':'waiting','tier':'Free'}])
        self.post(admin,'join',event,409)
        self.assertTrue(self.state(self.guest)['events'][0]['liked'])
        self.post(self.guest,'leave',event)
        self.post(admin,'join',event)
        self.post(self.guest,'cancel',event,403)
        self.post(self.user,'cancel',event)
        self.assertEqual(self.state(admin)['events'][0]['status'],'canceled')
        self.post(self.user,'create',self.event)
        second=max(e['id'] for e in self.state(admin)['events'])
        self.post(admin,'reject',dict(id=second,reason='Уточните место'))
        self.post(self.user,'resubmit',dict(self.event,id=second,place='Клуб'))
        self.assertEqual(next(e for e in self.state(admin)['events'] if e['id']==second)['status'],'pending')
        self.post(admin,'block',dict(id=self.state(self.user)['me']['id']))
        self.assertIsNone(self.state(self.user)['me'])

    def test_origin_guard_and_canceled_payment(self):
        self.assertEqual(self.user.post('/api/logout',json={}).status_code,403)
        result=self.pay()
        with patch('server.gateway',return_value=dict(result,status='canceled',paid=False)):
            self.post(self.user,'verify')
        self.assertEqual(self.state(self.user)['orders'][0]['status'],'canceled')
        self.assertEqual(self.state(self.user)['me']['until'],0)


if __name__=='__main__':
    unittest.main()
