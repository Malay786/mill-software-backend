from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.db import transaction
from django.db import models
from decimal import Decimal

from .models import (
    WeightBridgeEntry,
    WeightBridgeDeduction,
    ProteinDeduction,
    MoistureDeduction,
    BardanaDeduction,
    ExtraDeduction,
    DeductionConfig
)
from apps.users.models import Broker
from apps.purchase_orders.models import PurchaseOrder


# ==================== WEIGHT BRIDGE ENTRY SIGNALS ====================

@receiver(post_save, sender=WeightBridgeEntry)
def recalculate_deductions_on_entry_change(sender, instance, created, **kwargs):
    """
    Recalculate all WeightBridgeDeduction fields when WeightBridgeEntry changes.
    This handles changes to:
    - bill_weight: affects dalali_amount, labour_amount, variation, variation_deduction_amount
    - net_weight: affects variation, variation_deduction_amount
    - bill_amount: affects cd1_percentage_amount, tds_amount, bill_extra
    - total_amt: affects bill_extra
    - po_no: affects cd1_percentage_amount (broker lookup), variation_deduction_amount (rate lookup)
    - rate: affects total_amt calculation, variation_deduction_amount
    """
    if not created:  # Only recalculate on updates, not creation
        with transaction.atomic():
            # Find the associated WeightBridgeDeduction
            try:
                deduction = WeightBridgeDeduction.objects.get(weight_entry=instance)
                
                # Recalculate all dependent fields
                deduction.quality_deduction = deduction.calculate_quality_deduction()
                deduction.cd1_percentage_amount = deduction.calculate_cd1_amount()
                deduction.tds_amount = deduction.calculate_tds_amount()
                
                # Explicitly recalculate variation and variation deduction
                deduction.variation, deduction.variation_deduction_amount = deduction.calculate_variation_and_deduction()
                
                deduction.calculate_total_deduction()
                
                # Save without triggering signals again
                WeightBridgeDeduction.objects.filter(pk=deduction.pk).update(
                    quality_deduction=deduction.quality_deduction,
                    cd1_percentage_amount=deduction.cd1_percentage_amount,
                    tds_amount=deduction.tds_amount,
                    dalali_amount=deduction.dalali_amount,
                    labour_amount=deduction.labour_amount,
                    bill_extra=deduction.bill_extra,
                    variation=deduction.variation,
                    variation_deduction_amount=deduction.variation_deduction_amount,
                    total_deduction_amount=deduction.total_deduction_amount
                )
            except WeightBridgeDeduction.DoesNotExist:
                # No deduction exists yet, which is fine
                pass


# ==================== WEIGHT BRIDGE DEDUCTION SIGNALS ====================

@receiver(post_save, sender=WeightBridgeDeduction)
def recalculate_weight_bridge_deduction(sender, instance, created, **kwargs):
    """
    Recalculate all auto-calculated fields in WeightBridgeDeduction when any field changes.
    """
    if not created:  # Only recalculate on updates, not creation
        with transaction.atomic():
            # Force recalculation of all auto-calculated fields
            instance.quality_deduction = instance.calculate_quality_deduction()
            instance.cd1_percentage_amount = instance.calculate_cd1_amount()
            instance.tds_amount = instance.calculate_tds_amount()
            
            # NOTE: Variation should NOT be recalculated here as it depends on bill_weight and net_weight
            # which are in WeightBridgeEntry, not WeightBridgeDeduction
            # Variation is only recalculated when WeightBridgeEntry changes (in the other signal)
            
            instance.calculate_total_deduction()
            
            # Save without triggering signals again
            WeightBridgeDeduction.objects.filter(pk=instance.pk).update(
                quality_deduction=instance.quality_deduction,
                cd1_percentage_amount=instance.cd1_percentage_amount,
                tds_amount=instance.tds_amount,
                dalali_amount=instance.dalali_amount,
                labour_amount=instance.labour_amount,
                bill_extra=instance.bill_extra,
                # Remove variation and variation_deduction_amount from here
                # as they should only be updated when WeightBridgeEntry changes
                total_deduction_amount=instance.total_deduction_amount
            )


# ==================== PROTEIN DEDUCTION SIGNALS ====================

@receiver(post_save, sender=ProteinDeduction)
def recalculate_protein_deduction_and_parent(sender, instance, created, **kwargs):
    """
    Recalculate protein deduction amount and update parent WeightBridgeDeduction.
    """
    with transaction.atomic():
        # Recalculate protein deduction amount
        instance.deduction_amount = instance.calculate_deduction_amount()
        
        # Save protein deduction without triggering signals
        ProteinDeduction.objects.filter(pk=instance.pk).update(
            deduction_amount=instance.deduction_amount
        )
        
        # Recalculate parent WeightBridgeDeduction quality_deduction
        parent_deduction = instance.deduction
        parent_deduction.quality_deduction = parent_deduction.calculate_quality_deduction()
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            quality_deduction=parent_deduction.quality_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only quality deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


@receiver(post_delete, sender=ProteinDeduction)
def recalculate_parent_after_protein_delete(sender, instance, **kwargs):
    """
    Recalculate parent WeightBridgeDeduction when protein deduction is deleted.
    """
    with transaction.atomic():
        parent_deduction = instance.deduction
        parent_deduction.quality_deduction = parent_deduction.calculate_quality_deduction()
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            quality_deduction=parent_deduction.quality_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only quality deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


# ==================== MOISTURE DEDUCTION SIGNALS ====================

@receiver(post_save, sender=MoistureDeduction)
def recalculate_moisture_deduction_and_parent(sender, instance, created, **kwargs):
    """
    Recalculate moisture deduction amount and update parent WeightBridgeDeduction.
    """
    with transaction.atomic():
        # Recalculate moisture deduction amount
        instance.deduction_amount = instance.calculate_deduction_amount()
        
        # Save moisture deduction without triggering signals
        MoistureDeduction.objects.filter(pk=instance.pk).update(
            deduction_amount=instance.deduction_amount
        )
        
        # Recalculate parent WeightBridgeDeduction quality_deduction
        parent_deduction = instance.deduction
        parent_deduction.quality_deduction = parent_deduction.calculate_quality_deduction()
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            quality_deduction=parent_deduction.quality_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only quality deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


@receiver(post_delete, sender=MoistureDeduction)
def recalculate_parent_after_moisture_delete(sender, instance, **kwargs):
    """
    Recalculate parent WeightBridgeDeduction when moisture deduction is deleted.
    """
    with transaction.atomic():
        parent_deduction = instance.deduction
        parent_deduction.quality_deduction = parent_deduction.calculate_quality_deduction()
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            quality_deduction=parent_deduction.quality_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only quality deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


# ==================== BARDANA DEDUCTION SIGNALS ====================

@receiver(post_save, sender=BardanaDeduction)
def recalculate_bardana_deduction_and_parent(sender, instance, created, **kwargs):
    """
    Recalculate bardana deduction amount and update parent WeightBridgeDeduction.
    """
    with transaction.atomic():
        # Recalculate bardana deduction amount
        instance.deduction_amount = instance.calculate_deduction_amount()
        
        # Save bardana deduction without triggering signals
        BardanaDeduction.objects.filter(pk=instance.pk).update(
            deduction_amount=instance.deduction_amount
        )
        
        # Recalculate parent WeightBridgeDeduction bardana_deduction
        parent_deduction = instance.deduction
        # Sum all bardana deduction amounts
        bardana_sum = parent_deduction.bardana_deductions.aggregate(
            total=models.Sum('deduction_amount')
        )['total'] or Decimal('0.00')
        
        parent_deduction.bardana_deduction = bardana_sum
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            bardana_deduction=parent_deduction.bardana_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only bardana deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


@receiver(post_delete, sender=BardanaDeduction)
def recalculate_parent_after_bardana_delete(sender, instance, **kwargs):
    """
    Recalculate parent WeightBridgeDeduction when bardana deduction is deleted.
    """
    with transaction.atomic():
        parent_deduction = instance.deduction
        # Sum all bardana deduction amounts
        bardana_sum = parent_deduction.bardana_deductions.aggregate(
            total=models.Sum('deduction_amount')
        )['total'] or Decimal('0.00')
        
        parent_deduction.bardana_deduction = bardana_sum
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            bardana_deduction=parent_deduction.bardana_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only bardana deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


# ==================== EXTRA DEDUCTION SIGNALS ====================

@receiver(post_save, sender=ExtraDeduction)
def recalculate_extra_deduction_and_parent(sender, instance, created, **kwargs):
    """
    Recalculate extra deduction amount and update parent WeightBridgeDeduction.
    """
    with transaction.atomic():
        # Recalculate extra deduction amount
        instance.deduction_amount = instance.calculate_deduction_amount()
        
        # Save extra deduction without triggering signals
        ExtraDeduction.objects.filter(pk=instance.pk).update(
            deduction_amount=instance.deduction_amount
        )
        
        # Recalculate parent WeightBridgeDeduction quality_deduction
        parent_deduction = instance.deduction
        parent_deduction.quality_deduction = parent_deduction.calculate_quality_deduction()
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            quality_deduction=parent_deduction.quality_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only quality deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


@receiver(post_delete, sender=ExtraDeduction)
def recalculate_parent_after_extra_delete(sender, instance, **kwargs):
    """
    Recalculate parent WeightBridgeDeduction when extra deduction is deleted.
    """
    with transaction.atomic():
        parent_deduction = instance.deduction
        parent_deduction.quality_deduction = parent_deduction.calculate_quality_deduction()
        parent_deduction.calculate_total_deduction()
        
        # Save parent without triggering signals
        WeightBridgeDeduction.objects.filter(pk=parent_deduction.pk).update(
            quality_deduction=parent_deduction.quality_deduction,
            # Remove variation and variation_deduction_amount as they should not change
            # when only quality deductions change
            total_deduction_amount=parent_deduction.total_deduction_amount
        )


# ==================== EXTERNAL MODEL SIGNALS ====================

@receiver(post_save, sender=Broker)
def recalculate_weight_bridge_deductions_on_broker_change(sender, instance, created, **kwargs):
    """
    Recalculate all WeightBridgeDeductions when broker's dalali_factor or cd1_percentage changes.
    """
    if not created:  # Only recalculate on updates, not creation
        with transaction.atomic():
            # Find all WeightBridgeDeductions that use this broker
            from apps.purchase_orders.models import PurchaseOrder
            
            # Get all POs created by this broker
            broker_pos = PurchaseOrder.objects.filter(created_by=instance.user)
            po_numbers = list(broker_pos.values_list('po_no', flat=True))
            
            if po_numbers:
                # Get all WeightBridgeDeductions for these POs
                deductions = WeightBridgeDeduction.objects.filter(
                    weight_entry__po_no__in=po_numbers
                )
                
                for deduction in deductions:
                    # Recalculate CD1 amount and total deduction
                    deduction.cd1_percentage_amount = deduction.calculate_cd1_amount()
                    deduction.calculate_total_deduction()
                    
                    # Save without triggering signals
                    WeightBridgeDeduction.objects.filter(pk=deduction.pk).update(
                        cd1_percentage_amount=deduction.cd1_percentage_amount,
                        dalali_amount=deduction.dalali_amount,
                        labour_amount=deduction.labour_amount,
                        # Remove variation and variation_deduction_amount as broker changes
                        # don't affect bill_weight or net_weight
                        total_deduction_amount=deduction.total_deduction_amount
                    )


@receiver(post_save, sender=DeductionConfig)
def recalculate_weight_bridge_deductions_on_config_change(sender, instance, created, **kwargs):
    """
    Recalculate all WeightBridgeDeductions when DeductionConfig labour_factor changes.
    """
    if not created:  # Only recalculate on updates, not creation
        with transaction.atomic():
            # Recalculate all WeightBridgeDeductions
            deductions = WeightBridgeDeduction.objects.all()
            
            for deduction in deductions:
                # Recalculate labour_amount and total deduction
                deduction.calculate_total_deduction()
                
                # Save without triggering signals
                WeightBridgeDeduction.objects.filter(pk=deduction.pk).update(
                    labour_amount=deduction.labour_amount,
                    # Remove variation and variation_deduction_amount as labour factor changes
                    # don't affect bill_weight or net_weight
                    total_deduction_amount=deduction.total_deduction_amount
                )


@receiver(post_save, sender=PurchaseOrder)
def recalculate_weight_bridge_deductions_on_po_change(sender, instance, created, **kwargs):
    """
    Recalculate WeightBridgeDeductions when PurchaseOrder changes (affects broker lookup).
    """
    if not created:  # Only recalculate on updates, not creation
        with transaction.atomic():
            # Find all WeightBridgeDeductions for this PO
            deductions = WeightBridgeDeduction.objects.filter(
                weight_entry__po_no=instance.po_no
            )
            
            for deduction in deductions:
                # Recalculate CD1 amount and total deduction
                deduction.cd1_percentage_amount = deduction.calculate_cd1_amount()
                # Recalculate variation and variation_deduction_amount as PO rate may have changed
                deduction.variation, deduction.variation_deduction_amount = deduction.calculate_variation_and_deduction()
                deduction.calculate_total_deduction()
                
                # Save without triggering signals
                WeightBridgeDeduction.objects.filter(pk=deduction.pk).update(
                    cd1_percentage_amount=deduction.cd1_percentage_amount,
                    dalali_amount=deduction.dalali_amount,
                    labour_amount=deduction.labour_amount,
                    variation=deduction.variation,
                    variation_deduction_amount=deduction.variation_deduction_amount,
                    total_deduction_amount=deduction.total_deduction_amount
                )
