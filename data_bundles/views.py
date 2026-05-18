from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.urls import reverse
import uuid
import logging

from .models import DataPackage, DataNetwork, DataPurchase
from .forms import BuyDataForm, GuestBuyDataForm
from .services import DataMartAPIService
from wallet.models import Transaction
from .utils import PayStack

logger = logging.getLogger(__name__)


# --- INTERNAL SERVICE HELPERS ---

def _dispatch_data(purchase: DataPurchase) -> bool:
    """
    Calls the DataMart API using validated documentation requirements.
    """
    # 1. Map internal codes to API requirements (YELLO, TELECEL, AT_PREMIUM)
    network_mapping = {
        'mtn': 'YELLO',
        'telecel': 'TELECEL',
        'airteltigo': 'AT_PREMIUM'
    }
    raw_code = purchase.network_obj.code.lower() if purchase.network_obj else ""
    api_network_code = network_mapping.get(raw_code, raw_code.upper())

    # 2. Extract numeric capacity (e.g., "5GB" -> "5")
    api_capacity = ''.join(filter(str.isdigit, str(purchase.capacity)))

    # Using the updated buy_data method from services.py
    api_result = DataMartAPIService.buy_data(
        phone_number=purchase.phone_number,
        network=api_network_code,
        capacity=api_capacity,
    )

    if api_result.get('success'):
        # API returns success status
        purchase.status = 'PROCESSING'
        res_data = api_result.get('data', {})
        purchase.api_response = res_data

        # Capture the orderReference for future status syncs
        purchase.api_reference = res_data.get('orderReference') or res_data.get('reference')
    else:
        purchase.status = 'FAILED'
        purchase.api_response = {'error': api_result.get('error')}

    purchase.save()
    return api_result.get('success', False)


# --- AJAX UTILITIES ---

def get_packages_by_network(request, network_id):
    """Returns active packages for dynamic dropdowns."""
    packages = DataPackage.objects.filter(
        network_id=network_id, is_active=True
    ).values('id', 'name', 'capacity', 'price')
    return JsonResponse({'packages': list(packages)})


# --- GUEST CHECKOUT FLOW ---

def guest_buy_view(request):
    """Unauthenticated checkout logic using Paystack."""
    networks = DataNetwork.objects.filter(is_active=True)

    if request.method == 'POST':
        form = GuestBuyDataForm(request.POST)
        if form.is_valid():
            phone = form.cleaned_data['phone_number']
            email = form.cleaned_data['email']
            package = form.cleaned_data['package']

            # Generate unique reference for Paystack
            reference = str(uuid.uuid4()).replace('-', '')[:20].upper()

            purchase = DataPurchase.objects.create(
                user=None,
                package=package,
                network_obj=package.network,
                network_name=package.network.name,
                capacity=package.capacity,
                phone_number=phone,
                guest_email=email,
                amount=package.price,
                payment_method='PAYSTACK',
                paystack_reference=reference,
                status='PENDING',
            )

            ps = PayStack()
            result = ps.initialize_transaction(
                email=email,
                amount_ghs=float(package.price),
                reference=reference,
                callback_url=request.build_absolute_uri(reverse('guest_payment_callback')),
            )

            if result.get('status'):
                return redirect(result['data']['authorization_url'])
            else:
                purchase.delete()
                messages.error(request, 'Payment gateway error.')
    else:
        form = GuestBuyDataForm()

    return render(request, 'data_bundles/guest_buy.html', {'form': form, 'networks': networks})


def guest_payment_callback(request):
    """Callback after Paystack payment for guests."""
    reference = request.GET.get('reference')
    if not reference:
        return redirect('guest_buy')

    purchase = get_object_or_404(DataPurchase, paystack_reference=reference)

    if purchase.status in ['SUCCESS', 'PROCESSING']:
        return render(request, 'data_bundles/guest_success.html', {'purchase': purchase})

    ps = PayStack()
    verification = ps.verify_transaction(reference)

    if verification.get('status') and verification['data']['status'] == 'success':
        # Amount check in pesewas
        if int(verification['data']['amount']) == int(float(purchase.amount) * 100):
            _dispatch_data(purchase)
            return render(request, 'data_bundles/guest_success.html', {'purchase': purchase})

    purchase.status = 'FAILED'
    purchase.save()
    messages.error(request, 'Payment failed.')
    return redirect('guest_buy')


# --- WALLET PURCHASE FLOW (AUTHENTICATED) ---

@login_required
def buy_data_view(request):
    """Logged-in users paying via Wallet."""
    networks = DataNetwork.objects.filter(is_active=True)
    wallet = request.user.wallet

    if request.method == 'POST':
        form = BuyDataForm(request.POST)
        if form.is_valid():
            package = form.cleaned_data['package']
            phone = form.cleaned_data['phone_number']

            if not wallet.can_afford(package.price):
                messages.warning(request, 'Insufficient wallet balance.')
                return redirect('wallet')

            purchase = DataPurchase.objects.create(
                user=request.user,
                package=package,
                network_obj=package.network,
                network_name=package.network.name,
                capacity=package.capacity,
                phone_number=phone,
                amount=package.price,
                payment_method='WALLET',
                status='PENDING',
            )

            if _dispatch_data(purchase):
                # Deduct locally only if the DataMart API accepted the order
                balance_before = wallet.balance
                wallet.deduct(package.price)

                Transaction.objects.create(
                    wallet=wallet,
                    transaction_type='PURCHASE',
                    amount=package.price,
                    status='SUCCESS',
                    description=f'Data: {purchase.network_name} {purchase.capacity} to {phone}',
                    reference=str(purchase.id).zfill(8).upper(),
                    balance_before=balance_before,
                    balance_after=wallet.balance,
                )
                messages.success(request, 'Transaction successful. Your data is being processed.')
                return redirect('purchase_history')
            else:
                # Provide the actual API error message (e.g., "Insufficient wallet balance")
                api_error = purchase.api_response.get('error', 'Provider connection error.')
                messages.error(request, f'Data provider error: {api_error}')
    else:
        form = BuyDataForm()

    return render(request, 'data_bundles/buy_data.html', {
        'form': form, 'networks': networks, 'wallet': wallet
    })


# --- STATUS SYNC ---

@login_required
def check_order_status_view(request, purchase_id):
    """Manual status sync with DataMart API."""
    purchase = get_object_or_404(DataPurchase, id=purchase_id, user=request.user)

    if purchase.status in ['PROCESSING', 'PENDING'] and purchase.api_reference:
        status_result = DataMartAPIService.check_order_status(purchase.api_reference)

        if status_result.get('success'):
            # The API returns the order data inside 'data'
            data = status_result.get('data', {})
            # Possible status: completed, processing, failed, cancelled
            api_status = data.get('orderStatus', '').lower() or data.get('status', '').lower()

            if api_status in ['completed', 'success', 'delivered']:
                purchase.status = 'SUCCESS'
            elif api_status in ['failed', 'cancelled', 'refunded']:
                purchase.status = 'FAILED'

            purchase.api_response = data
            purchase.save()
            messages.info(request, f"Status updated: {purchase.get_status_display()}")
        else:
            messages.error(request, "Unable to sync status with DataMart.")

    return redirect('purchase_history')


# --- DASHBOARD & HISTORY ---

@login_required
def purchase_history_view(request):
    """User log for all purchases."""
    purchases = DataPurchase.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'data_bundles/purchase_history.html', {'purchases': purchases})


def dashboard_view(request):
    """Main dashboard with real-time balance and order tracking."""
    if not request.user.is_authenticated:
        return render(request, 'landing.html', {
            'networks': DataNetwork.objects.filter(is_active=True)[:6]
        })

    wallet = request.user.wallet

    # Optional: Fetch real-time API balance for the admin/reseller view
    api_balance = None
    if request.user.is_staff:
        balance_res = DataMartAPIService.get_balance()
        if balance_res.get('success'):
            api_balance = balance_res.get('data', {}).get('balance')

    recent_purchases = DataPurchase.objects.filter(user=request.user).order_by('-created_at')[:5]

    return render(request, 'dashboard.html', {
        'wallet': wallet,
        'api_balance': api_balance,
        'networks': DataNetwork.objects.filter(is_active=True),
        'recent_purchases': recent_purchases,
        'recent_transactions': Transaction.objects.filter(wallet=wallet).order_by('-created_at')[:5],
    })