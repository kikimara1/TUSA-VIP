"""Cross-client gate protocol, authority boundaries and replay behaviour."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
import server
import test_local_checkin
import test_v4

class GateTests(unittest.TestCase):
    setUp = test_v4.PulseTests.setUp
    post = test_v4.PulseTests.post
    state = test_v4.PulseTests.state
    pay = test_v4.PulseTests.pay
    administrator = test_v4.PulseTests.administrator
    public_event = test_v4.PulseTests.public_event
    register = test_local_checkin.LocalCheckinTests.register

    def prepare(self):
        self.event['cap']=4
        self.public_event()
        self.post(self.guest,'join',dict(id=1))
        self.ticket=self.state(self.guest)['events'][0]['ticket']
        self.device=self.app.test_client()
        self.settings=dict(op='create',label='Вход №1',hours=4,password=self.payload['password'])
        self.grant=self.manage(self.settings)
        self.token=self.grant['token']

    def manage(self,settings,expected=200,client=None,secure=True):
        response=(client or self.user).post('/api/gates/1',json=settings,base_url='https://localhost' if secure else 'http://localhost',headers={'X-Tusa':'2'})
        self.assertEqual(response.status_code,expected,response.data[:200])
        self.assertEqual(response.headers['Cache-Control'],'no-store')
        return response.get_json()

    def scan(self,mode='check',expected=200,**opts):
        key=opts.pop('key','unique_scan_key_001')
        headers={'Authorization':'Bearer '+opts.pop('token',self.token),'Idempotency-Key':key}
        path='/api/v1/events/'+str(opts.pop('eid',1))+'/tickets/'+mode
        r=self.device.post(path,base_url='https://localhost' if opts.pop('secure',True) else 'http://localhost',
            headers=headers,json=opts.pop('payload',{'code':opts.pop('code',self.ticket)}))
        if expected is not None:self.assertEqual(r.status_code,expected,r.data[:200])
        self.assertEqual(r.headers['Cache-Control'],'no-store')
        for field in [self.ticket,self.token,'guest','@example.org']:
            self.assertNotIn(field,r.get_data(as_text=True))
        return r.get_json()

    def test_check_repeat_admit_and_revoke(self):
        self.prepare()
        for _ in range(2):
            self.assertEqual(self.scan(code=self.ticket.lower())['status'],'valid')
        self.assertEqual(self.post(self.user,'checkTicket',dict(id=1,code=self.ticket))['status'],'valid')
        self.assertFalse(self.state(self.guest)['events'][0]['used'])
        result=self.scan('admit')
        self.assertEqual(result['status'],'admitted')
        repeat=self.scan('admit')
        self.assertEqual(repeat,dict(status='already_recorded',stamp=result['stamp']))
        self.assertEqual(self.scan('admit',409,key='next_scan_key_002')['status'],'used')
        self.assertEqual(self.scan('check',409)['status'],'used')
        self.assertEqual(self.scan('admit',409,code='A'*24)['status'],'key_conflict')
        self.post(self.user,'scan',dict(id=1,code=self.ticket),409)
        active=self.manage(dict(op='list'))
        self.assertNotIn(self.token,str(active))
        self.assertEqual(active['devices'][0]['admitted'],1)
        self.assertEqual(self.manage(dict(op='revoke',device=self.grant['device']))['devices'],[])
        self.scan(expected=401)

    def test_scope_and_expiry(self):
        self.prepare()
        for user in (self.guest,self.admin):
            self.manage(self.settings,403,user)
        self.manage(dict(self.settings,password='wrong'),403)
        self.manage(dict(self.settings,hours=100),400)
        self.manage(self.settings,403,secure=False)
        self.scan(expected=403,secure=False)
        self.scan(expected=401,token='invalid')
        self.scan(expected=401,eid=2)
        self.scan(expected=400,payload={'code':True})
        self.scan(expected=400,payload={'code':self.ticket,'event':1})
        self.scan('admit',400,key='')
        self.scan('admit',400,code='https://example.org')
        self.assertEqual(self.scan('admit',409,code='0'*24)['status'],'not_found')
        with patch('server.now',return_value=self.grant['expires']):
            self.scan(expected=401)
            self.assertFalse(self.manage(dict(op='list'))['devices'])
        self.assertFalse(self.state(self.guest)['events'][0]['used'])

    def test_web_device_race(self):
        self.prepare()
        barrier=Barrier(2)
        def run(web):
            barrier.wait(timeout=10)
            if web:
                return self.user.post('/api/scan',headers={'X-Tusa':'2'},json=dict(id=1,code=self.ticket)).json['status']
            return self.scan('admit',None)['status']
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(list(pool.map(run,(True,False))),['admitted','used'])
        self.assertEqual(self.user.get('/api/guests/1').json['counts']['admitted'],1)

    def test_revoke_on_cancel_and_session_reset(self):
        self.prepare()
        self.post(self.user,'endSessions')
        self.scan(expected=401)
        self.token=self.manage(self.settings)['token']
        self.post(self.user,'cancel',dict(id=1))
        self.scan(expected=401)

    def test_transfer_invalidates_previous_barcode(self):
        self.prepare()
        friend=self.register('gate-friend@example.org','Саша')
        uid=self.state(friend)['me']['id']
        sender=self.state(self.guest)['me']['id']
        self.post(self.guest,'gift',dict(id=1,target=uid))
        self.post(friend,'take',dict(id=1,target=sender))
        self.assertEqual(self.scan('admit',409)['status'],'not_found')
        new=self.state(friend)['events'][0]['ticket']
        self.assertEqual(self.scan('admit',code=new)['status'],'admitted')

    def test_blocked_holder_and_closed_window(self):
        self.prepare()
        start=self.state(self.guest)['events'][0]['date']
        with patch('server.now',return_value=start-server.DAY-1):
            self.assertEqual(self.scan('admit',409)['status'],'closed')
            self.manage(self.settings,409)
        self.post(self.admin,'block',dict(id=self.state(self.guest)['me']['id']))
        self.assertNotEqual(self.scan('admit',409)['status'],'admitted')

    def test_attendance_is_opt_in_short_lived_and_scoped(self):
        self.prepare()
        friend=self.register('gate-friend@example.org','Катя')
        friend_id=self.state(friend)['me']['id']
        self.post(friend,'join',dict(id=1))
        def here(client,op='list',status=200,**fields):
            r=client.post('/api/attendance/1',json=dict(op=op,**fields),headers={'X-Tusa':'2'})
            self.assertEqual(r.status_code,status,r.data[:150])
            return r.json
        here(self.guest,status=403)
        self.scan('admit')
        here(friend,status=403)
        self.post(self.user,'scan',dict(id=1,code=self.state(friend)['events'][0]['ticket']))
        self.assertEqual(here(friend)['items'],[])
        here(self.user,status=403)
        here(self.guest,'show',400)
        here(self.guest,'show',400,consent=True,revision=server.LEGAL_REV,latitude=50)
        def share():
            return here(self.guest,'show',consent=True,revision=server.LEGAL_REV)
        shared=share()
        self.assertTrue(shared['items'][0]['mine'])
        self.assertLessEqual(shared['until']-shared['stamp'],90*60000)
        data=here(friend)['items'][0]
        self.assertEqual(set(data),{'name','until','mine'})
        self.assertFalse(data['mine'])
        self.post(self.guest,'ignore',dict(id=friend_id))
        self.assertFalse(here(friend)['items'])
        self.post(self.guest,'ignore',dict(id=friend_id,undo=True))
        self.assertTrue(here(friend)['items'])
        here(self.guest,'hide')
        self.assertFalse(here(friend)['items'])
        with patch('server.now',return_value=share()['until']+1):
            self.assertFalse(here(friend)['items'])
        share()
        self.post(self.guest,'logout')
        self.assertFalse(here(friend)['items'])

    def test_api_paid_vip_refund(self):
        self.public_event(500)
        with patch('server.gateway',return_value=dict(test=True,id='demo',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.guest,'pay',dict(event=1,tier='VIP'))
            payload=create.call_args.kwargs['json']
        with patch('server.gateway',return_value=dict(payload,test=True,id='demo',status='succeeded',paid=True)):
            self.post(self.guest,'verify',dict(event=1))
        self.ticket=self.state(self.guest)['events'][0]['ticket']
        self.device=self.app.test_client()
        self.token=self.manage(dict(op='create',label='Контроль',hours=1,password=self.payload['password']))['token']
        self.assertEqual(self.scan(),dict(status='valid',tier='VIP'))
        self.post(self.guest,'refund',dict(id=1))
        self.assertEqual(self.scan('admit',409)['status'],'restricted')
        oid=self.state(self.admin)['refunds'][0]['id']
        with patch('server.gateway',return_value=dict(id='demo',refunded_amount=payload['amount'])):
            self.post(self.admin,'refundCheck',dict(order=oid))
        self.assertEqual(self.scan('admit',409)['status'],'not_found')

    def test_request_boundaries_and_retention(self):
        self.prepare()
        url='/api/v1/events/1/tickets/admit'
        # An authorized organizer cookie is not a scanner token.
        r=self.user.post(url,base_url='https://localhost',json={'code':self.ticket})
        self.assertEqual(r.status_code,401)
        self.scan('check?extra=1',400)
        self.scan('admit',400,code='A'*1200)
        stamp=server.now()
        with patch('server.now',return_value=stamp):
            for _ in range(120):
                self.scan()
            self.assertEqual(self.scan(expected=429)['status'],'rate_limited')
        with patch('server.now',return_value=stamp+60000):
            self.scan('admit')
        with patch('server.now',return_value=self.grant['expires']+1):
            self.state(self.guest)
        with self.app.app_context():
            server.g.app_db=self.app.config['DATABASE']
            self.assertEqual(server.one('SELECT count(*) FROM gate_devices')[0],0)
            self.assertEqual(server.one('SELECT count(*) FROM gate_receipts')[0],0)
            self.assertGreater(server.one('SELECT used FROM bookings')[0],0)

    def test_guest_who_owns_another_event_has_no_admission_rights_here(self):
        self.prepare()
        guest_id=self.state(self.guest)['me']['id']
        with patch('server.gateway',return_value=dict(test=True,id='org-sub',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.guest,'pay',dict(tier='VIP'))
            data=create.call_args.kwargs['json']
        with patch('server.gateway',return_value=dict(data,id='org-sub',test=True,status='succeeded',paid=True)):
            self.post(self.guest,'verify')
        self.post(self.guest,'create',dict(self.event,title='Другой организатор',date=server.now()+600000))
        self.post(self.admin,'approve',dict(id=2,checked=True))
        self.post(self.user,'join',dict(id=2))
        self.assertTrue(any(e['id']==2 and e['owner']==guest_id for e in self.state(self.guest)['events']))
        their_code=next(e['ticket'] for e in self.state(self.user)['events'] if e['id']==2)
        for c,event,code in [(self.guest,1,self.ticket),(self.user,2,their_code)]:
            self.assertEqual(c.get(f'/api/guests/{event}').status_code,403)
            for op in ('scan','checkTicket'):
                self.post(c,op,dict(id=event,code=code),403)
        self.manage(self.settings,403,self.guest)
        self.assertEqual(self.scan(eid=2,expected=401,code=their_code)['status'],'unauthorized')
        self.assertEqual(self.scan(code=their_code,expected=409)['status'],'not_found')
        self.assertEqual(self.post(self.guest,'scan',dict(id=2,code=their_code))['status'],'admitted')
        self.assertEqual(self.post(self.user,'scan',dict(id=1,code=self.ticket))['status'],'admitted')

    def test_restore_keeps_used_ticket_without_restoring_scanners_or_presence(self):
        from contextlib import closing
        import vault
        self.prepare()
        stamp=self.scan('admit')['stamp']
        self.post(self.guest,'attendance/1',dict(op='show',revision=server.LEGAL_REV,consent=True))
        path=self.app.config['DATABASE']
        key=self.app.config['DB_KEY']
        snapshot=path.with_suffix('.tusabak')
        target=path.with_name('restored.sqlite')
        vault.snapshot(path,snapshot,key)
        vault.snapshot(snapshot,target,key,restore=True)
        with closing(vault.connect(target,key,readonly=True)) as conn:
            vault.check(conn)
            self.assertEqual(conn.execute('SELECT used FROM bookings WHERE pass=?',(self.ticket,)).fetchone()[0],stamp)
            self.assertIsNone(conn.execute('SELECT 1 FROM devices WHERE closed=0').fetchone())
            for table in ('gate_devices','gate_receipts','at_venue'):
                self.assertIsNone(conn.execute('SELECT 1 FROM '+table).fetchone(),table)

    def test_missing_payment_is_restricted_in_list_and_scanner(self):
        self.prepare()
        # Simulate a stale booking imported without a confirmed payment.
        with self.app.app_context():
            server.g.app_db=self.app.config['DATABASE']
            server.db().execute('UPDATE events SET price=500 WHERE id=1')
            server.db().commit()
        guests=self.user.get('/api/guests/1').json
        self.assertEqual(guests['counts'],dict(restricted=1,admitted=0,waiting=0))
        self.assertEqual(self.scan(expected=409)['status'],'restricted')
        self.assertEqual(self.scan('admit',409)['status'],'restricted')
        self.post(self.user,'scan',dict(id=1,code=self.ticket),409)
        self.assertEqual(self.user.get('/api/guests/1').json['counts']['admitted'],0)
