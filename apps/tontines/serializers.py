import uuid
from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from apps.utilisateurs.models import Utilisateur

from .models import Adhesion, Invitation, Tontine


class TontineSerializer(serializers.ModelSerializer):
    nombre_membres_actifs = serializers.IntegerField(read_only=True)
    role_utilisateur = serializers.SerializerMethodField()

    class Meta:
        model = Tontine
        fields = [
            "id",
            "nom",
            "montant_cotisation",
            "frequence",
            "nombre_mains_total",
            "mode_passage",
            "pourcentage_reserve",
            "date_debut",
            "statut",
            "regles_penalite",
            "offre",
            "quota_sms_mensuel",
            "nombre_membres_actifs",
            "role_utilisateur",
            "cree_par",
        ]
        read_only_fields = ["id", "cree_par"]

    def get_role_utilisateur(self, tontine):
        utilisateur = self.context.get("request").user if self.context.get("request") else None
        if utilisateur is None:
            return None
        adhesion = tontine.adhesions.filter(
            utilisateur=utilisateur,
            statut=Adhesion.Statut.ACTIF,
        ).only("role").first()
        return adhesion.role if adhesion else None


class CreationTontineSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tontine
        fields = [
            "nom",
            "montant_cotisation",
            "frequence",
            "nombre_mains_total",
            "mode_passage",
            "pourcentage_reserve",
            "date_debut",
        ]


class InvitationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invitation
        fields = ["id", "tontine", "jeton", "role_propose", "expire_le", "usage_unique", "utilise_par"]
        read_only_fields = ["id", "jeton", "utilise_par"]

    def create(self, validated_data):
        validated_data["jeton"] = str(uuid.uuid4())
        validated_data["expire_le"] = timezone.now() + timedelta(days=7)
        return super().create(validated_data)


class RejoindreTontineSerializer(serializers.Serializer):
    jeton = serializers.CharField(max_length=64)


class ApercuInvitationSerializer(serializers.Serializer):
    nom_tontine = serializers.CharField()
    montant_cotisation = serializers.IntegerField()
    frequence = serializers.CharField()
    offre = serializers.CharField()


class BeneficiaireCycleSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nom = serializers.CharField()


class CycleTableauSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    numero = serializers.IntegerField()
    statut = serializers.CharField()
    date_limite = serializers.DateField()
    montant_a_verser = serializers.IntegerField()
    montant_encaisse = serializers.IntegerField()
    beneficiaire = BeneficiaireCycleSerializer(allow_null=True)


class MembreTableauSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    adhesion_id = serializers.IntegerField()
    cotisation_id = serializers.IntegerField(allow_null=True)
    nom = serializers.CharField()
    role = serializers.CharField()
    mains = serializers.IntegerField()
    montant_du = serializers.IntegerField()
    montant_paye = serializers.IntegerField()
    statut_cotisation = serializers.CharField()


class DetailTontineSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nom = serializers.CharField()
    montant_cotisation = serializers.IntegerField()
    frequence = serializers.CharField()
    nombre_mains_total = serializers.IntegerField()
    mode_passage = serializers.CharField()
    pourcentage_reserve = serializers.IntegerField()
    date_debut = serializers.DateField()
    statut = serializers.CharField()
    regles_penalite = serializers.JSONField()
    offre = serializers.CharField()
    quota_sms_mensuel = serializers.IntegerField()
    cree_par = serializers.IntegerField()
    role_utilisateur = serializers.CharField()
    caisse_reserve = serializers.IntegerField()
    cycle_actuel = CycleTableauSerializer(allow_null=True)
    membres = MembreTableauSerializer(many=True)


class ChangerRoleSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=Adhesion.Role.choices)


class AdhesionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Adhesion
        fields = ["id", "utilisateur", "tontine", "role", "mains", "statut"]
        read_only_fields = ["id", "utilisateur", "tontine"]
