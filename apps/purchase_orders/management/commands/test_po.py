from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date
import json

from apps.suppliers.models import Supplier
from apps.products.models import Product
from apps.users.models import User
from apps.purchase_orders.models import PurchaseOrder, OrderItem
from apps.purchase_orders.serializers import PurchaseOrderSummarySerializer, PurchaseOrderSerializer


class Command(BaseCommand):
    help = 'Test purchase order creation and response formats'

    def handle(self, *args, **options):
        self.stdout.write("🔍 Testing Purchase Order Endpoints")
        self.stdout.write("=" * 50)
        
        # Check if we have any existing data
        suppliers = Supplier.objects.all()
        products = Product.objects.all()
        users = User.objects.all()
        
        self.stdout.write(f"📊 Existing data:")
        self.stdout.write(f"   Suppliers: {suppliers.count()}")
        self.stdout.write(f"   Products: {products.count()}")
        self.stdout.write(f"   Users: {users.count()}")
        
        if suppliers.count() == 0:
            self.stdout.write("❌ No suppliers found. Creating a test supplier...")
            supplier = Supplier.objects.create(
                name="Test Supplier Ltd",
                license_no="TEST123456",
                gst_no="TEST123456789012",
                mandi_samiti_name="Test Mandi",
                address="123 Test Street",
                phone="+919876543210"
            )
            self.stdout.write(f"✅ Created supplier: {supplier.name}")
        else:
            supplier = suppliers.first()
            self.stdout.write(f"✅ Using existing supplier: {supplier.name}")
        
        if products.count() == 0:
            self.stdout.write("❌ No products found. Creating a test product...")
            product = Product.objects.create(
                name="Test Wheat",
                hsn_code="1001"
            )
            self.stdout.write(f"✅ Created product: {product.name}")
        else:
            product = products.first()
            self.stdout.write(f"✅ Using existing product: {product.name}")
        
        if users.count() == 0:
            self.stdout.write("❌ No users found. Please create a user first.")
            return
        else:
            user = users.first()
            self.stdout.write(f"✅ Using existing user: {user.name}")
        
        # Test PO number generation
        self.stdout.write("\n🔢 Testing PO number generation:")
        po_number = PurchaseOrder.generate_po_number()
        self.stdout.write(f"   Generated PO number: {po_number}")
        
        # Create a test purchase order
        self.stdout.write("\n📝 Creating test purchase order...")
        po = PurchaseOrder.objects.create(
            po_no=po_number,
            supplier=supplier,
            created_by=user,
            po_date=date(2025, 1, 20),
            delivery_date=date(2025, 1, 25),
            status="OPEN"
        )
        
        # Create order items
        item1 = OrderItem.objects.create(
            po=po,
            product=product,
            quantity=100.00,
            rate=50.75
        )
        
        self.stdout.write(f"✅ Created PO: {po.po_no}")
        self.stdout.write(f"   Supplier: {po.supplier.name}")
        self.stdout.write(f"   Total Quantity: {po.total_quantity}")
        self.stdout.write(f"   Total Amount: {po.total_amount}")
        self.stdout.write(f"   Items: {po.order_items.count()}")
        
        # Test the actual response format
        self.stdout.write("\n📋 Testing response formats:")
        
        # Test list response (summary serializer)
        self.stdout.write("\n1. List Response (Summary):")
        summary_serializer = PurchaseOrderSummarySerializer(po)
        summary_data = summary_serializer.data
        self.stdout.write(json.dumps(summary_data, indent=2))
        
        # Test detail response (full serializer)
        self.stdout.write("\n2. Detail Response (Full):")
        detail_serializer = PurchaseOrderSerializer(po)
        detail_data = detail_serializer.data
        self.stdout.write(json.dumps(detail_data, indent=2))
        
        self.stdout.write("\n✅ Test completed successfully!")
        self.stdout.write(f"📋 PO Number: {po.po_no}")
        self.stdout.write(f"🆔 PO ID: {po.po_id}")
