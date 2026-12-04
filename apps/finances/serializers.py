from rest_framework import serializers

from .models import Paiement


class EnregistrerPaiementSerializer(serializers.Serializer):
    montant = serializers.IntegerField(min_value=1)
    mode = serializers.ChoiceField(choices=Paiement.Mode.choices)


class RecuPaiementSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    code_verification = serializers.CharField()
    montant = serializers.IntegerField()
    mode = serializers.CharField()
    date = serializers.DateTimeField()
    reference_transaction = serializers.CharField()
    nom_membre = serializers.CharField()
    nom_tontine = serializers.CharField()
    numero_cycle = serializers.IntegerField()


class VerificationRecuSerializer(serializers.Serializer):
    code = serializers.RegexField(r"^[A-Fa-f0-9]{6}$")
