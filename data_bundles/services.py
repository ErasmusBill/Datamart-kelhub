import logging
import uuid
import hmac
import hashlib
import time
import requests
import json
from django.conf import settings

logger = logging.getLogger(__name__)


class DataMartAPIService:
    """
    Complete Service Layer for DataMart GH API.
    Handles Data, Bulk, Withdrawals (Momo), and Account Management.
    """

    # The Domain should not include '/api' to prevent doubling path segments
    DOMAIN = "https://api.datamartgh.shop"
    API_KEY = settings.DATAMART_API_TOKEN

    # Use a dedicated SECRET if available, otherwise fallback to TOKEN for HMAC
    API_SECRET = getattr(settings, 'DATAMART_API_SECRET', settings.DATAMART_API_TOKEN)

    @classmethod
    def _get_headers(cls, method, path, body_str="", idempotency_key=None):
        """
        Constructs standard headers and generates X-Signature for HMAC-enforced routes.
        """
        timestamp = str(int(time.time() * 1000))
        headers = {
            'X-API-Key': cls.API_KEY,
            'Content-Type': 'application/json',
            'X-Idempotency-Key': idempotency_key or str(uuid.uuid4()),
            'X-Timestamp': timestamp,
            'Accept': 'application/json',
        }

        if cls.API_SECRET:
            # Documentation Format: {ts}.{method}.{path}.{body}
            # Path must include the leading /api/ but no domain
            message = f"{timestamp}.{method.upper()}.{path}.{body_str}"
            signature = hmac.new(
                cls.API_SECRET.encode(),
                message.encode(),
                hashlib.sha256
            ).hexdigest()
            headers['X-Signature'] = signature

        return headers

    @classmethod
    def _make_request(cls, method, endpoint, payload=None, params=None):
        """Internal helper to handle the request lifecycle with clean pathing."""

        # Ensure the endpoint is clean and construct a single /api/ path
        clean_endpoint = endpoint.lstrip('/')
        path = f"/api/{clean_endpoint}"
        url = f"{cls.DOMAIN}{path}"

        # Logic for body string used in HMAC signature
        body_str = ""
        if payload:
            body_str = json.dumps(payload, separators=(',', ':'))

        headers = cls._get_headers(method, path, body_str)

        # Print for local debugging to verify the URL is now correct
        print(f"DEBUG: Requesting URL -> {url}")

        try:
            response = requests.request(
                method,
                url,
                json=payload,
                params=params,
                headers=headers,
                timeout=30
            )

            data = response.json() if response.content else {}

            if response.status_code in [200, 201] and data.get('status') == 'success':
                return {'success': True, 'data': data.get('data')}

            error_msg = data.get('message', f"HTTP {response.status_code}")
            logger.error(f"DataMart API Error ({endpoint}): {error_msg}")
            return {'success': False, 'error': error_msg}

        except Exception as e:
            logger.error(f"DataMart Connection Exception ({endpoint}): {e}")
            return {'success': False, 'error': "Provider connection failed."}

    # --- DATA & PURCHASES ---

    @classmethod
    def buy_data(cls, phone_number, network, capacity):
        """Single data purchase via /api/purchase."""
        payload = {
            "phoneNumber": phone_number,
            "network": network,  # YELLO, TELECEL, AT_PREMIUM
            "capacity": str(capacity),
            "gateway": "wallet"
        }
        return cls._make_request('POST', 'purchase', payload)

    @classmethod
    def bulk_purchase(cls, orders_list):
        """Send up to 50 orders in one batch via /api/bulk-purchase."""
        payload = {"orders": orders_list}
        return cls._make_request('POST', 'bulk-purchase', payload)

    @classmethod
    def check_order_status(cls, reference):
        """Check status using orderReference via /api/order-status/:ref."""
        return cls._make_request('GET', f'order-status/{reference}')

    @classmethod
    def get_data_packages(cls, network=None):
        """Fetch bundles via /api/data-packages."""
        params = {'network': network} if network else {}
        return cls._make_request('GET', 'data-packages', params=params)

    # --- WITHDRAWALS (MOMO) ---

    @classmethod
    def create_withdrawal(cls, amount, phone, network, recipient_name, client_ref):
        """Initiate MoMo withdrawal via /api/developer/v1/withdrawals."""
        payload = {
            "amount": float(amount),
            "phoneNumber": phone,
            "network": network,
            "recipientName": recipient_name,
            "clientRef": client_ref
        }
        return cls._make_request('POST', 'developer/v1/withdrawals', payload)

    # --- ACCOUNT & HISTORY ---

    @classmethod
    def get_balance(cls):
        """Fetch balance via /api/balance."""
        return cls._make_request('GET', 'balance')

    @classmethod
    def get_transactions(cls, page=1, limit=20):
        """Fetch logs via /api/transactions."""
        params = {'page': page, 'limit': limit}
        return cls._make_request('GET', 'transactions', params=params)

    @classmethod
    def get_purchase_history(cls, user_id, page=1, limit=20):
        """Fetch detailed history via /api/purchase-history/:userId."""
        params = {'page': page, 'limit': limit}
        return cls._make_request('GET', f'purchase-history/{user_id}', params=params)

    @classmethod
    def claim_referral_bonus(cls):
        """Claim bonuses via /api/claim-referral-bonus."""
        return cls._make_request('POST', 'claim-referral-bonus')