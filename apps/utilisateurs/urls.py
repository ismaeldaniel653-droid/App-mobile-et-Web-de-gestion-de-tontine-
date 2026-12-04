from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import VueDemanderCode, VueVerifierCode

urlpatterns = [
    path("demander-code/", VueDemanderCode.as_view(), name="demander_code"),
    path("verifier-code/", VueVerifierCode.as_view(), name="verifier_code"),
    path("rafraichir/", TokenRefreshView.as_view(), name="rafraichir_jeton"),
]