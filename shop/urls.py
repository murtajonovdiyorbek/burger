from django.urls import path

from .views import (index, product_by_category, product_detail, add_to_cart,
                    cart, success, cancel, checkout, payment, stripe_webhook)

urlpatterns = [
    path('', index, name='index'),
    path('category/<slug:category_slug>/', product_by_category, name='by_category'),
    path('product/<slug:slug>/', product_detail, name='product_detail'),

    path('add-to-cart/<slug:product_slug>/<int:current_value>/', add_to_cart, name='add_to_cart'),
    path('cart/', cart, name='cart'),
    path('checkout/', checkout, name='checkout'),
    path('payment/', payment, name='payment'),
    path('stripe/webhook/', stripe_webhook, name='stripe_webhook'),

    path('success/', success, name='success'),
    path('cancel/', cancel, name='cancel'),
]
