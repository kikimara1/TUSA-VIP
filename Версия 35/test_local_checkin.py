"""Admission workflow, event ownership and chat visibility regressions."""
import base64
from pathlib import Path
from unittest.mock import patch
import test_site
import test_v4
import server


class LocalCheckinTests(test_site.unittest.TestCase):
    setUp = test_site.SiteTest.setUp
    post = test_site.SiteTest.post
    state = test_site.SiteTest.state
    administrator = test_site.SiteTest.administrator
    pay = test_site.SiteTest.pay
    public_event = test_v4.PulseTests.public_event

    def register(self,email,name):
        client=self.app.test_client()
        self.post(client,'register',dict(self.payload,email=email,name=name))
        return client

    def test_checkin_roles_counts_and_privacy_during_event(self):
        self.event['cap']=3
        self.public_event()
        helper=self.register('helper@example.org','Сотрудник')
        outsider=self.register('outsider@example.org','Посторонний')
        helper_id=self.state(helper)['me']['id']
        self.post(self.user,'helper',dict(id=1,target=helper_id))
        self.post(self.guest,'join',dict(id=1))
        code=self.state(self.guest)['events'][0]['ticket']
        for c in (outsider,self.guest,self.admin,helper):
            self.assertEqual(c.get('/api/guests/1').status_code,403)
        start=self.state(self.user)['events'][0]['date']
        with patch('server.now',return_value=start+1000):
            event=self.state(helper)['events'][0]
            self.assertTrue(event['helper'])
            self.assertEqual(event['place'],'Лофт')
            self.assertEqual(self.state(outsider)['events'],[])
            for c in (self.guest,self.admin,helper):
                self.post(c,'checkTicket',dict(id=1,code=code),403)
                self.post(c,'scan',dict(id=1,code=code),403)
            before=self.user.get('/api/guests/1').json
            self.assertEqual(before['counts'],dict(admitted=0,waiting=1,restricted=0))
            self.assertEqual(before['guests'][0]['tier'],'Free')
            self.assertTrue(before['scanOpen'])
            self.assertEqual(before['regulars'],[])
            self.assertNotIn(code,str(before))
            self.assertNotIn('buyer@example.org',str(before))
            self.post(outsider,'scan',dict(id=1,code=code),403)
            result=self.post(self.user,'scan',dict(id=1,code=code))
            self.assertEqual(result['stamp'],start+1000)
            self.post(self.user,'scan',dict(id=1,code=code),409)
            after=self.user.get('/api/guests/1').json
            self.assertEqual(after['counts'],dict(admitted=1,waiting=0,restricted=0))
            self.assertEqual(after['guests'][0]['used'],start+1000)
            self.post(self.user,'unhelper',dict(id=1,target=helper_id))
            self.assertEqual(helper.get('/api/guests/1').status_code,403)
            self.assertEqual(self.state(helper)['events'],[])
            self.post(helper,'scan',dict(id=1,code=code),403)
            self.post(self.user,'helper',dict(id=1,target=helper_id))
        with patch('server.now',return_value=start+server.DAY+1000):
            self.assertEqual(helper.get('/api/guests/1').status_code,403)
            self.assertEqual(self.state(helper)['events'],[])
            self.assertFalse(self.user.get('/api/guests/1').json['scanOpen'])
            self.post(self.user,'unhelper',dict(id=1,target=helper_id))

    def test_pending_refund_is_not_admissible_and_tier_shown(self):
        self.public_event(500)
        with patch('server.gateway',return_value=dict(test=True,id='demo',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.guest,'pay',dict(event=1,tier='VIP'))
            payload=create.call_args.kwargs['json']
        with patch('server.gateway',return_value=dict(payload,test=True,id='demo',status='succeeded',paid=True)):
            self.post(self.guest,'verify',dict(event=1))
        code=self.state(self.guest)['events'][0]['ticket']
        self.assertEqual(self.user.get('/api/guests/1').json['guests'][0]['tier'],'VIP')
        self.post(self.guest,'refund',dict(id=1))
        data=self.user.get('/api/guests/1').json
        self.assertEqual(data['counts']['restricted'],1)
        self.assertEqual(data['counts']['waiting'],0)
        self.post(self.user,'scan',dict(id=1,code=code),409)

    def test_hidden_media_and_read_watermark(self):
        self.public_event()
        self.post(self.guest,'join',dict(id=1))
        uid=self.state(self.guest)['me']['id']
        picture=base64.b64encode(Path('assets/icon192.png').read_bytes()).decode()
        r=self.guest.post('/chat/1',json=dict(body='Фото',image=picture),headers={'X-Tusa':'2'})
        self.assertEqual(r.status_code,200)
        mid=r.json['items'][0]['id']
        self.assertEqual(self.user.get('/media/'+str(mid)).status_code,200)
        self.assertEqual(self.state(self.user)['events'][0]['unread'],1)
        self.user.get('/chat/1')
        self.assertEqual(self.state(self.user)['events'][0]['unread'],0)
        self.post(self.user,'ignore',dict(id=uid))
        self.assertEqual(self.user.get('/media/'+str(mid)).status_code,404)
        self.assertEqual(self.user.get('/chat/1').json['items'],[])
        self.post(self.user,'ignore',dict(id=uid,undo=True))
        self.assertEqual(self.state(self.user)['events'][0]['unread'],0)
        self.assertEqual(self.user.get('/media/'+str(mid)).status_code,200)
        self.post(self.admin,'block',dict(id=uid))
        self.assertEqual(self.user.get('/media/'+str(mid)).status_code,404)
        self.assertEqual(self.state(self.user)['events'][0]['unread'],0)

    def test_chat_history_search_paging_privacy_and_read_only(self):
        import json
        import vault
        self.public_event()
        guest_id=self.state(self.guest)['me']['id']
        owner_id=self.state(self.user)['me']['id']
        outsider=self.register('outsider@example.org','Посторонний')
        def search(client,query,expected=200,**extra):
            r=client.post('/chat/1/search',json=dict(query=query,**extra),headers={'X-Tusa':'2'})
            self.assertEqual(r.status_code,expected,r.data[:200])
            return r.get_json()
        search(self.guest,'ёлка',403)
        self.post(self.guest,'join',dict(id=1))
        db=vault.connect(self.app.config['DATABASE'],self.app.config['DB_KEY'])
        try:
            # Old records exceed both chat's latest 100 and history's per-call batch.
            db.executemany('INSERT INTO chat(event,user,body,stamp) VALUES(1,?,?,?)',
                           [(owner_id,f'Ёлка была здесь {i}',server.now()) for i in range(35)])
            mid=db.execute('INSERT INTO chat(event,user,body,stamp) VALUES(1,?,?,?)',(owner_id,'Опрос',server.now())).lastrowid
            db.execute('INSERT INTO extras(message,poll) VALUES(?,?)',(mid,json.dumps(['Вариант Ёлка','Море'])))
            hidden=db.execute('INSERT INTO chat(event,user,body,stamp) VALUES(1,?,?,?)',(guest_id,'Приватная ёлка',server.now())).lastrowid
            reply=db.execute('INSERT INTO chat(event,user,body,stamp) VALUES(1,?,?,?)',(owner_id,'Ответ',server.now())).lastrowid
            db.execute('INSERT INTO replies VALUES(?,?)',(reply,hidden))
            db.executemany('INSERT INTO chat(event,user,body,stamp) VALUES(1,?,?,?)',
                           [(guest_id,f'Другие новости {i}',server.now()) for i in range(410)])
            db.commit()
        finally: db.close()
        search(outsider,'ёлка',403)
        search(self.user,'x',400)
        search(self.user,'ёлка',400,before=-2)
        unread=self.state(self.user)['events'][0]['unread']
        first=search(self.user,'ЕЛКА')
        self.assertEqual(first['items'],[])
        self.assertEqual(first['searched'],400)
        self.assertIsNotNone(first['nextBefore'])
        second=search(self.user,'елка',before=first['nextBefore'])
        self.assertEqual(len(second['items']),30)
        self.assertTrue(any('Вариант Ёлка' in m['poll'] for m in second['items']))
        self.assertTrue(any(m['quote']=='Приватная ёлка' for m in second['items']))
        third=search(self.user,'елка',before=second['nextBefore'])
        self.assertEqual(len(third['items']),8)
        self.assertIsNone(third['nextBefore'])
        self.assertTrue(set(m['id'] for m in second['items']).isdisjoint(m['id'] for m in third['items']))
        self.assertEqual(self.state(self.user)['events'][0]['unread'],unread)
        self.post(self.user,'ignore',dict(id=guest_id))
        result=search(self.user,'приватная')
        self.assertEqual(result['items'],[])
        self.assertIsNone(result['nextBefore'])
        # Ticket withdrawal closes history just like live chat.
        self.post(self.guest,'leave',dict(id=1))
        search(self.guest,'елка',403)

    def test_simultaneous_scans_only_one_is_accepted(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        self.public_event()
        helper=self.register('helper@example.org','Сотрудник')
        helper_id=self.state(helper)['me']['id']
        self.post(self.user,'helper',dict(id=1,target=helper_id))
        self.post(self.user,'helper',dict(id=1,target=helper_id))
        self.assertEqual(sum(a['body']=='Вы соорганизатор' for a in self.state(helper)['alerts']),1)
        self.post(self.guest,'join',dict(id=1))
        code=self.state(self.guest)['events'][0]['ticket']
        self.post(helper,'scan',dict(id=1,code=code),403)
        second=self.app.test_client()
        self.post(second,'login',dict(email=self.payload['email'],password=self.payload['password']))
        barrier=Barrier(2)
        def scan(c):
            barrier.wait(timeout=5)
            result=c.post('/api/scan',json=dict(id=1,code=code),headers={'X-Tusa':'2'})
            return result.status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(scan,(self.user,second))),[200,409])
        self.assertEqual(self.user.get('/api/guests/1').json['counts']['admitted'],1)
