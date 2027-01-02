"""Access checks for organizer pages, reports, analytics and chat references."""
from contextlib import closing
from unittest.mock import patch
import unittest

import server
import vault
import test_site
import test_v4


class Release50(unittest.TestCase):
    setUp = test_site.SiteTest.setUp
    post = test_site.SiteTest.post
    state = test_site.SiteTest.state
    administrator = test_site.SiteTest.administrator
    pay = test_site.SiteTest.pay
    public_event = test_v4.PulseTests.public_event

    def test_owner_stats_and_archive(self):
        self.public_event()
        self.post(self.guest,'follow',dict(id=1))
        self.post(self.guest,'join',dict(id=1))
        ticket=self.state(self.guest)['events'][0]['ticket']
        self.post(self.user,'scan',dict(id=1,code=ticket))
        anon=self.app.test_client()
        for client in (self.guest,self.admin,anon):
            self.assertEqual(client.get('/api/trends/1').status_code,403)
        point,=self.user.get('/api/trends/1').json['points']
        self.assertEqual(set(point),{'visits','stamp'})
        self.assertEqual(point['visits'],1)
        uid=self.state(self.guest)['me']['id']
        with patch('server.now',return_value=server.now()+200000):
            self.assertEqual(anon.get('/api/hosts/1').status_code,404)
            self.assertEqual(self.guest.get('/api/hosts/1').json,dict(history=[],reviews=[],followers=1,photos=[]))
            cfg=self.app.config
            with closing(vault.connect(cfg['DATABASE'],cfg['DB_KEY'])) as db:
                db.execute('UPDATE events SET private=0 WHERE id=1')
                db.execute("INSERT INTO community(event,user,body,approved) VALUES(1,?,'Хорошо',1)",(uid,))
                db.commit()
            data=anon.get('/api/hosts/1').json
            self.assertEqual(set(data['history'][0]),{'title','genre','city','date'})
            self.assertEqual(data['reviews'][0]['body'],'Хорошо')
            self.post(self.user,'ignore',dict(id=uid))
            self.assertEqual(self.user.get('/api/hosts/1').json['reviews'],[])

    def test_decision_history(self):
        self.public_event()
        self.post(self.guest,'report',dict(id=1,reason='Чат №123 · автор №5 · test'))
        self.assertEqual(self.state(self.admin)['reports'][0]['source'],'event')
        rid=self.state(self.admin)['reports'][0]['id']
        data=dict(id=rid,decision='confirmed')
        self.post(self.user,'resolve',data,403)
        self.post(self.admin,'resolve',dict(id=rid,decision='invalid'),400)
        self.post(self.admin,'resolve',data)
        self.post(self.admin,'resolve',data,409)
        self.assertFalse(self.state(self.admin)['reports'])
        self.post(self.guest,'reopen',dict(id=rid),403)
        self.post(self.admin,'reopen',dict(id=rid))
        self.post(self.admin,'reopen',dict(id=rid),409)
        state=self.state(self.admin)
        self.assertEqual(len(state['reports']),1)
        self.assertEqual([row['decision'] for row in state['reviewLog']],['reopened','confirmed'])
        for client in (self.user,self.guest,self.app.test_client()):
            self.assertNotIn('reviewLog',self.state(client))

    def test_reply_visibility(self):
        self.public_event()
        self.post(self.guest,'join',dict(id=1))
        def send(client,**fields):
            return client.post('/chat/1',json=fields,headers={'X-Tusa':'2'}).json['items'][0]
        msg=send(self.guest,body='Встречаемся?')
        reply=send(self.user,body='Да',reply=msg['id'])
        self.assertEqual((reply['quote'],reply['reply']),(msg['body'],msg['id']))
        self.post(self.user,'ignore',dict(id=msg['author']))
        item,=self.user.get('/chat/1').json['items']
        self.assertFalse(item['quote'])
        self.assertNotIn('reply',item)

    def test_chat_report_source(self):
        self.public_event()
        self.post(self.guest,'join',dict(id=1))
        headers={'X-Tusa':'2'}
        message=self.user.post('/chat/1',json=dict(body='Проверка'),headers=headers).json['items'][0]
        self.assertEqual(self.guest.post('/chat/1',headers=headers,json=dict(
            op='flag',id=message['id'],reason='test')).status_code,200)
        report,=self.state(self.admin)['reports']
        self.assertEqual(report['source'],'chat')
        self.post(self.admin,'resolve',dict(id=report['id']))
        self.assertEqual(self.state(self.admin)['reviewLog'][0]['source'],'chat')

    def test_chart_amounts_after_refunds(self):
        self.public_event(500)
        cfg=self.app.config
        with closing(vault.connect(cfg['DATABASE'],cfg['DB_KEY'])) as db:
            for oid,status in [('sale','paid'),('part','refunded'),('full','refunded'),('wait','pending')]:
                db.execute('INSERT INTO orders(id,amount,paid_at,event,status) VALUES(?,500,?,1,?)',
                           (oid,server.now(),status))
            db.execute("INSERT INTO partial_returns VALUES('part',200)")
            db.commit()
        points=self.user.get('/api/trends/1').json['points']
        self.assertEqual(sum(p['paid'] for p in points),3)
        self.assertEqual(sum(p['net'] for p in points),800)


class ReadinessTests(unittest.TestCase):
    def test_configuration(self):
        import readiness
        env=dict(PUBLIC_URL='https://test.example.org',SMTP_HOST='mail.example.org',
                 SMTP_FROM='team@example.org',SMTP_USER='team',SMTP_PASSWORD='sample-value',
                 TUSA_OPERATOR='test',TUSA_DEMO='0')
        with patch('production.smtplib.SMTP_SSL') as transport:
            self.assertEqual(readiness.config(env),[])
            self.assertTrue(readiness.config(dict(env,TUSA_LIVE='1')))
            issues=readiness.config(env,sales=True)
            self.assertTrue(issues)
            self.assertNotIn(env['SMTP_PASSWORD'],str(issues))
            transport.assert_not_called()
