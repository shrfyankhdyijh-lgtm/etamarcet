"""Forms for the seller panel."""

from __future__ import annotations

from django import forms

from .models import Product

MAX_DESCRIPTION_LENGTH = 1000


class ProductSubmissionForm(forms.ModelForm):
    """Quick product submission form available to authenticated Eitaa users."""

    description = forms.CharField(
        label='توضیحات کوتاه',
        required=False,
        max_length=MAX_DESCRIPTION_LENGTH,
        widget=forms.Textarea(
            attrs={
                'rows': 4,
                'maxlength': MAX_DESCRIPTION_LENGTH,
                'placeholder': 'مثال: جنس نخی، سایزهای M تا XL، ارسال از تهران',
            }
        ),
        help_text=f'حداکثر {MAX_DESCRIPTION_LENGTH} کاراکتر.',
    )
    image = forms.ImageField(
        label='تصویر کالا',
        required=False,
        help_text='فرمت JPG، PNG یا WebP — حداکثر ۲ مگابایت.',
        widget=forms.ClearableFileInput(
            attrs={'accept': 'image/jpeg,image/png,image/webp'}
        ),
        error_messages={
            'invalid_image': 'فایل ارسالی یک تصویر معتبر نیست.',
        },
    )

    class Meta:
        model = Product
        fields = ['title', 'category', 'price', 'image', 'description', 'eitaa_post_link']
        widgets = {
            'title': forms.TextInput(
                attrs={
                    'placeholder': 'مثال: تی‌شرت نخی مردانه',
                    'autocomplete': 'off',
                }
            ),
            'category': forms.Select(),
            'price': forms.NumberInput(
                attrs={
                    'min': 0,
                    'step': 1,
                    'inputmode': 'numeric',
                    'placeholder': 'مثال: 1250000',
                }
            ),
            'eitaa_post_link': forms.URLInput(
                attrs={
                    'placeholder': 'https://eitaa.com/my_channel/123',
                    'dir': 'ltr',
                }
            ),
        }
        error_messages = {
            'title': {
                'required': 'عنوان محصول را وارد کنید.',
                'max_length': 'عنوان محصول نباید بیشتر از ۲۰۰ کاراکتر باشد.',
            },
            'category': {
                'required': 'دسته‌بندی محصول را انتخاب کنید.',
                'invalid_choice': 'دسته‌بندی انتخاب‌شده معتبر نیست.',
            },
            'price': {
                'required': 'قیمت محصول را وارد کنید.',
                'invalid': 'قیمت باید یک عدد صحیح مثبت باشد.',
            },
            'eitaa_post_link': {
                'required': 'لینک پست ایتا را وارد کنید.',
                'invalid': 'لینک پست ایتا معتبر نیست.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = 'انتخاب دسته‌بندی...'
        self.fields['title'].widget.attrs.setdefault('maxlength', 200)

    def clean_title(self):
        title = (self.cleaned_data.get('title') or '').strip()
        if len(title) < 3:
            raise forms.ValidationError('عنوان محصول باید حداقل ۳ کاراکتر باشد.')
        return title

    def clean_description(self):
        return (self.cleaned_data.get('description') or '').strip()

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price < 0:
            raise forms.ValidationError('قیمت محصول نمی‌تواند منفی باشد.')
        return price
