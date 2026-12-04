from rest_framework import serializers

from .models import Defaut


class DemandeSimulationCouvertureSerializer(serializers.Serializer):
    cycle_id = serializers.IntegerField(min_value=1)
    adhesion_id = serializers.IntegerField(min_value=1)
    mode_repartition = serializers.ChoiceField(choices=Defaut.ModeRepartition.choices)


class DeclarationDefautSerializer(DemandeSimulationCouvertureSerializer):
    motif = serializers.CharField(min_length=1, max_length=255, trim_whitespace=True)


class DecisionPonctionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approuver", "refuser"])


class RepartitionSimulationSerializer(serializers.Serializer):
    adhesion_id = serializers.IntegerField()
    nom = serializers.CharField()
    mains = serializers.IntegerField()
    montant = serializers.IntegerField()


class ResultatSimulationCouvertureSerializer(serializers.Serializer):
    cycle_id = serializers.IntegerField()
    adhesion_defaillante_id = serializers.IntegerField()
    nom_membre_defaillant = serializers.CharField()
    montant_manquant = serializers.IntegerField()
    reserve_disponible = serializers.IntegerField()
    reserve_utilisee = serializers.IntegerField()
    reste_a_repartir = serializers.IntegerField()
    mode_repartition = serializers.CharField()
    repartitions = RepartitionSimulationSerializer(many=True)
    double_validation_requise = serializers.BooleanField()


class DemandePonctionResumeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    montant = serializers.IntegerField()
    motif = serializers.CharField()
    statut = serializers.CharField()


class ResultatDeclarationDefautSerializer(ResultatSimulationCouvertureSerializer):
    defaut_id = serializers.IntegerField()
    statut_defaut = serializers.CharField()
    demande_ponction = DemandePonctionResumeSerializer(allow_null=True)


class DemandePonctionReserveSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    defaut_id = serializers.IntegerField()
    cycle_numero = serializers.IntegerField()
    nom_membre = serializers.CharField()
    montant = serializers.IntegerField()
    motif = serializers.CharField()
    nom_proposant = serializers.CharField()
    date_demande = serializers.DateTimeField()


class ResultatDecisionPonctionSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    statut = serializers.CharField()
    montant = serializers.IntegerField()
