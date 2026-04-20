from decimal import Decimal

from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from .models import Item, Order
from .stripe_client import StripeConfigError, client_for, keys_for


def _order_currency(order):
    currency = order.currency()
    if currency is None:
        raise Http404('Order contains items with mixed currencies.')
    return currency


def _line_item_for(item, quantity, tax_rate_id=None):
    data = {
        'price_data': {
            'currency': item.currency,
            'product_data': {
                'name': item.name,
                'description': item.description or None,
            },
            'unit_amount': item.price_in_minor_units(),
        },
        'quantity': quantity,
    }
    if tax_rate_id:
        data['tax_rates'] = [tax_rate_id]
    return data


@require_GET
def index(request):
    items = Item.objects.all()
    orders = Order.objects.prefetch_related('order_items__item').all()[:20]
    return render(request, 'shop/index.html', {'items': items, 'orders': orders})


@require_GET
def item_page(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    try:
        keys = keys_for(item.currency)
    except StripeConfigError as exc:
        return HttpResponseBadRequest(str(exc))
    return render(request, 'shop/item.html', {
        'item': item,
        'publishable_key': keys['public'],
    })


@require_GET
def buy_item(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    try:
        stripe, _ = client_for(item.currency)
    except StripeConfigError as exc:
        return JsonResponse({'error': str(exc)}, status=500)

    session = stripe.checkout.Session.create(
        mode='payment',
        payment_method_types=['card'],
        line_items=[_line_item_for(item, quantity=1)],
        success_url=request.build_absolute_uri('/success/') + '?session_id={CHECKOUT_SESSION_ID}',
        cancel_url=request.build_absolute_uri(f'/item/{item.pk}/'),
    )
    return JsonResponse({'id': session.id})


@require_GET
def intent_for_item(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    try:
        stripe, keys = client_for(item.currency)
    except StripeConfigError as exc:
        return JsonResponse({'error': str(exc)}, status=500)

    intent = stripe.PaymentIntent.create(
        amount=item.price_in_minor_units(),
        currency=item.currency,
        automatic_payment_methods={'enabled': True},
        metadata={'item_id': str(item.pk)},
    )
    return JsonResponse({
        'client_secret': intent.client_secret,
        'publishable_key': keys['public'],
    })


@require_GET
def pay_item_page(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    try:
        keys = keys_for(item.currency)
    except StripeConfigError as exc:
        return HttpResponseBadRequest(str(exc))
    return render(request, 'shop/pay.html', {
        'item': item,
        'publishable_key': keys['public'],
    })


@require_GET
def order_page(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    currency = _order_currency(order)
    try:
        keys = keys_for(currency)
    except StripeConfigError as exc:
        return HttpResponseBadRequest(str(exc))
    return render(request, 'shop/order.html', {
        'order': order,
        'publishable_key': keys['public'],
    })


@require_GET
def buy_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id)
    order_items = list(order.order_items.select_related('item').all())
    if not order_items:
        return JsonResponse({'error': 'Order is empty.'}, status=400)
    currency = _order_currency(order)
    try:
        stripe, _ = client_for(currency)
    except StripeConfigError as exc:
        return JsonResponse({'error': str(exc)}, status=500)

    tax_rate_id = order.tax.stripe_tax_rate_id if order.tax else None
    line_items = [_line_item_for(oi.item, oi.quantity, tax_rate_id) for oi in order_items]

    params = {
        'mode': 'payment',
        'payment_method_types': ['card'],
        'line_items': line_items,
        'success_url': request.build_absolute_uri('/success/') + '?session_id={CHECKOUT_SESSION_ID}',
        'cancel_url': request.build_absolute_uri(f'/order/{order.pk}/'),
    }

    if order.discount:
        if order.discount.stripe_coupon_id:
            params['discounts'] = [{'coupon': order.discount.stripe_coupon_id}]
        elif order.discount.percent_off or order.discount.amount_off:
            coupon_kwargs = {'duration': 'once', 'name': order.discount.name}
            if order.discount.percent_off:
                coupon_kwargs['percent_off'] = float(order.discount.percent_off)
            else:
                coupon_kwargs['amount_off'] = int(
                    (order.discount.amount_off * Decimal('100')).to_integral_value()
                )
                coupon_kwargs['currency'] = currency
            coupon = stripe.Coupon.create(**coupon_kwargs)
            params['discounts'] = [{'coupon': coupon.id}]

    session = stripe.checkout.Session.create(**params)
    return JsonResponse({'id': session.id})


@require_GET
def success(request):
    return render(request, 'shop/success.html')


@require_GET
def cancel(request):
    return render(request, 'shop/cancel.html')
