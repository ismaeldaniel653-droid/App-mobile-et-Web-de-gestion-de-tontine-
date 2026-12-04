from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.tontines.models import Invitation, Tontine
from apps.utilisateurs.models import Utilisateur


@pytest.mark.django_db
def test_apercu_invitation_retourne_uniquement_les_informations_generales():
    president = Utilisateur.objects.create(telephone="+237690000777")
    tontine = Tontine.objects.create(
        nom="Njangi test",
        montant_cotisation=5000,
        frequence="mensuelle",
        nombre_mains_total=5,
        mode_passage="ordre_fixe",
        pourcentage_reserve=10,
        date_debut=timezone.now().date(),
        cree_par=president,
    )
    invitation = Invitation.objects.create(
        tontine=tontine,
        jeton="jeton-apercu-public",
        expire_le=timezone.now() + timedelta(days=1),
    )

    reponse = APIClient().get(reverse("apercu_invitation", args=[invitation.jeton]))

    assert reponse.status_code == 200
    assert reponse.json() == {
        "nom_tontine": "Njangi test",
        "montant_cotisation": 5000,
        "frequence": "mensuelle",
        "offre": "freemium",
    }


@pytest.mark.django_db
def test_apercu_invitation_expiree_est_introuvable():
    president = Utilisateur.objects.create(telephone="+237690000778")
    tontine = Tontine.objects.create(
        nom="Njangi expire",
        montant_cotisation=5000,
        date_debut=timezone.now().date(),
        cree_par=president,
    )
    invitation = Invitation.objects.create(
        tontine=tontine,
        jeton="jeton-apercu-expire",
        expire_le=timezone.now() - timedelta(seconds=1),
    )

    reponse = APIClient().get(reverse("apercu_invitation", args=[invitation.jeton]))

    assert reponse.status_code == 404
