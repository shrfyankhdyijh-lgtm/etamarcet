"""Seed initial shop data: default categories and (optionally) an admin user."""

from django.core.management.base import BaseCommand
from django.db import transaction

from shop.models import Category, EitaaUser

DEFAULT_CATEGORIES = [
    ('پوشاک', 'پوشاک', 'fa-solid fa-shirt'),
    ('دیجیتال', 'دیجیتال', 'fa-solid fa-mobile-screen'),
    ('خانه و آشپزخانه', 'خانه-و-آشپزخانه', 'fa-solid fa-house'),
    ('زیبایی و سلامت', 'زیبایی-و-سلامت', 'fa-solid fa-heart'),
    ('خوراکی', 'خوراکی', 'fa-solid fa-basket-shopping'),
    ('کتاب و لوازم تحریر', 'کتاب-و-لوازم-تحریر', 'fa-solid fa-book'),
]


class Command(BaseCommand):
    help = 'دسته‌بندی‌های پیش‌فرض و در صورت درخواست کاربر مدیر را ایجاد می‌کند.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--admin-id',
            dest='admin_id',
            type=int,
            help='شناسه ایتای کاربری که باید مدیر شود.',
        )
        parser.add_argument(
            '--admin-password',
            dest='admin_password',
            help='رمز عبور پنل ادمین برای --admin-id (فقط هنگام ساخت).',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for name, slug, icon in DEFAULT_CATEGORIES:
            _, was_created = Category.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'icon': icon},
            )
            created += int(was_created)
        self.stdout.write(
            self.style.SUCCESS(
                f'دسته‌بندی‌ها آماده شد: {created} مورد جدید، '
                f'{Category.objects.count()} مورد در مجموع.'
            )
        )

        admin_id = options.get('admin_id')
        password = options.get('admin_password')
        if admin_id:
            user, was_created = EitaaUser.objects.get_or_create(
                eitaa_id=admin_id,
                defaults={'first_name': 'مدیر'},
            )
            changed = []
            if not user.is_staff:
                user.is_staff = True
                changed.append('is_staff')
            if not user.is_superuser:
                user.is_superuser = True
                changed.append('is_superuser')
            if was_created and password:
                user.set_password(password)
                changed.append('password')
            if changed:
                user.save(update_fields=changed)
            self.stdout.write(
                self.style.SUCCESS(f'کاربر مدیر {admin_id} آماده است.')
            )
