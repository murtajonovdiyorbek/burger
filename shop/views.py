from decimal import Decimal

from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.urls import reverse_lazy, reverse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator

import stripe

from user.models import CustomUser
from .models import Category, Product, Order, OrderProduct, ShippingAddress

stripe.api_key = settings.STRIPE_SECRET_KEY


def index(request):
    categories = Category.objects.all()
    products = Product.objects.all()
    p = Paginator(products, 2)

    page_number = request.GET.get('page', 1)
    page = p.page(page_number)

    context = {
        'categories': categories,
        'page': page
    }
    return render(request, 'shop/index.html', context)


def product_by_category(request, category_slug):
    categories = Category.objects.all()
    category = Category.objects.get(slug=category_slug)
    products = Product.objects.filter(category=category)
    context = {
        'categories': categories,
        'products': products
    }
    return render(request, 'shop/index.html', context)


@login_required(login_url='login')
def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    order, created = Order.objects.get_or_create(user=request.user, is_completed=False)
    count_order_products = order.orderproduct_set.all().count()
    context = {
        'product': product,
        'total_products': count_order_products
    }
    return render(request, 'shop/detail.html', context)


@login_required(login_url='login')
def add_to_cart(request, product_slug, current_value):
    if request.headers.get('x-requested-with') != 'XMLHttpRequest':
        return JsonResponse({'error': 'Invalid request'}, status=400)

    product = get_object_or_404(Product, slug=product_slug)


    order, created = Order.objects.get_or_create(user=request.user, is_completed=False)
    order_product, created = OrderProduct.objects.get_or_create(order=order, product=product)

    order_product.quantity = current_value
    order_product.price = product.price
    order_product.save()

    # return redirect('index')

    return JsonResponse({
        "success": True,
        "cart_count": current_value,
    })


@login_required(login_url='login')
def cart(request):
    order, created = Order.objects.get_or_create(user=request.user, is_completed=False)

    order_products = order.orderproduct_set.all()

    context = {
        "products": order_products,
        "total_products": order_products.count(),
        'order': order
    }

    return render(request, 'shop/cart.html', context)


@login_required(login_url='login')
def checkout(request):
    context = {
        "first_name": request.user.first_name,
        'last_name': request.user.last_name,
        'phone': request.user.phone
    }
    return render(request, 'shop/checkout.html', context)


@login_required(login_url='login')
def payment(request):
    if request.method == 'POST':
        ShippingAddress.objects.create(user=request.user, address=request.POST.get('address'))

        user = request.user
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.phone = request.POST.get('phone')
        user.save()

        if 'cash' == request.POST.get('payment'):
            return HttpResponse("Burutma qabul qilindi. Tez orada yo'lga chiqadi!!!")

        order, created = Order.objects.get_or_create(user=request.user, is_completed=False)
        order_products = order.orderproduct_set.all()

        line_items = []
        for product in order_products:
            line_items.append({
                'price_data': {
                    'currency': 'USD',
                    'product_data': {
                        'name': product.product.name,
                    },
                    'unit_amount': int(product.price) * 100,
                },
                'quantity': product.quantity,
            })

        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',
            metadata={
                'order_id': order.id
            },
            success_url='http://127.0.0.1:8000/success/',
            cancel_url='http://127.0.0.1:8000/cancel/',
        )

        return redirect(session.url, code=303)
    return redirect('index')


def success(request):
    return HttpResponse('To\'lov muvaffaqiyatli amalga oshirildi')


def cancel(request):
    return HttpResponse('To\'lov amalga oshirilmadi!')


import stripe
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Order


@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except ValueError as e:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        print("Signature error:", e)
        return HttpResponse(status=400)

    print("EVENT:", event['type'])

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']

        # ✅ metadata orqali order olish
        order_id = session.get('metadata', {}).get('order_id')

        print("ORDER ID:", order_id)

        if order_id:
            try:
                order = Order.objects.get(id=order_id)
                order.is_completed = True
                order.save()
                print("ORDER UPDATED ✅")
            except Order.DoesNotExist:
                print("ORDER TOPILMADI ❌")

    return HttpResponse(status=200)