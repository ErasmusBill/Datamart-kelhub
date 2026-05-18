from django.urls import path
from . import views

urlpatterns = [
    path('', views.wallet_view, name='wallet'),
    path('deposit/', views.deposit_view, name='deposit'),
    path('deposit/callback/', views.deposit_callback, name='deposit_callback'),
    path('transactions/', views.transaction_history_view, name='transactions'),
]
