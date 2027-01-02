import unittest
from unittest.mock import patch, Mock
import requests
import npd
import server
import test_site


class Npd(unittest.TestCase):
    setUp=test_site.SiteTest.setUp
    state=test_site.SiteTest.state
    post=test_site.SiteTest.post
    administrator=test_site.SiteTest.administrator

    def apply(self):
        self.admin=self.administrator()
        data=dict(company='Пример',inn='123456789047',kind='npd',npdConsent=True,legalRevision=server.LEGAL_REV)
        self.post(self.user,'applyHost',dict(data,npdConsent=False),400)
        self.post(self.user,'applyHost',dict(data,inn='123456789048'),400)
        with patch('server.check_npd',return_value={}) as auto:
            self.post(self.user,'applyHost',data)
            auto.assert_called_once()
        row=self.state(self.user)['checks'][0]
        self.assertEqual(row['registry'],'НПД')
        self.assertNotIn('checks',self.state(self.guest))
        self.target=dict(id=row['user'],checked=True,consentStamp=row['consentStamp'])

    def test_approval_is_separate(self):
        self.apply()
        self.post(self.admin,'trust',self.target,409)
        self.post(self.user,'manualNpd',self.target,403)
        self.post(self.admin,'manualNpd',self.target,409)
        with patch('npd.requests.post',return_value=Mock(status_code=200,json=lambda:dict(status=True))) as f:
            self.post(self.user,'checkNpd',self.target)
            self.post(self.user,'checkNpd',self.target)
            self.assertEqual(f.call_count,1)
            self.assertEqual(f.call_args.kwargs['json'],dict(inn='123456789047',requestDate=npd.day(server.now())))
        self.assertFalse(self.state(self.user)['me']['trusted'])
        with patch('server.now',return_value=server.now()+server.DAY):
            self.post(self.admin,'trust',self.target,409)
        self.post(self.admin,'trust',self.target)
        self.assertTrue(self.state(self.user)['me']['trusted'])

    def test_negative_and_throttle(self):
        self.apply()
        with patch('npd.lookup',return_value='no'):
            self.post(self.user,'checkNpd',self.target)
            self.post(self.user,'checkNpd',self.target,429)
        self.post(self.admin,'manualNpd',self.target,409)
        self.post(self.admin,'trust',self.target,409)

    def test_failure_fallback(self):
        self.apply()
        with patch('npd.requests.post',side_effect=requests.Timeout()):
            self.assertEqual(self.post(self.user,'checkNpd',self.target)['status'],'unknown')
        self.post(self.admin,'trust',self.target,409)
        self.post(self.admin,'manualNpd',self.target)
        self.assertEqual(self.state(self.user)['checks'][0]['npdSource'],'manual')
        self.assertFalse(self.state(self.user)['me']['trusted'])

    def test_invalid_responses(self):
        for code,value,expected in [(200,'true','unknown'),(200,False,'no'),(429,True,'unknown')]:
            with patch('npd.requests.post',return_value=Mock(status_code=code,json=lambda:dict(status=value))):
                self.assertEqual(npd.lookup('123456789047','2026-01-01'),expected)

    def test_submit_with_simulated_register(self):
        uid=self.state(self.user)['me']['id']
        with patch('npd.lookup',return_value='yes') as lookup:
            self.post(self.user,'applyHost',dict(company='Тест',inn='123456789047',kind='npd',
                npdConsent=True,legalRevision=server.LEGAL_REV))
            lookup.assert_called_once()
        self.assertEqual(self.state(self.user)['checks'][0]['npdState'],'yes')
        self.assertFalse(self.state(self.user)['me']['trusted'])
        self.post(self.administrator(),'trust',dict(id=uid,checked=True))
        self.assertTrue(self.state(self.user)['me']['trusted'])
        with self.app.app_context():
            from flask import g
            g.app_db=self.app.config['DATABASE']
            self.assertTrue(server.npd_ready(uid))
            with patch('server.now',return_value=server.now()+server.DAY):
                self.assertFalse(server.npd_ready(uid))
