import unittest
import test_site

class Updates(unittest.TestCase):
    setUp=test_site.SiteTest.setUp
    state=test_site.SiteTest.state
    post=test_site.SiteTest.post
    administrator=test_site.SiteTest.administrator
    pay=test_site.SiteTest.pay

    def test_host(self):
        uid=self.state(self.user)['me']['id']
        admin=self.administrator()
        d=dict(company='Тест',inn='7707083893',registry='1027700132195')
        self.post(self.user,'applyHost',dict(d,inn='7707083894'),400)
        self.post(self.user,'applyHost',d)
        self.assertNotIn('checks',self.state(self.guest))
        self.post(self.user,'trust',dict(id=uid,checked=True),403)
        self.post(admin,'trust',dict(id=uid,checked=True))
        self.assertTrue(self.state(self.user)['me']['trusted'])
        self.post(admin,'revokeHost',dict(id=uid,reason='test'))
        self.assertFalse(self.state(self.user)['me']['trusted'])

    def test_capacity(self):
        from unittest.mock import patch
        with patch('server.gateway',return_value=self.pay()): self.post(self.user,'verify')
        self.post(self.user,'create',dict(self.event,cap=2,capacity=1),400)
        form=dict(self.event,genre='Квартирники',weeks=2)
        self.post(self.user,'create',form,400)
        self.post(self.user,'create',dict(form,quiet=True))
        admin=self.administrator()
        self.assertIn('Квартирник',self.state(admin)['events'][1]['flags'])
        self.post(admin,'approve',dict(id=2),400)
        self.post(admin,'approve',dict(id=2,checked=True))

    def test_support(self):
        admin=self.administrator()
        self.post(self.guest,'register',dict(self.payload,email='guest@example.org'))
        tid=self.post(self.user,'supportNew',dict(topic='Спор',body='Вопрос'))['thread']
        self.assertEqual(self.state(self.guest)['cases'],[])
        reply=dict(id=tid,body='Ответ')
        self.post(self.guest,'supportReply',reply,404)
        self.post(admin,'supportReply',reply)
        self.assertTrue(self.state(self.user)['cases'][0]['messages'][1]['staff'])
        self.post(admin,'supportClose',reply)
        self.post(self.user,'supportReply',reply,409)
        self.post(self.user,'supportOpen',reply)
