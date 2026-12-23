"""
Django settings for the Eitaa Shop Aggregator project.

Environment variables (all optional in development):
    DJANGO_SECRET_KEY                  Secret key (a dev fallback is used when unset)
    DJANGO_DEBUG                       "1" (default) or "0"
    DJANGO_ALLOWED_HOSTS               Comma separated host list
    EITAA_BOT_TOKEN                    Bot token used to validate Mini-App initData
    EITAA_INIT_DATA_MAX_AGE_SECONDS    Max accepted age of initData (default: 3600)
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {'1', 'true', 'yes', 'on'}


# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env_bool('DJANGO_DEBUG', True)

# SECURITY WARNING: keep the secret key used in production secret!
_SECRET_KEY_ENV = os.environ.get('DJANGO_SECRET_KEY', '')
if not DEBUG and not _SECRET_KEY_ENV:
    raise ImproperlyConfigured(
        'DJANGO_SECRET_KEY must be set when DJANGO_DEBUG=0.'
    )
SECRET_KEY = _SECRET_KEY_ENV or (
    'django-insecure-u7n#5&rlk7tdg^=-xsqwn5+0&c-px7v@_&p^ed73l0$r3f-ujz'
)

# دامنه‌های مجاز (برای راحتی تست اولیه و اجرا روی دامنه‌های لیارا)
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('DJANGO_ALLOWED_HOSTS', '*').split(',')
    if host.strip()
]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'shop.apps.ShopConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Custom user model (identity is the Eitaa user id)

AUTH_USER_MODEL = 'shop.EitaaUser'


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'fa-ir'

TIME_ZONE = 'Asia/Tehran'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static'] if (BASE_DIR / 'static').exists() else []

# Media files (product images)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
# https://docs.djangoproject.com/en/6.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}


# ---------------------------------------------------------------------------
# Eitaa Mini-App settings
# ---------------------------------------------------------------------------

# Bot token of the Mini-App (from @myminiapp_app). NEVER commit the real value.
EITAA_BOT_TOKEN = os.environ.get('EITAA_BOT_TOKEN', '')

# Maximum accepted age of initData in seconds (0 disables the expiry check).
EITAA_INIT_DATA_MAX_AGE_SECONDS = int(
    os.environ.get('EITAA_INIT_DATA_MAX_AGE_SECONDS', '3600')
)

# Allowed clock skew for auth_date values slightly in the future.
EITAA_INIT_DATA_MAX_FUTURE_SKEW_SECONDS = 60


# ---------------------------------------------------------------------------
# Liara & WebView Production Deployment Settings
# ---------------------------------------------------------------------------

CSRF_TRUSTED_ORIGINS = [
    'https://*.iran.liara.run',
    'https://*.liara.run',
]

X_FRAME_OPTIONS = 'ALLOWALL'

# Production security switches (active only when DEBUG=0).
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'

# Serve uploaded media through Django. Liara has no separate web server for
# MEDIA_ROOT, so this stays on unless disabled explicitly.
SERVE_MEDIA = env_bool('DJANGO_SERVE_MEDIA', True)
