"""Tests for the EitaaYar notification service and its signal.

Every test mocks ``requests.post`` (or the notification function), so no
real network request is ever made.
"""

from __future__ import annotations

from unittest import mock

import requests
from django.test import TestCase

from shop import notifications
from shop.models import EitaaUser, Product

from .helpers import make_category, make_product, make_seller

POST = 'shop.notifications.requests.post'


def ok_response(payload=None, status=200):
    response = mock.Mock()
    response.status_code = status
    response.json.return_value = payload if payload is not None else {'ok': True, 'result': 'success'}
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(f'{status}')
    else:
        response.raise_for_status.return_value = None
    return response


class SendMessageTests(TestCase):
    def env(self, **values):
        return mock.patch.dict('os.environ', values, clear=False)

    def test_success_with_token(self):
        with self.env(EITAAYAR_API_TOKEN='tok-123'), mock.patch(POST, return_value=ok_response()) as post:
            self.assertTrue(notifications.send_eitaayar_message('279058397', 'سلام'))
        post.assert_called_once()
        args, kwargs = post.call_args
        self.assertEqual(args[0], 'https://eitaayar.ir/api/app/sendMessage')
        self.assertEqual(kwargs['json'], {'token': 'tok-123', 'chat_id': 279058397, 'text': 'سلام'})
        self.assertEqual(kwargs['timeout'], (3, 5))

    def test_no_token_sends_nothing_and_logs_warning(self):
        with mock.patch.dict('os.environ', {}, clear=False) as env:
            env.pop('EITAAYAR_API_TOKEN', None)
            with mock.patch(POST) as post, self.assertLogs('shop.notifications', 'WARNING'):
                self.assertFalse(notifications.send_eitaayar_message('1', 'x'))
        post.assert_not_called()

    def test_blank_token_treated_as_missing(self):
        with self.env(EITAAYAR_API_TOKEN='   '), mock.patch(POST) as post:
            with self.assertLogs('shop.notifications', 'WARNING'):
                self.assertFalse(notifications.send_eitaayar_message('1', 'x'))
        post.assert_not_called()

    def test_missing_chat_id_or_text_sends_nothing(self):
        with self.env(EITAAYAR_API_TOKEN='t'), mock.patch(POST) as post:
            with self.assertLogs('shop.notifications', 'WARNING'):
                self.assertFalse(notifications.send_eitaayar_message('', 'x'))
                self.assertFalse(notifications.send_eitaayar_message('1', ''))
        post.assert_not_called()

    def test_timeout_is_handled(self):
        with self.env(EITAAYAR_API_TOKEN='t'), mock.patch(POST, side_effect=requests.Timeout('slow')):
            with self.assertLogs('shop.notifications', 'ERROR'):
                self.assertFalse(notifications.send_eitaayar_message('1', 'x'))

    def test_connection_error_is_handled(self):
        with self.env(EITAAYAR_API_TOKEN='t'), mock.patch(POST, side_effect=requests.ConnectionError('down')):
            with self.assertLogs('shop.notifications', 'ERROR'):
                self.assertFalse(notifications.send_eitaayar_message('1', 'x'))

    def test_http_error_status_returns_false(self):
        with self.env(EITAAYAR_API_TOKEN='t'), mock.patch(POST, return_value=ok_response(status=500)):
            with self.assertLogs('shop.notifications', 'ERROR'):
                self.assertFalse(notifications.send_eitaayar_message('1', 'x'))

    def test_ok_false_returns_false(self):
        with self.env(EITAAYAR_API_TOKEN='t'), mock.patch(POST, return_value=ok_response({'ok': False})):
            with self.assertLogs('shop.notifications', 'WARNING'):
                self.assertFalse(notifications.send_eitaayar_message('1', 'x'))

    def test_non_json_response_returns_false(self):
        response = ok_response()
        response.json.side_effect = ValueError('no json')
        with self.env(EITAAYAR_API_TOKEN='t'), mock.patch(POST, return_value=response):
            with self.assertLogs('shop.notifications', 'ERROR'):
                self.assertFalse(notifications.send_eitaayar_message('1', 'x'))


class NotifyAdminTests(TestCase):
    def test_message_contains_product_details(self):
        user = EitaaUser.objects.create_user(eitaa_id=77, first_name='سارا')
        product = make_product(created_by=user, title='کیف چرمی', price=350000)
        text = notifications.build_new_product_message(product)
        for part in ('کیف چرمی', product.category.name, product.price_display, 'سارا', product.eitaa_post_link):
            self.assertIn(part, text)

    def test_without_admin_chat_id_nothing_is_sent(self):
        product = make_product()
        with mock.patch.dict('os.environ', {'EITAAYAR_API_TOKEN': 't'}, clear=False) as env:
            env.pop('EITAAYAR_ADMIN_CHAT_ID', None)
            with mock.patch(POST) as post:
                self.assertFalse(notifications.notify_admin_new_product(product))
        post.assert_not_called()

    def test_with_admin_chat_id_sends_to_admin(self):
        product = make_product()
        env = {'EITAAYAR_API_TOKEN': 't', 'EITAAYAR_ADMIN_CHAT_ID': '555'}
        with mock.patch.dict('os.environ', env, clear=False), mock.patch(POST, return_value=ok_response()) as post:
            self.assertTrue(notifications.notify_admin_new_product(product))
        self.assertEqual(post.call_args.kwargs['json']['chat_id'], 555)


NOTIFY = 'shop.signals.notifications.notify_admin_new_product'


class ProductSignalTests(TestCase):
    def setUp(self):
        self.seller = make_seller()
        self.category = make_category()

    def create(self, **kwargs):
        return Product.objects.create(
            seller=self.seller,
            category=self.category,
            title='محصول',
            price=1000,
            eitaa_post_link='https://eitaa.com/sample_shop/1',
            **kwargs,
        )

    def test_signal_fires_for_new_pending_product(self):
        with mock.patch(NOTIFY) as notify, self.captureOnCommitCallbacks(execute=True) as callbacks:
            product = self.create(approval_status=Product.ApprovalStatus.PENDING)
        self.assertEqual(len(callbacks), 1)
        notify.assert_called_once()
        self.assertEqual(notify.call_args.args[0].pk, product.pk)

    def test_not_fired_for_approved_product(self):
        with mock.patch(NOTIFY) as notify, self.captureOnCommitCallbacks(execute=True) as callbacks:
            self.create(approval_status=Product.ApprovalStatus.APPROVED)
        self.assertEqual(callbacks, [])
        notify.assert_not_called()

    def test_not_fired_on_update(self):
        with mock.patch(NOTIFY) as notify, self.captureOnCommitCallbacks(execute=True):
            product = self.create(approval_status=Product.ApprovalStatus.PENDING)
        notify.reset_mock()
        with mock.patch(NOTIFY) as notify, self.captureOnCommitCallbacks(execute=True) as callbacks:
            product.title = 'عنوان جدید'
            product.save()
        self.assertEqual(callbacks, [])
        notify.assert_not_called()

    def test_notification_failure_does_not_break_product_save(self):
        with mock.patch(NOTIFY, side_effect=RuntimeError('boom')):
            with self.assertLogs('shop.signals', 'ERROR'):
                with self.captureOnCommitCallbacks(execute=True):
                    product = self.create(approval_status=Product.ApprovalStatus.PENDING)
        self.assertTrue(Product.objects.filter(pk=product.pk).exists())

    def test_callback_failure_is_swallowed_even_when_scheduling_fails(self):
        with mock.patch('shop.signals.transaction.on_commit', side_effect=RuntimeError('x')):
            with self.assertLogs('shop.signals', 'ERROR'):
                product = self.create(approval_status=Product.ApprovalStatus.PENDING)
        self.assertTrue(Product.objects.filter(pk=product.pk).exists())

    def test_seller_form_submission_triggers_notification(self):
        user = EitaaUser.objects.create_user(eitaa_id=31, first_name='علی')
        self.client.force_login(user)
        with mock.patch(NOTIFY) as notify, self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                '/seller/add/',
                {
                    'title': 'کیف چرمی',
                    'category': self.category.pk,
                    'price': 1000,
                    'eitaa_post_link': 'https://eitaa.com/my_shop/5',
                },
            )
        self.assertEqual(response.status_code, 302)
        notify.assert_called_once()
