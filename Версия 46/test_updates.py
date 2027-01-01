import unittest
import server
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

    def test_capacity(self):
        from unittest.mock import patch
        with patch('server.gateway',return_value=self.pay()): self.post(self.user,'verify')
        self.post(self.user,'create',dict(self.event,cap=2,capacity=1),400)
        form=dict(self.event,genre='Квартирники',weeks=2)
        self.post(self.user,'create',form,400)
        self.post(self.user,'create',dict(form,quiet=True))
        admin=self.administrator()
        self.assertIn('Квартирник',self.state(admin)['events'][1]['flags'])
        self.post(admin,'approve',dict(id=2),400)
        self.post(admin,'approve',dict(id=2,checked=True))

    def test_support(self):
        admin=self.administrator()
        self.post(self.guest,'register',dict(self.payload,email='guest@example.org'))
        tid=self.post(self.user,'supportNew',dict(topic='Спор',body='Вопрос'))['thread']
        self.assertEqual(self.state(self.guest)['cases'],[])
        reply=dict(id=tid,body='Ответ')
        self.post(self.guest,'supportReply',reply,404)
        self.post(admin,'supportReply',reply)
        self.assertTrue(self.state(self.user)['cases'][0]['messages'][1]['staff'])
        self.post(admin,'supportClose',reply)
        self.post(self.user,'supportReply',reply,409)
        self.post(self.user,'supportOpen',reply)

    import test_finance
    public_event=test_finance.FinanceTests.public_event
    buy=test_finance.FinanceTests.buy
    complete=test_finance.FinanceTests.complete
    summary=test_finance.FinanceTests.summary

    def test_partial(self):
        from unittest.mock import patch
        self.app.config.update(RECEIPTS=True,VAT=1)
        self.buy()
        self.assertEqual(self.payload_paid['receipt']['customer']['email'],'buyer@example.org')
        self.post(self.guest,'refund',dict(id=1,amount=502),400)
        self.post(self.guest,'refund',dict(id=1,amount=210),400)
        self.post(self.guest,'refund',dict(id=1,amount=210,partial=True))
        order=self.state(self.admin)['refunds'][0]
        self.assertEqual(order['amount'],210)
        result=dict(id='refund-id',payment_id='payment',amount=dict(currency='RUB',value='210.00'),status='succeeded')
        with patch('server.gateway',return_value=result) as api:
            self.post(self.admin,'refundSend',dict(order=order['id']))
            self.assertEqual(api.call_args.kwargs['json']['receipt']['items'][0]['amount'],result['amount'])
        self.assertEqual(self.summary()['returned'],21000)
        self.assertEqual(self.summary()['retained'],29100)
        self.assertEqual(self.state(self.user)['events'][0]['income'],291)
        self.assertEqual(self.summary()['balance'],0)
        self.assertIn('210,00',self.user.get('/api/finance.csv').get_data(as_text=True))

    def test_circle(self):
        self.public_event()
        self.post(self.user,'circleJoin',expected=403)
        for c in [self.user,self.guest]:
            self.post(c,'profile',dict(name='Ира',color='#123456',cover=0,interests='Кино'))
            self.post(c,'circleJoin',dict(legalRevision=server.LEGAL_REV,consent=True))
            self.assertTrue(self.state(c)['me']['hidden'])
        friend=self.state(self.user)['people'][0]
        self.assertNotIn('email',friend)
        other=dict(id=friend['id'],body='тест')
        own=dict(id=self.state(self.user)['me']['id'])
        self.post(self.user,'befriend',other)
        self.post(self.user,'acceptFriend',other,409)
        self.post(self.guest,'acceptFriend',own)
        self.post(self.user,'inviteFriend',dict(other,event=1))
        self.assertEqual(self.state(self.guest)['invites'][0]['event'],1)
        self.post(self.user,'sendLetter',other,403)
        self.app.config['DM']=True
        self.post(self.user,'sendLetter',other)
        self.assertEqual(self.post(self.guest,'readLetters',own)['messages'][0]['body'],'тест')
        self.post(self.guest,'ignore',own)
        self.post(self.user,'sendLetter',other,403)
        self.assertFalse(self.state(self.guest)['people'])

    def test_support_upgrade(self):
        import server
        path=self.app.config['DATABASE']
        self.post(self.user,'supportNew',dict(topic='Вопрос',body='Сохранить'))
        conn=server.vault.connect(path,self.app.config['DB_KEY'])
        conn.executescript('DROP TABLE replies; ALTER TABLE support_replies RENAME TO replies;')
        conn.close()
        upgraded=server.create_app(dict(DATABASE=path,DEMO=False,TESTING=True,TEST_SHOP=True))
        client=upgraded.test_client()
        self.post(client,'login',self.payload)
        self.assertEqual(self.state(client)['cases'][0]['messages'][0]['body'],'Сохранить')

    def test_receipt_owner(self):
        from unittest.mock import patch
        self.app.config.update(RECEIPTS=True,VAT=1)
        self.buy()
        receipt=dict(order=self.state(self.guest)['orders'][0]['id'])
        self.post(self.user,'receiptCheck',receipt,404)
        with patch('server.gateway',return_value=dict(self.payload_paid,receipt_registration='succeeded')):
            self.post(self.guest,'receiptCheck',receipt)
        self.assertEqual(self.state(self.guest)['orders'][0]['receipt'],'succeeded')

    def test_partial_cancel_and_reauth(self):
        from unittest.mock import patch
        self.buy()
        self.post(self.guest,'refund',dict(id=1,amount=250,partial=True))
        self.post(self.user,'cancel',dict(id=1))
        item=self.state(self.admin)['refunds'][0]
        self.assertEqual(item['amount'],501)
        self.app.config['LIVE']=True
        with patch('server.gateway') as gateway:
            self.post(self.admin,'refundSend',dict(order=item['id']),403)
            self.post(self.admin,'refundSend',dict(order=item['id'],password='wrong'),403)
            gateway.assert_not_called()
