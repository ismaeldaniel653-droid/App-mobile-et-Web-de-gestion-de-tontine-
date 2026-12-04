from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [("utilisateurs", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Tontine",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nom", models.CharField(max_length=150)),
                ("montant_cotisation", models.PositiveIntegerField()),
                ("frequence", models.CharField(choices=[("hebdomadaire", "Hebdomadaire"), ("mensuelle", "Mensuelle")], default="hebdomadaire", max_length=20)),
                ("nombre_mains_total", models.PositiveSmallIntegerField(default=1)),
                ("mode_passage", models.CharField(choices=[("ordre_fixe", "Ordre fixe"), ("encheres", "Encheres")], default="ordre_fixe", max_length=20)),
                ("pourcentage_reserve", models.PositiveSmallIntegerField(default=0)),
                ("date_debut", models.DateField()),
                ("statut", models.CharField(choices=[("active", "Active"), ("fermee", "Fermee")], default="active", max_length=20)),
                ("regles_penalite", models.JSONField(blank=True, default=dict)),
                ("offre", models.CharField(choices=[("freemium", "Freemium"), ("pro", "Pro")], default="freemium", max_length=20)),
                ("quota_sms_mensuel", models.PositiveIntegerField(default=0)),
                ("cree_par", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="tontines_creees", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="Adhesion",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(choices=[("president", "President"), ("tresorier", "Tresorier"), ("membre", "Membre")], default="membre", max_length=20)),
                ("mains", models.PositiveSmallIntegerField(default=1)),
                ("statut", models.CharField(choices=[("actif", "Actif"), ("suspendu", "Suspendu")], default="actif", max_length=20)),
                ("utilisateur", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="adhesions", to=settings.AUTH_USER_MODEL)),
                ("tontine", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="adhesions", to="tontines.tontine")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("utilisateur", "tontine"), name="adhesion_unique_par_utilisateur_et_tontine")]},
        ),
        migrations.CreateModel(
            name="Invitation",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("jeton", models.CharField(max_length=64, unique=True)),
                ("role_propose", models.CharField(choices=[("president", "President"), ("tresorier", "Tresorier"), ("membre", "Membre")], default="membre", max_length=20)),
                ("expire_le", models.DateTimeField()),
                ("usage_unique", models.BooleanField(default=True)),
                ("tontine", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="invitations", to="tontines.tontine")),
                ("utilise_par", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="invitations_utilisees", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-id"]},
        ),
        migrations.CreateModel(
            name="Cycle",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("numero", models.PositiveSmallIntegerField(default=1)),
                ("date_limite", models.DateField()),
                ("montant_a_verser", models.PositiveIntegerField(default=0)),
                ("montant_encaisse", models.PositiveIntegerField(default=0)),
                ("montant_offert", models.PositiveIntegerField(default=0)),
                ("interet_distribue", models.PositiveIntegerField(default=0)),
                ("regle_penalite_appliquee", models.JSONField(blank=True, default=dict)),
                ("statut", models.CharField(choices=[("a_venir", "A venir"), ("ouvert", "Ouvert"), ("termine", "Termine")], default="a_venir", max_length=20)),
                ("beneficiaire", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="cycles_beneficiaires", to=settings.AUTH_USER_MODEL)),
                ("tontine", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="cycles", to="tontines.tontine")),
            ],
            options={"ordering": ["numero"], "constraints": [models.UniqueConstraint(fields=("tontine", "numero"), name="cycle_tontine_numero_unique")]},
        ),
    ]
