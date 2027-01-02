"""Cancellation belongs to one account and never edits a ticket or a payment."""
from unittest.mock import patch
import unittest
import test_finance
import server


class SubscriptionTests(unittest.TestCase):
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

    def snapshot(self):
        me=self.state(self.user)['me']
        return dict(account=me['id'],until=me['until'],revision=me['planRevision'])

    def test_income_and_tickets_survive_cancellation(self):
        self.buy()
        plan=self.snapshot()
        ticket=self.state(self.guest)['events'][0]['ticket']
        self.post(self.app.test_client(),'cancelPlan',plan,401)
        self.post(self.guest,'cancelPlan',plan,409)
        self.post(self.user,'cancelPlan',dict(plan,account=999),409)
        self.assertFalse(self.state(self.user)['me']['planCanceled'])
        self.post(self.user,'cancelPlan',plan)
        self.assertTrue(self.state(self.user)['me']['planCanceled'])
        self.post(self.user,'create',self.event,403)
        self.post(self.user,'resubmit',dict(self.event,id=1),403)
        self.post(self.guest,'scan',dict(id=1,code=ticket),403)
        self.post(self.user,'scan',dict(id=1,code=ticket))
        report=self.summary()
        self.assertEqual(report['owner'],plan['account'])
        self.assertEqual((report['gross'],report['fees'],report['net']),(50100,1879,48221))
        self.assertEqual(self.guest.get('/api/finance').json['net'],0)
        with patch('server.now',return_value=server.now()+4*server.DAY):
            self.post(self.admin,'reviewPayment',dict(id=1,action='release',checked=True,note='Площадка подтвердила проведение'))
            self.post(self.user,'payoutRequest',dict(amount=48221))
            self.assertEqual(self.summary()['balance'],0)

    def test_restore_does_not_extend_or_charge(self):
        self.public_event()
        plan=self.snapshot()
        with patch('server.gateway',side_effect=AssertionError('unexpected payment')):
            self.post(self.user,'cancelPlan',plan)
            self.post(self.user,'cancelPlan',plan,409)
            self.post(self.user,'restorePlan',plan,409)
            self.post(self.user,'logout')
            self.post(self.user,'login',dict(email=self.payload['email'],password=self.payload['password']))
            self.assertTrue(self.state(self.user)['me']['planCanceled'])
            self.post(self.user,'restorePlan',self.snapshot())
            self.post(self.user,'cancelPlan',plan,409)
            self.assertEqual(self.snapshot()['until'],plan['until'])
            self.assertFalse(self.state(self.user)['me']['planCanceled'])
            self.post(self.user,'create',self.event)

    def test_expiry_and_new_purchase(self):
        self.public_event()
        self.post(self.user,'cancelPlan',self.snapshot())
        canceled=self.snapshot()
        with patch('server.now',return_value=canceled['until']):
            self.post(self.user,'login',dict(email=self.payload['email'],password=self.payload['password']))
            self.post(self.user,'restorePlan',canceled,409)
            self.post(self.user,'create',self.event,403)
        paid=self.pay('next-subscription')
        with patch('server.gateway',return_value=paid):
            self.post(self.user,'verify')
            self.post(self.user,'verify')
        self.assertFalse(self.state(self.user)['me']['planCanceled'])
        self.assertEqual(self.snapshot()['until'],canceled['until']+30*server.DAY)
        self.post(self.user,'restorePlan',canceled,409)

    def test_pro_visibility(self):
        self.admin=self.administrator()
        remote=dict(test=True,id='pro',confirmation={'confirmation_url':'https://example.org/pay'})
        with patch('server.gateway',return_value=remote) as create:
            self.post(self.user,'pay',dict(tier='PRO'))
            confirmed=dict(create.call_args.kwargs['json'],id='pro',status='succeeded',paid=True,test=True)
        with patch('server.gateway',return_value=confirmed):
            self.post(self.user,'verify')
        self.post(self.user,'create',dict(self.event,promoted=True))
        self.post(self.admin,'approve',dict(id=1,checked=True))
        self.assertTrue(self.state(self.guest)['events'][0]['promoted'])
        self.post(self.user,'cancelPlan',self.snapshot())
        self.assertFalse(self.state(self.guest)['events'][0]['promoted'])
        self.post(self.user,'restorePlan',self.snapshot())
        self.assertTrue(self.state(self.guest)['events'][0]['promoted'])
