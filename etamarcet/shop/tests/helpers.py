"""Shared helpers for the shop test-suite."""

from __future__ import annotations

import json
import time
from urllib.parse import urlencode

from django.utils import timezone

from shop.eitaa_auth import compute_init_data_hash

TEST_BOT_TOKEN = '123456:TEST-BOT-TOKEN-for-unit-tests'


def make_init_data(
    user_payload: dict | None = None,
    *,
    auth_date: int | None = None,
    bot_token: str = TEST_BOT_TOKEN,
    **extra: str,
) -> str:
    """Build a correctly signed ``initData`` query string."""
    data: dict[str, str] = {
        'auth_date': str(int(time.time()) if auth_date is None else auth_date),
        'query_id': 'AAHdF6IQAAAAAN0XohDhrOrc',
    }
    if user_payload is None:
        user_payload = {
            'id': 279058397,
            'first_name': 'مهدی',
            'last_name': 'هاشمی',
            'username': 'mahdi',
            'language_code': 'fa',
            'allows_write_to_pm': True,
        }
    data['user'] = json.dumps(user_payload, ensure_ascii=False, separators=(',', ':'))
    data.update({key: str(value) for key, value in extra.items()})
    data['hash'] = compute_init_data_hash(data, bot_token)
    return urlencode(data)


def make_seller(**overrides):
    from django.db.models import Max

    from shop.models import SellerChannel

    defaults = {
        'channel_title': 'کانال فروشگاه نمونه',
        'channel_username': 'sample_shop',
        'admin_name': 'مدیر نمونه',
        'phone_number': '09121234567',
    }
    if 'eitaa_id' not in overrides:
        last_id = SellerChannel.objects.aggregate(last=Max('eitaa_id'))['last'] or 1000
        defaults['eitaa_id'] = last_id + 1
    defaults.update(overrides)
    return SellerChannel.objects.create(**defaults)


def make_category(**overrides):
    from shop.models import Category

    defaults = {
        'name': 'پوشاک',
        'icon': 'fa-solid fa-shirt',
    }
    base_slug = overrides.pop('slug', defaults['name'])
    slug = base_slug
    suffix = 1
    while Category.objects.filter(slug=slug).exists():
        suffix += 1
        slug = f'{base_slug}-{suffix}'
    defaults['slug'] = slug
    if 'name' not in overrides and suffix > 1:
        defaults['name'] = f'{defaults["name"]} {suffix}'
    defaults.update(overrides)
    return Category.objects.create(**defaults)


def make_product(seller=None, category=None, **overrides):
    from shop.models import Product

    if seller is None:
        seller = make_seller()
    if category is None:
        category = make_category()
    defaults = {
        'seller': seller,
        'category': category,
        'title': 'تی‌شرت نخی',
        'price': 1250000,
        'description': 'یک تی‌شرت خنک و راحت برای تابستان.',
        'eitaa_post_link': 'https://eitaa.com/sample_shop/123',
        'is_available': True,
    }
    defaults.update(overrides)
    return Product.objects.create(**defaults)


def now_ts() -> int:
    return int(timezone.now().timestamp())
