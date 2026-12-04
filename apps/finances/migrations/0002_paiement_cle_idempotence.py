from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("finances", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="paiement",
            name="cle_idempotence",
            field=models.UUIDField(blank=True, editable=False, null=True, unique=True),
        ),
    ]
