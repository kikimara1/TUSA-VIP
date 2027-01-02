"""Payment notifications delivered before the checkout response was stored."""
import unittest
from unittest.mock import patch

import server
import test_v4


class BookingRecoveryTests(unittest.TestCase):
    setUp = test_v4.PulseTests.setUp
    state = test_v4.PulseTests.state
    post = test_v4.PulseTests.post
    administrator = test_v4.PulseTests.administrator
    pay = test_v4.PulseTests.pay
    public_event = test_v4.PulseTests.public_event

    def interrupted(self, client, **params):
        with patch('server.requests.request', side_effect=server.requests.Timeout()) as sender:
            self.post(client, 'pay', params, 502)
        request = sender.call_args.kwargs['json']
        self.payment = dict(id='test-remote', metadata=request['metadata'], amount=request['amount'],
                            test=True, paid=True, status='succeeded')
        self.notice = dict(event='payment.succeeded', object=self.payment.copy())

    def deliver(self, status=200):
        response = self.app.test_client().post('/payments/webhook', json=self.notice)
        self.assertEqual(response.status_code, status, response.data[:200])

    def test_paid_ticket_recovered_once(self):
        self.public_event(501)
        self.interrupted(self.guest, event=1)
        self.assertTrue(self.state(self.guest)['events'][0]['waiting'])
        with patch('server.gateway', return_value=self.payment) as lookup:
            self.deliver()
            ticket = self.state(self.guest)['events'][0]['ticket']
            self.assertTrue(ticket)
            self.deliver()
            self.assertEqual(self.state(self.guest)['events'][0]['ticket'], ticket)
            self.assertEqual(self.post(self.guest, 'verify', dict(event=1))['status'], 'paid')
            self.assertEqual(lookup.call_count, 1)
            self.assertEqual(lookup.call_args.args[1:], ('GET', '/test-remote'))

    def test_canceled_releases_waitlist_once(self):
        self.public_event(501)
        self.interrupted(self.guest, event=1)
        self.post(self.admin, 'queue', dict(id=1))
        self.notice['event'] = 'payment.canceled'
        self.payment.update(status='canceled', paid=False)
        with patch('server.gateway', return_value=self.payment):
            self.deliver()
            self.deliver()
        state = self.state(self.admin)
        self.assertEqual(state['events'][0]['remaining'], 1)
        self.assertEqual([a['body'] for a in state['alerts']], ['Освободилось место'])

    def test_notification_before_redirect_response(self):
        def provider(cfg, method, path='', **kwargs):
            if method == 'GET':
                return self.payment
            request = kwargs['json']
            self.payment = dict(id='early', metadata=request['metadata'], amount=request['amount'],
                                test=True, paid=True, status='succeeded')
            self.notice = dict(event='payment.succeeded', object=self.payment)
            self.deliver()
            return dict(id='early', test=True, status='pending',
                        confirmation={'confirmation_url':'https://example.org/stale-payment'})

        with patch('server.gateway', side_effect=provider):
            response = self.post(self.user, 'pay')
            self.assertEqual(response['url'], 'https://example.org/?payment=0&order='+self.payment['metadata']['order'])
            self.assertEqual(self.state(self.user)['orders'][0]['status'], 'paid')

    def test_subscription_requires_independent_confirmation(self):
        self.interrupted(self.user)
        for mismatch in [dict(id='other'), dict(metadata={'order':'other'}), dict(test=False),
                         dict(amount={'value':'1.00','currency':'RUB'})]:
            with patch('server.gateway', return_value=dict(self.payment, **mismatch)):
                self.deliver(409)
        self.assertFalse(self.state(self.user)['me']['until'])
        with patch('server.gateway', return_value=self.payment):
            self.deliver()
            expiry = self.state(self.user)['me']['until']
            self.assertGreater(expiry, server.now()+29*server.DAY)
            self.deliver()
            self.assertEqual(self.state(self.user)['me']['until'], expiry)
