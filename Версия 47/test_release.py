import unittest
from contextlib import closing
import server
import test_site
import vault


class ReleaseTests(unittest.TestCase):
    setUp = test_site.SiteTest.setUp
    state = test_site.SiteTest.state
    post = test_site.SiteTest.post

    def test_isolated_notification(self):
        self.post(self.guest,'register',dict(self.payload,email='guest@example.org'))
        ids=[self.state(c)['me']['id'] for c in (self.user,self.guest)]
        with closing(vault.connect(self.app.config['DATABASE'],self.app.config['DB_KEY'])) as db:
            db.executemany("INSERT INTO alerts(user,event,body) VALUES(?,0,'Тест')", [(ids[0],),(ids[1],),(ids[0],)])
            db.commit()
        first,other=[self.state(c)['alerts'][0]['id'] for c in (self.user,self.guest)]
        self.post(self.user,'read',dict(id=other,one=True))
        self.post(self.user,'read',dict(id=first,one=True))
        self.assertEqual([a['seen'] for a in self.state(self.user)['alerts'][:2]],[1,0])
        self.assertFalse(self.state(self.guest)['alerts'][0]['seen'])

    def test_public_boundary(self):
        c=self.app.test_client()
        for url in ['/', '/api','/legal','/api/guests/1']:
            r=c.get(url)
            self.addCleanup(r.close)
            self.assertEqual(r.headers['Cross-Origin-Resource-Policy'],'same-origin')
            self.assertIn('no-store',r.headers['Cache-Control'])
        self.assertEqual(c.get('/api/guests/1').status_code,403)
        self.assertIsNone(c.get('/api').json['me'])
