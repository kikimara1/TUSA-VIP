from unittest.mock import patch
import unittest
import test_finance
import server
import settlement


class Settlement(unittest.TestCase):
    base=test_finance.FinanceTests
    setUp=base.setUp
    state=base.state
    post=base.post
    administrator=base.administrator
    pay=base.pay
    public_event=base.public_event
    buy=base.buy
    complete=base.complete
    summary=base.summary

    def setup_sale(self,entered=True):
        self.buy()
        event=self.state(self.guest)['events'][0]
        self.end=event['endsAt']
        self.assertEqual(self.end,event['date']+4*3600000)
        self.release=dict(id=1,action='release',checked=True,note='Сверены входы и проведение')
        self.amount=dict(amount=48221)
        self.claim=dict(id=1,recipientChecked=True)
        self.ok=dict(id=1,answer='ok')
        if entered:self.post(self.user,'scan',dict(id=1,code=event['ticket']))

    def test_guest_confirmation_then_review(self):
        self.setup_sale()
        self.post(self.guest,'afterParty',self.ok,409)
        with patch('server.now',return_value=self.end):
            for _ in range(2):
                info=self.state(self.guest)
                self.assertTrue(info['events'][0]['surveyDue'])
                self.assertEqual(sum(a['body']==settlement.PROMPT for a in info['alerts']),1)
            self.post(self.user,'afterParty',self.ok,409)
            self.post(self.guest,'afterParty',self.ok)
            self.post(self.guest,'afterParty',self.ok,409)
            self.assertNotIn('surveyDue',self.state(self.guest)['events'][0])
            self.post(self.admin,'reviewPayment',self.release,409)
        with patch('server.now',return_value=self.end+server.DAY):
            self.post(self.user,'payoutRequest',self.amount,409)
            self.post(self.user,'reviewPayment',self.release,403)
            self.post(self.admin,'reviewPayment',self.release)
            self.assertEqual(self.summary()['balance'],48221)
            self.post(self.user,'payoutRequest',self.amount)
            self.post(self.admin,'payoutClaim',dict(id=1),400)
            self.post(self.admin,'payoutClaim',self.claim)
            self.post(self.guest,'report',dict(id=1,reason='Спор'))
            self.post(self.admin,'payoutSent',dict(id=1,reference='ref-123'),409)
            self.assertEqual(self.summary()['events'][0]['stage'],'dispute')
            self.assertTrue(self.summary()['history'][0]['suspended'])
            self.assertTrue(self.state(self.admin)['transfers'][0]['suspended'])
            self.post(self.admin,'resolve',dict(id=1,decision='dismissed'))
            self.assertEqual(self.summary()['events'][0]['stage'],'review')
            self.assertEqual(self.summary()['released'],0)

    def test_unscanned_guest_can_report(self):
        self.setup_sale(False)
        with patch('server.now',return_value=self.end):
            self.assertFalse(self.user.get('/api/guests/1').json['scanOpen'])
            ticket=self.state(self.guest)['events'][0]['ticket']
            self.post(self.user,'scan',dict(id=1,code=ticket),409)
        with patch('server.now',return_value=self.end+3*server.DAY):
            self.post(self.guest,'afterParty',self.ok,403)
            self.post(self.guest,'afterParty',dict(id=1,answer='issue',reason='Двери закрыты'))
            self.post(self.admin,'reviewPayment',self.release,409)
            self.assertIn('Двери закрыты',self.state(self.admin)['reports'][0]['reason'])
            self.assertNotIn('Двери закрыты',str(self.summary()))

    def test_no_feedback_and_freeze(self):
        self.setup_sale(False)
        with patch('server.now',return_value=self.end+server.DAY):
            self.post(self.admin,'reviewPayment',self.release,409)
        with patch('server.now',return_value=self.end+3*server.DAY):
            self.assertEqual(self.summary()['balance'],0)
            self.post(self.admin,'reviewPayment',self.release)
            self.post(self.user,'payoutRequest',self.amount)
            review=self.summary()['events'][0]['decision']
            self.post(self.admin,'reviewPayment',dict(self.release,action='freeze',decision=review))
            self.post(self.admin,'payoutClaim',self.claim,409)
            self.assertEqual(self.summary()['events'][0]['stage'],'frozen')
