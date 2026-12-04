from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("couverture", "0001_initial"),
        ("utilisateurs", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="defaut",
            name="statut",
            field=models.CharField(
                choices=[
                    ("ouvert", "Ouvert"),
                    ("traite", "Traite"),
                    ("annule", "Annule"),
                ],
                default="ouvert",
                max_length=20,
            ),
        ),
        migrations.CreateModel(
            name="DemandePonctionReserve",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("montant", models.PositiveIntegerField()),
                ("motif", models.CharField(max_length=255)),
                (
                    "statut",
                    models.CharField(
                        choices=[
                            ("en_attente", "En attente"),
                            ("approuvee", "Approuvee"),
                            ("refusee", "Refusee"),
                        ],
                        default="en_attente",
                        max_length=20,
                    ),
                ),
                ("date_demande", models.DateTimeField(auto_now_add=True)),
                ("date_decision", models.DateTimeField(blank=True, null=True)),
                (
                    "decide_par",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ponctions_reserve_decidees",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "defaut",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="demande_ponction",
                        to="couverture.defaut",
                    ),
                ),
                (
                    "propose_par",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ponctions_reserve_proposees",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["-date_demande"]},
        ),
        migrations.AddConstraint(
            model_name="defaut",
            constraint=models.UniqueConstraint(
                condition=~models.Q(statut="annule"),
                fields=("cycle", "adhesion"),
                name="defaut_unique_cycle_adhesion_actif",
            ),
        ),
    ]
