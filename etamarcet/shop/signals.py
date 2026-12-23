"""Signals for the shop app (registered from ``ShopConfig.ready``)."""

from __future__ import annotations

import logging

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from . import notifications
from .models import Product

logger = logging.getLogger(__name__)


def _notify_safely(product_pk: int) -> None:
    """Send the admin alert; never raise (runs after the DB commit)."""
    try:
        product = Product.objects.select_related(
            'category', 'seller', 'created_by'
        ).get(pk=product_pk)
        notifications.notify_admin_new_product(product)
    except Exception:
        logger.exception('New-product notification failed (product=%s).', product_pk)


@receiver(post_save, sender=Product, dispatch_uid='shop_notify_admin_new_product')
def notify_admin_on_new_pending_product(sender, instance, created, raw=False, **kwargs):
    """Alert the admin once a new pending product has been committed."""
    if raw or not created:
        return
    if instance.approval_status != Product.ApprovalStatus.PENDING:
        return
    try:
        # on_commit: a rolled-back save sends nothing, and a failing
        # notification can never undo the product that was already saved.
        transaction.on_commit(lambda: _notify_safely(instance.pk))
    except Exception:
        logger.exception('Could not schedule notification (product=%s).', instance.pk)
