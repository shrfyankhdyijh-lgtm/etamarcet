"""Tests for shop models and their validators."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from shop.models import (
    Category,
    EitaaUser,
    Product,
    SellerChannel,
    validate_eitaa_post_link,
)

from .helpers import make_category, make_product, make_seller


class PhoneNumberValidatorTests(TestCase):
    def test_valid_iranian_mobile_formats(self):
        for number in ('09121234567', '+989121234567', '00989121234567', '9121234567'):
            seller = SellerChannel(
                eitaa_id=1,
                channel_title='فروشگاه',
                admin_name='مدیر',
                phone_number=number,
            )
            seller.full_clean(exclude=['channel_username'])

    def test_invalid_phone_numbers_rejected(self):
        for number in ('12345', '08121234567', '0912123456', '091212345678', 'abc'):
            seller = SellerChannel(
                eitaa_id=1,
                channel_title='فروشگاه',
                admin_name='مدیر',
                phone_number=number,
            )
            with self.assertRaises(ValidationError, msg=number):
                seller.full_clean()


class EitaaPostLinkValidatorTests(TestCase):
    def test_accepts_eitaa_hosts(self):
        for link in (
            'https://eitaa.com/channel/123',
            'http://eitaa.me/some_channel/42',
            'https://www.eitaa.com/channel/9',
            'https://eitaa.com/channel/123?comment=5',
        ):
            validate_eitaa_post_link(link)

    def test_rejects_other_hosts_and_schemes(self):
        for link in (
            'https://example.com/channel/123',
            'https://eitaa.com.evil.example/channel/1',
            'ftp://eitaa.com/channel/1',
            'eitaa.com/channel/1',
            'javascript:alert(1)',
            '',
        ):
            with self.assertRaises(ValidationError, msg=link):
                validate_eitaa_post_link(link)


class EitaaUserManagerTests(TestCase):
    def test_create_user_sets_unusable_password(self):
        user = EitaaUser.objects.create_user(eitaa_id=555, first_name='سارا')
        self.assertEqual(user.eitaa_id, 555)
        self.assertFalse(user.has_usable_password())
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)

    def test_create_user_requires_eitaa_id(self):
        with self.assertRaises(ValueError):
            EitaaUser.objects.create_user(eitaa_id=0)

    def test_create_superuser(self):
        admin = EitaaUser.objects.create_superuser(eitaa_id=777, password='secret-pass-123')
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.check_password('secret-pass-123'))

    def test_create_superuser_rejects_non_staff(self):
        with self.assertRaises(ValueError):
            EitaaUser.objects.create_superuser(eitaa_id=778, is_staff=False)

    def test_eitaa_id_is_unique(self):
        EitaaUser.objects.create_user(eitaa_id=999)
        with self.assertRaises(IntegrityError), transaction.atomic():
            EitaaUser.objects.create_user(eitaa_id=999)

    def test_str_prefers_full_name(self):
        user = EitaaUser.objects.create_user(eitaa_id=1, first_name='علی', last_name='رضایی')
        self.assertEqual(str(user), 'علی رضایی')
        nameless = EitaaUser.objects.create_user(eitaa_id=2)
        self.assertEqual(str(nameless), '2')


class CategoryAndSellerTests(TestCase):
    def test_category_slug_is_unique(self):
        Category.objects.create(name='پوشاک', slug='clothes')
        with self.assertRaises(IntegrityError), transaction.atomic():
            Category.objects.create(name='لباس', slug='clothes')

    def test_seller_str_is_channel_title(self):
        seller = make_seller(channel_title='فروشگاه دیجیتال')
        self.assertEqual(str(seller), 'فروشگاه دیجیتال')

    def test_seller_eitaa_id_is_unique(self):
        make_seller(eitaa_id=50)
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_seller(eitaa_id=50)


class ProductTests(TestCase):
    def test_price_display_uses_persian_digits(self):
        product = make_product(price=1250000)
        self.assertEqual(product.price_display, '۱,۲۵۰,۰۰۰ تومان')

    def test_price_display_zero(self):
        product = make_product(price=0)
        self.assertEqual(product.price_display, '۰ تومان')

    def test_register_view_increments_database_and_instance(self):
        product = make_product()
        product.register_view()
        product.register_view()
        product.refresh_from_db()
        self.assertEqual(product.views_count, 2)

    def test_register_view_only_touches_its_own_row(self):
        first = make_product(title='اول')
        second = make_product(title='دوم')
        first.register_view()
        second.refresh_from_db()
        self.assertEqual(second.views_count, 0)

    def test_negative_price_rejected(self):
        product = Product(
            seller=make_seller(),
            category=make_category(),
            title='محصول',
            price=-1,
            eitaa_post_link='https://eitaa.com/sample_shop/1',
        )
        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_default_ordering_is_newest_first(self):
        old = make_product(title='قدیمی')
        new = make_product(title='جدید')
        Product.objects.filter(pk=old.pk).update(created_at=old.created_at.replace(year=2020))
        self.assertEqual(list(Product.objects.all()), [new, old])

    def test_category_is_protected_while_products_exist(self):
        product = make_product()
        with self.assertRaises(Exception), transaction.atomic():
            product.category.delete()
