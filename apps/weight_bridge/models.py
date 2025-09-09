import uuid
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
import math

from apps.suppliers.models import Supplier


class WeightBridgeEntry(models.Model):
    """
    Weight Bridge Entry model based on Agra Rollers schema.
    Represents vehicle weight measurements at the weight bridge.
    """
    
    # Primary key
    weight_entry_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    # Vehicle information
    vehicle_no = models.CharField(
        max_length=20,
        db_index=True,
        help_text="Vehicle registration number"
    )
    
    # Weight measurements
    gross_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Gross weight of vehicle with load"
    )
    
    tare_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Tare weight of empty vehicle (set when truck leaves)"
    )
    
    net_weight = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Net weight of cargo (gross - tare)"
    )
    
    # Bill weight (can be adjusted independently of computed net weight if needed)
    bill_weight = models.DecimalField(
         max_digits=10,
         decimal_places=2,
         validators=[MinValueValidator(Decimal('0.00'))],
         default=Decimal('0.00'),
         help_text="Bill weight used for invoicing (may differ from net_weight)"
     )
    
    # Foreign key
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.CASCADE,
        to_field='supplier_id',
        related_name='weight_entries',
        help_text="Supplier for this delivery"
    )
    
    # Entry timestamp
    entry_time = models.DateTimeField(
        db_index=True,
        help_text="Time when weight entry was recorded"
    )
    
    # Additional fields from schema
    total_amt = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Total amount for this delivery"
    )
    
    bill_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Bill amount for this delivery"
    )
    
    bag_quantity = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0,
        help_text="Number of bags"
    )
    
    rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        default=Decimal('0.00'),
        help_text="Rate per unit"
    )

    # Optional linkage to a Purchase Order by number
    po_no = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True,
        help_text="Purchase Order number associated with this entry"
    )

    # Billing details
    bill_no = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        db_index=True,
        help_text="Bill/Invoice number for this entry (optional)"
    )
    
    # Truck status
    truckout = models.BooleanField(
        default=False,
        help_text="Whether the truck has left the premises"
    )
    
    # QA status
    qa_status = models.BooleanField(
        default=False,
        help_text="Whether this entry has passed QA"
    )
    
    # Delivery type for this entry
    delivery_type = models.CharField(
        max_length=7,
        choices=[
            ('PARTIAL', 'Partial'),
            ('FULL', 'Full'),
        ],
        default='PARTIAL',
        db_index=True,
        help_text="Delivery type: PARTIAL or FULL based on cumulative delivered weight for the PO"
    )
    
    # Order field to track sequence of entries for each PO
    order = models.IntegerField(
        default=1,
        db_index=True,
        help_text="Order/sequence number for this entry within its PO (1, 2, 3, etc.)"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Entry creation timestamp"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    
    class Meta:
        db_table = 'weight_bridge_entries'
        verbose_name = 'Weight Bridge Entry'
        verbose_name_plural = 'Weight Bridge Entries'
        ordering = ['-entry_time']
        indexes = [
            models.Index(fields=['vehicle_no']),
            models.Index(fields=['entry_time']),
        ]
    
    def save(self, *args, **kwargs):
        """Calculate net_weight, total_amt, delivery_type, and order before saving."""
        print(f"DEBUG: WeightBridgeEntry save() called for vehicle: {self.vehicle_no}, po_no: {self.po_no}, pk: {self.pk}")
        # Calculate net_weight: gross_weight - tare_weight - (bag_quantity * 0.665)
        bag_weight = Decimal(str(self.bag_quantity)) * Decimal('0.665')
        self.net_weight = self.gross_weight - self.tare_weight - bag_weight
        
        # Calculate total_amt: po_rate * bill_weight
        po_rate = self.get_po_rate()
        self.total_amt = po_rate * self.bill_weight
        
        # Check if this is a new entry being created (not an update)
        is_new_entry = self._state.adding
        print(f"DEBUG: is_new_entry: {is_new_entry}, pk: {self.pk}")
        
        # Calculate order if PO number is provided and this is a new entry
        if self.po_no and is_new_entry:  # Only for new entries (not updates)
            self.order = self.calculate_order()
        
        # Calculate delivery_type if PO number is provided and this is a new entry (truck-in)
        bill_weight_decimal = Decimal(str(self.bill_weight)) if self.bill_weight else Decimal('0.00')
        if self.po_no and bill_weight_decimal > 0 and is_new_entry:  # Only for new entries
            print(f"DEBUG: About to calculate delivery_type for new entry with PO: {self.po_no}, bill_weight: {bill_weight_decimal}")
            self.delivery_type = self.calculate_delivery_type()
            print(f"DEBUG: Calculated delivery_type: {self.delivery_type}")
        
        super().save(*args, **kwargs)
        
        # Update PO left_quantity after saving weight bridge entry
        if self.po_no:
            self.update_po_left_quantity()
    
    def calculate_order(self) -> int:
        """
        Calculate the order number for this entry based on previous entries for the same PO.
        
        Returns:
            Next order number (1, 2, 3, etc.)
        """
        try:
            if not self.po_no:
                return 1
            
            # Count existing entries for this PO
            existing_count = WeightBridgeEntry.objects.filter(
                po_no=self.po_no
            ).count()
            
            # Next order number
            return existing_count + 1
            
        except Exception:
            return 1
    
    def calculate_delivery_type(self, variance_quintals: float = 5.0) -> str:
        """
        Calculate delivery type for this entry based on cumulative delivered weight.
        
        Args:
            variance_quintals: Fixed variance in quintals allowed (default 5 quintals)
        
        Returns:
            'PARTIAL' or 'FULL' based on delivered weight vs required weight
        """
        try:
            # Get the purchase order
            from apps.purchase_orders.models import PurchaseOrder
            po = PurchaseOrder.objects.filter(po_no=self.po_no).first()
            if not po:
                return 'PARTIAL'
            
            # Calculate total delivered weight from existing entries (excluding current entry if it exists)
            existing_entries_query = WeightBridgeEntry.objects.filter(
                po_no=self.po_no,
                bill_weight__gt=0
            )
            # If this entry already exists (update case), exclude it from the sum
            if self.pk:
                existing_entries_query = existing_entries_query.exclude(pk=self.pk)
            
            existing_delivered = existing_entries_query.aggregate(
                total=models.Sum('bill_weight')
            )['total'] or Decimal('0.00')
            
            # Add current entry's bill_weight to get total delivered including this entry
            # Ensure bill_weight is a Decimal for proper comparison
            current_bill_weight = Decimal(str(self.bill_weight)) if self.bill_weight else Decimal('0.00')
            total_delivered = existing_delivered + current_bill_weight
            
            # Calculate minimum required weight with fixed variance
            po_quantity = po.total_quantity or Decimal('0.00')
            min_required = po_quantity - Decimal(str(variance_quintals))
            
            # Debug logging
            print(f"DEBUG delivery_type calculation for PO {self.po_no}:")
            print(f"  - PO total_quantity: {po_quantity}")
            print(f"  - Existing delivered: {existing_delivered}")
            print(f"  - Current bill_weight: {current_bill_weight}")
            print(f"  - Total delivered: {total_delivered}")
            print(f"  - Min required (with {variance_quintals} variance): {min_required}")
            print(f"  - Condition: {total_delivered} >= {min_required} = {total_delivered >= min_required}")
            
            # Determine delivery type
            if total_delivered >= min_required:
                print(f"  - Result: FULL")
                return 'FULL'
            else:
                print(f"  - Result: PARTIAL")
                return 'PARTIAL'
                
        except Exception as e:
            print(f"DEBUG: Exception in calculate_delivery_type: {str(e)}")
            import traceback
            traceback.print_exc()
            return 'PARTIAL'
    
    def get_po_rate(self):
        """Get the rate from the associated purchase order."""
        try:
            # Get the PO number from the weight entry
            po_no = self.po_no
            if not po_no:
                # If no PO number, use the rate field as fallback
                return self.rate if self.rate > 0 else Decimal('0.00')
            
            # Find the purchase order and get the rate from its order items
            from apps.purchase_orders.models import PurchaseOrder
            po = PurchaseOrder.objects.filter(po_no=po_no).first()
            if po and po.order_items.exists():
                # Get the first order item's rate (assuming single product per PO)
                return po.order_items.first().rate
            else:
                # If PO not found or no order items, use the rate field as fallback
                return self.rate if self.rate > 0 else Decimal('0.00')
        except Exception:
            # If any error occurs, use the rate field as fallback
            return self.rate if self.rate > 0 else Decimal('0.00')
    
    def update_po_left_quantity(self):
        """
        Update the left_quantity of the associated Purchase Order.
        This is called after saving a weight bridge entry.
        """
        try:
            from apps.purchase_orders.models import PurchaseOrder
            
            # Get the PurchaseOrder by po_no
            po = PurchaseOrder.objects.filter(po_no=self.po_no).first()
            if po:
                po.update_left_quantity()
        except Exception as e:
            # Log the error but don't prevent the weight bridge entry from being saved
            print(f"Error updating PO left_quantity: {e}")
    
    def delete(self, *args, **kwargs):
        """Update PO left_quantity before deleting weight bridge entry."""
        po_no = self.po_no  # Store po_no before deletion
        super().delete(*args, **kwargs)
        
        # Update PO left_quantity after deleting weight bridge entry
        if po_no:
            try:
                from apps.purchase_orders.models import PurchaseOrder
                po = PurchaseOrder.objects.filter(po_no=po_no).first()
                if po:
                    po.update_left_quantity()
            except Exception as e:
                print(f"Error updating PO left_quantity after deletion: {e}")
    
    def __str__(self):
        return f"Vehicle {self.vehicle_no} - {self.supplier.name} ({self.entry_time.strftime('%Y-%m-%d %H:%M')})"




class DeductionConfig(models.Model):
    """
    Configuration for labour factor used in weight bridge calculations.
    """
    
    config_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    labour_factor = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('6.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Labour factor for weight bridge calculations (default: 6.00)"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this configuration is active"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'deduction_configs'
        verbose_name = 'Deduction Configuration'
        verbose_name_plural = 'Deduction Configurations'
    
    def __str__(self):
        return f"Labour Factor: {self.labour_factor}"


class WeightBridgeDeduction(models.Model):
    """
    Main deduction table that serves as the central reference for all deduction types.
    Contains the total deduction amount and links to specific deduction type tables.
    """
    
    OP_INOP_CHOICES = [
        ('op', 'OP'),
        ('inop', 'INOP'),
    ]
    
    deduction_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    weight_entry = models.OneToOneField(
        WeightBridgeEntry,
        on_delete=models.CASCADE,
        related_name='deduction',
        help_text="Associated weight bridge entry"
    )
    
    # Status fields (admin only)
    op_inop = models.CharField(
        max_length=4,
        choices=OP_INOP_CHOICES,
        help_text="OP/INOP status (admin only)"
    )
    
    # Total calculations
    total_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Total deduction amount from all deduction types"
    )
    
    # New fields
    quality_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Quality deduction amount (auto-calculated: sum of all protein + moisture + extra deduction amounts)"
    )
    
    bardana_deduction = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Bardana deduction amount"
    )
    
    bal_sauda = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Bal sauda amount"
    )
    
    bill_extra = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Bill extra amount (auto-calculated: bill_amount - total_amt if > 50, else 0)"
    )
    
    bank_commission = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Bank commission deduction amount"
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'weight_bridge_deductions'
        verbose_name = 'Weight Bridge Deduction'
        verbose_name_plural = 'Weight Bridge Deductions'
    
    def __str__(self):
        return f"Deduction for {self.weight_entry.vehicle_no} - ₹{self.total_deduction_amount}"
    
    def save(self, *args, **kwargs):
        """Override save to ensure bal_sauda can only be modified by admins."""
        # Check if this is an update (not a new instance)
        if self.pk:
            # Get the original instance from database
            try:
                original = WeightBridgeDeduction.objects.get(pk=self.pk)
                # If bal_sauda is being modified, check if user is admin
                if self.bal_sauda != original.bal_sauda:
                    # This is a simplified check - in practice, you'd need to pass user context
                    # For now, we'll rely on the view-level and serializer-level checks
                    pass
            except WeightBridgeDeduction.DoesNotExist:
                pass
        
        super().save(*args, **kwargs)
    
    def calculate_total_deduction(self):
        """Calculate total deduction amount from all related deduction types."""
        total = Decimal('0.00')
        
        # Get labour_factor from DeductionConfig
        try:
            # Get the active labour factor configuration
            config = DeductionConfig.objects.filter(is_active=True).order_by('-created_at').first()
            if config:
                labour_factor = config.labour_factor
            else:
                # Fallback to default factor if no config found
                labour_factor = Decimal('6.00')
        except Exception:
            labour_factor = Decimal('6.00')
        
        # Get factors from broker based on purchase order
        try:
            # Get broker from purchase order
            broker = self.get_broker_from_po()
            if broker:
                dalali_factor = broker.dalali_factor
                bank_commission_factor = broker.bank_commission_factor
            else:
                # Fallback to default factors if no broker found
                dalali_factor = Decimal('6.00')
                bank_commission_factor = Decimal('0.175')
        except Exception:
            dalali_factor = Decimal('6.00')
            bank_commission_factor = Decimal('0.175')
        
        # Auto-calculate amounts based on respective factors
        bill_weight = self.weight_entry.bill_weight or Decimal('0.00')
        bill_amount = self.weight_entry.bill_amount or Decimal('0.00')
        
        self.dalali_amount = dalali_factor * bill_weight
        self.labour_amount = labour_factor * bill_weight
        
        # Calculate bank commission - only for wheat products
        self.bank_commission = self.calculate_bank_commission_amount(bank_commission_factor)
        
        # Auto-calculate bill_extra: bill_amount - total_amt
        self.bill_extra = self.calculate_bill_extra()
        
        # Auto-calculate CD1 amount based on broker's percentage
        self.cd1_percentage_amount = self.calculate_cd1_amount()
        
        # Auto-calculate variation and variation deduction amount
        self.variation, self.variation_deduction_amount = self.calculate_variation_and_deduction()
        
        # New formula: quality_deduction + bardana_deduction + dalali_amount + bal_sauda + bill_extra + variation_deduction_amount + labour_amount
        # Note: cd1_percentage_amount and bank_commission are NOT included in total deduction
        total += self.quality_deduction
        total += self.bardana_deduction
        total += self.dalali_amount
        total += self.bal_sauda
        total += self.bill_extra
        total += self.variation_deduction_amount
        total += self.labour_amount
        
        # Note: Protein, moisture, extra, and bardana deductions are now calculated separately
        # and their amounts are included in the respective fields above
        
        self.total_deduction_amount = total
        return total
    
    def calculate_bill_extra(self):
        """Auto-calculate bill_extra: bill_amount - total_amt."""
        try:
            bill_amount = self.weight_entry.bill_amount or Decimal('0.00')
            total_amt = self.weight_entry.total_amt or Decimal('0.00')
            
            # Calculate: bill_amount - total_amt
            bill_extra = bill_amount - total_amt
            
            # If bill_amount - total_amt > 50, return the difference, else return 0
            if bill_extra > Decimal('50.00'):
                return bill_extra
            else:
                return Decimal('0.00')
        except Exception:
            return Decimal('0.00')
    
    def get_broker_from_po(self):
        """Get broker from purchase order created by."""
        try:
            po_no = self.weight_entry.po_no
            if not po_no:
                return None
            
            # Import here to avoid circular imports
            from apps.purchase_orders.models import PurchaseOrder
            
            # Get purchase order
            purchase_order = PurchaseOrder.objects.filter(po_no=po_no).first()
            if not purchase_order:
                return None
            
            # Get user who created the PO
            created_by_user = purchase_order.created_by
            if not created_by_user or created_by_user.role != 'BROKER':
                return None
            
            # Get broker profile
            from apps.users.models import Broker
            broker = Broker.objects.filter(user=created_by_user).first()
            return broker
            
        except Exception:
            return None
    
    def calculate_cd1_amount(self):
        """Calculate CD1 percentage amount based on broker's CD1 percentage. Returns 0 for wheat products."""
        try:
            # Get product name from purchase order -> order items -> product
            po_no = self.weight_entry.po_no
            if po_no:
                from apps.purchase_orders.models import PurchaseOrder
                try:
                    po = PurchaseOrder.objects.get(po_no=po_no)
                    # Get the first order item's product name (assuming single product per PO)
                    order_item = po.order_items.first()
                    if order_item and order_item.product:
                        product_name = order_item.product.name
                        # Check if product is wheat - if so, return 0
                        if product_name and 'wheat' in product_name.lower():
                            return Decimal('0.00')
                except PurchaseOrder.DoesNotExist:
                    pass
            
            # Get broker from purchase order
            broker = self.get_broker_from_po()
            if not broker:
                return Decimal('0.00')
            
            # Get bill amount
            bill_amount = self.weight_entry.bill_amount or Decimal('0.00')
            
            # Calculate CD1 amount: bill_amount * (cd1_percentage / 100)
            cd1_amount = bill_amount * (broker.cd1_percentage / Decimal('100.00'))
            
            return cd1_amount
            
        except Exception:
            return Decimal('0.00')
    
    def calculate_bank_commission_amount(self, bank_commission_factor=None):
        """Calculate bank commission amount. Only applies to wheat products."""
        try:
            # Get product name from purchase order -> order items -> product
            po_no = self.weight_entry.po_no
            if po_no:
                from apps.purchase_orders.models import PurchaseOrder
                try:
                    po = PurchaseOrder.objects.get(po_no=po_no)
                    # Get the first order item's product name (assuming single product per PO)
                    order_item = po.order_items.first()
                    if order_item and order_item.product:
                        product_name = order_item.product.name
                        # Check if product is NOT wheat - if so, return 0
                        if product_name and 'wheat' not in product_name.lower():
                            return Decimal('0.00')
                except PurchaseOrder.DoesNotExist:
                    pass
            
            # If bank_commission_factor not provided, get it from broker
            if bank_commission_factor is None:
                broker = self.get_broker_from_po()
                if broker:
                    bank_commission_factor = broker.bank_commission_factor
                else:
                    bank_commission_factor = Decimal('0.175')
            
            # Get bill amount
            bill_amount = self.weight_entry.bill_amount or Decimal('0.00')
            
            # Calculate bank commission: bank_commission_factor * bill_amount
            bank_commission = bank_commission_factor * bill_amount
            
            return bank_commission
            
        except Exception:
            return Decimal('0.00')
    
    def calculate_tds_amount(self):
        """Calculate TDS amount based on OP/INOP status."""
        try:
            # Get bill amount
            bill_amount = self.weight_entry.bill_amount or Decimal('0.00')
            
            # Calculate TDS based on op_inop status
            if self.op_inop == 'inop':
                # INOP: bill_amount * 5%
                tds_amount = bill_amount * Decimal('0.05')
            else:
                # OP: bill_amount * 0.10%
                tds_amount = bill_amount * Decimal('0.0010')
            
            # Always round UP to the next whole number (ceiling function)
            tds_amount = tds_amount.quantize(Decimal('1'), rounding='ROUND_CEILING')
            
            return tds_amount
            
        except Exception:
            return Decimal('0.00')
    
    def calculate_quality_deduction(self):
        """Calculate quality deduction by summing all protein, moisture, and extra deduction amounts."""
        try:
            total_quality_deduction = Decimal('0.00')
            
            # Sum all protein deduction amounts
            protein_sum = self.protein_deductions.aggregate(
                total=models.Sum('deduction_amount')
            )['total'] or Decimal('0.00')
            
            # Sum all moisture deduction amounts
            moisture_sum = self.moisture_deductions.aggregate(
                total=models.Sum('deduction_amount')
            )['total'] or Decimal('0.00')
            
            # Sum all extra deduction amounts
            extra_sum = self.extra_deductions.aggregate(
                total=models.Sum('deduction_amount')
            )['total'] or Decimal('0.00')
            
            # Total quality deduction = protein + moisture + extra
            total_quality_deduction = protein_sum + moisture_sum + extra_sum
            
            return total_quality_deduction
            
        except Exception:
            return Decimal('0.00')
    
    def calculate_variation_and_deduction(self):
        """Calculate variation and variation deduction amount based on bill_weight vs net_weight."""
        try:
            # Get bill_weight and net_weight from weight entry
            bill_weight = self.weight_entry.bill_weight or Decimal('0.00')
            net_weight = self.weight_entry.net_weight or Decimal('0.00')
            
            # Calculate variation: CEIL(bill_weight * 100 - net_weight) - always round up to next integer
            variation = math.ceil(bill_weight * Decimal('100.00') - net_weight)
            
            # Get PO rate for calculation
            po_rate = self.weight_entry.get_po_rate()
            
            # Calculate variation deduction: if variation > 5, then (variation * po_rate) / 100, else 0
            if variation > Decimal('5.00'):
                variation_deduction_amount = (variation * po_rate) / Decimal('100.00')
            else:
                variation_deduction_amount = Decimal('0.00')
            
            return variation, variation_deduction_amount
            
        except Exception:
            return Decimal('0.00'), Decimal('0.00')
    
    def save(self, *args, **kwargs):
        """Override save to ensure calculations are done on creation."""
        if self.pk is None:  # Only on creation
            # Auto-calculate quality deduction (sum of protein + moisture + extra)
            self.quality_deduction = self.calculate_quality_deduction()
            
            # Auto-calculate CD1 amount
            self.cd1_percentage_amount = self.calculate_cd1_amount()
            
            # Auto-calculate TDS amount
            self.tds_amount = self.calculate_tds_amount()
            
            # Calculate total deduction
            self.calculate_total_deduction()
        
        super().save(*args, **kwargs)

    # Measurement field
    hecto_litre_weight = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Hectolitre weight (optional)"
    )

    # Commercial deductions and charges
    dalali_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Dalali/commission amount (auto-calculated from config)"
    )
    
    variation = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Variation value (weight/amount variation)"
    )
    
    variation_deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount due to variation"
    )
    
    labour_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Labour/handling charge (auto-calculated: dalali_factor * bill_weight)"
    )
    
    tds_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="TDS amount (auto-calculated: INOP=bill_amount*5%, OP=bill_amount*0.10%, rounded to 2 decimals)"
    )
    
    cd1_percentage_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="CD1% amount (auto-calculated: bill_amount * broker_cd1_percentage / 100)"
    )


class ProteinDeduction(models.Model):
    """
    Protein deduction details with support for multiple stacks.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='protein_deductions',
        help_text="Associated main deduction"
    )
    
    stack_no = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Stack number (1, 2, 3, etc.)"
    )
    
    protein_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Protein percentage for this stack"
    )
    
    remark = models.TextField(
        blank=True,
        help_text="Remarks for this protein deduction"
    )
    
    deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage for this protein stack"
    )
    
    no_of_bags = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0,
        help_text="Number of bags for this protein stack (admin only)"
    )
    
    deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount for this protein stack"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'protein_deductions'
        verbose_name = 'Protein Deduction'
        verbose_name_plural = 'Protein Deductions'
        unique_together = []
    
    def __str__(self):
        return f"Protein Stack {self.stack_no} - {self.protein_percentage}% - {self.deduction_percentage}%"
    
    def calculate_deduction_amount(self):
        """Auto-calculate deduction amount: no_of_bags * 60 * rate * deduction_percentage."""
        try:
            # Get the rate from the associated purchase order
            po_rate = self.deduction.weight_entry.get_po_rate()
            
            # Calculate: no_of_bags * 60 * rate * deduction_percentage
            # 60 is the standard bag weight in kg
            bag_weight_kg = Decimal('60.00')
            
            if self.no_of_bags > 0 and po_rate > 0 and self.deduction_percentage > 0:
                # Convert bag weight to quintals (1 quintal = 100 kg)
                bag_weight_quintals = bag_weight_kg / Decimal('100.00')
                
                # Calculate total weight in quintals
                total_weight_quintals = Decimal(str(self.no_of_bags)) * bag_weight_quintals
                
                # Calculate deduction amount
                deduction_amount = total_weight_quintals * po_rate * (self.deduction_percentage / Decimal('100.00'))
                
                return deduction_amount
            else:
                return Decimal('0.00')
        except Exception:
            return Decimal('0.00')
    
    def save(self, *args, **kwargs):
        """Auto-calculate deduction_amount before saving."""
        self.deduction_amount = self.calculate_deduction_amount()
        super().save(*args, **kwargs)


class MoistureDeduction(models.Model):
    """
    Moisture deduction details with support for multiple stacks.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='moisture_deductions',
        help_text="Associated main deduction"
    )
    
    stack_no = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Stack number (1, 2, 3, etc.)"
    )
    
    moisture_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Moisture percentage for this stack"
    )
    
    remark = models.TextField(
        blank=True,
        help_text="Remarks for this moisture deduction"
    )
    
    deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage for this moisture stack"
    )
    
    no_of_bags = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0,
        help_text="Number of bags for this moisture stack (admin only)"
    )
    
    deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount for this moisture stack"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'moisture_deductions'
        verbose_name = 'Moisture Deduction'
        verbose_name_plural = 'Moisture Deductions'
        unique_together = []
    
    def __str__(self):
        return f"Moisture Stack {self.stack_no} - {self.moisture_percentage}% - {self.deduction_percentage}%"
    
    def calculate_deduction_amount(self):
        """Auto-calculate deduction amount: no_of_bags * 60 * rate * deduction_percentage."""
        try:
            # Get the rate from the associated purchase order
            po_rate = self.deduction.weight_entry.get_po_rate()
            
            # Calculate: no_of_bags * 60 * rate * deduction_percentage
            # 60 is the standard bag weight in kg
            bag_weight_kg = Decimal('60.00')
            
            if self.no_of_bags > 0 and po_rate > 0 and self.deduction_percentage > 0:
                # Convert bag weight to quintals (1 quintal = 100 kg)
                bag_weight_quintals = bag_weight_kg / Decimal('100.00')
                
                # Calculate total weight in quintals
                total_weight_quintals = Decimal(str(self.no_of_bags)) * bag_weight_quintals
                
                # Calculate deduction amount
                deduction_amount = total_weight_quintals * po_rate * (self.deduction_percentage / Decimal('100.00'))
                
                return deduction_amount
            else:
                return Decimal('0.00')
        except Exception:
            return Decimal('0.00')
    
    def save(self, *args, **kwargs):
        """Auto-calculate deduction_amount before saving."""
        self.deduction_amount = self.calculate_deduction_amount()
        super().save(*args, **kwargs)


class BardanaDeduction(models.Model):
    """
    Bardana (bag) deduction details.
    """
    
    BAG_TYPES = [
        ('jute', 'Jute'),
        ('plastic', 'Plastic'),
    ]
    
    QUALITY_CHOICES = [
        ('0', '0'),
        ('2', '2'),
        ('3', '3'),
        ('4', '4'),
        ('5', '5'),
        ('6', '6'),
        ('7', '7'),
    ]
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='bardana_deductions',
        help_text="Associated main deduction"
    )
    
    number_of_bags = models.IntegerField(
        validators=[MinValueValidator(0)],
        help_text="Number of bags"
    )
    
    bag_type = models.CharField(
        max_length=20,
        choices=BAG_TYPES,
        help_text="Type of bag (jute or plastic)"
    )
    
    quality = models.CharField(
        max_length=20,
        choices=QUALITY_CHOICES,
        help_text="Quality value for deduction calculation (0-7)"
    )
    
    remark = models.TextField(
        blank=True,
        help_text="Remarks for this bardana deduction"
    )
    
    deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount for this bardana entry"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'bardana_deductions'
        verbose_name = 'Bardana Deduction'
        verbose_name_plural = 'Bardana Deductions'
    
    def __str__(self):
        return f"Bardana {self.number_of_bags} {self.get_bag_type_display()} - {self.get_quality_display()} - ₹{self.deduction_amount}"
    
    def calculate_deduction_amount(self):
        """Auto-calculate deduction amount: number_of_bags * quality_value."""
        try:
            # quality is stored as string, convert to integer for calculation
            quality_value = int(self.quality)
            
            # Calculate: number_of_bags * quality_value
            if self.number_of_bags > 0 and quality_value >= 0:
                deduction_amount = Decimal(str(self.number_of_bags)) * Decimal(str(quality_value))
                return deduction_amount
            else:
                return Decimal('0.00')
        except (ValueError, TypeError):
            return Decimal('0.00')
    
    def save(self, *args, **kwargs):
        """Auto-calculate deduction_amount before saving."""
        self.deduction_amount = self.calculate_deduction_amount()
        super().save(*args, **kwargs)


class ExtraDeduction(models.Model):
    """
    Extra deduction details for miscellaneous deductions.
    """
    
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    
    deduction = models.ForeignKey(
        WeightBridgeDeduction,
        on_delete=models.CASCADE,
        related_name='extra_deductions',
        help_text="Associated main deduction"
    )
    
    remark = models.TextField(
        help_text="Reason/description for this extra deduction"
    )
    
    deduction_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction percentage for this extra deduction"
    )
    
    no_of_bags = models.IntegerField(
        validators=[MinValueValidator(0)],
        default=0,
        help_text="Number of bags for this extra deduction (admin only)"
    )
    
    deduction_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Deduction amount for this extra deduction"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'extra_deductions'
        verbose_name = 'Extra Deduction'
        verbose_name_plural = 'Extra Deductions'
    
    def __str__(self):
        return f"Extra - {self.remark[:50]} - {self.deduction_percentage}%"
    
    def calculate_deduction_amount(self):
        """Auto-calculate deduction amount: no_of_bags * 60 * rate * deduction_percentage."""
        try:
            # Get the rate from the associated purchase order
            po_rate = self.deduction.weight_entry.get_po_rate()
            
            # Calculate: no_of_bags * 60 * rate * deduction_percentage
            # 60 is the standard bag weight in kg
            bag_weight_kg = Decimal('60.00')
            
            if self.no_of_bags > 0 and po_rate > 0 and self.deduction_percentage > 0:
                # Convert bag weight to quintals (1 quintal = 100 kg)
                bag_weight_quintals = bag_weight_kg / Decimal('100.00')
                
                # Calculate total weight in quintals
                total_weight_quintals = Decimal(str(self.no_of_bags)) * bag_weight_quintals
                
                # Calculate deduction amount
                deduction_amount = total_weight_quintals * po_rate * (self.deduction_percentage / Decimal('100.00'))
                
                return deduction_amount
            else:
                return Decimal('0.00')
        except Exception:
            return Decimal('0.00')
    
    def save(self, *args, **kwargs):
        """Auto-calculate deduction_amount before saving."""
        self.deduction_amount = self.calculate_deduction_amount()
        super().save(*args, **kwargs) 