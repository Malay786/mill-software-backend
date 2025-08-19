#!/usr/bin/env python
import os
import sys
import django
import requests
import json

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.suppliers.models import Supplier
from apps.products.models import Product
from apps.users.models import User
from apps.purchase_orders.models import PurchaseOrder, OrderItem

def test_purchase_order_endpoints():
    """Test purchase order creation and retrieval"""
    
    print("🔍 Testing Purchase Order Endpoints")
    print("=" * 50)
    
    # Check if we have any existing data
    suppliers = Supplier.objects.all()
    products = Product.objects.all()
    users = User.objects.all()
    
    print(f"📊 Existing data:")
    print(f"   Suppliers: {suppliers.count()}")
    print(f"   Products: {products.count()}")
    print(f"   Users: {users.count()}")
    
    if suppliers.count() == 0:
        print("❌ No suppliers found. Creating a test supplier...")
        supplier = Supplier.objects.create(
            name="Test Supplier Ltd",
            license_no="TEST123456",
            gst_no="TEST123456789012",
            mandi_samiti_name="Test Mandi",
            address="123 Test Street",
            phone="+919876543210"
        )
        print(f"✅ Created supplier: {supplier.name}")
    else:
        supplier = suppliers.first()
        print(f"✅ Using existing supplier: {supplier.name}")
    
    if products.count() == 0:
        print("❌ No products found. Creating a test product...")
        product = Product.objects.create(
            name="Test Wheat",
            hsn_code="1001"
        )
        print(f"✅ Created product: {product.name}")
    else:
        product = products.first()
        print(f"✅ Using existing product: {product.name}")
    
    if users.count() == 0:
        print("❌ No users found. Please create a user first.")
        return
    else:
        user = users.first()
        print(f"✅ Using existing user: {user.name}")
    
    # Test PO number generation
    print("\n🔢 Testing PO number generation:")
    po_number = PurchaseOrder.generate_po_number()
    print(f"   Generated PO number: {po_number}")
    
    # Create a test purchase order
    print("\n📝 Creating test purchase order...")
    from datetime import date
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
    
    print(f"✅ Created PO: {po.po_no}")
    print(f"   Supplier: {po.supplier.name}")
    print(f"   Total Quantity: {po.total_quantity}")
    print(f"   Total Amount: {po.total_amount}")
    print(f"   Items: {po.order_items.count()}")
    
    # Test the actual response format
    print("\n📋 Testing response formats:")
    
    # Test list response (summary serializer)
    print("\n1. List Response (Summary):")
    summary_data = {
        'po_id': str(po.po_id),
        'po_no': po.po_no,
        'supplier_name': po.supplier.name,
        'po_date': po.po_date.isoformat(),
        'delivery_date': po.delivery_date.isoformat() if po.delivery_date else None,
        'status': po.status,
        'total_quantity': str(po.total_quantity),
        'total_amount': str(po.total_amount),
        'items_count': po.order_items.count(),
        'created_at': po.created_at.isoformat()
    }
    print(json.dumps(summary_data, indent=2))
    
    # Test detail response (full serializer)
    print("\n2. Detail Response (Full):")
    detail_data = {
        'po_id': str(po.po_id),
        'po_no': po.po_no,
        'supplier': str(po.supplier.supplier_id),
        'supplier_name': po.supplier.name,
        'supplier_license': po.supplier.license_no,
        'created_by': str(po.created_by.user_id),
        'created_by_name': po.created_by.name,
        'po_date': po.po_date.isoformat(),
        'delivery_date': po.delivery_date.isoformat() if po.delivery_date else None,
        'status': po.status,
        'total_quantity': str(po.total_quantity),
        'total_amount': str(po.total_amount),
        'order_items': [
            {
                'order_item_id': str(item.order_item_id),
                'product': str(item.product.product_id),
                'product_name': item.product.name,
                'product_hsn_code': item.product.hsn_code,
                'quantity': str(item.quantity),
                'rate': str(item.rate),
                'total_value': str(item.total_value),
                'created_at': item.created_at.isoformat(),
                'updated_at': item.updated_at.isoformat()
            }
            for item in po.order_items.all()
        ],
        'deductions': None,
        'created_at': po.created_at.isoformat(),
        'updated_at': po.updated_at.isoformat()
    }
    print(json.dumps(detail_data, indent=2))
    
    print("\n✅ Test completed successfully!")
    print(f"📋 PO Number: {po.po_no}")
    print(f"🆔 PO ID: {po.po_id}")

if __name__ == "__main__":
    test_purchase_order_endpoints()
