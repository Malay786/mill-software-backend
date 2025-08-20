from django.core.management.base import BaseCommand
from django.utils import timezone
from decimal import Decimal
from datetime import datetime, timedelta
import random

from apps.weight_bridge.models import WeightBridgeEntry
from apps.suppliers.models import Supplier


class Command(BaseCommand):
    help = 'Create sample weight bridge entries for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=10,
            help='Number of sample entries to create'
        )

    def handle(self, *args, **options):
        count = options['count']
        
        # Get all suppliers
        suppliers = list(Supplier.objects.all())
        
        if not suppliers:
            self.stdout.write(
                self.style.ERROR('No suppliers found. Please create suppliers first.')
            )
            return
        
        # Sample vehicle numbers
        vehicle_numbers = [
            'MH12AB1234', 'UP14CD5678', 'RJ09EF9012', 'GJ05GH3456',
            'KA03IJ7890', 'TN07KL2345', 'AP28MN6789', 'TS08OP1234',
            'DL01QR5678', 'HR26ST9012', 'PB03UV3456', 'CH01WX7890'
        ]
        
        # Sample PO numbers
        po_numbers = [
            'PO-2024-0001', 'PO-2024-0002', 'PO-2024-0003', 'PO-2024-0004',
            'PO-2024-0005', 'PO-2024-0006', 'PO-2024-0007', 'PO-2024-0008',
            None, None  # Some entries without PO
        ]
        
        # Sample bill numbers
        bill_numbers = [
            'BILL-001', 'BILL-002', 'BILL-003', 'BILL-004',
            'BILL-005', 'BILL-006', 'BILL-007', 'BILL-008',
            None, None  # Some entries without bill
        ]
        
        created_entries = []
        
        for i in range(count):
            # Random vehicle number
            vehicle_no = random.choice(vehicle_numbers)
            
            # Random supplier
            supplier = random.choice(suppliers)
            
            # Random weights (realistic values for agricultural commodities)
            gross_weight = Decimal(str(random.randint(3000, 8000)))  # 3-8 tons
            
            # Some entries should have truckout=True (already processed)
            is_truckout = random.choice([True, False, False])  # 1/3 chance of being truckout
            
            if is_truckout:
                tare_weight = Decimal(str(random.randint(1500, 2500)))  # 1.5-2.5 tons
                net_weight = gross_weight - tare_weight
            else:
                tare_weight = Decimal('0.00')
                net_weight = Decimal('0.00')
            
            # Bill weight (always add realistic bill weight)
            if is_truckout:
                # For completed entries, bill weight is close to net weight
                bill_weight = net_weight + Decimal(str(random.randint(-50, 50)))  # Small variation
                if bill_weight < 0:
                    bill_weight = net_weight
            else:
                # For active entries, bill weight is estimated based on gross weight
                # Assuming average tare weight of 2000kg for estimation
                estimated_net = gross_weight - Decimal('2000')
                bill_weight = estimated_net + Decimal(str(random.randint(-100, 100)))  # Some variation
                if bill_weight < 1000:  # Minimum realistic bill weight
                    bill_weight = Decimal('1000')
            
            # Random entry time (within last 7 days)
            days_ago = random.randint(0, 7)
            hours_ago = random.randint(0, 23)
            minutes_ago = random.randint(0, 59)
            entry_time = timezone.now() - timedelta(days=days_ago, hours=hours_ago, minutes=minutes_ago)
            
            # Random quantities and amounts (manually set, not calculated)
            bag_quantity = random.randint(50, 200)
            rate = Decimal(str(random.randint(2000, 4000)))  # Rs. 2000-4000 per quintal
            # Manually set total amount (realistic range for agricultural commodities)
            total_amt = Decimal(str(random.randint(80000, 300000)))  # Rs. 80,000 to 3,00,000
            
            # Random PO and bill numbers
            po_no = random.choice(po_numbers)
            bill_no = random.choice(bill_numbers) if is_truckout else None
            
            try:
                entry = WeightBridgeEntry.objects.create(
                    vehicle_no=vehicle_no,
                    gross_weight=gross_weight,
                    tare_weight=tare_weight,
                    net_weight=net_weight,
                    bill_weight=bill_weight,
                    supplier=supplier,
                    entry_time=entry_time,
                    total_amt=total_amt,
                    bag_quantity=bag_quantity,
                    rate=rate,
                    po_no=po_no,
                    bill_no=bill_no,
                    truckout=is_truckout,
                    qa_status=random.choice([False, False, True])
                )
                
                created_entries.append(entry)
                
                status = "✅ Truckout" if is_truckout else "🚛 Active"
                self.stdout.write(
                    f"Created entry {i+1}: {vehicle_no} - {supplier.name} - {status}"
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error creating entry {i+1}: {str(e)}')
                )
        
        # Summary
        active_count = sum(1 for entry in created_entries if not entry.truckout)
        truckout_count = sum(1 for entry in created_entries if entry.truckout)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSample data creation completed!\n'
                f'Total entries created: {len(created_entries)}\n'
                f'Active entries (truckout=False): {active_count}\n'
                f'Completed entries (truckout=True): {truckout_count}\n'
            )
        )
        
        # Show some example entries
        self.stdout.write('\n📋 Sample of created entries:')
        for entry in created_entries[:5]:
            status = "OUT" if entry.truckout else "IN"
            self.stdout.write(
                f"  • {entry.vehicle_no} | {entry.supplier.name} | "
                f"Gross: {entry.gross_weight}kg | Status: {status}"
            )
