from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date
import os
from rest_framework.test import APIClient
from django.conf import settings

from apps.users.models import User
from apps.suppliers.models import Supplier
from apps.products.models import Product
from apps.purchase_orders.models import PurchaseOrder, OrderItem


class Command(BaseCommand):
    help = 'Test the /api/v1/purchase-orders/download-invoice/{po_no}/ endpoint and save the PDF'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting download-invoice by po_no endpoint test...'))

        # Allow test host
        if 'testserver' not in settings.ALLOWED_HOSTS:
            settings.ALLOWED_HOSTS.append('testserver')
        if 'localhost' not in settings.ALLOWED_HOSTS:
            settings.ALLOWED_HOSTS.append('localhost')

        # Ensure user
        user, created = User.objects.get_or_create(
            email='test@example.com',
            defaults={'name': 'Test User'}
        )
        user.is_active = True
        user.set_password('testpass123')
        user.save()
        self.stdout.write(f"Using user: {user.email}")

        # Ensure at least one PO exists with items
        po = PurchaseOrder.objects.order_by('-created_at').first()
        if not po or not po.order_items.exists():
            supplier, _ = Supplier.objects.get_or_create(
                license_no='TEST123456',
                defaults={
                    'name': 'Test Supplier Pvt Ltd',
                    'gst_no': 'GST123456789',
                    'mandi_samiti_name': 'Test Mandi Samiti',
                    'address': '123 Test Street',
                    'phone': '+919876543210'
                }
            )
            product, _ = Product.objects.get_or_create(
                name='Test Wheat',
                defaults={'hsn_code': '1001.90'}
            )
            product2, _ = Product.objects.get_or_create(
                name='Test Rice',
                defaults={'hsn_code': '1006.30'}
            )
            if not po:
                po = PurchaseOrder.objects.create(
                    po_no=PurchaseOrder.generate_po_number(),
                    supplier=supplier,
                    created_by=user,
                    po_date=date(2025, 1, 20),
                    delivery_date=None,
                    status='OPEN'
                )
            OrderItem.objects.get_or_create(po=po, product=product, defaults={'quantity': 1000.00, 'rate': 25.50, 'total_value': 1000.00 * 25.50})
            OrderItem.objects.get_or_create(po=po, product=product2, defaults={'quantity': 500.00, 'rate': 35.75, 'total_value': 500.00 * 35.75})

            # Recalc totals
            from django.db.models import Sum
            totals = po.order_items.aggregate(total_quantity=Sum('quantity'), total_amount=Sum('total_value'))
            po.total_quantity = totals['total_quantity'] or 0
            po.total_amount = totals['total_amount'] or 0
            po.save()

        self.stdout.write(f"Testing with PO: {po.po_no}")

        # Login and get token
        client = APIClient()
        login_resp = client.post('/api/v1/users/auth/login/', {'email': 'test@example.com', 'password': 'testpass123'}, format='json')
        try:
            login_data = login_resp.json()
        except Exception:
            login_data = {}
        if login_resp.status_code != 200 or 'access' not in login_data:
            preview = str(login_resp.content[:200]) if hasattr(login_resp, 'content') else ''
            self.stdout.write(self.style.ERROR(f"Login failed: {login_resp.status_code} {login_data or preview}"))
            return
        access = login_data['access']
        client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        # Call download by po_no endpoint
        url = f'/api/v1/purchase-orders/download-invoice/{po.po_no}/'
        resp = client.get(url)
        content_type = resp.get('Content-Type', '')
        if resp.status_code != 200 or 'application/pdf' not in content_type:
            preview = str(resp.content[:200]) if hasattr(resp, 'content') else ''
            self.stdout.write(self.style.ERROR(f"Endpoint failed: {resp.status_code} CT={content_type} {preview}"))
            return

        # Save PDF
        output_dir = 'test_invoices'
        os.makedirs(output_dir, exist_ok=True)
        out_path = os.path.join(output_dir, f'PO_{po.po_no}_Invoice_by_po_no.pdf')
        with open(out_path, 'wb') as f:
            f.write(resp.content)

        self.stdout.write(self.style.SUCCESS('✅ Download by po_no endpoint test succeeded'))
        self.stdout.write(f'📄 Saved to: {out_path}')
        self.stdout.write(f'🔗 URL tested: {url}')
