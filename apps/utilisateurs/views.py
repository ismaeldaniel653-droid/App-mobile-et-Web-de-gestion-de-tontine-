import time
from urllib.parse import urlsplit

from django.conf import settings
from drf_spectacular.utils import OpenApiExample, extend_schema, inline_serializer
from django.core.cache import cache
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView
from rest_framework.throttling import BaseThrottle

from .serializers import DemandeCodeSerializer, VerificationCodeSerializer
from .services import ErreurAuthentification, demander_code, verifier_code


class LimitateurDebitIp(BaseThrottle):
    def allow_request(self, request, view):
        identifiant = self.get_ident(request)
        scope = getattr(view, "throttle_scope", None)
        if identifiant is None or scope is None:
            return True

        taux = api_settings.DEFAULT_THROTTLE_RATES.get(scope)
        if not taux:
            return True

        nombre, unite = taux.split("/")
        durees = {"minute": 60, "hour": 3600, "day": 86400}
        duree = durees.get(unite)
        if duree is None:
            return True

        cle = f"limite_ip_{scope}_{identifiant}"
        maintenant = time.time()
        historique = [instant for instant in cache.get(cle, []) if maintenant - instant < duree]
        if len(historique) >= int(nombre):
            cache.set(cle, historique, timeout=duree)
            return False

        historique.append(maintenant)
        cache.set(cle, historique, timeout=duree)
        return True

    def get_ident(self, request):
        return request.META.get("REMOTE_ADDR") or request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()


class VueDemanderCode(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LimitateurDebitIp]
    throttle_scope = "otp_demande"

    @extend_schema(
        request=DemandeCodeSerializer,
        responses={
            200: inline_serializer(
                name="ReponseDemandeCode",
                fields={
                    "statut": serializers.CharField(),
                    "code_test": serializers.CharField(required=False),
                },
            ),
            400: inline_serializer(
                name="ErreurDemandeCode",
                fields={"erreur": serializers.CharField()},
            ),
            429: inline_serializer(
                name="LimiteDemandeCode",
                fields={"erreur": serializers.CharField()},
            ),
        },
        description=(
            "Envoie un code de connexion via la passerelle configuree. En mode "
            "developpement local, le code peut etre retourne pour faciliter les tests."
        ),
        examples=[
            OpenApiExample(
                "Demande de code",
                value={"telephone": "+237690000123"},
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = DemandeCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            code = demander_code(serializer.validated_data["telephone"])
        except ErreurAuthentification as erreur:
            return Response({"erreur": erreur.message}, status=erreur.statut_http)

        adresse = request.META.get("REMOTE_ADDR")
        hote = urlsplit(f"//{request.get_host()}").hostname
        requete_locale = (
            adresse in {"127.0.0.1", "::1"}
            and hote in {"localhost", "127.0.0.1", "::1"}
        )
        requete_emulateur_android = adresse == "10.0.2.15" and hote == "10.0.2.2"
        if (
            settings.DEBUG
            and settings.OTP_RETOURNER_CODE_TEST
            and (requete_locale or requete_emulateur_android)
        ):
            return Response({"statut": "code_test", "code_test": code})
        return Response({"statut": "code_envoye"})


class VueVerifierCode(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "otp_verification"
    throttle_classes = [LimitateurDebitIp]
    @extend_schema(
        request=VerificationCodeSerializer,
        responses={
            200: inline_serializer(
                name="ReponseVerificationCode",
                fields={
                    "acces": serializers.CharField(),
                    "rafraichissement": serializers.CharField(),
                    "utilisateur": inline_serializer(
                        name="UtilisateurAuthentifie",
                        fields={
                            "id": serializers.IntegerField(),
                            "telephone": serializers.CharField(),
                            "nom": serializers.CharField(),
                            "ville": serializers.CharField(),
                            "langue": serializers.CharField(),
                            "statut": serializers.CharField(),
                        },
                    ),
                },
            ),
            400: inline_serializer(
                name="ErreurVerificationCode",
                fields={"erreur": serializers.CharField()},
            ),
            429: inline_serializer(
                name="LimiteVerificationCode",
                fields={"erreur": serializers.CharField()},
            ),
            403: inline_serializer(
                name="CompteSuspendu",
                fields={"erreur": serializers.CharField()},
            ),
        },
        description="Verifie le code, enregistre le consentement et renvoie les jetons JWT. Un compte inactif ou suspendu est refuse.",
        examples=[
            OpenApiExample(
                "Verification du code",
                value={
                    "telephone": "+237690000123",
                    "code": "123456",
                    "version_consentement": "v1",
                    "type_consentement": "conditions_utilisation",
                },
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = VerificationCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            resultat = verifier_code(**serializer.validated_data)
        except ErreurAuthentification as erreur:
            return Response({"erreur": erreur.message}, status=erreur.statut_http)
        return Response(resultat, status=status.HTTP_200_OK)
