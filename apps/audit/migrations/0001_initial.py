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
            name="JournalAudit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=120)),
                ("objet", models.CharField(max_length=120)),
                ("ancienne_valeur", models.TextField(blank=True, default="")),
                ("nouvelle_valeur", models.TextField(blank=True, default="")),
                ("date", models.DateTimeField(auto_now_add=True)),
                ("utilisateur", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="journal_audit", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-date"]},
        ),
        migrations.CreateModel(
            name="Contestation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("type_objet", models.CharField(max_length=30)),
                ("id_objet", models.PositiveIntegerField()),
                ("motif", models.TextField(blank=True, default="")),
                ("statut", models.CharField(choices=[("ouverte", "Ouverte"), ("traitee", "Traitee")], default="ouverte", max_length=20)),
                ("date", models.DateTimeField(auto_now_add=True)),
                ("adhesion", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="contestations", to="tontines.adhesion")),
                ("traitee_par", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="contestations_traitees", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-date"]},
        ),
    ]
