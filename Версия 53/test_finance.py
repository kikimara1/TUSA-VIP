from unittest.mock import patch

import server
import unittest
import test_v4


class FinanceTests(unittest.TestCase):
    setUp = test_v4.PulseTests.setUp
    state = test_v4.PulseTests.state
    post = test_v4.PulseTests.post
    administrator = test_v4.PulseTests.administrator
    pay = test_v4.PulseTests.pay
    public_event = test_v4.PulseTests.public_event

    def buy(self, complete=True):
        self.public_event(501)
        self.app.config['FEE_BPS']=375
        with patch('server.gateway',return_value=dict(test=True,id='payment',confirmation={'confirmation_url':'https://example.org/pay'})) as create:
            self.post(self.guest,'pay',dict(event=1))
            self.payload_paid=dict(create.call_args.kwargs['json'],id='payment',status='succeeded',paid=True,test=True)
        self.app.config['FEE_BPS']=800
        if complete:
            self.complete()

    def complete(self):
        with patch('server.gateway',return_value=self.payload_paid):
            self.post(self.guest,'verify',dict(event=1))

    def summary(self):
        return self.user.get('/api/finance').get_json()

    def test_settlement(self):
        self.buy()
        self.assertEqual(self.summary()['fees'],1879)
        self.assertEqual(self.summary()['held'],48221)
        self.assertEqual(self.guest.get('/api/finance').get_json()['gross'],0)
        self.assertEqual(self.app.test_client().get('/api/finance.csv').status_code,401)
        self.assertIn('482,21',self.user.get('/api/finance.csv').get_data(as_text=True))
        request=dict(amount=48221)
        self.post(self.user,'payoutRequest',request,409)
        with patch('server.now',return_value=server.now()+4*server.DAY):
            self.post(self.admin,'reviewPayment',dict(id=1,action='release',checked=True,note='Площадка подтвердила проведение'))
            self.post(self.user,'payoutRequest',request)
            self.post(self.user,'payoutRequest',request,409)
            self.post(self.guest,'payoutClaim',dict(id=1),403)
            self.post(self.admin,'payoutReject',dict(id=1,reason='Уточните реквизиты'))
            self.assertEqual(self.summary()['balance'],48221)
            self.post(self.user,'payoutRequest',request)
            self.post(self.admin,'payoutClaim',dict(id=2,recipientChecked=True))
            self.post(self.admin,'payoutSent',dict(id=2,reference='bank-123'))
            self.post(self.admin,'payoutSent',dict(id=2,reference='bank-123'),409)
            self.assertEqual(self.summary()['sent'],48221)
            self.assertEqual(self.summary()['balance'],0)

    def test_cancel_during_checkout(self):
        self.buy(complete=False)
        self.post(self.user,'cancel',dict(id=1))
        self.complete()
        self.assertFalse(self.state(self.guest)['events'])
        order=dict(order=self.state(self.admin)['refunds'][0]['id'])
        self.post(self.admin,'refundDeny',order,409)
        self.assertEqual(self.summary()['reviewing'],50100)

    def test_refund_retry(self):
        self.buy()
        self.post(self.user,'cancel',dict(id=1))
        order=dict(order=self.state(self.admin)['refunds'][0]['id'])
        self.post(self.guest,'refundSend',order,403)
        with patch('server.requests.request',side_effect=server.requests.Timeout()) as first:
            self.post(self.admin,'refundSend',order,502)
        result=dict(id='refund-id',payment_id='payment',amount=self.payload_paid['amount'],status='pending')
        with patch('server.gateway',return_value=result) as retry:
            self.post(self.admin,'refundSend',order)
            self.assertEqual(retry.call_args.kwargs['headers'],first.call_args.kwargs['headers'])
        with patch('server.gateway',return_value=dict(result,payment_id='wrong')):
            self.post(self.admin,'refundSend',order,502)
        with patch('server.gateway',return_value=dict(result,status='succeeded')) as check:
            self.post(self.admin,'refundSend',order)
            self.assertEqual(check.call_args.args[1:3],('GET','/refund-id'))
        self.assertEqual(self.summary()['returned'],50100)
        self.assertEqual(self.summary()['fees'],0)
        self.assertEqual(self.summary()['net'],0)
        self.post(self.admin,'refundSend',order,409)

    def test_refund_webhook(self):
        self.buy()
        payload=dict(event='refund.succeeded',object=dict(payment_id='payment'))
        with patch('server.gateway',return_value=dict(id='payment',refunded_amount=self.payload_paid['amount'],test=True)) as check:
            for _ in range(2):
                response=self.guest.post('/payments/webhook',json=payload)
                self.assertEqual(response.status_code,204)
            check.assert_called_once()
        self.assertFalse(self.state(self.guest)['events'][0]['ticket'])
        self.assertEqual(self.summary()['returned'],50100)

    def test_refund_stops_unpaid_transfer(self):
        self.buy()
        with patch('server.now',return_value=server.now()+4*server.DAY):
            self.post(self.admin,'reviewPayment',dict(id=1,action='release',checked=True,note='Площадка подтвердила проведение'))
            self.post(self.user,'payoutRequest',dict(amount=48221))
            self.post(self.guest,'refund',dict(id=1))
            self.post(self.admin,'payoutClaim',dict(id=1),409)
            self.post(self.admin,'payoutReject',dict(id=1,reason='Возврат'))
            self.assertEqual(self.summary()['balance'],0)

    def test_legacy_and_pro(self):
        self.buy()
        with server.vault.connect(self.app.config['DATABASE'],self.app.config['DB_KEY']) as conn:
            conn.execute('DELETE FROM rates')
        self.assertEqual(self.summary()['fees'],0)
        self.app.config['PRO_PRICE']=1234
        self.assertEqual(self.state(self.user)['proPrice'],1234)
        remote=dict(test=True,id='pro',confirmation={'confirmation_url':'https://example.org/pay'})
        with patch('server.gateway',return_value=remote) as create:
            self.post(self.user,'pay',dict(tier='PRO'))
            self.assertEqual(create.call_args.kwargs['json']['amount']['value'],'1234.00')
