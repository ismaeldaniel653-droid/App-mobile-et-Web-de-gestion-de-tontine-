from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("tontines", "0001_initial"),
        ("utilisateurs", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Cotisation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("montant_du", models.PositiveIntegerField(default=0)),
                ("montant_paye", models.PositiveIntegerField(default=0)),
                ("statut", models.CharField(choices=[("paye", "Paye"), ("partiel", "Partiel"), ("en_retard", "En retard"), ("absent", "Absent")], default="absent", max_length=20)),
                ("adhesion", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cotisations", to="tontines.adhesion")),
                ("cycle", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cotisations", to="tontines.cycle")),
            ],
            options={"ordering": ["adhesion__utilisateur__telephone"], "constraints": [models.UniqueConstraint(fields=("cycle", "adhesion"), name="cotisation_cycle_adhesion_unique")]},
        ),
        migrations.CreateModel(
            name="Penalite",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("type", models.CharField(default="retard", max_length=30)),
                ("montant", models.PositiveIntegerField(default=0)),
                ("regle_appliquee", models.JSONField(blank=True, default=dict)),
                ("motif", models.CharField(blank=True, default="", max_length=255)),
                ("date", models.DateTimeField(auto_now_add=True)),
                ("cotisation", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="penalites", to="finances.cotisation")),
            ],
            options={"ordering": ["-date"], "constraints": [models.UniqueConstraint(fields=("cotisation", "type"), name="penalite_cotisation_type_unique")]},
        ),
        migrations.CreateModel(
            name="Paiement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("montant", models.IntegerField()),
                ("mode", models.CharField(choices=[("cash", "Cash"), ("momo", "MoMo"), ("orange_money", "Orange Money")], default="cash", max_length=30)),
                ("reference_transaction", models.CharField(max_length=120, unique=True)),
                ("date", models.DateTimeField(auto_now_add=True)),
                ("preuve", models.CharField(blank=True, default="", max_length=255)),
                ("code_verification", models.CharField(max_length=6)),
                ("motif_annulation", models.CharField(blank=True, default="", max_length=255)),
                ("annulation_de", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="annulations", to="finances.paiement")),
                ("cotisation", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="paiements", to="finances.cotisation")),
                ("enregistre_par", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="paiements_enregistres", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-date"]},
        ),
    ]
