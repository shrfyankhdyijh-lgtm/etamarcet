"""Database models for the Eitaa Shop Aggregator."""

from urllib.parse import urlparse

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.db.models import F
from django.utils import timezone

from .validators import validate_product_image

# Iranian mobile numbers: 09xxxxxxxxx, +989xxxxxxxxx or 00989xxxxxxxxx
phone_number_validator = RegexValidator(
    regex=r'^(?:\+98|0098|0)?9\d{9}$',
    message='شماره تلفن باید یک شماره موبایل معتبر ایرانی باشد (مثال: 09121234567).',
)

EITAA_POST_HOSTS = ('eitaa.com', 'eitaa.me')


def validate_eitaa_post_link(value: str) -> None:
    """Ensure the product link points to an Eitaa channel post."""
    parsed = urlparse(value)
    host = (parsed.hostname or '').lower()
    if parsed.scheme not in {'http', 'https'} or not any(
        host == allowed or host.endswith(f'.{allowed}') for allowed in EITAA_POST_HOSTS
    ):
        raise ValidationError(
            'لینک پست باید یک آدرس معتبر از ایتا باشد (مثال: https://eitaa.com/channel/123).',
            code='invalid_eitaa_link',
        )


class EitaaUserManager(BaseUserManager):
    """Manager for users identified by their Eitaa numeric id."""

    def create_user(self, eitaa_id, password=None, **extra_fields):
        if not eitaa_id:
            raise ValueError('شناسه کاربر ایتا (eitaa_id) الزامی است.')
        user = self.model(eitaa_id=eitaa_id, **extra_fields)
        if password:
            user.set_password(password)
        else:
            # Mini-App users log in through validated initData, not a password.
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, eitaa_id, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('کاربر مدیر باید is_staff=True داشته باشد.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('کاربر مدیر باید is_superuser=True داشته باشد.')

        return self.create_user(eitaa_id, password, **extra_fields)


class EitaaUser(AbstractBaseUser, PermissionsMixin):
    """A user authenticated through the Eitaa Mini-App (initData)."""

    eitaa_id = models.BigIntegerField('شناسه ایتا', unique=True)
    first_name = models.CharField('نام', max_length=150, blank=True)
    last_name = models.CharField('نام خانوادگی', max_length=150, blank=True)
    username = models.CharField('نام کاربری', max_length=150, blank=True)
    language_code = models.CharField('کد زبان', max_length=10, blank=True)
    is_active = models.BooleanField('فعال', default=True)
    is_staff = models.BooleanField('دسترسی پنل مدیریت', default=False)
    date_joined = models.DateTimeField('تاریخ عضویت', default=timezone.now)

    objects = EitaaUserManager()

    USERNAME_FIELD = 'eitaa_id'
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = 'کاربر ایتا'
        verbose_name_plural = 'کاربران ایتا'
        ordering = ['-date_joined']

    def __str__(self):
        full_name = self.get_full_name()
        return full_name or str(self.eitaa_id)

    def get_full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    def get_short_name(self):
        return self.first_name


class Category(models.Model):
    """Product category shown as a filter pill in the catalog."""

    name = models.CharField('نام دسته‌بندی', max_length=100, unique=True)
    slug = models.SlugField(
        'نامک',
        max_length=100,
        unique=True,
        allow_unicode=True,
        help_text='شناسه یکتا در URL (فارسی مجاز است).',
    )
    icon = models.CharField(
        'آیکون',
        max_length=100,
        blank=True,
        help_text='کلاس آیکون FontAwesome (مثال: fa-solid fa-shirt) یا شناسه SVG.',
    )

    class Meta:
        verbose_name = 'دسته‌بندی'
        verbose_name_plural = 'دسته‌بندی‌ها'
        ordering = ['name']

    def __str__(self):
        return self.name


class SellerChannel(models.Model):
    """An Eitaa channel whose admin sells products through the Mini-App."""

    eitaa_id = models.BigIntegerField('شناسه ایتا', unique=True)
    channel_title = models.CharField('عنوان کانال', max_length=200)
    channel_username = models.CharField(
        'نام کاربری کانال',
        max_length=100,
        blank=True,
        help_text='بدون علامت @ (مثال: my_shop_channel).',
    )
    admin_name = models.CharField('نام مدیر کانال', max_length=150)
    phone_number = models.CharField(
        'شماره تماس',
        max_length=20,
        validators=[phone_number_validator],
    )
    is_verified = models.BooleanField('تأییدشده', default=False)
    created_at = models.DateTimeField('تاریخ عضویت', auto_now_add=True)

    class Meta:
        verbose_name = 'فروشنده (کانال ایتا)'
        verbose_name_plural = 'فروشندگان (کانال‌های ایتا)'
        ordering = ['-created_at']

    def __str__(self):
        return self.channel_title


class Product(models.Model):
    """A product published by a seller in their Eitaa channel."""

    class ApprovalStatus(models.TextChoices):
        PENDING = 'pending', 'در انتظار تایید'
        APPROVED = 'approved', 'تایید شده'
        REJECTED = 'rejected', 'رد شده'

    seller = models.ForeignKey(
        SellerChannel,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name='فروشنده',
        null=True,
        blank=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='products',
        verbose_name='ثبت‌کننده',
        null=True,
        blank=True,
        help_text='کاربر ایتایی که محصول را از طریق برنامک ثبت کرده است.',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='products',
        verbose_name='دسته‌بندی',
    )
    title = models.CharField('عنوان محصول', max_length=200)
    price = models.PositiveBigIntegerField(
        'قیمت (تومان)',
        validators=[MinValueValidator(0)],
        help_text='قیمت به تومان، بدون اعشار.',
    )
    description = models.TextField('توضیحات', blank=True)
    image = models.ImageField(
        'تصویر محصول',
        upload_to='products/%Y/%m/',
        blank=True,
        null=True,
        validators=[validate_product_image],
        help_text='فرمت JPG، PNG یا WebP — حداکثر ۲ مگابایت.',
    )
    eitaa_post_link = models.URLField(
        'لینک پست ایتا',
        max_length=500,
        validators=[validate_eitaa_post_link],
        help_text='لینک دقیق پست محصول در کانال ایتا.',
    )
    is_available = models.BooleanField('موجود', default=True, db_index=True)
    approval_status = models.CharField(
        'وضعیت تایید',
        max_length=10,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.APPROVED,
        db_index=True,
        help_text='محصولات ثبت‌شده از برنامک ابتدا «در انتظار تایید» هستند.',
    )
    views_count = models.PositiveIntegerField('تعداد بازدید', default=0)
    created_at = models.DateTimeField('تاریخ ثبت', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'محصول'
        verbose_name_plural = 'محصولات'
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['is_available', '-created_at'],
                name='shop_prod_avail_created_idx',
            ),
            models.Index(
                fields=['category', 'is_available'],
                name='shop_prod_cat_avail_idx',
            ),
            models.Index(
                fields=['approval_status', 'is_available', '-created_at'],
                name='shop_prod_status_avail_idx',
            ),
            models.Index(
                fields=['created_by', '-created_at'],
                name='shop_prod_creator_created_idx',
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def is_public(self) -> bool:
        """Whether the product is visible in the public catalog."""
        return self.is_available and self.approval_status == self.ApprovalStatus.APPROVED

    @property
    def price_display(self):
        """Price formatted with thousands separators, e.g. '۱,۲۵۰,۰۰۰ تومان'."""
        persian_digits = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
        return f'{self.price:,}'.translate(persian_digits) + ' تومان'

    def register_view(self):
        """Atomically increment the view counter."""
        Product.objects.filter(pk=self.pk).update(views_count=F('views_count') + 1)
        self.views_count += 1
