import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.finances.models import Cotisation, Paiement
from apps.finances.services import calculer_solde
from apps.tontines.models import Adhesion, Cycle, Tontine
from apps.utilisateurs.models import Utilisateur


@pytest.fixture
def contexte_api_paiement():
    president = Utilisateur.objects.create(telephone="+237690000921")
    tresorier = Utilisateur.objects.create(telephone="+237690000922")
    membre = Utilisateur.objects.create(telephone="+237690000923")
    tontine = Tontine.objects.create(
        nom="Tontine API paiement",
        montant_cotisation=5000,
        date_debut=timezone.now().date(),
        cree_par=president,
    )
    Adhesion.objects.create(
        utilisateur=president,
        tontine=tontine,
        role=Adhesion.Role.PRESIDENT,
    )
    Adhesion.objects.create(
        utilisateur=tresorier,
        tontine=tontine,
        role=Adhesion.Role.TRESORIER,
    )
    adhesion_membre = Adhesion.objects.create(
        utilisateur=membre,
        tontine=tontine,
        role=Adhesion.Role.MEMBRE,
    )
    cycle = Cycle.objects.create(
        tontine=tontine,
        numero=1,
        date_limite=timezone.now().date(),
        montant_a_verser=5000,
        statut=Cycle.Statut.OUVERT,
    )
    cotisation = Cotisation.objects.create(
        cycle=cycle,
        adhesion=adhesion_membre,
        montant_du=5000,
        statut=Cotisation.Statut.ABSENT,
    )
    return tontine, president, tresorier, membre, cotisation


@pytest.mark.django_db
def test_seul_le_tresorier_peut_enregistrer_un_paiement(contexte_api_paiement):
    tontine, president, _, _, cotisation = contexte_api_paiement
    client = APIClient()
    client.force_authenticate(user=president)

    reponse = client.post(
        reverse("enregistrer_paiement", args=[tontine.pk, cotisation.pk]),
        {"montant": 1000, "mode": "cash"},
        format="json",
    )

    assert reponse.status_code == 403
    assert Paiement.objects.count() == 0


@pytest.mark.django_db
def test_tresorier_enregistre_paiement_et_un_membre_verifie_le_recu(contexte_api_paiement):
    tontine, _, tresorier, membre, cotisation = contexte_api_paiement
    client = APIClient()
    client.force_authenticate(user=tresorier)

    reponse_paiement = client.post(
        reverse("enregistrer_paiement", args=[tontine.pk, cotisation.pk]),
        {"montant": 2000, "mode": "cash"},
        format="json",
    )

    assert reponse_paiement.status_code == 201
    donnees_recu = reponse_paiement.json()
    assert donnees_recu["montant"] == 2000
    assert len(donnees_recu["code_verification"]) == 6
    cotisation.refresh_from_db()
    assert cotisation.montant_paye == 2000
    assert cotisation.statut == Cotisation.Statut.PARTIEL
    assert calculer_solde(cotisation.adhesion) == 2000

    client.force_authenticate(user=membre)
    reponse_verification = client.get(
        reverse("verifier_recu_tontine", args=[tontine.pk]),
        {"code": donnees_recu["code_verification"]},
    )

    assert reponse_verification.status_code == 200
    assert reponse_verification.json()["valide"] is True
    assert reponse_verification.json()["recu"]["id"] == donnees_recu["id"]


@pytest.mark.django_db
def test_paiement_superieur_au_reste_du_est_refuse(contexte_api_paiement):
    tontine, _, tresorier, _, cotisation = contexte_api_paiement
    client = APIClient()
    client.force_authenticate(user=tresorier)

    reponse = client.post(
        reverse("enregistrer_paiement", args=[tontine.pk, cotisation.pk]),
        {"montant": 5001, "mode": "cash"},
        format="json",
    )

    assert reponse.status_code == 400
    assert Paiement.objects.count() == 0


@pytest.mark.django_db
def test_reessai_idempotent_ne_cree_pas_un_second_paiement(contexte_api_paiement):
    tontine, _, tresorier, _, cotisation = contexte_api_paiement
    client = APIClient()
    client.force_authenticate(user=tresorier)
    url = reverse("enregistrer_paiement", args=[tontine.pk, cotisation.pk])
    cle = "9caa4de9-f39d-4c36-a97c-f88f0325229e"

    premier = client.post(
        url,
        {"montant": 2000, "mode": "cash"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=cle,
    )
    reessai = client.post(
        url,
        {"montant": 2000, "mode": "cash"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=cle,
    )
    conflit = client.post(
        url,
        {"montant": 1500, "mode": "cash"},
        format="json",
        HTTP_IDEMPOTENCY_KEY=cle,
    )

    assert premier.status_code == 201
    assert reessai.status_code == 201
    assert reessai.json()["id"] == premier.json()["id"]
    assert reessai.json()["code_verification"] == premier.json()["code_verification"]
    assert conflit.status_code == 409
    assert Paiement.objects.count() == 1
    cotisation.refresh_from_db()
    assert cotisation.montant_paye == 2000


@pytest.mark.django_db
def test_cle_idempotence_mal_formee_est_refusee(contexte_api_paiement):
    tontine, _, tresorier, _, cotisation = contexte_api_paiement
    client = APIClient()
    client.force_authenticate(user=tresorier)

    reponse = client.post(
        reverse("enregistrer_paiement", args=[tontine.pk, cotisation.pk]),
        {"montant": 1000, "mode": "cash"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="pas-un-uuid",
    )

    assert reponse.status_code == 400
    assert Paiement.objects.count() == 0


@pytest.mark.django_db
def test_code_falsifie_est_refuse_et_une_personne_exterieure_ne_peut_pas_verifier(contexte_api_paiement):
    tontine, _, tresorier, _, cotisation = contexte_api_paiement
    client = APIClient()
    client.force_authenticate(user=tresorier)
    reponse_paiement = client.post(
        reverse("enregistrer_paiement", args=[tontine.pk, cotisation.pk]),
        {"montant": 1000, "mode": "cash"},
        format="json",
    )
    assert reponse_paiement.status_code == 201

    code_recu = reponse_paiement.json()["code_verification"]
    code_falsifie = "000000" if code_recu != "000000" else "000001"
    reponse_falsifie = client.get(
        reverse("verifier_recu_tontine", args=[tontine.pk]),
        {"code": code_falsifie},
    )
    assert reponse_falsifie.status_code == 200
    assert reponse_falsifie.json()["valide"] is False

    exterieur = Utilisateur.objects.create(telephone="+237690000924")
    client.force_authenticate(user=exterieur)
    reponse_exterieur = client.get(
        reverse("verifier_recu_tontine", args=[tontine.pk]),
        {"code": reponse_paiement.json()["code_verification"]},
    )
    assert reponse_exterieur.status_code == 403


@pytest.mark.django_db
def test_exports_csv_pdf_sont_reserves_a_pro_et_protegent_les_cellules(contexte_api_paiement):
    tontine, _, tresorier, membre, _ = contexte_api_paiement
    membre.nom = " =1+1<script>alert(1)</script>"
    membre.save(update_fields=["nom"])
    url = reverse("exporter_cotisations", args=[tontine.pk])
    url_pdf = reverse("imprimer_cotisations", args=[tontine.pk])
    client = APIClient()
    client.force_authenticate(user=tresorier)

    reponse_freemium = client.get(url)
    reponse_pdf_freemium = client.get(url_pdf)
    assert reponse_freemium.status_code == 403
    assert reponse_pdf_freemium.status_code == 403

    tontine.offre = Tontine.Offre.PRO
    tontine.save(update_fields=["offre"])
    reponse_pro = client.get(url)
    reponse_pdf_pro = client.get(url_pdf)

    assert reponse_pro.status_code == 200
    assert "attachment;" in reponse_pro["Content-Disposition"]
    assert "' =1+1<script>" in reponse_pro.content.decode("utf-8-sig")
    assert reponse_pdf_pro.status_code == 200
    assert reponse_pdf_pro["Content-Type"].startswith("text/html")
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in reponse_pdf_pro.content.decode("utf-8")

    client.force_authenticate(user=membre)
    reponse_membre = client.get(url)
    reponse_pdf_membre = client.get(url_pdf)
    assert reponse_membre.status_code == 403
    assert reponse_pdf_membre.status_code == 403
