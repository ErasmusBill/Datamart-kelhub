from django.contrib import admin
from django.utils.html import format_html
from .models import DataNetwork, DataPackage, DataPurchase


@admin.register(DataNetwork)
class DataNetworkAdmin(admin.ModelAdmin):
    # Added a logo preview to help you troubleshoot missing images
    list_display = ('display_logo', 'name', 'code', 'is_active')
    list_editable = ('is_active',)

    def display_logo(self, obj):
        if obj.logo:
            return format_html('<img src="{}" style="width: 30px; height: 30px; object-fit: contain;" />', obj.logo.url)
        return "No Logo"

    display_logo.short_description = 'Logo'


@admin.register(DataPackage)
class DataPackageAdmin(admin.ModelAdmin):
    # 'capacity' here controls what shows on the dashboard (e.g., "5GB")
    list_display = ('network', 'name', 'capacity', 'price', 'package_code', 'is_active')
    list_filter = ('network', 'is_active')
    list_editable = ('price', 'is_active')
    search_fields = ('name', 'package_code', 'capacity')


@admin.register(DataPurchase)
class DataPurchaseAdmin(admin.ModelAdmin):
    # Updated to use the new field names: network_name and network_obj
    list_display = ('created_at', 'get_user', 'network_name', 'capacity', 'phone_number', 'amount', 'status')
    list_filter = ('status', 'network_name', 'payment_method', 'created_at')
    search_fields = ('user__email', 'guest_email', 'phone_number', 'paystack_reference', 'api_reference')

    # These fields should not be edited manually to maintain audit integrity
    readonly_fields = (
        'order_id',
        'paystack_reference',
        'api_reference',
        'api_response',
        'created_at',
        'network_name',
        'capacity'
    )

    def get_user(self, obj):
        return obj.user.email if obj.user else f"Guest: {obj.guest_email}"

    get_user.short_description = 'Customer'

    # Color-coded status for better visibility in the admin panel
    def status_tag(self, obj):
        colors = {
            'SUCCESS': '#059669',  # Emerald
            'PROCESSING': '#d97706',  # Amber
            'PENDING': '#4b5563',  # Gray
            'FAILED': '#dc2626',  # Red
        }
        return format_html(
            '<span style="color: white; background-color: {}; padding: 3px 10px; border-radius: 10px; font-weight: bold; font-size: 10px;">{}</span>',
            colors.get(obj.status, '#000'),
            obj.status
        )

    status_tag.short_description = 'Status'