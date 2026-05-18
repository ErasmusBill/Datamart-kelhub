import hmac
import hashlib
import json
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings


@csrf_exempt
def paystack_webhook(request):
    if request.method == 'POST':
        # 1. Verify the signature to ensure it's actually from Paystack
        paystack_signature = request.headers.get('x-paystack-signature')
        payload = request.body

        # Hash the payload with your Secret Key
        secret = getattr(settings, 'PAYSTACK_SECRET_KEY', '') or ''
        hash_gen = hmac.new(
            secret.encode('utf-8'),
            payload,
            hashlib.sha512
        ).hexdigest()

        # 2. Compare signatures
        if (
            not paystack_signature
            or len(hash_gen) != len(paystack_signature)
            or not hmac.compare_digest(hash_gen, paystack_signature)
        ):
            return HttpResponse(status=401)  # Unauthorized

        # 3. Process the data
        event_data = json.loads(payload)
        event_type = event_data.get('event')

        if event_type == 'charge.success':
            reference = event_data['data']['reference']
            amount = event_data['data']['amount']
            customer_email = event_data['data']['customer']['email']

            # Logic: Update your Order/Payment model here
            # e.g., Order.objects.filter(ref=reference).update(status='paid')
            print(f"Payment successful for {customer_email}: {reference}")

        # 4. Always return 200 OK so Paystack stops retrying
        return HttpResponse(status=200)

    return HttpResponse(status=405)