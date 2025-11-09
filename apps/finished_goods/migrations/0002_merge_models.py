# Generated manually for model merge

import django.core.validators
import django.db.models.deletion
from decimal import Decimal
from django.db import migrations, models


def migrate_truck_out_data(apps, schema_editor):
    """Migrate data from FinishedGoodsTruckOut to FinishedGoodsEntry."""
    FinishedGoodsEntry = apps.get_model('finished_goods', 'FinishedGoodsEntry')
    FinishedGoodsTruckOut = apps.get_model('finished_goods', 'FinishedGoodsTruckOut')
    
    # Migrate data from truck_out to entry
    for truck_out in FinishedGoodsTruckOut.objects.all():
        entry = truck_out.entry
        entry.party = truck_out.party
        entry.bill_weight = truck_out.bill_weight
        entry.bag_50kg_count = truck_out.bag_50kg_count
        entry.bag_30kg_count = truck_out.bag_30kg_count
        entry.bag_20kg_count = truck_out.bag_20kg_count
        entry.empty_bags_weight = truck_out.empty_bags_weight
        entry.net_weight = truck_out.net_weight
        entry.variance = truck_out.variance
        entry.bill_image_path = truck_out.bill_image_path
        entry.bill_image_storage_type = truck_out.bill_image_storage_type
        # Ensure loaded_weight and is_loaded are set
        if not entry.loaded_weight:
            entry.loaded_weight = truck_out.loaded_weight
        entry.is_loaded = True
        entry.save()


def reverse_migrate(apps, schema_editor):
    """Reverse migration - create truck_out records from entries with detailed info."""
    FinishedGoodsEntry = apps.get_model('finished_goods', 'FinishedGoodsEntry')
    FinishedGoodsTruckOut = apps.get_model('finished_goods', 'FinishedGoodsTruckOut')
    
    # Create truck_out records for entries with party info
    for entry in FinishedGoodsEntry.objects.filter(party__isnull=False):
        FinishedGoodsTruckOut.objects.create(
            entry=entry,
            party=entry.party,
            loaded_weight=entry.loaded_weight or Decimal('0.00'),
            bill_weight=entry.bill_weight or Decimal('0.00'),
            bag_50kg_count=entry.bag_50kg_count,
            bag_30kg_count=entry.bag_30kg_count,
            bag_20kg_count=entry.bag_20kg_count,
            empty_bags_weight=entry.empty_bags_weight,
            net_weight=entry.net_weight or Decimal('0.00'),
            variance=entry.variance or Decimal('0.00'),
            bill_image_path=entry.bill_image_path,
            bill_image_storage_type=entry.bill_image_storage_type,
        )


class Migration(migrations.Migration):

    dependencies = [
        ('finished_goods', '0001_initial'),
        ('parties', '0001_initial'),
    ]

    operations = [
        # Add new fields to FinishedGoodsEntry
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='party',
            field=models.ForeignKey(
                blank=True,
                db_index=True,
                help_text='Party receiving the finished goods (for detailed workflow)',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='finished_goods_entries',
                to='parties.party'
            ),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bill_weight',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='Bill weight (manual entry, for detailed workflow)',
                max_digits=10,
                null=True,
                validators=[django.core.validators.MinValueValidator(Decimal('0.00'))]
            ),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bag_50kg_count',
            field=models.PositiveIntegerField(default=0, help_text='Number of 50kg bags'),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bag_30kg_count',
            field=models.PositiveIntegerField(default=0, help_text='Number of 30kg bags'),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bag_20kg_count',
            field=models.PositiveIntegerField(default=0, help_text='Number of 20kg bags'),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='empty_bags_weight',
            field=models.DecimalField(
                decimal_places=3,
                default=Decimal('0.000'),
                help_text='Total weight of all empty bags (calculated)',
                max_digits=10
            ),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='net_weight',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='Net weight = Loaded Weight - Empty Truck Weight - Empty Bags Weight',
                max_digits=10,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='variance',
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text='Variance = Net Weight - Bill Weight',
                max_digits=10,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bill_image_path',
            field=models.CharField(
                blank=True,
                help_text='Path to bill image in S3 or local storage',
                max_length=500,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bill_image_storage_type',
            field=models.CharField(
                choices=[('s3', 'S3'), ('local', 'Local')],
                default='local',
                help_text='Storage type for bill image',
                max_length=10
            ),
        ),
        # Add index for party
        migrations.AddIndex(
            model_name='finishedgoodsentry',
            index=models.Index(fields=['party'], name='finished_go_party_i_merged_idx'),
        ),
        # Migrate data from FinishedGoodsTruckOut to FinishedGoodsEntry
        migrations.RunPython(migrate_truck_out_data, reverse_migrate),
        # Delete FinishedGoodsTruckOut model
        migrations.DeleteModel(
            name='FinishedGoodsTruckOut',
        ),
    ]


