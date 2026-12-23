"""Tests for Eitaa Mini-App initData validation and user sync."""

from __future__ import annotations

import json
import time
from urllib.parse import urlencode

from django.test import TestCase, override_settings

from shop.eitaa_auth import (
    EitaaInitDataError,
    build_data_check_string,
    compute_init_data_hash,
    parse_init_data,
    sync_user_from_init_data,
    validate_init_data,
    verify_init_data_hash,
)
from shop.models import EitaaUser

from .helpers import TEST_BOT_TOKEN, make_init_data


class ParseInitDataTests(TestCase):
    def test_parses_and_strips_hash(self):
        data, received_hash = parse_init_data('auth_date=1709144340&device_id=abc&hash=' + 'a' * 64)
        self.assertEqual(data, {'auth_date': '1709144340', 'device_id': 'abc'})
        self.assertEqual(received_hash, 'a' * 64)

    def test_leading_question_mark_is_accepted(self):
        data, _ = parse_init_data('?auth_date=1&hash=' + 'b' * 64)
        self.assertEqual(data['auth_date'], '1')

    def test_hash_is_lowercased(self):
        _, received_hash = parse_init_data('auth_date=1&hash=' + 'A' * 64)
        self.assertEqual(received_hash, 'a' * 64)

    def test_empty_or_non_string_input_rejected(self):
        for value in ('', '   ', None, 123):
            with self.assertRaises(EitaaInitDataError):
                parse_init_data(value)

    def test_missing_hash_rejected(self):
        with self.assertRaises(EitaaInitDataError):
            parse_init_data('auth_date=1&device_id=abc')

    def test_malformed_hash_rejected(self):
        for bad_hash in ('xyz', 'a' * 63, 'g' * 64):
            with self.assertRaises(EitaaInitDataError, msg=bad_hash):
                parse_init_data('auth_date=1&hash=' + bad_hash)

    def test_duplicate_keys_rejected(self):
        with self.assertRaises(EitaaInitDataError):
            parse_init_data('auth_date=1&auth_date=2&hash=' + 'a' * 64)

    def test_unparseable_string_rejected(self):
        with self.assertRaises(EitaaInitDataError):
            parse_init_data('this-is-not-a-query-string&hash=' + 'a' * 64)


class HashComputationTests(TestCase):
    def test_check_string_is_sorted_and_newline_joined(self):
        data = {'user': '{}', 'auth_date': '1709144340', 'device_id': 'abc'}
        self.assertEqual(
            build_data_check_string(data),
            'auth_date=1709144340\ndevice_id=abc\nuser={}',
        )

    def test_documented_example_signature(self):
        # Example from eitaa_docs/17_authorization_via_hash.md
        bot_token = '5768337691:AAGDAe6rjxu1cUgxK4BizYi--Utc3J9v5AU'
        user = (
            '{"id":279058397,"first_name":"مهدی","last_name":"هاشمی",'
            '"language_code":"fa","allows_write_to_pm":true}'
        )
        data = {
            'auth_date': '1709144340',
            'device_id': '5d41402abc4b2a76b9719d911017c592',
            'chat_instance': '-3788475317572404878',
            'chat_type': 'private',
            'user': user,
        }
        self.assertEqual(
            compute_init_data_hash(data, bot_token),
            'c3bb1efcada7b75eec382110554ab07e57622e982a72cac38ba3e64f51d40bb9',
        )

    def test_verify_hash_true_for_valid_signature(self):
        init_data = make_init_data()
        self.assertTrue(verify_init_data_hash(init_data, TEST_BOT_TOKEN))

    def test_verify_hash_false_for_tampered_data(self):
        init_data = make_init_data().replace('first_name', 'first_name%20x')
        self.assertFalse(verify_init_data_hash(init_data, TEST_BOT_TOKEN))

    def test_verify_hash_requires_bot_token(self):
        with self.assertRaises(EitaaInitDataError):
            verify_init_data_hash(make_init_data(), '')


class ValidateInitDataTests(TestCase):
    def test_valid_payload_is_returned(self):
        init_data = validate_init_data(
            make_init_data(query_id='Q1', device_id='DEV1'),
            TEST_BOT_TOKEN,
            now=int(time.time()),
        )
        self.assertEqual(init_data.query_id, 'Q1')
        self.assertEqual(init_data.device_id, 'DEV1')
        self.assertIsNotNone(init_data.user)
        self.assertEqual(init_data.user.id, 279058397)
        self.assertEqual(init_data.user.first_name, 'مهدی')
        self.assertEqual(init_data.user.last_name, 'هاشمی')
        self.assertEqual(init_data.user.username, 'mahdi')
        self.assertEqual(init_data.user.language_code, 'fa')
        self.assertTrue(init_data.user.allows_write_to_pm)
        self.assertEqual(init_data.user.full_name, 'مهدی هاشمی')

    def test_wrong_signature_rejected(self):
        init_data = make_init_data()
        with self.assertRaisesMessage(EitaaInitDataError, 'امضای initData نامعتبر است.'):
            validate_init_data(init_data, 'another-token')

    def test_tampered_field_rejected(self):
        init_data = make_init_data().replace('mahdi', 'hacker')
        with self.assertRaises(EitaaInitDataError):
            validate_init_data(init_data, TEST_BOT_TOKEN)

    def test_token_defaults_to_settings(self):
        with override_settings(EITAA_BOT_TOKEN=TEST_BOT_TOKEN):
            payload = validate_init_data(make_init_data())
        self.assertEqual(payload.user.id, 279058397)

    def test_missing_bot_token_rejected(self):
        with override_settings(EITAA_BOT_TOKEN=''):
            with self.assertRaisesMessage(EitaaInitDataError, 'EITAA_BOT_TOKEN'):
                validate_init_data(make_init_data())

    def test_missing_auth_date_rejected(self):
        data = {'query_id': 'x'}
        data['hash'] = compute_init_data_hash(data, TEST_BOT_TOKEN)
        with self.assertRaisesMessage(EitaaInitDataError, 'auth_date'):
            validate_init_data(urlencode(data), TEST_BOT_TOKEN)

    def test_non_numeric_auth_date_rejected(self):
        init_data = make_init_data(auth_date='yesterday')
        with self.assertRaises(EitaaInitDataError):
            validate_init_data(init_data, TEST_BOT_TOKEN)

    def test_expired_init_data_rejected(self):
        now = 1_700_000_000
        init_data = make_init_data(auth_date=now - 3601)
        with self.assertRaisesMessage(EitaaInitDataError, 'منقضی'):
            validate_init_data(init_data, TEST_BOT_TOKEN, max_age_seconds=3600, now=now)

    def test_expiry_disabled_when_max_age_is_zero(self):
        now = 1_700_000_000
        init_data = make_init_data(auth_date=now - 10_000_000)
        payload = validate_init_data(init_data, TEST_BOT_TOKEN, max_age_seconds=0, now=now)
        self.assertEqual(payload.auth_date, now - 10_000_000)

    def test_future_auth_date_beyond_skew_rejected(self):
        now = 1_700_000_000
        init_data = make_init_data(auth_date=now + 120)
        with self.assertRaisesMessage(EitaaInitDataError, 'آینده'):
            validate_init_data(init_data, TEST_BOT_TOKEN, now=now)

    def test_small_clock_skew_accepted(self):
        now = 1_700_000_000
        init_data = make_init_data(auth_date=now + 30)
        payload = validate_init_data(init_data, TEST_BOT_TOKEN, now=now)
        self.assertEqual(payload.auth_date, now + 30)

    def test_payload_without_user(self):
        data = {'auth_date': str(int(time.time()))}
        data['hash'] = compute_init_data_hash(data, TEST_BOT_TOKEN)
        payload = validate_init_data(urlencode(data), TEST_BOT_TOKEN)
        self.assertIsNone(payload.user)

    def test_invalid_user_json_rejected(self):
        init_data = make_init_data(user_payload='not-an-object')
        with self.assertRaisesMessage(EitaaInitDataError, 'user'):
            validate_init_data(init_data, TEST_BOT_TOKEN)

    def test_user_without_valid_id_rejected(self):
        for bad_id in (None, 0, -5, '123', True, 1.5):
            init_data = make_init_data(user_payload={'id': bad_id, 'first_name': 'x'})
            with self.assertRaises(EitaaInitDataError, msg=repr(bad_id)):
                validate_init_data(init_data, TEST_BOT_TOKEN)

    def test_user_without_first_name_rejected(self):
        for payload in ({'id': 5}, {'id': 5, 'first_name': '   '}, {'id': 5, 'first_name': 7}):
            init_data = make_init_data(user_payload=payload)
            with self.assertRaises(EitaaInitDataError):
                validate_init_data(init_data, TEST_BOT_TOKEN)

    def test_optional_user_fields_default_to_empty(self):
        init_data = make_init_data(user_payload={'id': 5, 'first_name': 'تک'})
        user = validate_init_data(init_data, TEST_BOT_TOKEN).user
        self.assertEqual(user.last_name, '')
        self.assertEqual(user.username, '')
        self.assertEqual(user.language_code, '')
        self.assertFalse(user.allows_write_to_pm)


class SyncUserTests(TestCase):
    def test_creates_new_user_from_init_data(self):
        payload = validate_init_data(make_init_data(), TEST_BOT_TOKEN)
        user = sync_user_from_init_data(payload)
        self.assertIsInstance(user, EitaaUser)
        self.assertEqual(user.eitaa_id, 279058397)
        self.assertEqual(user.first_name, 'مهدی')
        self.assertEqual(user.username, 'mahdi')
        self.assertFalse(user.has_usable_password())

    def test_updates_existing_user(self):
        payload = validate_init_data(make_init_data(), TEST_BOT_TOKEN)
        sync_user_from_init_data(payload)
        changed = validate_init_data(
            make_init_data(user_payload={'id': 279058397, 'first_name': 'نام جدید'}),
            TEST_BOT_TOKEN,
        )
        user = sync_user_from_init_data(changed)
        self.assertEqual(EitaaUser.objects.count(), 1)
        self.assertEqual(user.first_name, 'نام جدید')
        self.assertEqual(user.last_name, '')

    def test_returns_none_without_user(self):
        self.assertIsNone(sync_user_from_init_data(
            type('P', (), {'user': None})()
        ))
