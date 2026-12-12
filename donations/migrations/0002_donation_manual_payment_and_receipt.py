import uuid

import django.conf
import django.db.models.deletion
from django.db import migrations, models


def assign_public_ids(apps, schema_editor):
    Donation = apps.get_model("donations", "Donation")
    for donation in Donation.objects.all().iterator():
        donation.public_id = uuid.uuid4()
        donation.save(update_fields=("public_id",))


class Migration(migrations.Migration):
    dependencies = [
        ("donations", "0001_initial"),
        migrations.swappable_dependency(django.conf.settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="donation",
            name="message",
            field=models.TextField(blank=True, max_length=1000),
        ),
        migrations.AddField(
            model_name="donation",
            name="payment_method",
            field=models.CharField(
                choices=[
                    ("stk_push", "M-Pesa Express"),
                    ("manual_paybill", "Manual Paybill"),
                    ("manual_till", "Manual Till"),
                ],
                default="stk_push",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="donation",
            name="show_in_recent_donations",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="donation",
            name="transaction_reference",
            field=models.CharField(blank=True, max_length=24, null=True, unique=True),
        ),
        migrations.AddField(
            model_name="donation",
            name="public_id",
            field=models.UUIDField(default=uuid.uuid4, editable=False),
        ),
        migrations.RunPython(assign_public_ids, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="donation",
            name="public_id",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True),
        ),
        migrations.AddField(
            model_name="donation",
            name="verified_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="verified_donations",
                to=django.conf.settings.AUTH_USER_MODEL,
            ),
        ),
    ]
