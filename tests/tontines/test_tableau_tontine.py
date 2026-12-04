import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.finances.models import Cotisation
from apps.tontines.models import Adhesion, Cycle, Tontine
from apps.utilisateurs.models import Utilisateur


@pytest.mark.django_db
def test_detail_tontine_fournit_les_indicateurs_et_cotisations_du_cycle():
    president = Utilisateur.objects.create(telephone="+237690000811", nom="Presidente")
    membre = Utilisateur.objects.create(telephone="+237690000812", nom="Membre Test")
    tontine = Tontine.objects.create(
        nom="Tontine tableau",
        montant_cotisation=5000,
        frequence="mensuelle",
        nombre_mains_total=2,
        pourcentage_reserve=10,
        date_debut=timezone.now().date(),
        cree_par=president,
    )
    adhesion_presidente = Adhesion.objects.create(
        utilisateur=president,
        tontine=tontine,
        role=Adhesion.Role.PRESIDENT,
        mains=1,
    )
    adhesion_membre = Adhesion.objects.create(
        utilisateur=membre,
        tontine=tontine,
        role=Adhesion.Role.MEMBRE,
        mains=1,
    )
    cycle = Cycle.objects.create(
        tontine=tontine,
        numero=1,
        date_limite=timezone.now().date(),
        montant_a_verser=10000,
        statut=Cycle.Statut.OUVERT,
    )
    Cotisation.objects.create(
        cycle=cycle,
        adhesion=adhesion_presidente,
        montant_du=5000,
        montant_paye=5000,
        statut=Cotisation.Statut.PAYE,
    )
    Cotisation.objects.create(
        cycle=cycle,
        adhesion=adhesion_membre,
        montant_du=5000,
        montant_paye=2000,
        statut=Cotisation.Statut.PARTIEL,
    )
    client = APIClient()
    client.force_authenticate(user=president)

    reponse = client.get(reverse("tontine_detail", args=[tontine.pk]))

    assert reponse.status_code == 200
    donnees = reponse.json()
    assert donnees["role_utilisateur"] == "president"
    assert donnees["cycle_actuel"]["numero"] == 1
    assert donnees["cycle_actuel"]["montant_encaisse"] == 7000
    assert donnees["caisse_reserve"] == 0
    assert len(donnees["membres"]) == 2
    assert {membre["statut_cotisation"] for membre in donnees["membres"]} == {"paye", "partiel"}


@pytest.mark.django_db
def test_liste_tontines_ne_retourne_que_les_adhesions_actives():
    utilisateur = Utilisateur.objects.create(telephone="+237690000813")
    tontine = Tontine.objects.create(
        nom="Adhesion suspendue",
        montant_cotisation=1000,
        date_debut=timezone.now().date(),
        cree_par=utilisateur,
    )
    Adhesion.objects.create(
        utilisateur=utilisateur,
        tontine=tontine,
        statut=Adhesion.Statut.SUSPENDU,
    )
    client = APIClient()
    client.force_authenticate(user=utilisateur)

    reponse = client.get(reverse("tontines_liste"))

    assert reponse.status_code == 200
    assert reponse.json() == []


@pytest.mark.django_db
def test_liste_tontines_compte_tous_les_membres_actifs():
    president = Utilisateur.objects.create(telephone="+237690000814")
    membre = Utilisateur.objects.create(telephone="+237690000815")
    tontine = Tontine.objects.create(
        nom="Comptage des membres",
        montant_cotisation=1000,
        date_debut=timezone.now().date(),
        cree_par=president,
    )
    Adhesion.objects.create(utilisateur=president, tontine=tontine, role=Adhesion.Role.PRESIDENT)
    Adhesion.objects.create(utilisateur=membre, tontine=tontine, role=Adhesion.Role.MEMBRE)
    client = APIClient()
    client.force_authenticate(user=president)

    reponse = client.get(reverse("tontines_liste"))

    assert reponse.status_code == 200
    assert reponse.json()[0]["nombre_membres_actifs"] == 2
    assert reponse.json()[0]["role_utilisateur"] == "president"
