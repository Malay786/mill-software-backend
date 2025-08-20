from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date
import os
from apps.suppliers.models import Supplier
from apps.products.models import Product
from apps.users.models import User
from apps.purchase_orders.models import PurchaseOrder, OrderItem
from apps.purchase_orders.invoice_service import PurchaseOrderInvoiceGenerator


class Command(BaseCommand):
    help = 'Test purchase order invoice download functionality'
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting invoice download test...'))
        
        try:
            # Create test supplier if not exists
            supplier, created = Supplier.objects.get_or_create(
                license_no='TEST123456',
                defaults={
                    'name': "Test Supplier Pvt Ltd",
                    'gst_no': 'GST123456789',
                    'mandi_samiti_name': 'Test Mandi Samiti',
                    'address': '123 Test Street, Test City, Test State',
                    'phone': '+919876543210'
                }
            )
            
            if created:
                self.stdout.write(f'Created test supplier: {supplier.name}')
            else:
                self.stdout.write(f'Using existing supplier: {supplier.name}')
            
            # Create test product if not exists
            product, created = Product.objects.get_or_create(
                name="Test Wheat",
                defaults={
                    'hsn_code': '1001.90'
                }
            )
            
            if created:
                self.stdout.write(f'Created test product: {product.name}')
            else:
                self.stdout.write(f'Using existing product: {product.name}')
            
            # Get or create test user
            try:
                user = User.objects.first()
                if not user:
                    user = User.objects.create_user(
                        email='test@example.com',
                        name='Test User',
                        password='testpass123',
                        role=User.UserRole.ADMIN
                    )
                    self.stdout.write(f'Created test user: {user.name}')
                else:
                    self.stdout.write(f'Using existing user: {user.name}')
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'Error creating user: {e}'))
                return
            
            # Create test purchase order
            po_number = PurchaseOrder.generate_po_number()
            purchase_order = PurchaseOrder.objects.create(
                po_no=po_number,
                supplier=supplier,
                created_by=user,
                po_date=date(2025, 1, 20),
                delivery_date=date(2025, 1, 25),
                status="OPEN"
            )
            
            self.stdout.write(f'Created test purchase order: {purchase_order.po_no}')
            
            # Add order items
            order_item1 = OrderItem.objects.create(
                po=purchase_order,
                product=product,
                quantity=1000.00,
                rate=25.50
            )
            
            # Create another test product for variety
            product2, created = Product.objects.get_or_create(
                name="Test Rice",
                defaults={
                    'hsn_code': '1006.30'
                }
            )
            
            order_item2 = OrderItem.objects.create(
                po=purchase_order,
                product=product2,
                quantity=500.00,
                rate=35.75
            )
            
            self.stdout.write(f'Added order items: {order_item1.product.name} and {order_item2.product.name}')
            
            # Recalculate PO totals manually
            from django.db.models import Sum
            totals = purchase_order.order_items.aggregate(
                total_quantity=Sum('quantity'),
                total_amount=Sum('total_value')
            )
            purchase_order.total_quantity = totals['total_quantity'] or 0
            purchase_order.total_amount = totals['total_amount'] or 0
            purchase_order.save()
            
            self.stdout.write(f'PO Total Amount: ₹{purchase_order.total_amount:,.2f}')
            self.stdout.write(f'PO Total Quantity: {purchase_order.total_quantity:,.2f} units')
            
            # Test PDF generation
            self.stdout.write('Testing PDF generation...')
            
            invoice_generator = PurchaseOrderInvoiceGenerator()
            
            # Generate PDF
            response = invoice_generator.generate_invoice_pdf(purchase_order)
            
            # Save PDF to file for inspection
            output_dir = 'test_invoices'
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            filename = f'{output_dir}/PO_{purchase_order.po_no}_Invoice.pdf'
            
            with open(filename, 'wb') as f:
                f.write(response.content)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ Invoice generated successfully!\n'
                    f'📄 PDF saved to: {filename}\n'
                    f'📊 File size: {len(response.content)} bytes\n'
                    f'🔗 API Endpoint: GET /api/v1/purchase-orders/{purchase_order.po_id}/download-invoice/'
                )
            )
            
            # Test API endpoint simulation
            self.stdout.write('\n' + '='*60)
            self.stdout.write('API ENDPOINT TEST SIMULATION')
            self.stdout.write('='*60)
            self.stdout.write(f'Endpoint: GET /api/v1/purchase-orders/{purchase_order.po_id}/download-invoice/')
            self.stdout.write(f'Headers: Authorization: Bearer <access_token>')
            self.stdout.write(f'Response: PDF file download with filename: PO_{purchase_order.po_no}_Invoice.pdf')
            self.stdout.write(f'Content-Type: application/pdf')
            self.stdout.write(f'Content-Disposition: attachment; filename="PO_{purchase_order.po_no}_Invoice.pdf"')
            
            # Show PO details for reference
            self.stdout.write('\n' + '='*60)
            self.stdout.write('PURCHASE ORDER DETAILS')
            self.stdout.write('='*60)
            self.stdout.write(f'PO ID: {purchase_order.po_id}')
            self.stdout.write(f'PO Number: {purchase_order.po_no}')
            self.stdout.write(f'Supplier: {purchase_order.supplier.name}')
            self.stdout.write(f'PO Date: {purchase_order.po_date}')
            self.stdout.write(f'Delivery Date: {purchase_order.delivery_date}')
            self.stdout.write(f'Status: {purchase_order.status}')
            self.stdout.write(f'Total Amount: ₹{purchase_order.total_amount:,.2f}')
            self.stdout.write(f'Total Quantity: {purchase_order.total_quantity:,.2f} units')
            self.stdout.write(f'Items Count: {purchase_order.order_items.count()}')
            
            # Show order items
            self.stdout.write('\nOrder Items:')
            for item in purchase_order.order_items.all():
                self.stdout.write(f'  - {item.product.name}: {item.quantity:,.2f} units @ ₹{item.rate:,.2f} = ₹{item.total_value:,.2f}')
            
            self.stdout.write('\n' + '='*60)
            self.stdout.write(self.style.SUCCESS('✅ Invoice download test completed successfully!'))
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error during invoice test: {str(e)}')
            )
            import traceback
            self.stdout.write(traceback.format_exc())
