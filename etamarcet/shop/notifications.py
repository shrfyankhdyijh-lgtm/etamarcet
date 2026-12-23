"""EitaaYar notification service.

API reference: eitaa_docs/20_send_message.md
"""

from __future__ import annotations

import logging
import os

import requests

logger = logging.getLogger(__name__)

EITAAYAR_SEND_MESSAGE_URL = 'https://eitaayar.ir/api/app/sendMessage'
EITAAYAR_TIMEOUT = (3, 5)  # (connect, read) in seconds


def send_eitaayar_message(chat_id: str, text: str) -> bool:
    """Send text to chat_id; return True only on {"ok": true}."""
    token = os.environ.get('EITAAYAR_API_TOKEN', '').strip()
    if not token:
        logger.warning('EITAAYAR_API_TOKEN is not set; EitaaYar message was not sent.')
        return False

    chat_id = str(chat_id).strip() if chat_id is not None else ''
    if not chat_id or not text:
        logger.warning('EitaaYar message skipped: chat_id and text are required.')
        return False

    payload_chat_id = int(chat_id) if chat_id.isdigit() else chat_id
    payload = {'token': token, 'chat_id': payload_chat_id, 'text': text}

    try:
        response = requests.post(
            EITAAYAR_SEND_MESSAGE_URL, json=payload, timeout=EITAAYAR_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        logger.exception('EitaaYar request failed (chat_id=%s).', chat_id)
        return False
    except ValueError:
        logger.error('EitaaYar returned a non-JSON response (chat_id=%s).', chat_id)
        return False

    if not isinstance(data, dict) or data.get('ok') is not True:
        logger.warning('EitaaYar rejected the message (chat_id=%s): %s', chat_id, data)
        return False
    return True


def build_new_product_message(product) -> str:
    submitter = ''
    if product.created_by_id:
        submitter = product.created_by.get_full_name() or str(product.created_by.eitaa_id)
    elif product.seller_id:
        submitter = product.seller.channel_title
    return (
        'محصول جدید در انتظار تأیید\n'
        f'عنوان: {product.title}\n'
        f'دسته‌بندی: {product.category.name}\n'
        f'قیمت: {product.price_display}\n'
        f'ثبت‌کننده: {submitter or "نامشخص"}\n'
        f'لینک پست: {product.eitaa_post_link}'
    )


def notify_admin_new_product(product) -> bool:
    admin_chat_id = os.environ.get('EITAAYAR_ADMIN_CHAT_ID', '').strip()
    if not admin_chat_id:
        return False
    return send_eitaayar_message(admin_chat_id, build_new_product_message(product))
