from unittest.mock import patch
import test_site
import server

class PulseTests(test_site.unittest.TestCase):
    setUp=test_site.SiteTest.setUp
    post=test_site.SiteTest.post
    state=test_site.SiteTest.state
    administrator=test_site.SiteTest.administrator
    pay=test_site.SiteTest.pay

    def public_event(self,price=0):
        self.admin=self.administrator()
        paid=self.pay()
        with patch('server.gateway',return_value=paid):
            self.post(self.user,'verify')
        self.post(self.user,'create',dict(self.event,date=server.now()+100000,private=True,lat=55.75,lng=37.6,
            promo='HELLO',vip=price*2,price=price))
        self.post(self.admin,'approve',dict(id=1,checked=True))
        self.post(self.guest,'register',dict(self.payload,email='buyer@example.org'))
        public=self.state(self.guest)['events'][0]
        self.assertIsNone(public['lat'])
        self.assertNotIn('promo',public)
        self.assertNotEqual(public['place'],'Лофт')

    def test_meeting_groups(self):
        self.event['cap']=3
        self.public_event()
        other=self.app.test_client()
        self.post(other,'register',dict(self.payload,email='next@example.org',name='Саша'))
        for client in (self.guest,other):
            self.post(client,'join',dict(id=1))
        def event(client):
            return self.state(client)['events'][0]
        self.post(other,'company',dict(id=1,slot=4),400)
        self.post(other,'company',dict(id=1,slot=2))
        self.assertNotIn('group',event(self.guest))
        self.post(self.guest,'company',dict(id=1,slot=1))
        self.assertEqual(event(self.guest)['group'],['Аня'])
        self.assertEqual(event(other)['meetCounts'],[1,1,0])
        self.post(self.guest,'company',dict(id=1,slot=2))
        self.assertCountEqual(event(other)['group'],['Аня','Саша'])
        self.post(self.guest,'company',dict(id=1,slot=0))
        self.assertNotIn('group',event(self.guest))
        self.assertEqual(event(other)['companions'],1)

    def test_guest_pass(self):
        self.public_event()
        self.post(self.guest,'company',dict(id=1),409)
        self.post(self.guest,'join',dict(id=1))
        self.post(self.guest,'company',dict(id=1))
        event=self.state(self.guest)['events'][0]
        self.assertEqual(event['place'],'Лофт')
        self.assertEqual(event['group'],['Аня'])
        self.assertNotIn('group',self.state(self.admin)['events'][0])
        scan=dict(id=1,code=event['ticket'])
        self.post(self.admin,'scan',scan,403)
        self.post(self.user,'scan',scan)
        self.post(self.user,'scan',scan,409)
        self.post(self.guest,'leave',dict(id=1))
        self.assertTrue(self.state(self.guest)['events'][0]['used'])
        self.post(self.guest,'report',dict(id=1,reason='test'))
        self.assertEqual(len(self.state(self.admin)['reports']),1)
        with patch('server.now',return_value=server.now()+200000):
            self.post(self.guest,'rate',dict(id=1,stars=5))
            self.post(self.user,'story',dict(id=1,body='Вечер прошёл отлично'))
            self.assertFalse(self.state(self.guest)['stories'])
            self.post(self.admin,'publishStory',dict(id=1))
            self.assertEqual(len(self.state(self.guest)['stories']),1)
            self.assertFalse(self.state(self.app.test_client())['stories'])

    def test_vip_refund(self):
        self.public_event(500)
        self.post(self.guest,'pay',dict(event=1,tier='Early Bird'),409)
        self.post(self.guest,'pay',dict(event=1,tier='VIP',promo='wrong'),400)
        with patch('server.gateway',return_value=dict(test=True,id='demo',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.guest,'pay',dict(event=1,tier='VIP',promo='hello'))
            payload=create.call_args.kwargs['json']
            self.assertEqual(payload['amount']['value'],'900.00')
        with patch('server.gateway',return_value=dict(payload,test=True,id='demo',status='succeeded',paid=True)):
            self.post(self.guest,'verify',dict(event=1))
        self.post(self.guest,'refund',dict(id=1))
        oid=self.state(self.admin)['refunds'][0]['id']
        with patch('server.gateway',return_value=dict(id='demo',refunded_amount=payload['amount'])):
            self.post(self.admin,'refundCheck',dict(order=oid))
        self.assertEqual(self.state(self.user)['events'][0]['remaining'],1)
        self.assertIsNone(self.state(self.guest)['events'][0]['ticket'])

    def test_email(self):
        with patch.dict('os.environ',{'SMTP_HOST':'example.org','SMTP_FROM':'no-reply@example.org'}),patch('server.smtplib.SMTP_SSL') as transport:
            app=server.create_app(dict(DATABASE=self.app.config['DATABASE'],DEMO=False))
            client=app.test_client()
            info=dict(purpose='reset',email=self.payload['email'])
            self.post(client,'sendmail',info)
            msg=transport.return_value.__enter__.return_value.send_message.call_args.args[0]
            info.update(token=msg.get_content().split()[-1],password='fresh-password')
            self.post(client,'reset',info)
            self.post(client,'reset',info,400)
            self.post(client,'login',info)

    def test_verify_mail(self):
        with patch.dict('os.environ',{'SMTP_HOST':'example.org','SMTP_FROM':'no-reply@example.org'}),patch('server.smtplib.SMTP_SSL') as transport:
            app=server.create_app(dict(DATABASE=self.app.config['DATABASE'],DEMO=False))
            client=app.test_client()
            self.post(client,'login',self.payload)
            self.post(client,'pay',{},403)
            send=transport.return_value.__enter__.return_value.send_message
            info=dict(purpose='verify')
            send.side_effect=OSError()
            self.post(client,'sendmail',info,502)
            send.side_effect=None
            self.post(client,'sendmail',info)
            msg=send.call_args.args[0]
            self.assertEqual(msg['To'],self.payload['email'])
            code=msg.get_content().split()[-1]
            self.post(client,'sendmail',info,429)
            self.post(client,'reset',dict(info,token='wrong'),400)
            self.assertFalse(self.state(client)['me']['verified'])
            with patch('server.now',return_value=server.now()+901000):
                self.post(client,'reset',dict(info,token=code),400)
            self.post(client,'reset',dict(info,token=code))
            self.post(client,'reset',dict(info,token=code),400)
            self.assertTrue(self.state(client)['me']['verified'])

    def test_chat(self):
        self.public_event()
        path='/chat/1'
        def post(client,**d):
            return client.post(path,json=d,headers={'X-Tusa':'2'})
        self.assertEqual(self.guest.get(path).status_code,403)
        self.post(self.guest,'join',dict(id=1))
        mid=post(self.guest,body='Привет').get_json()['items'][0]['id']
        self.assertEqual(self.state(self.user)['events'][0]['unread'],1)
        self.assertEqual(post(self.guest,id=mid,op='delete').status_code,403)
        self.assertTrue(post(self.user,id=mid,op='pin').get_json()['items'][0]['pinned'])
        self.assertFalse(post(self.user,id=mid,op='delete').get_json()['items'])
        self.post(self.guest,'leave',dict(id=1))
        self.assertEqual(self.guest.get(path).status_code,403)

    def test_waitlist(self):
        self.public_event()
        key=dict(id=1)
        self.post(self.admin,'queue',key,409)
        self.post(self.guest,'join',key)
        self.post(self.admin,'queue',key)
        self.post(self.admin,'queue',key)
        self.post(self.guest,'leave',key)
        alerts=self.state(self.admin)['alerts']
        self.assertEqual(len(alerts),1)
        self.assertFalse(self.state(self.admin)['events'][0]['joined'])
        self.post(self.admin,'read',dict(id=alerts[0]['id']))
        self.assertTrue(self.state(self.admin)['alerts'][0]['seen'])
        self.post(self.admin,'join',key)
        self.assertFalse(self.state(self.admin)['events'][0]['queued'])

    def test_requests_and_media(self):
        import base64
        from pathlib import Path
        self.event.update(approval=True)
        self.public_event()
        key=dict(id=1)
        self.post(self.guest,'join',key,403)
        self.post(self.guest,'apply',key)
        req=self.state(self.user)['events'][0]['requests'][0]
        self.post(self.user,'accept',dict(id=1,user=req['user']))
        self.post(self.guest,'join',key)
        self.post(self.user,'editLive',dict(self.event,id=1,title='Концерт'))
        self.assertNotEqual(self.state(self.guest)['events'][0]['title'],'Концерт')
        self.post(self.admin,'publishEdit',key,400)
        self.post(self.admin,'publishEdit',dict(key,checked=True))
        self.assertEqual(self.state(self.guest)['events'][0]['title'],'Концерт')
        def send(**d):
            return self.guest.post('/chat/1',json=d,headers={'X-Tusa':'2'}).get_json()['items'][0]
        item=send(body='Когда?',poll=['Сегодня','Завтра'],image=base64.b64encode(Path('assets/icon192.png').read_bytes()).decode())
        self.assertEqual(self.app.test_client().get('/media/1').status_code,401)
        self.assertEqual(self.user.get('/media/1').status_code,200)
        send(op='vote',id=item['id'],value=1)
        self.assertEqual(len(send(op='reaction',id=item['id'],value=0)['counts']),2)

    def test_transfer(self):
        self.public_event(500)
        with patch('server.gateway',return_value=dict(test=True,id='gift',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.guest,'pay',dict(event=1))
            payload=create.call_args.kwargs['json']
        with patch('server.gateway',return_value=dict(payload,test=True,id='gift',status='succeeded',paid=True)):
            self.post(self.guest,'verify',dict(event=1))
        recipient=self.app.test_client()
        self.post(recipient,'register',dict(self.payload,email='friend@example.org'))
        previous=self.state(self.guest)['events'][0]['ticket']
        sender=self.state(self.guest)['me']['id']
        target=self.state(recipient)['me']['id']
        self.post(self.guest,'gift',dict(id=1,target=target))
        self.post(self.guest,'revoke',dict(id=1))
        self.assertFalse(self.state(recipient)['events'][0]['incoming'])
        self.post(self.guest,'gift',dict(id=1,target=target))
        self.post(self.admin,'take',dict(id=1,target=sender),403)
        self.post(recipient,'take',dict(id=1,target=sender))
        self.assertIsNone(self.state(self.guest)['events'][0]['ticket'])
        self.assertEqual(self.state(self.guest)['orders'][0]['amount'],500)
        self.assertFalse(self.state(recipient)['orders'])
        event=self.state(recipient)['events'][0]
        self.assertEqual(event['remaining'],0)
        self.assertNotEqual(previous,event['ticket'])
        self.post(self.user,'scan',dict(id=1,code=previous),409)
        self.post(self.user,'scan',dict(id=1,code=event['ticket']))

    def test_helper_gallery(self):
        from pathlib import Path
        import base64
        self.public_event()
        uid=self.state(self.guest)['me']['id']
        pic=base64.b64encode(Path('assets/icon192.png').read_bytes()).decode()
        self.post(self.guest,'profile',dict(background=pic,color='#b5ff60',cover=1,name='Гость'))
        self.assertEqual(self.guest.get('/background').status_code,200)
        self.post(self.guest,'view',dict(id=1))
        self.post(self.guest,'view',dict(id=1))
        self.assertEqual(self.state(self.user)['events'][0]['views'],1)
        self.post(self.guest,'post',dict(id=1,body='test'),403)
        self.post(self.user,'post',dict(id=1,image=pic,body='Встреча'))
        self.assertEqual(self.guest.get('/gallery/1').status_code,404)
        self.post(self.admin,'publishPost',dict(id=1))
        # Moderation does not turn a closed venue's gallery into a public URL.
        self.assertEqual(self.guest.get('/gallery/1').status_code,404)
        self.assertFalse(self.state(self.guest)['events'][0]['posts'])
        self.post(self.guest,'join',dict(id=1))
        self.assertEqual(self.guest.get('/gallery/1').status_code,200)
        self.assertEqual(self.state(self.guest)['events'][0]['posts'][0]['name'],'Гость')
        with patch('server.now',return_value=server.now()+200000):
            self.assertEqual(self.state(self.app.test_client())['recaps'],[])
        self.post(self.user,'helper',dict(id=1,target=uid))
        self.assertEqual(self.guest.get('/api/guests/1').status_code,403)
        self.post(self.guest,'checkTicket',dict(id=1,code=self.state(self.guest)['events'][0]['ticket']),403)
        self.post(self.guest,'cancel',dict(id=1),403)
        self.post(self.user,'unhelper',dict(id=1,target=uid))
        self.assertEqual(self.guest.get('/api/guests/1').status_code,403)

    def test_registration_retry_and_login(self):
        new = dict(self.payload, email='Guest@example.org')
        self.post(self.guest,'register',dict(new,adult=False),400)
        self.post(self.guest,'register',dict(new,password=' '*12),400)
        self.post(self.guest,'register',new)
        self.post(self.guest,'logout')
        self.post(self.guest,'register',dict(new,email='guest@example.org'),409)
        self.post(self.guest,'login',dict(new,password='wrong-password'),401)
        self.post(self.guest,'login',dict(new,email='GUEST@example.org'))
        self.assertEqual(self.state(self.guest)['me']['name'],new['name'])

    def test_submission_retry(self):
        form=dict(self.event,submission='same-form',private=True)
        self.post(self.user,'create',form,403)
        paid=self.pay()
        with patch('server.gateway',return_value=paid):
            self.post(self.user,'verify')
        self.post(self.user,'create',dict(form,description='Встреча в ЛОФТ'),400)
        self.post(self.user,'create',form)
        self.post(self.user,'create',form)
        self.assertEqual(len(self.state(self.user)['events']),1)

    def test_payment_retry_and_return(self):
        with patch('server.requests.request',side_effect=server.requests.Timeout()) as failed:
            self.post(self.user,'pay',expected=502)
            key=failed.call_args.kwargs['headers']['Idempotence-Key']
        self.post(self.user,'pay',dict(tier='PRO'),409)
        remote=self.pay()
        self.assertEqual(remote['metadata']['order'],key)
        with patch('server.gateway',return_value=dict(remote,status='canceled',paid=False)):
            self.assertEqual(self.post(self.user,'verify',dict(order=key))['status'],'canceled')
        other=self.pay('other')
        self.post(self.user,'logout')
        self.post(self.user,'verify',dict(order=key),401)
        self.post(self.user,'login',self.payload)
        with patch('server.gateway',return_value=other) as check:
            self.assertEqual(self.post(self.user,'verify',dict(order=key))['status'],'canceled')
            check.assert_not_called()
            for _ in range(2):
                self.assertEqual(self.post(self.user,'verify',other['metadata'])['status'],'paid')
            check.assert_called_once()

    def test_ticket_pending_price(self):
        self.public_event(500)
        with patch('server.gateway',return_value=dict(test=True,id='demo',confirmation={'confirmation_url':'https://example.org/pay'})):
            url=self.post(self.guest,'pay',dict(event=1,tier='VIP',promo='hello'))
        self.post(self.guest,'pay',dict(event=1,tier='Standard'),409)
        self.post(self.guest,'pay',dict(event=1,tier='VIP',promo=''),409)
        self.assertEqual(self.post(self.guest,'pay',dict(event=1)),url)

    def test_reply_and_private_handle(self):
        self.public_event()
        profile=dict(name='Анна',color='#ffffff',cover=0,handle='Party_12')
        self.post(self.user,'profile',profile)
        self.assertIsNone(self.state(self.guest)['events'][0]['handle'])
        self.post(self.user,'visibility',dict(fields=['handle'],consent=True,legalRevision=server.LEGAL_REV))
        self.assertEqual(self.state(self.guest)['events'][0]['handle'],'party_12')
        self.post(self.guest,'profile',dict(profile,handle='party_12'),409)
        self.post(self.user,'profile',dict(profile,hidden=True))
        self.assertIsNone(self.state(self.guest)['events'][0]['handle'])
        self.post(self.guest,'join',dict(id=1))
        def send(client,**data):
            return client.post('/chat/1',json=data,headers={'X-Tusa':'2'}).get_json()['items']
        mid=send(self.user,body='Во сколько?')[0]['id']
        self.assertEqual(send(self.guest,body='В восемь',reply=mid)[0]['quote'],'Во сколько?')
        self.assertIsNone(send(self.user,op='delete',id=mid)[0]['quote'])

    def test_reminder_mode(self):
        self.public_event()
        self.post(self.guest,'reminderMode',dict(muted='yes'),400)
        self.post(self.guest,'reminderMode',dict(muted=True))
        self.post(self.guest,'join',dict(id=1))
        data=self.state(self.guest)
        self.assertTrue(data['mutedReminders'])
        self.assertFalse(self.state(self.user)['mutedReminders'])
        self.assertFalse(any('До начала' in a['body'] for a in data['alerts']))
        self.post(self.guest,'reminderMode',dict(muted=False))
        data=self.state(self.guest)
        self.assertTrue(any('До начала' in a['body'] for a in data['alerts']))
        self.post(self.guest,'read',dict(id=data['alerts'][0]['id']))
        self.assertTrue(all(a['seen'] for a in self.state(self.guest)['alerts']))

    def test_chat_controls_and_reminder(self):
        self.public_event()
        self.post(self.guest,'join',dict(id=1))
        def send(client,expected=200,**body):
            response=client.post('/chat/1',json=body,headers={'X-Tusa':'2'})
            self.assertEqual(response.status_code,expected)
            return response.get_json()
        mid=send(self.guest,body='Привет')['items'][0]['id']
        self.assertEqual(send(self.user,op='flag',id=mid,reason='Спам')['online'],2)
        self.assertIn('Спам',self.state(self.admin)['reports'][0]['reason'])
        send(self.user,op='silence',id=mid,value=True)
        send(self.guest,403,body='Ещё')
        send(self.guest,op='quiet',value=True)
        for _ in range(2):
            data=self.state(self.guest)
            self.assertTrue(data['events'][0]['quiet'])
            self.assertEqual(sum('До начала' in a['body'] for a in data['alerts']),1)
        send(self.user,op='silence',id=mid,value=False)
        send(self.guest,body='Снова')

    def test_scheduled_series(self):
        paid=self.pay()
        with patch('server.gateway',return_value=paid):
            self.post(self.user,'verify')
        release=server.now()+60000
        form=dict(self.event,submission='series',weeks=3,releaseAt=release,rules='Правила',approval=True)
        for _ in range(2):
            self.post(self.user,'create',form)
        events=self.state(self.user)['events']
        self.assertEqual(len(events),3)
        self.assertTrue(all(e['rules']=='Правила' and e['approval'] for e in events))
        self.post(self.administrator(),'approve',dict(id=1,checked=True))
        self.assertFalse(self.state(self.guest)['events'])
        with patch('server.now',return_value=release+1):
            self.assertEqual(len(self.state(self.guest)['events']),1)

    def test_device_factor(self):
        password=dict(password=self.payload['password'])
        self.post(self.guest,'login',self.payload)
        self.post(self.user,'endSessions')
        self.assertIsNone(self.state(self.guest)['me'])
        setup=self.post(self.user,'setupFactor',password)
        backup=self.post(self.user,'enableFactor',dict(password,code=server.pyotp.TOTP(setup['secret']).now()))
        self.assertTrue(self.post(self.guest,'login',self.payload)['challenge'])
        self.assertIsNone(self.state(self.guest)['me'])
        self.post(self.guest,'second',dict(code=backup['backup']))
        self.assertFalse(self.state(self.guest)['factor'])
        self.post(self.guest,'erase',password)
        self.assertIsNone(self.state(self.guest)['me'])

    def test_device_revoke_and_ignore(self):
        self.public_event()
        self.post(self.guest,'join',dict(id=1))
        self.guest.post('/chat/1',json={'body':'Сообщение'},headers={'X-Tusa':'2'})
        sender=self.state(self.guest)['me']['id']
        self.post(self.user,'ignore',dict(id=sender))
        self.assertFalse(self.user.get('/chat/1').get_json()['items'])
        self.post(self.user,'ignore',dict(id=sender,undo=True))
        self.assertTrue(self.user.get('/chat/1').get_json()['items'])
        other=self.app.test_client()
        self.post(other,'login',self.payload)
        self.post(self.user,'revokeDevice',dict(id=self.state(other)['devices'][0]['id']))
        self.assertIsNone(self.state(other)['me'])

    def test_promo_rotation_and_settlement(self):
        self.public_event(501)
        def rotate(client,value,status=200):
            self.post(client,'setPromo',dict(id=1,promo=value),status)
        rotate(self.guest,'NEW',403)
        rotate(self.user,'BAD CODE',400)
        rotate(self.user,'лето_26')
        self.assertEqual(self.state(self.user)['events'][0]['promo'],'ЛЕТО_26')
        self.post(self.guest,'pay',dict(event=1,promo='HELLO'),400)
        order=dict(event=1,tier='Standard',promo='лето_26')
        with patch('server.gateway',return_value=dict(test=True,id='ticket',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            link=self.post(self.guest,'pay',order)
            payment=dict(create.call_args.kwargs['json'],id='ticket',test=True,status='succeeded',paid=True)
            self.assertEqual(payment['amount']['value'],'450.00')
            rotate(self.user,'')
            self.assertEqual(self.post(self.guest,'pay',order),link)
            self.post(self.guest,'pay',dict(order,promo=''),409)
            self.assertEqual(create.call_count,1)
        self.assertEqual(self.state(self.user)['events'][0]['breakdown'],[])
        with patch('server.gateway',return_value=payment):
            for _ in range(2):
                self.post(self.guest,'verify',dict(event=1))
        event=self.state(self.user)['events'][0]
        self.assertEqual(event['tickets'],1)
        self.assertEqual(event['breakdown'],[dict(tier='Standard',sold=1,gross=450,returned=0,discounted=1,savings=51)])
        public=self.state(self.guest)['events'][0]
        self.assertFalse({'promo','breakdown','income'} & set(public))
        self.assertEqual(self.guest.get('/chat/1').status_code,200)

    def test_pin_permissions_and_removed_message(self):
        self.public_event()
        self.post(self.user,'setPromo',dict(id=1,promo='FREE'),409)
        self.post(self.guest,'join',dict(id=1))
        def send(client,**d):
            return client.post('/chat/1',json=d,headers={'X-Tusa':'2'})
        mid=send(self.guest,body='Сбор у входа').get_json()['items'][0]['id']
        send(self.user,id=mid,op='pin')
        self.assertEqual(send(self.guest,id=mid,op='unpin').status_code,403)
        self.assertEqual(send(self.user,id=mid+10,op='pin').status_code,404)
        self.assertTrue(self.guest.get('/chat/1').get_json()['items'][0]['pinned'])
        self.assertFalse(send(self.user,id=mid,op='unpin').get_json()['items'][0]['pinned'])
