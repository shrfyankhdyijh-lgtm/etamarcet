"""Tests for production hardening, media serving and the seed command."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import resolve

from shop.models import Category, EitaaUser

MEDIA_TMP = tempfile.mkdtemp(prefix='shop-deploy-media-')


def load_settings_in_subprocess(**env_overrides):
    """Import config.settings in a fresh interpreter with the given env."""
    env = os.environ.copy()
    for key in ('DJANGO_DEBUG', 'DJANGO_SECRET_KEY', 'DJANGO_ALLOWED_HOSTS'):
        env.pop(key, None)
    env.update(env_overrides)
    code = (
        'import json, config.settings as s;'
        'print(json.dumps({'
        '"debug": s.DEBUG,'
        '"session_secure": s.SESSION_COOKIE_SECURE,'
        '"csrf_secure": s.CSRF_COOKIE_SECURE,'
        '"allowed_hosts": s.ALLOWED_HOSTS,'
        '}))'
    )
    result = subprocess.run(
        [sys.executable, '-c', code],
        capture_output=True,
        text=True,
        env=env,
        cwd=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    )
    return result


class ProductionHardeningTests(SimpleTestCase):
    def test_production_flags_when_debug_is_off(self):
        result = load_settings_in_subprocess(
            DJANGO_DEBUG='0', DJANGO_SECRET_KEY='prod-secret-key-xyz'
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        flags = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertFalse(flags['debug'])
        self.assertTrue(flags['session_secure'])
        self.assertTrue(flags['csrf_secure'])

    def test_production_requires_secret_key(self):
        result = load_settings_in_subprocess(DJANGO_DEBUG='0')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('DJANGO_SECRET_KEY', result.stderr)

    def test_development_defaults_are_not_secure_only(self):
        result = load_settings_in_subprocess()
        self.assertEqual(result.returncode, 0, result.stderr)
        flags = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertTrue(flags['debug'])
        self.assertFalse(flags['session_secure'])


@override_settings(MEDIA_ROOT=MEDIA_TMP, SERVE_MEDIA=True)
class MediaServingTests(SimpleTestCase):
    def test_media_url_resolves_even_with_debug_off(self):
        match = resolve('/media/products/2026/12/photo.jpg')
        self.assertEqual(match.url_name, 'shop_media')


class SeedShopCommandTests(TestCase):
    def test_seed_creates_categories_idempotently(self):
        call_command('seed_shop')
        count = Category.objects.count()
        self.assertGreaterEqual(count, 5)
        call_command('seed_shop')
        self.assertEqual(Category.objects.count(), count)

    def test_categories_have_unique_slugs_and_names(self):
        call_command('seed_shop')
        categories = list(Category.objects.all())
        self.assertEqual(len({c.slug for c in categories}), len(categories))
        self.assertEqual(len({c.name for c in categories}), len(categories))

    def test_seed_creates_admin_only_when_requested(self):
        call_command('seed_shop')
        self.assertEqual(EitaaUser.objects.filter(is_superuser=True).count(), 0)
        call_command('seed_shop', '--admin-id', '12345', '--admin-password', 'StrongPass-123')
        admin = EitaaUser.objects.get(eitaa_id=12345)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.check_password('StrongPass-123'))

    def test_seed_does_not_reset_existing_admin_password(self):
        call_command('seed_shop', '--admin-id', '12345', '--admin-password', 'FirstPass-123')
        call_command('seed_shop', '--admin-id', '12345', '--admin-password', 'SecondPass-123')
        admin = EitaaUser.objects.get(eitaa_id=12345)
        self.assertTrue(admin.check_password('FirstPass-123'))
