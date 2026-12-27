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
