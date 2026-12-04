import csv
import uuid

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from apps.audit.services import journaliser
from apps.tontines.models import Adhesion, Tontine

from .models import Cotisation, Paiement
from .serializers import (
    EnregistrerPaiementSerializer,
    RecuPaiementSerializer,
    VerificationRecuSerializer,
)
from .services import ConflitCleIdempotence, enregistrer_paiement, verifier_paiement


def _est_membre_actif(utilisateur, tontine_id):
    return Adhesion.objects.filter(
        utilisateur=utilisateur,
        tontine_id=tontine_id,
        statut=Adhesion.Statut.ACTIF,
    ).exists()


def _donnees_recu(paiement):
    telephone = paiement.cotisation.adhesion.utilisateur.telephone
    return {
        "id": paiement.pk,
        "code_verification": paiement.code_verification,
        "montant": paiement.montant,
        "mode": paiement.mode,
        "date": paiement.date,
        "reference_transaction": paiement.reference_transaction,
        "nom_membre": paiement.cotisation.adhesion.utilisateur.nom
        or f"Membre ···{telephone[-4:]}",
        "nom_tontine": paiement.cotisation.cycle.tontine.nom,
        "numero_cycle": paiement.cotisation.cycle.numero,
    }


class VueEnregistrerPaiement(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "paiement_enregistrer"

    @extend_schema(
        summary="Enregistrer un paiement",
        description="Seul le trésorier actif de la tontine peut enregistrer un paiement encaissé hors plateforme.",
        request=EnregistrerPaiementSerializer,
        parameters=[
            OpenApiParameter(
                name="Idempotency-Key",
                type=str,
                location=OpenApiParameter.HEADER,
                required=False,
                description="UUID stable pour réessayer la même demande sans créer un second paiement.",
            )
        ],
        responses={
            201: RecuPaiementSerializer,
            400: {"description": "Montant invalide ou supérieur au reste dû"},
            409: {"description": "La cle d'idempotence a deja ete utilisee avec une autre demande"},
            403: {"description": "Seul le trésorier actif peut enregistrer le paiement"},
            404: {"description": "Cotisation introuvable dans cette tontine"},
        },
    )
    def post(self, request, tontine_id, cotisation_id):
        adhesion = Adhesion.objects.filter(
            utilisateur=request.user,
            tontine_id=tontine_id,
            statut=Adhesion.Statut.ACTIF,
        ).first()
        if adhesion is None or adhesion.role != Adhesion.Role.TRESORIER:
            return Response(
                {"erreur": "Seul le tresorier actif peut enregistrer un paiement."},
                status=status.HTTP_403_FORBIDDEN,
            )

        cotisation = get_object_or_404(
            Cotisation.objects.filter(cycle__tontine_id=tontine_id),
            pk=cotisation_id,
        )
        serializer = EnregistrerPaiementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        valeur_cle = request.headers.get("Idempotency-Key")
        try:
            cle_idempotence = uuid.UUID(valeur_cle) if valeur_cle else None
        except (ValueError, AttributeError):
            return Response(
                {"erreur": "La cle Idempotency-Key doit etre un UUID valide."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            paiement = enregistrer_paiement(
                cotisation.pk,
                serializer.validated_data["montant"],
                serializer.validated_data["mode"],
                request.user,
                cle_idempotence=cle_idempotence,
            )
        except ConflitCleIdempotence as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_409_CONFLICT)
        except ValueError as erreur:
            return Response({"erreur": str(erreur)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            RecuPaiementSerializer(_donnees_recu(paiement)).data,
            status=status.HTTP_201_CREATED,
        )


class VueRecuPaiement(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "paiement_recu"

    @extend_schema(
        summary="Consulter un reçu",
        responses={
            200: RecuPaiementSerializer,
            404: {"description": "Paiement introuvable ou accès refusé"},
        },
    )
    def get(self, request, tontine_id, paiement_id):
        paiement = get_object_or_404(
            Paiement.objects.select_related(
                "cotisation__adhesion__utilisateur",
                "cotisation__cycle__tontine",
            ),
            pk=paiement_id,
            cotisation__cycle__tontine_id=tontine_id,
        )
        if not _est_membre_actif(request.user, tontine_id):
            return Response({"detail": "Recu introuvable."}, status=status.HTTP_404_NOT_FOUND)
        return Response(RecuPaiementSerializer(_donnees_recu(paiement)).data)


class VueVerifierRecu(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "paiement_verifier"

    @extend_schema(
        summary="Vérifier un code de reçu",
        description="Un membre actif de la tontine peut vérifier un code de reçu à six caractères.",
        parameters=[
            OpenApiParameter(
                name="code",
                type=str,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Code du reçu composé de six caractères hexadécimaux.",
            )
        ],
        responses={
            200: inline_serializer(
                name="ResultatVerificationRecu",
                fields={
                    "valide": serializers.BooleanField(),
                    "recu": RecuPaiementSerializer(required=False),
                },
            ),
            403: {"description": "Vous ne faites pas partie de cette tontine"},
        },
    )
    def get(self, request, tontine_id):
        if not _est_membre_actif(request.user, tontine_id):
            return Response(
                {"erreur": "Vous ne faites pas partie de cette tontine."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = VerificationRecuSerializer(data=request.query_params)
        if not serializer.is_valid():
            return Response({"valide": False}, status=status.HTTP_200_OK)

        paiement = (
            Paiement.objects.select_related(
                "cotisation__adhesion__utilisateur",
                "cotisation__cycle__tontine",
            )
            .filter(
                code_verification__iexact=serializer.validated_data["code"],
                cotisation__cycle__tontine_id=tontine_id,
            )
            .first()
        )
        if paiement is None or not verifier_paiement(paiement):
            return Response({"valide": False}, status=status.HTTP_200_OK)

        journaliser(
            "verification_recu",
            f"paiement:{paiement.pk}",
            utilisateur=request.user,
        )
        return Response(
            {
                "valide": True,
                "recu": RecuPaiementSerializer(_donnees_recu(paiement)).data,
            }
        )


def _obtenir_adhesion_exportable(utilisateur, tontine_id):
    adhesion = Adhesion.objects.filter(
        utilisateur=utilisateur,
        tontine_id=tontine_id,
        statut=Adhesion.Statut.ACTIF,
    ).select_related("tontine").first()
    if adhesion is None:
        return None, Response({"detail": "Tontine introuvable."}, status=status.HTTP_404_NOT_FOUND)
    if adhesion.role not in {Adhesion.Role.PRESIDENT, Adhesion.Role.TRESORIER}:
        return None, Response(
            {"erreur": "Votre role ne permet pas cet export."},
            status=status.HTTP_403_FORBIDDEN,
        )
    if adhesion.tontine.offre != Tontine.Offre.PRO:
        return None, Response(
            {"erreur": "L'export comptable est reserve a l'offre Pro."},
            status=status.HTTP_403_FORBIDDEN,
        )
    return adhesion, None


class VueExporterCotisations(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "export_comptable"

    @extend_schema(
        summary="Exporter les cotisations en CSV",
        description="Export réservé aux présidents et trésoriers actifs d'une tontine Pro.",
        responses={
            200: {"type": "string", "format": "binary", "description": "Fichier CSV des cotisations"},
            403: {"description": "Export réservé aux rôles autorisés et à l'offre Pro"},
            404: {"description": "Tontine introuvable"},
        },
    )
    def get(self, request, tontine_id):
        adhesion, erreur = _obtenir_adhesion_exportable(request.user, tontine_id)
        if erreur:
            return erreur

        reponse = HttpResponse(content_type="text/csv; charset=utf-8")
        reponse["Content-Disposition"] = f'attachment; filename="tontine-{tontine_id}-cotisations.csv"'
        reponse.write("\ufeff")
        ecrivain = csv.writer(reponse)
        ecrivain.writerow(
            ["Cycle", "Echeance", "Membre", "Role", "Mains", "Montant du (FCFA)", "Montant paye (FCFA)", "Statut"]
        )
        cotisations = Cotisation.objects.filter(
            cycle__tontine_id=tontine_id,
            adhesion__statut=Adhesion.Statut.ACTIF,
        ).select_related("cycle", "adhesion__utilisateur").order_by("cycle__numero", "adhesion_id")

        for cotisation in cotisations:
            telephone = cotisation.adhesion.utilisateur.telephone
            nom = cotisation.adhesion.utilisateur.nom or f"Membre ···{telephone[-4:]}"
            ecrivain.writerow(
                [
                    cotisation.cycle.numero,
                    cotisation.cycle.date_limite.isoformat(),
                    _cellule_csv(nom),
                    cotisation.adhesion.role,
                    cotisation.adhesion.mains,
                    cotisation.montant_du,
                    cotisation.montant_paye,
                    cotisation.statut,
                ]
            )
        return reponse


class VueImprimerCotisations(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [UserRateThrottle]
    throttle_scope = "export_comptable"

    @extend_schema(
        summary="Préparer le relevé imprimable des cotisations",
        description="Relevé HTML optimisé pour l'impression et l'enregistrement en PDF, réservé aux présidents et trésoriers actifs d'une tontine Pro.",
        responses={
            200: {"type": "string", "description": "Relevé HTML imprimable"},
            403: {"description": "Export réservé aux rôles autorisés et à l'offre Pro"},
            404: {"description": "Tontine introuvable"},
        },
    )
    def get(self, request, tontine_id):
        adhesion, erreur = _obtenir_adhesion_exportable(request.user, tontine_id)
        if erreur:
            return erreur

        cotisations = Cotisation.objects.filter(
            cycle__tontine_id=tontine_id,
            adhesion__statut=Adhesion.Statut.ACTIF,
        ).select_related("cycle", "adhesion__utilisateur").order_by("cycle__numero", "adhesion_id")
        lignes = []
        for cotisation in cotisations:
            telephone = cotisation.adhesion.utilisateur.telephone
            lignes.append(
                {
                    "cycle": cotisation.cycle.numero,
                    "echeance": cotisation.cycle.date_limite,
                    "membre": cotisation.adhesion.utilisateur.nom
                    or f"Membre ···{telephone[-4:]}",
                    "role": cotisation.adhesion.role,
                    "mains": cotisation.adhesion.mains,
                    "montant_du": cotisation.montant_du,
                    "montant_paye": cotisation.montant_paye,
                    "statut": cotisation.statut,
                }
            )
        contenu = render_to_string(
            "finances/export_cotisations.html",
            {"tontine": adhesion.tontine, "lignes": lignes},
            request=request,
        )
        reponse = HttpResponse(contenu, content_type="text/html; charset=utf-8")
        reponse["Content-Disposition"] = f'inline; filename="tontine-{tontine_id}-cotisations.html"'
        reponse["Cache-Control"] = "private, no-store"
        return reponse


def _cellule_csv(valeur):
    texte = str(valeur)
    if texte.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return f"'{texte}"
    return texte
