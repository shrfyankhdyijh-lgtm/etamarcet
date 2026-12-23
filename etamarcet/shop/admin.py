"""Django admin configuration for the shop app."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html

from .models import Category, EitaaUser, Product, SellerChannel


@admin.register(EitaaUser)
class EitaaUserAdmin(BaseUserAdmin):
    list_display = (
        'eitaa_id',
        'first_name',
        'last_name',
        'username',
        'is_active',
        'is_staff',
        'date_joined',
    )
    list_filter = ('is_active', 'is_staff', 'is_superuser')
    search_fields = ('eitaa_id', 'first_name', 'last_name', 'username')
    ordering = ('-date_joined',)
    readonly_fields = ('date_joined', 'last_login')
    fieldsets = (
        (None, {'fields': ('eitaa_id', 'password')}),
        ('اطلاعات شخصی', {'fields': ('first_name', 'last_name', 'username', 'language_code')}),
        ('دسترسی‌ها', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('تاریخ‌ها', {'fields': ('date_joined', 'last_login')}),
    )
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': ('eitaa_id', 'first_name', 'last_name', 'username', 'password1', 'password2'),
            },
        ),
    )


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'product_count')
    search_fields = ('name', 'slug')

    @admin.display(description='تعداد محصولات')
    def product_count(self, obj):
        return obj.products.count()


@admin.register(SellerChannel)
class SellerChannelAdmin(admin.ModelAdmin):
    list_display = (
        'channel_title',
        'channel_username',
        'admin_name',
        'phone_number',
        'is_verified',
        'created_at',
    )
    list_filter = ('is_verified',)
    search_fields = ('channel_title', 'channel_username', 'admin_name', 'phone_number', 'eitaa_id')
    readonly_fields = ('created_at',)
    list_editable = ('is_verified',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'seller',
        'category',
        'price_display',
        'approval_status',
        'is_available',
        'views_count',
        'created_at',
    )
    list_filter = ('approval_status', 'is_available', 'category', 'seller')
    actions = ('approve_products', 'reject_products')
    search_fields = ('title', 'description', 'seller__channel_title')
    list_editable = ('is_available',)
    readonly_fields = ('views_count', 'created_at', 'image_preview')
    raw_id_fields = ('created_by',)
    fieldsets = (
        (None, {'fields': ('title', 'seller', 'created_by', 'category', 'price', 'eitaa_post_link')}),
        ('توضیحات', {'fields': ('description', 'image', 'image_preview')}),
        ('وضعیت', {'fields': ('approval_status', 'is_available', 'views_count', 'created_at')}),
    )

    @admin.action(description='تایید محصولات انتخاب‌شده')
    def approve_products(self, request, queryset):
        queryset.update(approval_status=Product.ApprovalStatus.APPROVED)

    @admin.action(description='رد محصولات انتخاب‌شده')
    def reject_products(self, request, queryset):
        queryset.update(approval_status=Product.ApprovalStatus.REJECTED)

    @admin.display(description='قیمت', ordering='price')
    def price_display(self, obj):
        return obj.price_display

    @admin.display(description='پیش‌نمایش تصویر')
    def image_preview(self, obj):
        if not obj.image:
            return '—'
        return format_html(
            '<img src="{}" alt="{}" style="max-height: 120px; border-radius: 8px;">',
            obj.image.url,
            obj.title,
        )


admin.site.site_header = 'مدیریت ایتا‌مارکت'
admin.site.site_title = 'ایتا‌مارکت'
admin.site.index_title = 'پنل مدیریت'
