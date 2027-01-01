"""Public documents, hidden identity, commercial acceptance and seller boundaries."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os

import legal
import server
import test_site
import test_v4

class Documents(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.folder=self.base/'texts'
        self.folder.mkdir()
        self.env=dict(TUSA_OPERATOR='Тестовый оператор · <проверка>',TUSA_PRIVACY_EMAIL='test@example.org',
            PUBLIC_URL='https://test.example.org',TUSA_LEGAL_DIR=str(self.folder),TUSA_RECEIPTS='1',TUSA_VAT_CODE='1',
            TUSA_LIVE='1',TUSA_DEMO='0',SMTP_HOST='test',SMTP_FROM='test@example.org',SMTP_USER='test',
            SMTP_PASSWORD='fake',YOOKASSA_SHOP_ID='fake',YOOKASSA_SECRET_KEY='fake')
        for slug,body in legal.drafts().items():
            (self.folder/(slug+'.txt')).write_text(body,encoding='utf-8')

    def make(self,**flags):
        with patch.dict(os.environ,dict(self.env,**flags),clear=True):
            return server.create_app(dict(DATABASE=self.base/'test.sqlite',TESTING=True))

    def review(self):
        (self.folder/'terms.txt').write_text('Проверено в тесте <script>test()</script>',encoding='utf-8')
        self.env['TUSA_LEGAL_APPROVED']=legal.check(self.env)[0]['revision']
        return self.env['TUSA_LEGAL_APPROVED']

    def test_templates_alone_do_not_enable_sales(self):
        self.env['TUSA_LEGAL_APPROVED']=legal.check(self.env)[0]['revision']
        self.assertFalse(self.make().test_client().get('/api').json['payments'])
        self.review()
        self.assertFalse(self.make(TUSA_RECEIPTS='0').test_client().get('/api').json['payments'])
        self.assertFalse(self.make(TUSA_LEGAL_APPROVED='old').test_client().get('/api').json['payments'])
        self.assertFalse(self.make(SMTP_PASSWORD='').test_client().get('/api').json['payments'])
        self.assertTrue(self.make().test_client().get('/api').json['payments'])
        self.assertEqual(legal.check(self.env)[1],[])

    def test_public_documents_and_reapproval(self):
        revision=self.review()
        app=self.make()
        client=app.test_client()
        self.assertEqual(client.get('/legal/text.json').json['revision'],revision)
        self.assertEqual(client.get('/legal/unknown').status_code,404)
        for slug in ['',*legal.TITLES]:
            r=client.get('/legal'+('/'+slug if slug else ''))
            self.assertEqual(r.status_code,200)
            self.assertIn(revision,r.text)
            self.assertIn('test@example.org',r.text)
            self.assertNotIn('<script>',r.text)
            self.assertNotIn(str(self.folder),r.text)
        self.assertIn('&lt;script&gt;',client.get('/legal/terms').text)
        with app.app_context():
            server.g.app_db=app.config['DATABASE']
            self.assertEqual(server.one('SELECT count(*) FROM legal_versions WHERE revision=?',(revision,))[0],1)
        (self.folder/'privacy.txt').write_text('Изменения после утверждения',encoding='utf-8')
        changed=self.make().test_client().get('/api').json
        self.assertNotEqual(changed['legalRevision'],revision)
        self.assertFalse(changed['payments'])
        self.assertFalse(changed['promotion'])
        (self.folder/'privacy.txt').unlink()
        with self.assertRaises(ValueError):self.make()

    def test_checkout_requires_current_terms(self):
        rev=self.review()
        app=self.make()
        client=app.test_client()
        def post(action,data,status=200):
            r=client.post('/api/'+action,json=data,headers={'X-Tusa':'2'})
            self.assertEqual(r.status_code,status,r.data[:120])
            return r.json
        reg=dict(name='Кира',password='demo-user-password',email='test@example.org',
                 adult=True,privacy=True,terms=True,legalRevision=rev)
        post('register',dict(reg,legalRevision=legal.REVISION),400)
        post('register',reg)
        with app.app_context():
            server.g.app_db=app.config['DATABASE']
            server.db().execute('UPDATE users SET verified=1')
            server.db().commit()
        post('pay',dict(tier='PRO',saleRevision=rev),409)
        post('pay',dict(tier='VIP'),400)
        with patch('server.gateway',return_value=dict(test=False,id='p1',confirmation={'confirmation_url':'https://example.org/pay'})) as gateway:
            post('pay',dict(tier='VIP',saleRevision=rev))
            self.assertIn('receipt',gateway.call_args.kwargs['json'])
        with app.app_context():
            server.g.app_db=app.config['DATABASE']
            self.assertEqual(server.one('SELECT revision FROM sale_terms')[0],rev)
            self.assertEqual(server.one('SELECT revision FROM sale_disclosures')[0],rev)

class SellerDisclosure(unittest.TestCase):
    setUp = test_site.SiteTest.setUp
    post = test_site.SiteTest.post
    state = test_site.SiteTest.state
    pay = test_site.SiteTest.pay
    administrator = test_site.SiteTest.administrator
    public_event = test_v4.PulseTests.public_event

    def test_only_approved_disclosed_business_info(self):
        self.public_event(500)
        public=self.app.test_client()
        def event():
            return self.state(public)['events'][0]
        self.assertTrue(event()['host'].startswith('Организатор №'))
        self.assertNotIn('seller',event())
        data=dict(company='Пример',inn='7707083893',registry='1027700132195',address='Пермь, тестовый адрес',
                  contact='shop@example.org',hours='10–18',disclose=True,legalRevision=server.LEGAL_REV)
        self.post(self.user,'applyHost',dict(data,legalRevision='old'),400)
        self.post(self.user,'applyHost',dict(data,contact='invalid'),400)
        self.post(self.user,'applyHost',data)
        self.assertNotIn('shop@example.org',str(event()))
        uid=self.state(self.user)['me']['id']
        self.post(self.admin,'trust',dict(id=uid,checked=True))
        seller=event()['seller']
        self.assertEqual(set(seller),{'company','inn','registry','contact','address','hours'})
        self.assertEqual(seller['contact'],data['contact'])
        self.post(self.admin,'revokeHost',dict(id=uid,reason='test'))
        self.assertNotIn('seller',event())

    def test_granular_consent_and_revocation(self):
        self.public_event()
        uid=self.state(self.user)['me']['id']
        import base64
        photo=base64.b64encode(Path('assets/icon192.png').read_bytes()).decode()
        self.post(self.user,'profile',dict(name='Ирина',bio='Свой текст',color='#ffffff',cover=0,
                                             handle='testhost',avatar=photo))
        self.post(self.admin,'photoOk',dict(id=uid))
        public=self.app.test_client()
        path=f'/avatar/{uid}'
        def event():
            return self.state(public)['events'][0]
        self.assertEqual(public.get(path).status_code,404)
        settings=dict(legalRevision=server.LEGAL_REV,consent=True,fields=['handle','photo'])
        for bad in [{'consent':False},{'legalRevision':'old'},{'fields':['name','name']},{'fields':['email']},{'fields':[1]}]:
            self.post(self.user,'visibility',dict(settings,**bad),400)
        self.post(self.user,'visibility',settings)
        self.assertEqual(event()['handle'],'testhost')
        self.assertFalse(event()['bio'])
        self.assertNotEqual(event()['host'],'Ирина')
        self.assertTrue(event()['photo'])
        self.assertEqual(public.get(path).status_code,200)
        self.post(self.user,'visibility',dict(settings,fields=['name','bio']))
        self.assertEqual(event()['host'],'Ирина')
        self.assertEqual(event()['bio'],'Свой текст')
        self.assertFalse(event()['handle'])
        self.assertEqual(public.get(path).status_code,404)
        self.post(self.user,'visibility',dict(fields=[]))
        self.assertFalse(event()['bio'])
        self.assertNotEqual(event()['host'],'Ирина')
        self.assertFalse(self.state(self.user)['publicFields'])
