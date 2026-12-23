"""Tests for the seller panel: add product, my products, image validation."""

from __future__ import annotations

import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

import tempfile

from shop.models import EitaaUser, Product
from shop.validators import MAX_PRODUCT_IMAGE_SIZE

from .helpers import make_category, make_product, make_seller

MEDIA_TMP = tempfile.mkdtemp(prefix='shop-test-media-')


def image_file(fmt='PNG', name='photo.png', size=(20, 20), content_type='image/png'):
    buffer = io.BytesIO()
    Image.new('RGB', size, 'orange').save(buffer, format=fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)


@override_settings(MEDIA_ROOT=MEDIA_TMP)
class AddProductTests(TestCase):
    def setUp(self):
        self.user = EitaaUser.objects.create_user(eitaa_id=4242, first_name='سارا')
        self.category = make_category()
        self.url = reverse('shop:add_product')

    def payload(self, **overrides):
        data = {
            'title': 'کیف چرمی',
            'category': self.category.pk,
            'price': 350000,
            'description': 'کیف دست‌دوز',
            'eitaa_post_link': 'https://eitaa.com/my_shop/55',
        }
        data.update(overrides)
        return data

    def test_anonymous_is_redirected_to_catalog(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('shop:catalog'))
        response = self.client.post(self.url, self.payload())
        self.assertRedirects(response, reverse('shop:catalog'))
        self.assertEqual(Product.objects.count(), 0)

    def test_get_renders_form(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ثبت نهایی محصول')
        self.assertContains(response, 'data-catalog-url')

    def test_valid_submission_creates_pending_product(self):
        self.client.force_login(self.user)
        response = self.client.post(self.url, {**self.payload(), 'image': image_file()})
        self.assertRedirects(response, reverse('shop:my_products'))
        product = Product.objects.get()
        self.assertEqual(product.created_by, self.user)
        self.assertEqual(product.approval_status, Product.ApprovalStatus.PENDING)
        self.assertTrue(product.is_available)
        self.assertTrue(product.image.name.startswith('products/'))

    def test_submission_without_image_is_allowed(self):
        self.client.force_login(self.user)
        self.client.post(self.url, self.payload())
        self.assertEqual(Product.objects.count(), 1)

    def test_client_cannot_force_approval_status(self):
        self.client.force_login(self.user)
        self.client.post(self.url, self.payload(approval_status='approved', created_by=999))
        product = Product.objects.get()
        self.assertEqual(product.approval_status, Product.ApprovalStatus.PENDING)
        self.assertEqual(product.created_by, self.user)

    def test_pending_product_not_in_public_catalog(self):
        self.client.force_login(self.user)
        self.client.post(self.url, self.payload(title='محصول در انتظار'))
        product = Product.objects.get()
        self.assertNotContains(self.client.get(reverse('shop:catalog')), 'محصول در انتظار')
        self.assertEqual(
            self.client.get(reverse('shop:product_detail', args=[product.pk])).status_code,
            404,
        )

    def test_invalid_fields_rerender_with_errors(self):
        self.client.force_login(self.user)
        cases = {
            'title': '',
            'price': 'abc',
            'eitaa_post_link': 'https://example.com/post/1',
            'category': 99999,
        }
        for field, value in cases.items():
            response = self.client.post(self.url, self.payload(**{field: value}))
            self.assertEqual(response.status_code, 200, field)
            self.assertIn(field, response.context['form'].errors, field)
        self.assertEqual(Product.objects.count(), 0)

    def test_short_title_and_negative_price_rejected(self):
        self.client.force_login(self.user)
        response = self.client.post(self.url, self.payload(title='ab', price=-5))
        self.assertEqual(response.status_code, 200)
        self.assertIn('title', response.context['form'].errors)
        self.assertIn('price', response.context['form'].errors)

    def test_oversized_image_rejected(self):
        self.client.force_login(self.user)
        big = SimpleUploadedFile(
            'big.png',
            image_file().read() + b'0' * (MAX_PRODUCT_IMAGE_SIZE + 1),
            content_type='image/png',
        )
        response = self.client.post(self.url, {**self.payload(), 'image': big})
        self.assertEqual(response.status_code, 200)
        self.assertIn('image', response.context['form'].errors)
        self.assertEqual(Product.objects.count(), 0)

    def test_non_image_file_rejected(self):
        self.client.force_login(self.user)
        fake = SimpleUploadedFile('x.png', b'not an image', content_type='image/png')
        response = self.client.post(self.url, {**self.payload(), 'image': fake})
        self.assertIn('image', response.context['form'].errors)

    def test_unsupported_image_format_rejected(self):
        self.client.force_login(self.user)
        gif = image_file(fmt='GIF', name='a.gif', content_type='image/gif')
        response = self.client.post(self.url, {**self.payload(), 'image': gif})
        self.assertIn('image', response.context['form'].errors)
        self.assertEqual(Product.objects.count(), 0)

    def test_jpeg_and_webp_accepted(self):
        self.client.force_login(self.user)
        self.client.post(self.url, {**self.payload(), 'image': image_file('JPEG', 'a.jpg', content_type='image/jpeg')})
        self.client.post(self.url, {**self.payload(), 'image': image_file('WEBP', 'a.webp', content_type='image/webp')})
        self.assertEqual(Product.objects.count(), 2)


class MyProductsTests(TestCase):
    def setUp(self):
        self.user = EitaaUser.objects.create_user(eitaa_id=1, first_name='علی')
        self.other = EitaaUser.objects.create_user(eitaa_id=2, first_name='رضا')
        self.seller = make_seller()
        self.category = make_category()

    def own(self, **kw):
        return make_product(seller=self.seller, category=self.category, created_by=self.user, **kw)

    def test_requires_login(self):
        response = self.client.get(reverse('shop:my_products'))
        self.assertRedirects(response, reverse('shop:catalog'))

    def test_lists_only_own_products_with_statuses(self):
        self.own(title='در انتظار', approval_status=Product.ApprovalStatus.PENDING)
        self.own(title='تاییدشده', approval_status=Product.ApprovalStatus.APPROVED)
        self.own(title='ردشده', approval_status=Product.ApprovalStatus.REJECTED)
        make_product(
            seller=self.seller, category=self.category, created_by=self.other, title='مال دیگری'
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse('shop:my_products'))
        self.assertContains(response, 'در انتظار تایید')
        self.assertContains(response, 'تایید شده')
        self.assertContains(response, 'رد شده')
        self.assertNotContains(response, 'مال دیگری')
        self.assertEqual(len(response.context['products']), 3)

    def test_toggle_availability(self):
        product = self.own()
        self.client.force_login(self.user)
        url = reverse('shop:toggle_availability', args=[product.pk])
        self.client.post(url)
        product.refresh_from_db()
        self.assertFalse(product.is_available)
        self.client.post(url)
        product.refresh_from_db()
        self.assertTrue(product.is_available)

    def test_delete_own_product(self):
        product = self.own()
        self.client.force_login(self.user)
        response = self.client.post(reverse('shop:delete_product', args=[product.pk]))
        self.assertRedirects(response, reverse('shop:my_products'))
        self.assertFalse(Product.objects.filter(pk=product.pk).exists())

    def test_cannot_modify_or_delete_others_products(self):
        product = make_product(
            seller=self.seller, category=self.category, created_by=self.other
        )
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.post(reverse('shop:delete_product', args=[product.pk])).status_code, 404
        )
        self.assertEqual(
            self.client.post(reverse('shop:toggle_availability', args=[product.pk])).status_code, 404
        )
        product.refresh_from_db()
        self.assertTrue(product.is_available)

    def test_state_changing_views_reject_get(self):
        product = self.own()
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.get(reverse('shop:delete_product', args=[product.pk])).status_code, 405
        )
        self.assertEqual(
            self.client.get(reverse('shop:toggle_availability', args=[product.pk])).status_code, 405
        )

    def test_anonymous_cannot_delete(self):
        product = self.own()
        self.client.post(reverse('shop:delete_product', args=[product.pk]))
        self.assertTrue(Product.objects.filter(pk=product.pk).exists())


class SellerFrontendWiringTests(TestCase):
    """The seller JS must be wired to the native Eitaa objects."""

    def test_seller_script_uses_native_apis(self):
        from pathlib import Path

        from django.conf import settings

        source = (Path(settings.BASE_DIR) / 'static/shop/seller.js').read_text(encoding='utf-8')
        for token in ('MainButton', 'HapticFeedback', 'notificationOccurred', 'BackButton'):
            self.assertIn(token, source)

    def test_pages_include_seller_script(self):
        user = EitaaUser.objects.create_user(eitaa_id=9, first_name='x')
        self.client.force_login(user)
        for name in ('shop:add_product', 'shop:my_products'):
            self.assertContains(self.client.get(reverse(name)), 'shop/seller.js')
