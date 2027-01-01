import unittest
from unittest.mock import patch
from production import check

class DeployTests(unittest.TestCase):
    env=dict(PUBLIC_URL='https://test.example.org',SMTP_HOST='smtp.example.org',
             SMTP_USER='test',SMTP_PASSWORD='test',SMTP_FROM='test@example.org',TUSA_OPERATOR='test')

    def test_bad_settings(self):
        for bad in [dict(PUBLIC_URL='http://test.example.org'),dict(SMTP_PASSWORD=''),
                    dict(SMTP_PORT='25'),dict(TUSA_LIVE='1')]:
            with self.assertRaises(ValueError):
                check(dict(self.env,**bad))

    @patch('production.smtplib.SMTP_SSL')
    def test_no_delivery(self,smtp):
        check(self.env)
        smtp.assert_not_called()
        check(self.env,True)
        client=smtp.return_value.__enter__.return_value
        client.login.assert_called_once_with('test','test')
        client.send_message.assert_not_called()

    def test_https_for_scanners_only_behind_the_local_proxy(self):
        from server import serve_settings
        public=self.env['PUBLIC_URL']
        settings=serve_settings(public)
        self.assertEqual(settings['trusted_proxy'],'127.0.0.1')
        self.assertEqual(settings['trusted_proxy_headers'],{'x-forwarded-for','x-forwarded-proto'})
        self.assertEqual(settings['trusted_proxy_count'],1)
        for args in [('',), (public,'0.0.0.0'), (public,'192.168.1.1')]:
            self.assertNotIn('trusted_proxy',serve_settings(*args))
