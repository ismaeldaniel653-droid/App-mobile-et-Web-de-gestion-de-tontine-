from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from apps.utilisateurs.models import Utilisateur, CodeOtp, Consentement
admin.site.register(Utilisateur, UserAdmin)
admin.site.register(CodeOtp)
admin.site.register(Consentement)
from django.http import HttpResponse
from django.urls import include, path
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework.permissions import AllowAny
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

def accueil(request):
    html = """
    <html><head><title>Vakoa - Tontine</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
      body{font-family:Arial;text-align:center;padding:40px;background:#f0f4ff}
      h1{color:#1e3a8a;font-size:32px}
      p{color:#333}
      a{display:block;margin:12px auto;padding:15px;max-width:300px;
        background:#1e3a8a;color:white;text-decoration:none;border-radius:12px;font-weight:bold}
      .vert{background:#16a34a}
    </style></head>
    <body>
      <h1>👋 Bienvenue sur Vakoa</h1>
      <p>API de suivi et d'organisation des tontines</p>
      <p><b>Demo privee :</b> +237682284695</p>
      <a href="/api/docs/">📱 Tester la Demo / API</a>
      <a href="/admin/">🔐 Admin - Se connecter</a>
      <a href="/api/sante/">💚 Verifier que le site est en ligne</a>
    </body></html>
    """
    return HttpResponse(html)

class VueSante(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        responses=inline_serializer(
            name="ReponseSante",
            fields={"statut": serializers.CharField()},
        )
    )
    def get(self, request):
        return Response({"statut": "ok", "version": "1.0.0"})

urlpatterns = [
    path("", accueil, name="accueil"),
    path("admin/", admin.site.urls),
    path("api/sante/", VueSante.as_view(), name="sante"),
    path("api/auth/", include("apps.utilisateurs.urls")),
    path("api/", include("apps.tontines.urls")),
    path("api/", include("apps.finances.urls")),
    path("api/", include("apps.couverture.urls")),
    path("api/schema/", SpectacularAPIView.as_view(permission_classes=[AllowAny]), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[AllowAny]), name="swagger-ui"),
]
