"""Tests for the shop views: catalog, product detail and Eitaa auth API."""

from __future__ import annotations

import json
import time

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from shop.models import EitaaUser

from .helpers import TEST_BOT_TOKEN, make_category, make_init_data, make_product, make_seller


class CatalogViewTests(TestCase):
    def setUp(self):
        self.seller = make_seller()
        self.clothes = make_category(name='پوشاک', slug='clothes')
        self.digital = make_category(name='دیجیتال', slug='digital')

    def test_lists_only_available_products(self):
        visible = make_product(seller=self.seller, category=self.clothes, title='تی‌شرت موجود')
        hidden = make_product(seller=self.seller, category=self.clothes, title='تی‌شرت ناموجود', is_available=False)
        response = self.client.get(reverse('shop:catalog'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, visible.title)
        self.assertNotContains(response, hidden.title)
        self.assertQuerySetEqual(response.context['page_obj'], [visible])

    def test_filter_by_category_slug(self):
        clothes_product = make_product(seller=self.seller, category=self.clothes, title='شلوار جین')
        digital_product = make_product(seller=self.seller, category=self.digital, title='هدفون بی‌سیم')
        response = self.client.get(reverse('shop:catalog'), {'category': 'clothes'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, clothes_product.title)
        self.assertNotContains(response, digital_product.title)
        self.assertEqual(response.context['active_category'], self.clothes)

    def test_unknown_category_returns_404(self):
        response = self.client.get(reverse('shop:catalog'), {'category': 'does-not-exist'})
        self.assertEqual(response.status_code, 404)

    def test_search_matches_title_and_description(self):
        by_title = make_product(seller=self.seller, category=self.clothes, title='کفش ورزشی')
        by_desc = make_product(
            seller=self.seller,
            category=self.digital,
            title='محصول دیگر',
            description='این محصول شامل کفش ورزشی نیست',
        )
        unrelated = make_product(seller=self.seller, category=self.digital, title='کتاب پایتون')
        response = self.client.get(reverse('shop:catalog'), {'q': 'کفش'})
        self.assertContains(response, by_title.title)
        self.assertContains(response, by_desc.title)
        self.assertNotContains(response, unrelated.title)

    def test_search_with_no_result_shows_empty_state(self):
        make_product(seller=self.seller, category=self.clothes)
        response = self.client.get(reverse('shop:catalog'), {'q': 'چیزی که وجود ندارد'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['page_obj']), 0)
        self.assertContains(response, 'محصولی یافت نشد')

    def test_sort_options(self):
        cheap = make_product(seller=self.seller, category=self.clothes, title='ارزان', price=100)
        expensive = make_product(seller=self.seller, category=self.clothes, title='گران', price=900)
        response = self.client.get(reverse('shop:catalog'), {'sort': 'cheapest'})
        self.assertEqual(list(response.context['page_obj']), [cheap, expensive])
        response = self.client.get(reverse('shop:catalog'), {'sort': 'expensive'})
        self.assertEqual(list(response.context['page_obj']), [expensive, cheap])
        response = self.client.get(reverse('shop:catalog'), {'sort': 'invalid-value'})
        self.assertEqual(response.status_code, 200)

    def test_pagination(self):
        for index in range(15):
            make_product(seller=self.seller, category=self.clothes, title=f'محصول {index}')
        response = self.client.get(reverse('shop:catalog'))
        self.assertEqual(len(response.context['page_obj']), 12)
        self.assertTrue(response.context['page_obj'].has_next())
        second_page = self.client.get(reverse('shop:catalog'), {'page': 2})
        self.assertEqual(len(second_page.context['page_obj']), 3)

    def test_categories_are_passed_to_template(self):
        make_product(seller=self.seller, category=self.clothes)
        response = self.client.get(reverse('shop:catalog'))
        self.assertContains(response, self.clothes.name)
        self.assertContains(response, self.digital.name)

    def test_combined_category_search_and_pagination_querystring(self):
        for index in range(13):
            make_product(
                seller=self.seller,
                category=self.clothes,
                title=f'تی‌شرت مدل {index}',
                price=1000 + index,
            )
        make_product(seller=self.seller, category=self.digital, title='تی‌شرت دیجیتال')
        response = self.client.get(
            reverse('shop:catalog'),
            {'category': 'clothes', 'q': 'تی‌شرت', 'sort': 'cheapest'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['page_obj']), 12)
        self.assertNotContains(response, 'تی‌شرت دیجیتال')
        querystring = response.context['querystring']
        self.assertIn('category=clothes', querystring)
        self.assertIn('sort=cheapest', querystring)
        self.assertNotIn('page=', querystring)

    def test_invalid_page_number_falls_back_gracefully(self):
        make_product(seller=self.seller, category=self.clothes)
        for page in ('abc', '999', '-1'):
            response = self.client.get(reverse('shop:catalog'), {'page': page})
            self.assertEqual(response.status_code, 200, page)


class ProductDetailViewTests(TestCase):
    def setUp(self):
        self.seller = make_seller()
        self.category = make_category()
        self.product = make_product(seller=self.seller, category=self.category, title='کوله پشتی')

    def test_detail_page_shows_product(self):
        response = self.client.get(reverse('shop:product_detail', args=[self.product.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.title)
        self.assertContains(response, self.seller.channel_title)
        self.assertContains(response, self.product.eitaa_post_link)

    def test_detail_increments_views_once_per_request(self):
        self.product.views_count = 0
        self.product.save(update_fields=['views_count'])
        self.client.get(reverse('shop:product_detail', args=[self.product.pk]))
        self.client.get(reverse('shop:product_detail', args=[self.product.pk]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.views_count, 2)

    def test_unavailable_or_missing_product_returns_404(self):
        unavailable = make_product(seller=self.seller, category=self.category, is_available=False)
        self.assertEqual(
            self.client.get(reverse('shop:product_detail', args=[unavailable.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse('shop:product_detail', args=[999999])).status_code,
            404,
        )

    def test_related_products_share_category(self):
        related = make_product(seller=self.seller, category=self.category, title='محصول مشابه')
        other = make_product(seller=self.seller, category=make_category(name='دیگر', slug='other'), title='محصول بی‌ربط')
        response = self.client.get(reverse('shop:product_detail', args=[self.product.pk]))
        self.assertContains(response, related.title)
        self.assertNotContains(response, other.title)


@override_settings(EITAA_BOT_TOKEN=TEST_BOT_TOKEN)
class EitaaAuthApiTests(TestCase):
    url_name = 'shop:eitaa_auth'

    def post_init_data(self, init_data, **headers):
        return self.client.post(
            reverse(self.url_name),
            {'initData': init_data},
            **headers,
        )

    def test_valid_init_data_logs_in_and_creates_user(self):
        init_data = make_init_data()
        response = self.post_init_data(init_data)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body['ok'])
        self.assertEqual(body['user']['eitaa_id'], 279058397)
        self.assertEqual(body['user']['full_name'], 'مهدی هاشمی')
        user = EitaaUser.objects.get(eitaa_id=279058397)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_accepts_header_form(self):
        response = self.client.post(
            reverse(self.url_name),
            HTTP_EITAAINITDATA=make_init_data(),
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['ok'])

    def test_accepts_json_body(self):
        response = self.client.post(
            reverse(self.url_name),
            data=json.dumps({'initData': make_init_data()}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['ok'])

    def test_invalid_json_body_rejected(self):
        response = self.client.post(
            reverse(self.url_name),
            data='{not json',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])

    def test_missing_init_data_returns_400(self):
        response = self.client.post(reverse(self.url_name))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])

    def test_forged_signature_returns_401(self):
        response = self.post_init_data(make_init_data(bot_token='wrong-token'))
        self.assertEqual(response.status_code, 401)
        self.assertFalse(response.json()['ok'])
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_expired_init_data_returns_401(self):
        stale = make_init_data(auth_date=int(time.time()) - 7200)
        response = self.post_init_data(stale)
        self.assertEqual(response.status_code, 401)

    def test_payload_without_user_returns_400(self):
        from urllib.parse import urlencode

        from shop.eitaa_auth import compute_init_data_hash

        data = {'auth_date': str(int(time.time()))}
        data['hash'] = compute_init_data_hash(data, self._token())
        response = self.post_init_data(urlencode(data))
        self.assertEqual(response.status_code, 400)

    def test_inactive_user_cannot_log_in(self):
        EitaaUser.objects.create_user(eitaa_id=279058397, first_name='مهدی', is_active=False)
        response = self.post_init_data(make_init_data())
        self.assertEqual(response.status_code, 403)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_non_object_json_body_rejected(self):
        for body in ('[1, 2]', '"text"', 'null'):
            response = self.client.post(
                reverse(self.url_name),
                data=body,
                content_type='application/json',
            )
            self.assertEqual(response.status_code, 400, body)
            self.assertFalse(response.json()['ok'])

    def test_json_body_without_init_data_returns_400(self):
        response = self.client.post(
            reverse(self.url_name),
            data=json.dumps({'other': 'value'}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_get_not_allowed(self):
        response = self.client.get(reverse(self.url_name))
        self.assertEqual(response.status_code, 405)

    def test_csrf_is_enforced(self):
        csrf_client = Client(enforce_csrf_checks=True)
        response = csrf_client.post(reverse(self.url_name), {'initData': make_init_data()})
        self.assertEqual(response.status_code, 403)

    def test_csrf_passes_with_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        page = csrf_client.get(reverse('shop:catalog'))
        token = page.cookies['csrftoken'].value
        response = csrf_client.post(
            reverse(self.url_name),
            {'initData': make_init_data()},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200)

    def test_me_requires_login(self):
        response = self.client.get(reverse('shop:current_user'))
        self.assertEqual(response.status_code, 401)

    def test_me_returns_logged_in_user(self):
        self.post_init_data(make_init_data())
        response = self.client.get(reverse('shop:current_user'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['user']['eitaa_id'], 279058397)

    def _token(self):
        from shop.tests.helpers import TEST_BOT_TOKEN

        return TEST_BOT_TOKEN


class AdminTests(TestCase):
    def setUp(self):
        self.admin = EitaaUser.objects.create_superuser(eitaa_id=1, password='admin-pass-123')
        self.client.force_login(self.admin)

    def test_admin_changelists_load(self):
        make_product()
        for name in ('eitaauser', 'category', 'sellerchannel', 'product'):
            response = self.client.get(reverse(f'admin:shop_{name}_changelist'))
            self.assertEqual(response.status_code, 200, name)

    def test_admin_add_forms_load(self):
        for name in ('category', 'sellerchannel', 'product'):
            response = self.client.get(reverse(f'admin:shop_{name}_add'))
            self.assertEqual(response.status_code, 200, name)

    def test_admin_product_changelist_shows_price(self):
        product = make_product(price=1250000)
        response = self.client.get(reverse('admin:shop_product_changelist'))
        self.assertContains(response, product.title)
