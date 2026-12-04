from django.db import migrations, models
import apps.utilisateurs.models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.CreateModel(
            name="Utilisateur",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("password", models.CharField(max_length=128, verbose_name="password")),
                ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
                ("is_superuser", models.BooleanField(default=False)),
                ("telephone", models.CharField(max_length=16, unique=True)),
                ("nom", models.CharField(blank=True, max_length=150)),
                ("ville", models.CharField(blank=True, max_length=100)),
                ("langue", models.CharField(default="fr", max_length=5)),
                ("statut", models.CharField(choices=[("actif", "Actif"), ("suspendu", "Suspendu")], default="actif", max_length=10)),
                ("is_staff", models.BooleanField(default=False)),
                ("is_active", models.BooleanField(default=True)),
                ("date_inscription", models.DateTimeField(auto_now_add=True)),
                ("groups", models.ManyToManyField(blank=True, related_name="user_set", related_query_name="user", to="auth.group")),
                ("user_permissions", models.ManyToManyField(blank=True, related_name="user_set", related_query_name="user", to="auth.permission")),
            ],
            options={"abstract": False},
            managers=[("objects", apps.utilisateurs.models.GestionnaireUtilisateur())],
        ),
        migrations.CreateModel(
            name="CodeOtp",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("telephone", models.CharField(db_index=True, max_length=16)),
                ("code_hash", models.CharField(max_length=128)),
                ("cree_le", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("expiration", models.DateTimeField()),
                ("tentatives", models.PositiveSmallIntegerField(default=0)),
                ("utilise", models.BooleanField(default=False)),
            ],
            options={"ordering": ["-cree_le"]},
        ),
        migrations.CreateModel(
            name="Consentement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("type_consentement", models.CharField(default="conditions_utilisation", max_length=50)),
                ("version_texte", models.CharField(max_length=50)),
                ("date", models.DateTimeField(auto_now_add=True)),
                ("utilisateur", models.ForeignKey(on_delete=models.PROTECT, related_name="consentements", to="utilisateurs.utilisateur")),
            ],
            options={"constraints": [models.UniqueConstraint(fields=("utilisateur", "type_consentement", "version_texte"), name="consentement_utilisateur_type_version_unique")]},
        ),
    ]
