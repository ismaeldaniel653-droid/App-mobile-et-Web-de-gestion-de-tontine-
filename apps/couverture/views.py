from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.tontines.models import Adhesion

from .models import DemandePonctionReserve
from .serializers import (
    DeclarationDefautSerializer,
    DemandePonctionReserveSerializer,
    ResultatDeclarationDefautSerializer,
    ResultatDecisionPonctionSerializer,
    ResultatSimulationCouvertureSerializer,
    DemandeSimulationCouvertureSerializer,
    DecisionPonctionSerializer,
)
from .services import (
    ConflitCouverture,
    decider_ponction_reserve,
    declarer_defaut_tontine,
    simuler_couverture_tontine,
)


class VueSimulerCouverture(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "couverture_simuler"

    @extend_schema(
        summary="Simuler la couverture d'un défaut",
        description="Simulation en lecture seule réservée au trésorier actif. Aucune sortie de réserve n'est enregistrée par cet endpoint.",
        request=DemandeSimulationCouvertureSerializer,
        responses={
            200: ResultatSimulationCouvertureSerializer,
            400: {"description": "Données invalides ou aucun montant à couvrir"},
            403: {"description": "Seul le trésorier actif peut simuler"},
            404: {"description": "Cycle ou adhésion introuvable"},
        },
    )
    def post(self, request, tontine_id):
        adhesion_utilisateur = Adhesion.objects.filter(
            utilisateur=request.user,
            tontine_id=tontine_id,
            statut=Adhesion.Statut.ACTIF,
        ).first()
        if adhesion_utilisateur is None or adhesion_utilisateur.role != Adhesion.Role.TRESORIER:
            return Response(
                {"erreur": "Seul le tresorier actif peut simuler une couverture."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = DemandeSimulationCouvertureSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            resultat = simuler_couverture_tontine(
                tontine_id=tontine_id,
                **serializer.validated_data,
            )
        except LookupError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(resultat)


class VueDeclarerDefaut(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "couverture_declarer"

    @extend_schema(
        summary="Déclarer un défaut",
        description="Le trésorier actif déclare un défaut. Toute ponction de réserve reste en attente de la décision d'un président distinct.",
        request=DeclarationDefautSerializer,
        responses={
            201: ResultatDeclarationDefautSerializer,
            400: {"description": "Déclaration invalide"},
            403: {"description": "Seul le trésorier actif peut déclarer"},
            404: {"description": "Cycle ou adhésion introuvable"},
            409: {"description": "Un défaut actif existe déjà"},
        },
    )
    def post(self, request, tontine_id):
        serializer = DeclarationDefautSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            resultat = declarer_defaut_tontine(
                tontine_id=tontine_id,
                utilisateur=request.user,
                **serializer.validated_data,
            )
        except PermissionError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_403_FORBIDDEN)
        except LookupError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_404_NOT_FOUND)
        except ConflitCouverture as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_409_CONFLICT)
        except ValueError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(resultat, status=status.HTTP_201_CREATED)


class VueListerPonctionsEnAttente(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "couverture_ponctions"

    @extend_schema(
        summary="Lister les demandes de ponction en attente",
        responses={200: DemandePonctionReserveSerializer(many=True), 403: {"description": "Réservé au président actif"}},
    )
    def get(self, request, tontine_id):
        est_president = Adhesion.objects.filter(
            utilisateur=request.user,
            tontine_id=tontine_id,
            role=Adhesion.Role.PRESIDENT,
            statut=Adhesion.Statut.ACTIF,
        ).exists()
        if not est_president:
            return Response(
                {"erreur": "Seul le president actif peut consulter les demandes de ponction."},
                status=status.HTTP_403_FORBIDDEN,
            )

        demandes = (
            DemandePonctionReserve.objects.filter(
                defaut__cycle__tontine_id=tontine_id,
                statut=DemandePonctionReserve.Statut.EN_ATTENTE,
            )
            .select_related(
                "defaut__cycle",
                "defaut__adhesion__utilisateur",
                "propose_par",
            )
        )
        donnees = [
            {
                "id": demande.pk,
                "defaut_id": demande.defaut_id,
                "cycle_numero": demande.defaut.cycle.numero,
                "nom_membre": demande.defaut.adhesion.utilisateur.nom or "Membre",
                "montant": demande.montant,
                "motif": demande.motif,
                "nom_proposant": demande.propose_par.nom or "Trésorier",
                "date_demande": demande.date_demande,
            }
            for demande in demandes
        ]
        return Response(DemandePonctionReserveSerializer(donnees, many=True).data)


class VueDeciderPonctionReserve(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "couverture_decider"

    @extend_schema(
        summary="Approuver ou refuser une ponction de réserve",
        description="Un président actif distinct du trésorier initiateur décide. Un mouvement sortant n'est écrit qu'en cas d'approbation.",
        request=DecisionPonctionSerializer,
        responses={
            200: ResultatDecisionPonctionSerializer,
            400: {"description": "Le solde ou les rôles ne permettent pas cette décision"},
            403: {"description": "Seul un président actif distinct peut décider"},
            404: {"description": "Demande introuvable"},
            409: {"description": "La demande a déjà été traitée"},
        },
    )
    def post(self, request, tontine_id, demande_id):
        serializer = DecisionPonctionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            demande = decider_ponction_reserve(
                tontine_id=tontine_id,
                demande_id=demande_id,
                decision=serializer.validated_data["decision"],
                utilisateur=request.user,
            )
        except PermissionError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_403_FORBIDDEN)
        except LookupError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_404_NOT_FOUND)
        except ConflitCouverture as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_409_CONFLICT)
        except ValueError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "id": demande.pk,
                "statut": demande.statut,
                "montant": demande.montant,
            }
        )
