"""Validators shared by shop models and forms."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

#: Maximum allowed size for an uploaded product image (2 MB).
MAX_PRODUCT_IMAGE_SIZE = 2 * 1024 * 1024

#: Pillow format names accepted for product images.
ALLOWED_PRODUCT_IMAGE_FORMATS = frozenset({'JPEG', 'PNG', 'WEBP'})


def validate_product_image(file) -> None:
    """Validate an uploaded product image's size and real format.

    Raises:
        ValidationError: if the file is larger than 2 MB, is not a readable
            image, or uses a format other than JPG/PNG/WebP.
    """
    if file is None:
        return

    size = getattr(file, 'size', None)
    if size is not None and size > MAX_PRODUCT_IMAGE_SIZE:
        raise ValidationError(
            'حجم تصویر نباید بیشتر از ۲ مگابایت باشد.',
            code='image_too_large',
        )

    image_format = ''
    try:
        if hasattr(file, 'seek'):
            file.seek(0)
        with Image.open(file) as image:
            image_format = (image.format or '').upper()
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError(
            'فایل ارسالی یک تصویر معتبر نیست.',
            code='invalid_image',
        ) from exc
    finally:
        if hasattr(file, 'seek'):
            file.seek(0)

    if image_format not in ALLOWED_PRODUCT_IMAGE_FORMATS:
        raise ValidationError(
            'فرمت تصویر باید JPG، PNG یا WebP باشد.',
            code='unsupported_image_format',
        )
