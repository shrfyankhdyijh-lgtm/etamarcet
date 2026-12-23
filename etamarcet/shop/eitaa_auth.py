"""Eitaa Mini-App ``initData`` validation.

Algorithm (per eitaa_docs/17_authorization_via_hash.md):

1. Parse the query string into ``key=value`` pairs and take out ``hash``.
2. Sort the remaining pairs alphabetically.
3. Join them with a newline (``\\n``).
4. ``secret_key = HMAC_SHA256(key="WebAppData", msg=bot_token)``
5. ``expected = HMAC_SHA256(key=secret_key, msg=check_string).hexdigest()``
6. Compare ``expected`` with the received ``hash`` in constant time.

In addition to the signature, ``auth_date`` is checked against a configurable
maximum age to limit replay of a stolen ``initData`` (recommended by the docs).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.parse import parse_qsl

from django.conf import settings

WEBAPP_DATA_KEY = b'WebAppData'
_HASH_HEX_CHARS = frozenset('0123456789abcdefABCDEF')


class EitaaInitDataError(ValueError):
    """Raised when ``initData`` is missing, malformed, forged or expired."""


@dataclass(frozen=True)
class EitaaUserInfo:
    """User payload extracted from the validated ``user`` field."""

    id: int
    first_name: str
    last_name: str = ''
    username: str = ''
    language_code: str = ''
    allows_write_to_pm: bool = False

    @property
    def full_name(self) -> str:
        return f'{self.first_name} {self.last_name}'.strip()


@dataclass(frozen=True)
class EitaaInitData:
    """Validated ``initData`` payload."""

    auth_date: int
    hash: str
    user: EitaaUserInfo | None = None
    query_id: str = ''
    chat_type: str = ''
    chat_instance: str = ''
    start_param: str = ''
    device_id: str = ''
    raw: Mapping[str, str] = field(default_factory=dict)


def parse_init_data(init_data: str) -> tuple[dict[str, str], str]:
    """Split ``init_data`` into ``(data_without_hash, received_hash)``.

    Raises:
        EitaaInitDataError: if the input is empty, malformed, contains
            duplicate keys, or has no valid ``hash`` parameter.
    """
    if not isinstance(init_data, str) or not init_data.strip():
        raise EitaaInitDataError('initData ارسال نشده است.')

    cleaned = init_data.strip()
    if cleaned.startswith('?'):
        cleaned = cleaned[1:]

    try:
        pairs = parse_qsl(
            cleaned,
            keep_blank_values=True,
            strict_parsing=True,
            encoding='utf-8',
        )
    except ValueError as exc:
        raise EitaaInitDataError('initData قابل تجزیه نیست.') from exc

    data: dict[str, str] = {}
    for key, value in pairs:
        if key in data:
            raise EitaaInitDataError(f'پارامتر تکراری در initData: {key}')
        data[key] = value

    received_hash = data.pop('hash', '')
    if not received_hash:
        raise EitaaInitDataError('پارامتر hash در initData وجود ندارد.')
    if len(received_hash) != 64 or any(ch not in _HASH_HEX_CHARS for ch in received_hash):
        raise EitaaInitDataError('فرمت hash نامعتبر است.')

    return data, received_hash.lower()


def build_data_check_string(data: Mapping[str, str]) -> str:
    """Sort pairs alphabetically by key and join them with newlines."""
    return '\n'.join(f'{key}={data[key]}' for key in sorted(data))


def compute_init_data_hash(data: Mapping[str, str], bot_token: str) -> str:
    """Return the hex HMAC-SHA256 signature for already-parsed ``data``."""
    secret_key = hmac.new(
        WEBAPP_DATA_KEY,
        bot_token.encode('utf-8'),
        hashlib.sha256,
    ).digest()
    check_string = build_data_check_string(data)
    return hmac.new(
        secret_key,
        check_string.encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()


def verify_init_data_hash(init_data: str, bot_token: str) -> bool:
    """Return ``True`` only if the ``hash`` of ``init_data`` is authentic.

    This checks the cryptographic signature only; it does not check
    ``auth_date`` or parse the ``user`` field.
    """
    if not bot_token:
        raise EitaaInitDataError('توکن ربات ایتا (EITAA_BOT_TOKEN) تنظیم نشده است.')
    data, received_hash = parse_init_data(init_data)
    expected_hash = compute_init_data_hash(data, bot_token)
    return hmac.compare_digest(expected_hash, received_hash)


def _parse_user(raw_user: str | None) -> EitaaUserInfo | None:
    if not raw_user:
        return None

    try:
        payload: Any = json.loads(raw_user)
    except (TypeError, json.JSONDecodeError) as exc:
        raise EitaaInitDataError('اطلاعات user نامعتبر است.') from exc

    if not isinstance(payload, dict):
        raise EitaaInitDataError('اطلاعات user نامعتبر است.')

    user_id = payload.get('id')
    # bool is a subclass of int in Python, so reject it explicitly.
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        raise EitaaInitDataError('شناسه کاربر در user نامعتبر است.')

    first_name = payload.get('first_name')
    if not isinstance(first_name, str) or not first_name.strip():
        raise EitaaInitDataError('نام کاربر در user نامعتبر است.')

    def text(key: str) -> str:
        value = payload.get(key)
        return value.strip() if isinstance(value, str) else ''

    return EitaaUserInfo(
        id=user_id,
        first_name=first_name.strip(),
        last_name=text('last_name'),
        username=text('username'),
        language_code=text('language_code'),
        allows_write_to_pm=payload.get('allows_write_to_pm') is True,
    )


def validate_init_data(
    init_data: str,
    bot_token: str | None = None,
    *,
    max_age_seconds: int | None = None,
    max_future_skew_seconds: int | None = None,
    now: int | None = None,
) -> EitaaInitData:
    """Validate ``init_data`` and return the parsed payload.

    Args:
        init_data: Raw query-string ``initData`` sent by the Eitaa client.
        bot_token: Bot token; defaults to ``settings.EITAA_BOT_TOKEN``.
        max_age_seconds: Maximum allowed age of ``auth_date``. Defaults to
            ``settings.EITAA_INIT_DATA_MAX_AGE_SECONDS``. Pass ``0`` to skip
            the expiry check.
        max_future_skew_seconds: Tolerated clock skew for ``auth_date`` values
            slightly in the future. Defaults to
            ``settings.EITAA_INIT_DATA_MAX_FUTURE_SKEW_SECONDS``.
        now: Unix timestamp used as "current time" (useful in tests).

    Raises:
        EitaaInitDataError: on any validation failure.
    """
    token = bot_token if bot_token is not None else getattr(settings, 'EITAA_BOT_TOKEN', '')
    if not token:
        raise EitaaInitDataError('توکن ربات ایتا (EITAA_BOT_TOKEN) تنظیم نشده است.')

    data, received_hash = parse_init_data(init_data)
    expected_hash = compute_init_data_hash(data, token)
    if not hmac.compare_digest(expected_hash, received_hash):
        raise EitaaInitDataError('امضای initData نامعتبر است.')

    raw_auth_date = data.get('auth_date', '')
    try:
        auth_date = int(raw_auth_date)
    except (TypeError, ValueError) as exc:
        raise EitaaInitDataError('auth_date نامعتبر است.') from exc
    if auth_date <= 0:
        raise EitaaInitDataError('auth_date نامعتبر است.')

    if max_age_seconds is None:
        max_age_seconds = int(getattr(settings, 'EITAA_INIT_DATA_MAX_AGE_SECONDS', 3600))
    if max_future_skew_seconds is None:
        max_future_skew_seconds = int(
            getattr(settings, 'EITAA_INIT_DATA_MAX_FUTURE_SKEW_SECONDS', 60)
        )

    current_time = int(time.time()) if now is None else int(now)
    if max_age_seconds and max_age_seconds > 0:
        if current_time - auth_date > max_age_seconds:
            raise EitaaInitDataError('مدت اعتبار initData منقضی شده است.')
    if auth_date - current_time > max_future_skew_seconds:
        raise EitaaInitDataError('auth_date در آینده است.')

    return EitaaInitData(
        auth_date=auth_date,
        hash=received_hash,
        user=_parse_user(data.get('user')),
        query_id=data.get('query_id', ''),
        chat_type=data.get('chat_type', ''),
        chat_instance=data.get('chat_instance', ''),
        start_param=data.get('start_param', ''),
        device_id=data.get('device_id', ''),
        raw=data,
    )


def sync_user_from_init_data(init_data: EitaaInitData):
    """Create or update the ``EitaaUser`` matching validated ``init_data``.

    Returns ``None`` when the payload carries no ``user`` object.
    """
    if init_data.user is None:
        return None

    from .models import EitaaUser

    info = init_data.user
    user, created = EitaaUser.objects.update_or_create(
        eitaa_id=info.id,
        defaults={
            'first_name': info.first_name,
            'last_name': info.last_name,
            'username': info.username,
            'language_code': info.language_code,
        },
    )
    if created:
        # Mini-App users authenticate through initData, never a password.
        user.set_unusable_password()
        user.save(update_fields=['password'])
    return user
