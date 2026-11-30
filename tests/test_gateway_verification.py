import hashlib
import hmac
import importlib
import json
import os
import secrets
import unittest
from unittest.mock import patch

from requests import Response


class GatewayVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app_secret = secrets.token_hex(32)
        cls.verify_token = secrets.token_hex(32)
        with patch.dict(os.environ, {
            'SECRET_KEY': secrets.token_hex(32),
            'WHATSAPP_APP_SECRET': cls.app_secret,
            'WEBHOOK_VERIFY_TOKEN': cls.verify_token,
            'DATABASE_URL': 'sqlite:///:memory:',
        }):
            cls.gateway = importlib.import_module('app')
        cls.gateway.app.config['TESTING'] = True

    def setUp(self):
        self.client = self.gateway.app.test_client()
        self.reference = 'fixture-order'
        with self.gateway.app.app_context():
            self.gateway.Transaction.query.delete()
            self.gateway.db.session.add(self.gateway.Transaction(
                reference=self.reference, amount=50, currency='NGN',
                phone_number='15550100000', status='PENDING',
            ))
            self.gateway.db.session.commit()

    def signature_for(self, body):
        digest = hmac.new(self.app_secret.encode(), body, hashlib.sha256).hexdigest()
        return 'sha256=' + digest

    def test_subscription_challenge_uses_the_verify_token(self):
        response = self.client.get('/webhook', query_string={
            'hub.mode': 'subscribe',
            'hub.verify_token': self.verify_token,
            'hub.challenge': '1234',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, b'1234')

    def test_signed_message_reaches_the_handler(self):
        message = {'text': {'body': 'Olá'}}
        value = {'messages': [message]}
        body = json.dumps({
            'object': 'whatsapp_business_account',
            'entry': [{'changes': [{'field': 'messages', 'value': value}]}],
        }, ensure_ascii=False, indent=2).encode()
        with patch.object(self.gateway, 'process_message') as process:
            response = self.client.post('/webhook', data=body, content_type='application/json',
                                        headers={'X-Hub-Signature-256': self.signature_for(body)})
        self.assertEqual(response.status_code, 200)
        process.assert_called_once_with(message, value)

    def test_webhook_rejects_missing_or_nonmatching_signatures(self):
        body = b'{"object":"whatsapp_business_account"}'
        signature = self.signature_for(body)
        for headers, data in (
            ({}, body),
            ({'X-Hub-Signature-256': 'invalid'}, body),
            ({'X-Hub-Signature-256': signature}, body + b' '),
        ):
            with self.subTest(headers=bool(headers), body_changed=data != body):
                with patch.object(self.gateway, 'process_message') as process:
                    response = self.client.post('/webhook', data=data, content_type='application/json',
                                                headers=headers)
                self.assertEqual(response.status_code, 403)
                process.assert_not_called()

    def test_webhook_rejects_events_when_app_secret_is_unset(self):
        with patch.object(self.gateway, 'WHATSAPP_APP_SECRET', ''):
            response = self.client.post('/webhook')
        self.assertEqual(response.status_code, 503)

    def test_signed_invalid_json_is_rejected(self):
        body = b'not JSON'
        response = self.client.post('/webhook', data=body, content_type='application/json',
                                    headers={'X-Hub-Signature-256': self.signature_for(body)})
        self.assertEqual(response.status_code, 400)

    def callback(self, **overrides):
        query = {'status': 'successful', 'tx_ref': self.reference, 'transaction_id': '1234'}
        return self.client.get('/payment/callback', query_string={**query, **overrides})

    def saved_status(self):
        with self.gateway.app.app_context():
            return self.gateway.Transaction.query.filter_by(reference=self.reference).one().status

    def verification(self, **overrides):
        return {'success': True, 'status': 'successful', 'tx_ref': self.reference,
                'amount': '50.00', 'currency': 'NGN', **overrides}

    def test_matching_payment_is_confirmed_only_once(self):
        with patch.object(self.gateway.flutterwave_service, 'verify_transaction',
                          return_value=self.verification(currency='ngn')) as verify:
            with patch.object(self.gateway.whatsapp_service, 'send_payment_confirmation') as send:
                first = self.callback()
                second = self.callback()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertIn(b'Payment Successful!', first.data)
        self.assertEqual(verify.call_count, 2)
        self.assertEqual(self.saved_status(), 'successful')
        send.assert_called_once_with(recipient_phone='15550100000', reference=self.reference,
                                    amount=50, currency='NGN')

    def test_mismatched_payments_leave_the_record_pending(self):
        for difference in (
            {'tx_ref': 'another-order'}, {'amount': 49.99}, {'amount': '50.01'},
            {'amount': None}, {'amount': 'NaN'}, {'currency': 'USD'}, {'currency': None},
        ):
            with self.subTest(difference=difference):
                with patch.object(self.gateway.flutterwave_service, 'verify_transaction',
                                  return_value=self.verification(**difference)):
                    with patch.object(self.gateway.whatsapp_service, 'send_payment_confirmation') as send:
                        response = self.callback()
                self.assertEqual(response.status_code, 400)
                self.assertNotIn(b'Payment Successful!', response.data)
                self.assertEqual(self.saved_status(), 'PENDING')
                send.assert_not_called()

    def test_flutterwave_amount_is_compared_before_float_rounding(self):
        provider_response = Response()
        provider_response.status_code = 200
        provider_response.encoding = 'utf-8'
        provider_response._content = (
            b'{"status":"success","data":{"status":"successful","tx_ref":"fixture-order",'
            b'"amount":50.00000000000000001,"currency":"NGN"}}'
        )
        with patch('services.flutterwave.requests.get', return_value=provider_response):
            with patch.object(self.gateway.whatsapp_service, 'send_payment_confirmation') as send:
                response = self.callback()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.saved_status(), 'PENDING')
        send.assert_not_called()

    def test_provider_status_overrides_redirect_status(self):
        with patch.object(self.gateway.flutterwave_service, 'verify_transaction',
                          return_value=self.verification(status='failed')):
            with patch.object(self.gateway.whatsapp_service, 'send_payment_confirmation') as send:
                response = self.callback(status='successful')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Payment Not Completed', response.data)
        self.assertEqual(self.saved_status(), 'failed')
        send.assert_not_called()

    def test_callbacks_without_a_verified_payment_cannot_show_success(self):
        with patch.object(self.gateway.flutterwave_service, 'verify_transaction') as verify:
            with patch.object(self.gateway.whatsapp_service, 'send_payment_confirmation') as send:
                missing = self.callback(transaction_id='')
                cancelled = self.callback(status='failed', transaction_id='')
                invalid = self.callback(transaction_id='not-a-numeric-id')
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(cancelled.status_code, 200)
        self.assertIn(b'Payment Not Completed', cancelled.data)
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(self.saved_status(), 'PENDING')
        verify.assert_not_called()
        send.assert_not_called()

    def test_unavailable_verification_does_not_confirm_payment(self):
        with patch.object(self.gateway.flutterwave_service, 'verify_transaction', return_value={'success': False}):
            with patch.object(self.gateway.whatsapp_service, 'send_payment_confirmation') as send:
                response = self.callback()
        self.assertEqual(response.status_code, 502)
        self.assertEqual(self.saved_status(), 'PENDING')
        send.assert_not_called()
