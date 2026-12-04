import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.couverture.models import (
    Defaut,
    DemandePonctionReserve,
    MouvementReserve,
    RepartitionDefaut,
)
from apps.finances.models import Cotisation
from apps.tontines.models import Adhesion, Cycle, Tontine
from apps.utilisateurs.models import Utilisateur


@pytest.fixture
def contexte_declaration_defaut(db):
    president = Utilisateur.objects.create(telephone="+237690000941", nom="Presidente")
    tresorier = Utilisateur.objects.create(telephone="+237690000942", nom="Tresorier")
    membre_defaillant = Utilisateur.objects.create(telephone="+237690000943", nom="Membre absent")
    membre = Utilisateur.objects.create(telephone="+237690000944", nom="Autre membre")
    tontine = Tontine.objects.create(
        nom="Declaration defaut",
        montant_cotisation=1000,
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
    adhesion_defaillante = Adhesion.objects.create(
        utilisateur=membre_defaillant,
        tontine=tontine,
        role=Adhesion.Role.MEMBRE,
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
        montant_a_verser=1000,
        statut=Cycle.Statut.OUVERT,
    )
    cotisation = Cotisation.objects.create(
        cycle=cycle,
        adhesion=adhesion_defaillante,
        montant_du=1000,
        montant_paye=200,
        statut=Cotisation.Statut.PARTIEL,
    )
    mouvement = MouvementReserve.objects.create(
        tontine=tontine,
        cycle=cycle,
        sens=MouvementReserve.Sens.ENTREE,
        montant=300,
        motif="Contribution existante",
        enregistre_par=president,
    )
    return {
        "president": president,
        "tresorier": tresorier,
        "tontine": tontine,
        "cycle": cycle,
        "adhesion_defaillante": adhesion_defaillante,
        "adhesion_membre": adhesion_membre,
        "cotisation": cotisation,
        "mouvement": mouvement,
    }


@pytest.mark.django_db
def test_tresorier_simule_couverture_sans_ecriture_financiere():
    president = Utilisateur.objects.create(telephone="+237690000931", nom="Presidente")
    tresorier = Utilisateur.objects.create(telephone="+237690000932", nom="Tresorier")
    membre_defaillant = Utilisateur.objects.create(telephone="+237690000933", nom="Membre absent")
    membre = Utilisateur.objects.create(telephone="+237690000934", nom="Autre membre")
    tontine = Tontine.objects.create(
        nom="Simulation couverture",
        montant_cotisation=1000,
        date_debut=timezone.now().date(),
        cree_par=president,
    )
    adhesion_president = Adhesion.objects.create(
        utilisateur=president,
        tontine=tontine,
        role=Adhesion.Role.PRESIDENT,
    )
    adhesion_tresorier = Adhesion.objects.create(
        utilisateur=tresorier,
        tontine=tontine,
        role=Adhesion.Role.TRESORIER,
    )
    adhesion_defaillante = Adhesion.objects.create(
        utilisateur=membre_defaillant,
        tontine=tontine,
        role=Adhesion.Role.MEMBRE,
    )
    Adhesion.objects.create(utilisateur=membre, tontine=tontine, role=Adhesion.Role.MEMBRE)
    cycle = Cycle.objects.create(
        tontine=tontine,
        numero=1,
        date_limite=timezone.now().date(),
        statut=Cycle.Statut.OUVERT,
    )
    cotisation = Cotisation.objects.create(
        cycle=cycle,
        adhesion=adhesion_defaillante,
        montant_du=1000,
        montant_paye=200,
        statut=Cotisation.Statut.PARTIEL,
    )
    MouvementReserve.objects.create(
        tontine=tontine,
        cycle=cycle,
        sens=MouvementReserve.Sens.ENTREE,
        montant=300,
        motif="Contribution existante",
        enregistre_par=president,
    )
    client = APIClient()
    url = reverse("simuler_couverture", args=[tontine.pk])
    donnees = {
        "cycle_id": cycle.pk,
        "adhesion_id": adhesion_defaillante.pk,
        "mode_repartition": "egal",
    }

    client.force_authenticate(user=president)
    assert client.post(url, donnees, format="json").status_code == 403

    client.force_authenticate(user=tresorier)
    reponse = client.post(url, donnees, format="json")

    assert reponse.status_code == 200
    resultat = reponse.json()
    assert resultat["montant_manquant"] == 800
    assert resultat["reserve_utilisee"] == 300
    assert resultat["reste_a_repartir"] == 500
    assert sum(part["montant"] for part in resultat["repartitions"]) == 500
    assert resultat["double_validation_requise"] is True
    assert Cotisation.objects.count() == 1
    assert MouvementReserve.objects.count() == 1


@pytest.mark.django_db
def test_simulation_refuse_un_cycle_dune_autre_tontine():
    tresorier = Utilisateur.objects.create(telephone="+237690000935")
    membre = Utilisateur.objects.create(telephone="+237690000936")
    tontine = Tontine.objects.create(
        nom="Tontine autorisee",
        montant_cotisation=1000,
        date_debut=timezone.now().date(),
        cree_par=tresorier,
    )
    Adhesion.objects.create(
        utilisateur=tresorier,
        tontine=tontine,
        role=Adhesion.Role.TRESORIER,
    )
    tontine_etrangere = Tontine.objects.create(
        nom="Tontine etrangere",
        montant_cotisation=1000,
        date_debut=timezone.now().date(),
        cree_par=membre,
    )
    adhesion_etrangere = Adhesion.objects.create(utilisateur=membre, tontine=tontine_etrangere)
    cycle_etranger = Cycle.objects.create(
        tontine=tontine_etrangere,
        numero=1,
        date_limite=timezone.now().date(),
    )
    Cotisation.objects.create(
        cycle=cycle_etranger,
        adhesion=adhesion_etrangere,
        montant_du=1000,
        statut=Cotisation.Statut.ABSENT,
    )
    client = APIClient()
    client.force_authenticate(user=tresorier)

    reponse = client.post(
        reverse("simuler_couverture", args=[tontine.pk]),
        {
            "cycle_id": cycle_etranger.pk,
            "adhesion_id": adhesion_etrangere.pk,
            "mode_repartition": "egal",
        },
        format="json",
    )

    assert reponse.status_code == 404


@pytest.mark.django_db
def test_ponction_reste_en_attente_jusqua_approbation_distincte_du_president(
    contexte_declaration_defaut,
):
    contexte = contexte_declaration_defaut
    tontine = contexte["tontine"]
    cycle = contexte["cycle"]
    adhesion = contexte["adhesion_defaillante"]
    client = APIClient()
    url_declaration = reverse("declarer_defaut", args=[tontine.pk])
    donnees = {
        "cycle_id": cycle.pk,
        "adhesion_id": adhesion.pk,
        "mode_repartition": "egal",
        "motif": "Absence confirmée au cycle",
    }
    client.force_authenticate(user=contexte["tresorier"])

    declaration = client.post(url_declaration, donnees, format="json")

    assert declaration.status_code == 201
    demande_id = declaration.json()["demande_ponction"]["id"]
    assert declaration.json()["reserve_utilisee"] == 300
    declaration_dupliquee = client.post(url_declaration, donnees, format="json")
    assert declaration_dupliquee.status_code == 409
    assert MouvementReserve.objects.filter(sens=MouvementReserve.Sens.SORTIE).count() == 0
    assert DemandePonctionReserve.objects.count() == 1
    assert RepartitionDefaut.objects.count() == 0

    url_decision = reverse("decider_ponction_reserve", args=[tontine.pk, demande_id])
    tentative_tresorier = client.post(
        url_decision,
        {"decision": "approuver"},
        format="json",
    )
    assert tentative_tresorier.status_code == 403

    url_liste = reverse("lister_ponctions_en_attente", args=[tontine.pk])
    client.force_authenticate(user=contexte["president"])
    demandes = client.get(url_liste)
    assert demandes.status_code == 200
    assert len(demandes.json()) == 1
    assert demandes.json()[0]["motif"] == donnees["motif"]

    approbation = client.post(
        url_decision,
        {"decision": "approuver"},
        format="json",
    )

    assert approbation.status_code == 200
    assert approbation.json()["statut"] == DemandePonctionReserve.Statut.APPROUVEE
    assert MouvementReserve.objects.filter(sens=MouvementReserve.Sens.SORTIE).count() == 1
    assert sum(RepartitionDefaut.objects.values_list("montant_du", flat=True)) == 500
    assert Defaut.objects.get(pk=declaration.json()["defaut_id"]).statut == Defaut.Statut.OUVERT
    assert client.post(url_decision, {"decision": "approuver"}, format="json").status_code == 409


@pytest.mark.django_db
def test_refus_ponction_annule_le_defaut_sans_sortie_de_reserve(contexte_declaration_defaut):
    contexte = contexte_declaration_defaut
    tontine = contexte["tontine"]
    client = APIClient()
    client.force_authenticate(user=contexte["tresorier"])
    declaration = client.post(
        reverse("declarer_defaut", args=[tontine.pk]),
        {
            "cycle_id": contexte["cycle"].pk,
            "adhesion_id": contexte["adhesion_defaillante"].pk,
            "mode_repartition": "egal",
            "motif": "Défaut à examiner",
        },
        format="json",
    )
    demande_id = declaration.json()["demande_ponction"]["id"]

    client.force_authenticate(user=contexte["president"])
    refus = client.post(
        reverse("decider_ponction_reserve", args=[tontine.pk, demande_id]),
        {"decision": "refuser"},
        format="json",
    )

    assert refus.status_code == 200
    assert refus.json()["statut"] == DemandePonctionReserve.Statut.REFUSEE
    assert Defaut.objects.get(pk=declaration.json()["defaut_id"]).statut == Defaut.Statut.ANNULE
    assert MouvementReserve.objects.filter(sens=MouvementReserve.Sens.SORTIE).count() == 0


@pytest.mark.django_db
def test_defaut_sans_ponction_cree_directement_les_repartitions(contexte_declaration_defaut):
    contexte = contexte_declaration_defaut
    contexte["mouvement"].delete()
    client = APIClient()
    client.force_authenticate(user=contexte["tresorier"])

    declaration = client.post(
        reverse("declarer_defaut", args=[contexte["tontine"].pk]),
        {
            "cycle_id": contexte["cycle"].pk,
            "adhesion_id": contexte["adhesion_defaillante"].pk,
            "mode_repartition": "egal",
            "motif": "Aucun solde de réserve",
        },
        format="json",
    )

    assert declaration.status_code == 201
    assert declaration.json()["demande_ponction"] is None
    assert RepartitionDefaut.objects.count() == 3
    assert sum(RepartitionDefaut.objects.values_list("montant_du", flat=True)) == 800


@pytest.mark.django_db
def test_ponctions_en_attente_respectent_le_plafond_dun_cycle(contexte_declaration_defaut):
    contexte = contexte_declaration_defaut
    contexte["mouvement"].montant = 5000
    contexte["mouvement"].save(update_fields=["montant"])
    Cotisation.objects.create(
        cycle=contexte["cycle"],
        adhesion=contexte["adhesion_membre"],
        montant_du=1000,
        statut=Cotisation.Statut.ABSENT,
    )
    client = APIClient()
    client.force_authenticate(user=contexte["tresorier"])
    url = reverse("declarer_defaut", args=[contexte["tontine"].pk])

    premiere = client.post(
        url,
        {
            "cycle_id": contexte["cycle"].pk,
            "adhesion_id": contexte["adhesion_defaillante"].pk,
            "mode_repartition": "egal",
            "motif": "Premier défaut",
        },
        format="json",
    )
    seconde = client.post(
        url,
        {
            "cycle_id": contexte["cycle"].pk,
            "adhesion_id": contexte["adhesion_membre"].pk,
            "mode_repartition": "egal",
            "motif": "Second défaut",
        },
        format="json",
    )

    assert premiere.status_code == 201
    assert seconde.status_code == 201
    assert premiere.json()["demande_ponction"]["montant"] == 800
    assert seconde.json()["demande_ponction"]["montant"] == 200
    assert sum(DemandePonctionReserve.objects.values_list("montant", flat=True)) == 1000
    assert MouvementReserve.objects.filter(sens=MouvementReserve.Sens.SORTIE).count() == 0
