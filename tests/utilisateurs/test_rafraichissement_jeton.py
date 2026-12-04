import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.utilisateurs.models import Utilisateur


@pytest.mark.django_db
def test_rafraichir_jeton_retourne_un_nouveau_jeton_acces():
    utilisateur = Utilisateur.objects.create(telephone="+237690000901")
    jeton = RefreshToken.for_user(utilisateur)

    reponse = APIClient().post(
        reverse("rafraichir_jeton"),
        {"refresh": str(jeton)},
        format="json",
    )

    assert reponse.status_code == 200
    assert "access" in reponse.json()
