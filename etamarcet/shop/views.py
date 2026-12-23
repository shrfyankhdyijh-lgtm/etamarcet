"""Views for the Eitaa Shop Aggregator."""

from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .eitaa_auth import EitaaInitDataError, sync_user_from_init_data, validate_init_data
from .forms import ProductSubmissionForm
from .models import Category, Product

PRODUCTS_PER_PAGE = 12

SORT_OPTIONS = {
    'newest': ('جدیدترین', '-created_at'),
    'cheapest': ('ارزان‌ترین', 'price'),
    'expensive': ('گران‌ترین', '-price'),
    'popular': ('پربازدیدترین', '-views_count'),
}
DEFAULT_SORT = 'newest'


def _base_catalog_queryset():
    return Product.objects.filter(
        is_available=True,
        approval_status=Product.ApprovalStatus.APPROVED,
    ).select_related('seller', 'category')


@require_GET
def catalog(request):
    """Product catalog with category filter, search, sorting and pagination."""
    products = _base_catalog_queryset()

    active_category = None
    category_slug = request.GET.get('category', '').strip()
    if category_slug:
        active_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=active_category)

    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(seller__channel_title__icontains=query)
        )

    sort = request.GET.get('sort', DEFAULT_SORT)
    if sort not in SORT_OPTIONS:
        sort = DEFAULT_SORT
    products = products.order_by(SORT_OPTIONS[sort][1], '-pk')

    paginator = Paginator(products, PRODUCTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    # Querystring for pagination links (without the page parameter itself).
    params = request.GET.copy()
    params.pop('page', None)
    querystring = params.urlencode()

    categories = Category.objects.all()

    return render(
        request,
        'shop/catalog.html',
        {
            'page_obj': page_obj,
            'categories': categories,
            'active_category': active_category,
            'query': query,
            'sort': sort,
            'sort_options': [(key, label) for key, (label, _) in SORT_OPTIONS.items()],
            'querystring': querystring,
        },
    )


@require_GET
def product_detail(request, pk: int):
    """Product page; increments the view counter on every visit."""
    product = get_object_or_404(
        Product.objects.select_related('seller', 'category'),
        pk=pk,
        is_available=True,
        approval_status=Product.ApprovalStatus.APPROVED,
    )
    product.register_view()

    related_products = (
        _base_catalog_queryset()
        .filter(category=product.category)
        .exclude(pk=product.pk)
        .order_by('-created_at')[:4]
    )

    return render(
        request,
        'shop/product_detail.html',
        {
            'product': product,
            'related_products': related_products,
        },
    )


def _extract_init_data(request) -> str:
    """Read initData from the JSON body, form body or EitaaInitData header."""
    content_type = (request.content_type or '').split(';')[0].strip().lower()
    if content_type == 'application/json':
        try:
            payload = json.loads(request.body or b'{}')
        except (TypeError, ValueError) as exc:
            raise EitaaInitDataError('بدنه درخواست JSON معتبر نیست.') from exc
        if not isinstance(payload, dict):
            raise EitaaInitDataError('بدنه درخواست JSON معتبر نیست.')
        init_data = payload.get('initData', '')
        if isinstance(init_data, str) and init_data.strip():
            return init_data

    init_data = request.POST.get('initData', '')
    if not init_data:
        init_data = request.headers.get('EitaaInitData', '')
    return init_data


def _user_payload(user) -> dict:
    return {
        'id': user.pk,
        'eitaa_id': user.eitaa_id,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'full_name': user.get_full_name(),
        'username': user.username,
    }


@require_POST
def eitaa_auth(request):
    """Validate Mini-App ``initData``, sync the user and start a session."""
    try:
        init_data = _extract_init_data(request)
    except EitaaInitDataError as exc:
        return JsonResponse({'ok': False, 'error': str(exc)}, status=400)

    if not isinstance(init_data, str) or not init_data.strip():
        return JsonResponse({'ok': False, 'error': 'initData ارسال نشده است.'}, status=400)

    try:
        validated = validate_init_data(init_data)
    except EitaaInitDataError as exc:
        return JsonResponse({'ok': False, 'error': str(exc)}, status=401)

    user = sync_user_from_init_data(validated)
    if user is None:
        return JsonResponse(
            {'ok': False, 'error': 'اطلاعات کاربر در initData وجود ندارد.'},
            status=400,
        )
    if not user.is_active:
        return JsonResponse({'ok': False, 'error': 'حساب کاربری غیرفعال است.'}, status=403)

    login(request, user)
    return JsonResponse({'ok': True, 'user': _user_payload(user)})


@require_GET
def current_user(request):
    """Return the currently logged-in Eitaa user, if any."""
    if not request.user.is_authenticated:
        return JsonResponse({'ok': False, 'error': 'کاربر وارد نشده است.'}, status=401)
    return JsonResponse({'ok': True, 'user': _user_payload(request.user)})


# ---------------------------------------------------------------------------
# Seller panel
# ---------------------------------------------------------------------------

seller_login_required = login_required(login_url='shop:catalog', redirect_field_name=None)


@seller_login_required
@require_http_methods(['GET', 'POST'])
def add_product(request):
    """Quick product submission form (authenticated users only)."""
    if request.method == 'POST':
        form = ProductSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.created_by = request.user
            product.approval_status = Product.ApprovalStatus.PENDING
            product.is_available = True
            product.save()
            messages.success(request, 'محصول ثبت شد و پس از بررسی در کاتالوگ نمایش داده می‌شود.')
            return redirect('shop:my_products')
    else:
        form = ProductSubmissionForm()
    return render(request, 'shop/add_product.html', {'form': form})


def _own_product_or_404(request, pk):
    return get_object_or_404(Product, pk=pk, created_by=request.user)


@seller_login_required
@require_GET
def my_products(request):
    """List the products submitted by the current user with their status."""
    products = (
        Product.objects.filter(created_by=request.user)
        .select_related('category')
        .order_by('-created_at')
    )
    return render(request, 'shop/my_products.html', {'products': products})


@seller_login_required
@require_POST
def toggle_availability(request, pk: int):
    """Flip the in-stock flag of one of the user's own products."""
    product = _own_product_or_404(request, pk)
    product.is_available = not product.is_available
    product.save(update_fields=['is_available'])
    messages.success(
        request,
        'محصول موجود شد.' if product.is_available else 'محصول ناموجود شد.',
    )
    return redirect('shop:my_products')


@seller_login_required
@require_POST
def delete_product(request, pk: int):
    """Delete one of the user's own products."""
    product = _own_product_or_404(request, pk)
    product.delete()
    messages.success(request, 'محصول حذف شد.')
    return redirect('shop:my_products')
