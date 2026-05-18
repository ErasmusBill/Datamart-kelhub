from django.conf import settings
import requests


def _paystack_secret():
    return getattr(settings, 'PAYSTACK_SECRET_KEY', None) or getattr(
        settings, 'PAYSTACK_SECRET', ''
    )


class PayStack:
    """Thin client for Paystack transaction initialize / verify."""

    def __init__(self):
        secret = _paystack_secret()
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {secret}',
        }
        self.base_url = getattr(settings, 'BASE_URL', 'https://api.paystack.co').rstrip('/')

    def initialize_transaction(
        self,
        email: str,
        amount_ghs: float,
        reference: str,
        callback_url: str,
        currency: str = 'GHS',
    ):
        """
        Start a hosted checkout. amount_ghs is in Ghana Cedis; Paystack expects pesewas (×100).
        """
        amount_pesewas = int(round(float(amount_ghs) * 100))
        payload = {
            'email': email,
            'amount': amount_pesewas,
            'currency': currency,
            'reference': reference,
            'callback_url': callback_url,
        }
        url = f'{self.base_url}/transaction/initialize'
        response = requests.post(url, headers=self.headers, json=payload, timeout=30)
        try:
            return response.json()
        except ValueError:
            return {'status': False, 'message': 'Invalid response from Paystack'}

    def verify_transaction(self, reference=None):
        if not reference:
            return {'status': False, 'message': 'Missing reference'}
        url = f'{self.base_url}/transaction/verify/{reference}'
        response = requests.get(url, headers=self.headers, timeout=30)
        try:
            return response.json()
        except ValueError:
            return {'status': False, 'message': 'Invalid response from Paystack'}
