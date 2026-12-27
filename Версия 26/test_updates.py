import unittest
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
        self.assertEqual(self.summary()['balance'],0)
        self.assertIn('210,00',self.user.get('/api/finance.csv').get_data(as_text=True))
