from contextlib import closing
from pathlib import Path
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import server
import test_site
import vault


class PrivacyTests(unittest.TestCase):
    setUp = test_site.SiteTest.setUp
    state = test_site.SiteTest.state
    post = test_site.SiteTest.post
    administrator = test_site.SiteTest.administrator

    def test_registration_receipts_and_hidden_default(self):
        for bad in (dict(privacy=False), dict(terms='true'), dict(legalRevision='21')):
            self.post(self.guest,'register',dict(self.payload,email='new@example.org',**bad),400)
        data=self.state(self.user)
        self.assertEqual({'adult','terms','privacy'},{r['kind'] for r in data['accepted']})
        self.assertTrue(data['me']['hidden'])
        profile=dict(name='Саша',cover=1,color='#bbeeee')
        self.post(self.user,'profile',profile)
        self.assertTrue(self.state(self.user)['me']['hidden'])
        self.post(self.user,'profile',dict(profile,hidden=False),400)
        self.post(self.user,'profile',dict(profile,hidden=False,legalRevision=server.LEGAL_REV),400)
        self.post(self.user,'visibility',dict(fields=['name'],consent=True,legalRevision=server.LEGAL_REV))
        self.assertFalse(self.state(self.user)['me']['hidden'])
        self.post(self.user,'profile',dict(profile,hidden=True))
        self.assertTrue(self.state(self.user)['me']['hidden'])
        self.assertEqual(len(self.state(self.user)['accepted']),5)
        self.assertNotIn('accepted',self.state(self.guest))

    def test_admin_requires_second_step(self):
        admin=self.administrator()
        login=dict(email='admin@example.org',password='administrator-test')
        self.app.config['ADMIN_2FA']=True
        self.assertIsNone(self.state(admin)['me'])
        self.post(admin,'login',login,403)
        secret=server.pyotp.random_base32()
        with patch('server.pyotp.random_base32',return_value=secret):
            runner=self.app.test_cli_runner()
            result=runner.invoke(args=['admin-factor',login['email']],input=server.pyotp.TOTP(secret).now()+'\n')
            self.assertEqual(result.exit_code,0)
        self.assertTrue(self.post(admin,'login',login)['challenge'])
        self.assertNotIn('safety',self.state(admin))
        with patch('server.now',return_value=server.now()+31000):
            with patch('server.pyotp.TOTP.verify',return_value=True):
                self.post(admin,'second',dict(code='123456'))
        state=self.state(admin)
        self.assertTrue(state['safety']['mandatory'])
        self.assertTrue(state['safety']['cipher'])
        self.assertNotIn('email',state['users'][0])
        self.assertNotIn('safety',self.state(self.user))
        self.post(admin,'disableFactor',login,403)

    def test_cross_site_and_headers(self):
        r=self.user.post('/api/logout',json={},headers={'X-Tusa':'2','Origin':'https://else.example'})
        self.assertEqual(r.status_code,403)
        r=self.user.get('/api')
        self.assertEqual(r.headers['X-Frame-Options'],'DENY')
        self.assertIn('max-age',r.headers['Strict-Transport-Security'])
        self.assertIn('no-store',r.headers['Cache-Control'])
        self.assertTrue(r.get_json()['me'])

    def test_alert_and_audit(self):
        self.post(self.guest,'login',dict(self.payload,password='a-different-password'),401)
        self.post(self.guest,'login',self.payload)
        self.assertTrue(any('Безопасность' in a['body'] for a in self.state(self.user)['alerts']))
        admin=self.administrator()
        uid=self.state(self.user)['me']['id']
        self.post(self.user,'applyHost',dict(company='Тест',inn='7707083893',registry='1027700132195'))
        self.post(admin,'trust',dict(id=uid,checked=True))
        summary=self.state(admin)['safety']
        self.assertEqual(summary['failures'],1)
        self.assertTrue(any(a['action']=='trust' and a['subject']==uid for a in summary['audit']))
        self.assertNotIn(self.payload['email'],str(summary))

    def test_block_real_payments_by_default(self):
        with patch.dict(os.environ,{'TUSA_LIVE':'0'}):
            app=server.create_app(dict(PUBLIC='https://example.org',DATABASE=self.app.config['DATABASE'],
                                       TEST_SHOP=False,DEMO=False,SHOP='mock',KEY='mock'))
        self.assertFalse(self.state(app.test_client())['payments'])

    def test_encrypted_restore(self):
        path=Path(self.app.config['DATABASE'])
        key=self.app.config['DB_KEY']
        self.assertNotIn(self.payload['email'].encode(),path.read_bytes())
        with closing(sqlite3.connect(path)) as plain,self.assertRaises(sqlite3.DatabaseError):
            plain.execute('SELECT name FROM users').fetchall()
        with patch.dict(os.environ,{'TUSA_BACKUP_DIR':str(path.parent/'archive')}):
            vault.automatic(path,key)
            vault.automatic(path,key)
            files=list(vault.backup_dir(path).glob('*.tusabak'))
            self.assertEqual(len(files),1)
            restored=path.parent/'restored.sqlite'
            vault.snapshot(files[0],restored,key,restore=True)
            with self.assertRaises(FileExistsError):
                vault.snapshot(files[0],restored,key)
            with closing(vault.connect(restored,key,readonly=True)) as conn:
                self.assertEqual(conn.execute('SELECT count(*) FROM devices WHERE closed=0').fetchone()[0],0)
                self.assertEqual(conn.execute('SELECT email FROM users').fetchone()[0],self.payload['email'])
            self.assertNotIn(self.payload['email'].encode(),files[0].read_bytes())

    def test_migration(self):
        dest=Path(self.app.config['DATABASE']).parent/'migrated.sqlite'
        old=dest.with_name('before.sqlite')
        with closing(sqlite3.connect(old)) as conn:
            conn.executescript(server.SCHEMA)
            conn.execute("INSERT INTO users(name) VALUES('Гость')")
            conn.commit()
        original=old.read_bytes()
        with self.assertRaises(RuntimeError):
            server.create_app(dict(DATABASE=old))
        key=self.app.config['DB_KEY']
        vault.snapshot(old,dest,key,migrate=True)
        self.assertEqual(old.read_bytes(),original)
        with closing(vault.connect(dest,key)) as db:
            self.assertEqual(db.execute('SELECT name FROM users').fetchone()[0],'Гость')
