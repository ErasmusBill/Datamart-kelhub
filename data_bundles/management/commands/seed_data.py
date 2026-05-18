from django.core.management.base import BaseCommand
from data_bundles.models import DataNetwork, DataPackage


class Command(BaseCommand):
    help = 'Seed database with sample networks and data packages'

    def handle(self, *args, **kwargs):
        mtn, _ = DataNetwork.objects.get_or_create(name='MTN', defaults={'code': 'mtn'})
        at, _ = DataNetwork.objects.get_or_create(name='AirtelTigo', defaults={'code': 'airteltigo'})
        tel, _ = DataNetwork.objects.get_or_create(name='Telecel', defaults={'code': 'telecel'})

        packages = [
            {'network': mtn, 'name': 'MTN 1GB Daily', 'volume': '1GB', 'price': 3.50, 'validity': '1 Day', 'package_code': 'MTN_1GB_DAY'},
            {'network': mtn, 'name': 'MTN 2GB Non-Expiry', 'volume': '2GB', 'price': 7.00, 'validity': 'Non-Expiry', 'package_code': 'MTN_2GB_NE'},
            {'network': mtn, 'name': 'MTN 5GB Non-Expiry', 'volume': '5GB', 'price': 15.00, 'validity': 'Non-Expiry', 'package_code': 'MTN_5GB_NE'},
            {'network': mtn, 'name': 'MTN 10GB Monthly', 'volume': '10GB', 'price': 28.00, 'validity': '30 Days', 'package_code': 'MTN_10GB_M'},
            {'network': mtn, 'name': 'MTN 20GB Monthly', 'volume': '20GB', 'price': 50.00, 'validity': '30 Days', 'package_code': 'MTN_20GB_M'},
            {'network': at, 'name': 'AT 1GB Daily', 'volume': '1GB', 'price': 3.00, 'validity': '1 Day', 'package_code': 'AT_1GB_DAY'},
            {'network': at, 'name': 'AT 3GB Weekly', 'volume': '3GB', 'price': 9.00, 'validity': '7 Days', 'package_code': 'AT_3GB_WEEK'},
            {'network': at, 'name': 'AT 5GB Monthly', 'volume': '5GB', 'price': 20.00, 'validity': '30 Days', 'package_code': 'AT_5GB_M'},
            {'network': at, 'name': 'AT 15GB Monthly', 'volume': '15GB', 'price': 45.00, 'validity': '30 Days', 'package_code': 'AT_15GB_M'},
            {'network': tel, 'name': 'Telecel 500MB Daily', 'volume': '500MB', 'price': 2.00, 'validity': '1 Day', 'package_code': 'TEL_500MB_DAY'},
            {'network': tel, 'name': 'Telecel 2GB Weekly', 'volume': '2GB', 'price': 8.00, 'validity': '7 Days', 'package_code': 'TEL_2GB_WEEK'},
            {'network': tel, 'name': 'Telecel 10GB Monthly', 'volume': '10GB', 'price': 30.00, 'validity': '30 Days', 'package_code': 'TEL_10GB_M'},
        ]

        for p in packages:
            obj, created = DataPackage.objects.get_or_create(package_code=p['package_code'], defaults=p)
            status = 'Created' if created else 'Exists'
            self.stdout.write(f'{status}: {obj}')

        self.stdout.write(self.style.SUCCESS('\n✅ Seed data complete!'))
