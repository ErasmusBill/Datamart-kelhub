from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from .models import Wallet, Transaction
from .forms import DepositForm
from data_bundles.utils import PayStack   # reuse the shared PayStack class
from decimal import Decimal
import uuid


@login_required
def wallet_view(request):
    wallet = request.user.wallet
    transactions = wallet.transactions.all()[:20]
    form = DepositForm()
    return render(request, 'wallet/wallet.html', {
        'wallet': wallet,
        'transactions': transactions,
        'form': form,
    })


@login_required
def deposit_view(request):
    """
    Step 1 — validate the form, then redirect to Paystack's hosted payment page.
    The actual wallet credit happens in deposit_callback once payment is verified.
    """
    if request.method != 'POST':
        return redirect('wallet')

    form = DepositForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Invalid deposit details.')
        return redirect('wallet')

    amount = form.cleaned_data['amount']
    phone  = form.cleaned_data['phone_number']
    method = form.cleaned_data['payment_method']

    # Generate a unique reference and stash it in session
    reference = str(uuid.uuid4()).replace('-', '')[:20].upper()
    request.session['deposit_reference'] = reference
    request.session['deposit_amount']    = str(amount)
    request.session['deposit_phone']     = phone
    request.session['deposit_method']    = method

    ps = PayStack()
    result = ps.initialize_transaction(
        email=request.user.email,
        amount_ghs=float(amount),
        reference=reference,
        callback_url=request.build_absolute_uri(reverse('deposit_callback')),
    )

    if result.get('status'):
        return redirect(result['data']['authorization_url'])

    messages.error(request, 'Could not reach payment gateway. Please try again.')
    return redirect('wallet')


@login_required
def deposit_callback(request):
    """
    Step 2 — Paystack redirects here after payment.
    Verify the transaction, then credit the wallet exactly as your original code did.
    """
    reference       = request.GET.get('reference')
    saved_reference = request.session.get('deposit_reference')
    saved_amount    = request.session.get('deposit_amount')
    saved_phone     = request.session.get('deposit_phone')
    saved_method    = request.session.get('deposit_method')

    if not reference or reference != saved_reference:
        messages.error(request, 'Invalid or mismatched payment reference.')
        return redirect('wallet')

    ps = PayStack()
    verification = ps.verify_transaction(reference)

    if (
        verification.get('status') and
        verification['data']['status'] == 'success' and
        int(verification['data']['amount']) == int(float(saved_amount) * 100)
    ):
        wallet = request.user.wallet
        amount = Decimal(saved_amount)

        # ---- Your original deposit logic, unchanged ----
        balance_before = wallet.balance
        wallet.deposit(amount)
        balance_after = wallet.balance

        Transaction.objects.create(
            wallet=wallet,
            transaction_type='DEPOSIT',
            amount=amount,
            status='SUCCESS',
            description=f'Wallet deposit via {saved_method.upper()} from {saved_phone}',
            reference=reference,
            balance_before=balance_before,
            balance_after=balance_after,
        )
        messages.success(request, f'GH₵{amount} deposited successfully to your wallet.')
        # ---- End of your original logic ----

        # Clean up session
        for key in ('deposit_reference', 'deposit_amount', 'deposit_phone', 'deposit_method'):
            request.session.pop(key, None)

        return redirect('wallet')

    # Payment failed or amount mismatch
    messages.error(request, 'Payment verification failed. Your wallet was not credited.')
    return redirect('wallet')


@login_required
def transaction_history_view(request):
    wallet = request.user.wallet
    transactions = wallet.transactions.all()
    return render(request, 'wallet/transactions.html', {
        'wallet': wallet,
        'transactions': transactions,
    })