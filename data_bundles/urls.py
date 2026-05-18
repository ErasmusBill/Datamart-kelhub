from django.urls import path
from . import views
from .webhook import paystack_webhook

urlpatterns = [
    path('webhooks/paystack/', paystack_webhook, name='paystack_webhook'),
    path('buy/', views.buy_data_view, name='buy_data'),
    path('guest-buy/', views.guest_buy_view, name='guest_buy'),
    path('guest-pay/callback/', views.guest_payment_callback, name='guest_payment_callback'),
    path('history/', views.purchase_history_view, name='purchase_history'),
    path('packages/<int:network_id>/', views.get_packages_by_network, name='packages_by_network'),
]
