import os
import tempfile
import unittest
from unittest.mock import patch

import preview
import server


class RoomTest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        with patch.dict(os.environ,dict(TUSA_LIVE='1',SMTP_FROM='fake@example.org',SMTP_HOST='local',
                YOOKASSA_SHOP_ID='fake',YOOKASSA_SECRET_KEY='fake')):
            self.app=preview.make_preview(temp.name,['http://192.168.10.100:3000/'])
        self.guest=self.app.test_client()
        self.host=self.app.test_client()
        self.room=self.app.config['ROOM']

    def post(self,c,action,expected=200,ip='127.0.0.1',**data):
        r=c.post('/api/'+action,json=data,headers={'X-Tusa':'2'},environ_overrides={'REMOTE_ADDR':ip})
        self.assertEqual(r.status_code,expected,r.data[:250])
        return r.get_json()

    def join(self):
        self.post(self.host,'enterRoom',code=self.room['host'],adult=True)
        self.post(self.guest,'enterRoom',code=self.room['pin'],adult=True,name='Маша')

    def test_device_roles(self):
        with self.host.get('/') as page: self.assertIn(b'/room.js',page.data)
        self.assertEqual(self.guest.get('/api').status_code,401)
        self.post(self.guest,'enterRoom',403,code=self.room['host'],adult=True,ip='192.168.1.1')
        self.post(self.guest,'enterRoom',400,code=self.room['pin'],name='Гость')
        self.join()
        user=self.guest.get('/api').get_json()
        self.assertNotIn('roomAccess',user)
        self.assertFalse(user['me']['admin'])
        self.assertFalse(user['mail'] or user['payments'] or self.app.config['LIVE'])
        self.assertTrue(self.host.get('/api').get_json()['me']['admin'])
        self.assertNotIn(self.room['host'],self.host.get('/api').get_data(as_text=True))
        for action in ['pay','register','login','sendmail','payoutRequest','applyHost']:
            self.post(self.guest,action,403)
        self.post(self.guest,'logout')
        self.assertEqual(self.guest.get('/api').status_code,401)

    def test_shared_event(self):
        self.join()
        self.post(self.guest,'roomPlan',tier='VIP')
        self.post(self.guest,'create',title='Вечер',date=server.now()+server.DAY,art=0,genre='Квартирники',
                  city='Пермь',place='Секрет',description='Музыка',quiet=True,cap=1,capacity=5,private=True,
                  responsible=True,price=490)
        event=next(e for e in self.host.get('/api').json['events'] if e['title']=='Вечер')
        self.assertEqual(event['status'],'pending')
        eid=event['id']
        self.post(self.guest,'approve',403,id=eid,checked=True)
        self.post(self.host,'approve',id=eid,checked=True)
        buyer=self.app.test_client()
        self.post(buyer,'enterRoom',code=self.room['pin'],name='Ира',adult=True)
        def offered(c):
            return next(e for e in c.get('/api').json['events'] if e['id']==eid)
        self.assertNotIn('Секрет',str(offered(buyer)))
        self.assertEqual(buyer.get('/chat/'+str(eid)).status_code,403)
        self.post(buyer,'join',id=eid,tier='Standard')
        self.assertEqual(offered(buyer)['place'],'Секрет')
        self.assertEqual(offered(buyer)['demoAmount'],490)
        self.assertEqual(buyer.get('/chat/'+str(eid)).status_code,200)
        self.assertEqual(offered(self.guest)['remaining'],0)
        self.assertEqual(self.host.get('/api').json['sales'],[])

    def test_normal_server_cannot_open_room(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=server.create_app(dict(DATABASE=tmp+'/other.db',TEST_SHOP=True,DEMO=True)).test_client()
            self.assertFalse(c.get('/api').json['room'])
            self.assertEqual(c.get('/room.js').status_code,404)
            self.post(c,'enterRoom',401,code=self.room['host'],adult=True)

    def test_gift_preserves_vip_on_a_new_qr(self):
        self.join()
        owner=self.guest
        self.post(owner,'roomPlan',tier='VIP')
        self.post(owner,'create',title='Тариф и подарок',date=server.now()+3600000,art=0,genre='Квартирники',
                  city='Пермь',place='Сцена',description='Музыка',quiet=True,cap=1,capacity=5,
                  responsible=True,price=490,vip=700)
        eid=next(e['id'] for e in self.host.get('/api').json['events'] if e['title']=='Тариф и подарок')
        self.post(self.host,'approve',id=eid,checked=True)
        buyer,friend=self.app.test_client(),self.app.test_client()
        def enter(client,name):
            self.post(client,'enterRoom',code=self.room['pin'],name=name,adult=True)
            return client.get('/api').json['me']['id']
        sender=enter(buyer,'Лена')
        target=enter(friend,'Миша')
        def event(client):
            return next(e for e in client.get('/api').json['events'] if e['id']==eid)
        self.post(buyer,'join',id=eid,tier='VIP')
        old=event(buyer)['ticket']
        self.post(buyer,'gift',id=eid,target=target)
        self.post(friend,'take',id=eid,target=sender)
        new=event(friend)['ticket']
        self.assertNotEqual(old,new)
        self.assertIsNone(event(buyer)['ticket'])
        self.assertEqual(self.post(owner,'checkTicket',409,id=eid,code=old)['status'],'not_found')
        self.assertEqual(self.post(owner,'checkTicket',id=eid,code=new)['tier'],'VIP')
        self.assertEqual(event(friend)['demoAmount'],700)
        self.assertEqual(owner.get('/api/guests/'+str(eid)).json['guests'][0]['tier'],'VIP')
        self.post(friend,'scan',403,id=eid,code=new)
        self.assertEqual(self.post(owner,'scan',id=eid,code=new)['status'],'admitted')
