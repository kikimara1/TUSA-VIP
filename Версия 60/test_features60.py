import os
import unittest
from unittest.mock import patch, Mock
import test_finance


class Features(unittest.TestCase):
    base=test_finance.FinanceTests
    setUp=base.setUp
    post=base.post
    state=base.state
    administrator=base.administrator
    pay=base.pay
    public_event=base.public_event
    buy=base.buy
    complete=base.complete
    summary=base.summary

    def test_controls(self):
        self.buy()
        data=dict(price=650,pro=999,bps=400)
        self.post(self.guest,'setTariffs',data,403)
        self.post(self.admin,'setTariffs',dict(data,bps=-1),400)
        self.post(self.admin,'setTariffs',data)
        self.post(self.guest,'pay',dict(expectedPrice=499),409)
        self.assertEqual(self.state(self.user)['price'],650)
        result=self.state(self.admin)['ops']
        self.assertEqual([result[k] for k in ('fees','subscriptions','gross')],[1879,49900,50100])
        uid=self.state(self.guest)['me']['id']
        self.post(self.admin,'toggleMod',dict(id=uid,enable=True))
        mod=self.state(self.guest)
        self.assertEqual(mod['moderation'],[])
        self.assertNotIn('ops',mod)
        self.post(self.guest,'toggleMod',dict(id=uid,enable=True),403)
        self.post(self.admin,'toggleMod',dict(id=uid,enable=False))
        self.assertNotIn('moderation',self.state(self.guest))
        budget=dict(year=2027,business=0,cost=100,outside=2300000)
        self.post(self.user,'budget',budget)
        self.assertEqual(self.summary()['budgets'],[budget])
        self.assertEqual(self.guest.get('/api/finance').get_json()['budgets'],[])

    @patch.dict(os.environ,TUSA_RECIPIENT_ORIGIN='https://pay.example.org',TUSA_RECIPIENT_KEY='fake')
    def test_partner(self):
        self.buy()
        uid=self.state(self.user)['me']['id']
        self.post(self.user,'applyHost',dict(company='Тест',inn='7707083893',registry='1027700132195'))
        self.post(self.admin,'trust',dict(id=uid,checked=True))
        data=dict(password=self.payload['password'])
        self.post(self.user,'startBinding',dict(password='invalid'),403)
        inn='0000000000'
        def respond(*args,**kwargs):
            return Mock(status_code=200,json=lambda:dict(reference=kwargs['json']['reference'],url='https://pay.example.org/session',status='verified',token='mock_token_123456789',inn=inn,last4='1234'))
        with patch('recipient.requests.post',side_effect=respond):
            self.post(self.user,'startBinding',data)
            self.post(self.user,'checkBinding',{},403)
            inn='7707083893'
            self.post(self.user,'checkBinding')
            self.post(self.user,'checkBinding',{},409)
        self.assertEqual(self.summary()['binding']['last4'],'1234')
        self.assertNotIn('mock_token',str(self.summary()))

    def test_badge_and_moderation(self):
        import server
        self.buy()
        uid=self.state(self.user)['me']['id']
        mid=self.state(self.guest)['me']['id']
        cfg=self.app.config
        conn=server.vault.connect(cfg['DATABASE'],cfg['DB_KEY'])
        self.addCleanup(conn.close)
        conn.execute('UPDATE users SET trusted=1 WHERE id=?',(uid,))
        for i in range(2,7):
            conn.execute("""INSERT INTO events(id,owner,title,date,status,cap,price,art,city,genre,place,description)
                         VALUES(?,?,'Show',?,'approved',15,0,0,'Москва','Техно','Hall','test')""",(i,uid,server.now()-server.DAY*3))
        for i in range(10,20):
            conn.execute("INSERT INTO users(id,name) VALUES(?,'Test')",(i,))
            conn.execute("INSERT INTO bookings(event,user,used,pass) VALUES(2,?,1,?)",(i,str(i)))
            conn.execute("INSERT INTO ratings VALUES(2,?,?)",(i,4+i%2))
        conn.execute("INSERT INTO community VALUES(1,2,10,'OK',?,0)",(b'photo',))
        conn.execute("INSERT INTO community VALUES(2,2,?,'own',NULL,0)",(mid,))
        conn.commit()
        self.assertTrue(self.state(self.user)['events'][0]['hostStats']['reliable'])
        conn.execute('UPDATE bookings SET used=0 WHERE user=11')
        conn.commit()
        self.assertFalse(self.state(self.user)['events'][0]['hostStats']['reliable'])
        self.post(self.admin,'toggleMod',dict(id=mid,enable=True))
        self.post(self.guest,'publishPost',dict(id=2),403)
        self.post(self.guest,'publishPost',dict(id=1))
        self.post(self.guest,'removePost',dict(id=1),403)
        info=self.guest.get('/api/hosts/1').get_json()
        self.assertEqual(info['photos'][0]['id'],1)
        self.assertEqual(info['reviews'][0]['stars'],4)
