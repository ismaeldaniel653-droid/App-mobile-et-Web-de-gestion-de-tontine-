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
            name="Defaut",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("montant_manquant", models.PositiveIntegerField(default=0)),
                ("mode_repartition", models.CharField(choices=[("egal", "Egal"), ("selon_mains", "Selon mains")], default="egal", max_length=30)),
                ("statut", models.CharField(choices=[("ouvert", "Ouvert"), ("traite", "Traite")], default="ouvert", max_length=20)),
                ("date_constat", models.DateTimeField(auto_now_add=True)),
                ("adhesion", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="defauts", to="tontines.adhesion")),
                ("cycle", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="defauts", to="tontines.cycle")),
            ],
            options={"ordering": ["-date_constat"]},
        ),
        migrations.CreateModel(
            name="RepartitionDefaut",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("montant_du", models.PositiveIntegerField(default=0)),
                ("montant_paye", models.PositiveIntegerField(default=0)),
                ("adhesion", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="repartitions_defaut", to="tontines.adhesion")),
                ("defaut", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="repartitions", to="couverture.defaut")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("defaut", "adhesion"), name="repartition_defaut_unique")]},
        ),
        migrations.CreateModel(
            name="MouvementReserve",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sens", models.CharField(choices=[("entree", "Entree"), ("sortie", "Sortie")], default="entree", max_length=20)),
                ("montant", models.PositiveIntegerField(default=0)),
                ("motif", models.CharField(blank=True, default="", max_length=255)),
                ("date", models.DateTimeField(auto_now_add=True)),
                ("cycle", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="mouvements_reserve", to="tontines.cycle")),
                ("enregistre_par", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="mouvements_reserve", to=settings.AUTH_USER_MODEL)),
                ("tontine", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="mouvements_reserve", to="tontines.tontine")),
            ],
            options={"ordering": ["-date"]},
        ),
    ]
