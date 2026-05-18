# DataMart Ghana - Django Full Stack App

A full-featured Django web application for buying MTN, AirtelTigo, and Telecel data bundles in Ghana, integrated with the **[datamart.shop](https://datamart.shop) API**.

---

## Features

- ✅ **User Authentication** — Register, Login, Logout with custom email-based user model
- ✅ **Password Management** — Change password (authenticated), Reset password via email link
- ✅ **User Profiles** — Update name, phone, profile picture
- ✅ **Wallet System** — Auto-created via Django signals on user registration
- ✅ **Wallet Deposits** — Fund wallet (integrates with MoMo / Card payment gateway)
- ✅ **Transaction History** — Full ledger with balance before/after
- ✅ **Buy Data Bundles** — MTN, AirtelTigo, Telecel packages via DataMart API
- ✅ **Purchase History** — View all data purchases with status
- ✅ **Django Admin** — Full admin panel for all models
- ✅ **DataMart API Service** — Clean service layer for API integration

---

## Project Structure

```
datamart_project/
├── accounts/           # Auth: register, login, profile, change/reset password
│   ├── models.py       # CustomUser (email-based login)
│   ├── views.py        # All auth views + CBVs for password reset
│   ├── forms.py        # Custom forms for all auth operations
│   └── urls.py
├── wallet/             # Wallet system
│   ├── models.py       # Wallet + Transaction models + SIGNALS
│   ├── views.py        # Wallet, deposit, transaction history
│   ├── forms.py        # Deposit form
│   └── urls.py
├── data_bundles/       # Data bundle purchasing
│   ├── models.py       # DataNetwork, DataPackage, DataPurchase
│   ├── views.py        # Buy data, purchase history, AJAX package endpoint
│   ├── forms.py        # Buy data form
│   ├── services.py     # 🔌 DataMart API service layer
│   └── management/commands/seed_data.py
├── templates/          # All HTML templates (Bootstrap 5)
│   ├── base.html
│   ├── dashboard.html
│   ├── accounts/
│   ├── wallet/
│   └── data_bundles/
└── static/css/style.css
```

---

## Quick Start

### 1. Install dependencies
```bash
pip install django djangorestframework djangorestframework-simplejwt \
            pillow requests django-crispy-forms crispy-bootstrap5
```

### 2. Configure environment
```bash
# .env (or export these):
export DATAMART_API_TOKEN="your-datamart-api-token"
export EMAIL_HOST_USER="your@gmail.com"
export EMAIL_HOST_PASSWORD="your-app-password"
```

### 3. Run migrations & seed data
```bash
python manage.py migrate
python manage.py seed_data   # Creates sample networks & packages
```

### 4. Create superuser & run
```bash
python manage.py createsuperuser
python manage.py runserver
```

Visit: http://127.0.0.1:8000

---

## DataMart API Integration

Edit `settings.py`:
```python
DATAMART_API_BASE_URL = 'https://datamart.shop/api'
DATAMART_API_TOKEN = 'your-api-token'   # Get from datamart.shop reseller portal
```

The service layer in `data_bundles/services.py` wraps all API calls:
```python
from data_bundles.services import DataMartAPIService

# Get available packages
result = DataMartAPIService.get_data_packages(network='mtn')

# Buy data
result = DataMartAPIService.buy_data(
    phone_number='0244000000',
    package_code='MTN_5GB_NE',
    network='mtn'
)
```

---

## How Wallet Signals Work

When a new user registers, Django's `post_save` signal **automatically creates their wallet**:

```python
# wallet/models.py
@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_user_wallet(sender, instance, created, **kwargs):
    if created:
        Wallet.objects.create(user=instance)
```

No manual wallet creation needed — it happens transparently.

---

## Admin Credentials (dev only)
- URL: http://127.0.0.1:8000/admin/
- Email: `admin@datamart.com`
- Password: `admin1234`

---

## Payment Gateway Integration

For real deposits, integrate one of these in `wallet/views.py → deposit_view()`:
- **Paystack** — `pip install paystackapi`
- **Hubtel** — Hubtel Ghana SDK
- **MTN MoMo API** — `https://momodeveloper.mtn.com`

---

## Default URL Routes

| URL | View |
|-----|------|
| `/` | Dashboard |
| `/accounts/register/` | Register |
| `/accounts/login/` | Login |
| `/accounts/logout/` | Logout |
| `/accounts/profile/` | Profile |
| `/accounts/change-password/` | Change Password |
| `/accounts/password-reset/` | Forgot Password |
| `/wallet/` | Wallet & Deposit |
| `/wallet/transactions/` | Transaction History |
| `/data/buy/` | Buy Data Bundle |
| `/data/history/` | Purchase History |
| `/admin/` | Django Admin |
