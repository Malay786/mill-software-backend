#!/usr/bin/env python
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.weight_bridge.models import WeightBridgeEntry, WeightBridgeDeduction
from apps.purchase_orders.models import PurchaseOrder, OrderItem

def flush_specific_data():
    print("Before deletion:")
    print(f"WeightBridgeEntry count: {WeightBridgeEntry.objects.count()}")
    print(f"WeightBridgeDeduction count: {WeightBridgeDeduction.objects.count()}")
    print(f"PurchaseOrder count: {PurchaseOrder.objects.count()}")
    print(f"OrderItem count: {OrderItem.objects.count()}")
    
    # Delete in correct order to avoid foreign key constraints
    print("\nDeleting data...")
    WeightBridgeDeduction.objects.all().delete()
    WeightBridgeEntry.objects.all().delete()
    OrderItem.objects.all().delete()
    PurchaseOrder.objects.all().delete()
    
    print("\nAfter deletion:")
    print(f"WeightBridgeEntry count: {WeightBridgeEntry.objects.count()}")
    print(f"WeightBridgeDeduction count: {WeightBridgeDeduction.objects.count()}")
    print(f"PurchaseOrder count: {PurchaseOrder.objects.count()}")
    print(f"OrderItem count: {OrderItem.objects.count()}")
    
    print("\nData flushed successfully!")

if __name__ == "__main__":
    flush_specific_data()
