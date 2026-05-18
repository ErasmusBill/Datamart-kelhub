from django.db import models
from django.conf import settings
import uuid


class DataNetwork(models.Model):
    """
    Represents mobile networks (MTN, Telecel, etc.) and stores their branding.
    """
    name = models.CharField(max_length=50)  # e.g. MTN, AirtelTigo, Telecel
    code = models.CharField(max_length=20)  # API code used for DataMart
    logo = models.ImageField(upload_to='networks/', blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class DataPackage(models.Model):
    """
    Specific data bundles. Set 'capacity' to '5GB' or '500mb' in Admin to
    control how it displays.
    """
    network = models.ForeignKey(DataNetwork, on_delete=models.CASCADE, related_name='packages')
    name = models.CharField(max_length=100)  # e.g. "5GB Non-Expiry"
    capacity = models.CharField(max_length=20)  # e.g. "5GB"
    price = models.DecimalField(max_digits=8, decimal_places=2)
    package_code = models.CharField(max_length=50)  # DataMart API package code
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.network.name} - {self.name} (GH₵{self.price})"


class DataPurchase(models.Model):
    """
    Records every purchase. Uses ForeignKeys to DataNetwork to ensure
    logos appear in history logs.
    """
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('PROCESSING', 'Processing'),
        ('SUCCESS', 'Successful'),
        ('FAILED', 'Failed'),
    )

    PAYMENT_METHOD = (
        ('PAYSTACK', 'Paystack'),
        ('WALLET', 'Wallet'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='purchases',
        null=True,
        blank=True,
    )

    guest_email = models.EmailField(blank=True, default='')
    package = models.ForeignKey(DataPackage, on_delete=models.SET_NULL, null=True)

    # ForeignKey to DataNetwork allows us to call p.network_obj.logo.url in templates
    network_obj = models.ForeignKey(DataNetwork, on_delete=models.SET_NULL, null=True)

    order_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    phone_number = models.CharField(max_length=15)

    # Historical fields: Stored as strings to keep records accurate if a package is deleted
    network_name = models.CharField(max_length=50)
    capacity = models.CharField(max_length=20)  # Captured from package.capacity (e.g., "5GB")

    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHOD, default='PAYSTACK')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')

    # References for tracking
    paystack_reference = models.CharField(max_length=100, blank=True, db_index=True)
    api_reference = models.CharField(max_length=100, blank=True, null=True)  # DataMart Reference
    api_response = models.JSONField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        who = self.user.email if self.user else (self.guest_email or 'guest')
        return f"{who} - {self.network_name} {self.capacity} to {self.phone_number}"