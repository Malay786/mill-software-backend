# Generated manually on 2025-01-XX

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('finished_goods', '0003_rename_finished_go_party_i_merged_idx_finished_go_party_i_5e6fb7_idx'),
    ]

    operations = [
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bilti_image_path',
            field=models.CharField(
                blank=True,
                help_text='Path to bilti image in S3 or local storage',
                max_length=500,
                null=True
            ),
        ),
        migrations.AddField(
            model_name='finishedgoodsentry',
            name='bilti_image_storage_type',
            field=models.CharField(
                choices=[('s3', 'S3'), ('local', 'Local')],
                default='local',
                help_text='Storage type for bilti image',
                max_length=10
            ),
        ),
    ]

