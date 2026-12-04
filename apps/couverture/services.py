from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.utils import timezone

from apps.finances.models import Cotisation
from apps.tontines.models import Adhesion, Cycle, Tontine

from .models import Defaut, DemandePonctionReserve, MouvementReserve, RepartitionDefaut


class ConflitCouverture(Exception):
    pass


def calculer_contribution_reserve(montant_encaisse, pourcentage_reserve):
    """Calcule la contribution vers la caisse de réserve."""
    if montant_encaisse < 0:
        raise ValueError("Le montant encaissé ne peut pas être négatif.")
    if pourcentage_reserve < 0:
        raise ValueError("Le pourcentage de réserve ne peut pas être négatif.")
    return int((montant_encaisse * pourcentage_reserve) / 100)


def calculer_couverture(montant_manquant, solde_reserve, membres, mode_repartition):
    """Calcule la répartition du manque après usage de la réserve."""
    if montant_manquant < 0:
        raise ValueError("Le montant manquant ne peut pas être négatif.")
    if solde_reserve < 0:
        raise ValueError("Le solde de réserve ne peut pas être négatif.")
    if not membres:
        return []

    montant_a_couvrir = max(0, montant_manquant - min(solde_reserve, montant_manquant))
    if montant_a_couvrir == 0:
        return [0 for _ in membres]

    if mode_repartition == "selon_mains":
        total_mains = sum(membres)
        if total_mains == 0:
            raise ValueError("Impossible de repartir selon les mains : aucun membre n'en possede.")
        parts = []
        for index, mains in enumerate(membres):
            part = (montant_a_couvrir * mains) // total_mains
            parts.append(part)
        reste = montant_a_couvrir - sum(parts)
        for index in range(reste):
            parts[index] += 1
        return parts

    if mode_repartition != "egal":
        raise ValueError("Mode de répartition inconnu.")

    base = montant_a_couvrir // len(membres)
    reste = montant_a_couvrir % len(membres)
    return [base + (1 if i < reste else 0) for i in range(len(membres))]


def _obtenir_cycle_et_adhesion(tontine_id, cycle_id, adhesion_id):
    try:
        cycle = Cycle.objects.get(pk=cycle_id, tontine_id=tontine_id)
    except Cycle.DoesNotExist as erreur:
        raise LookupError("Cycle introuvable dans cette tontine.") from erreur

    try:
        adhesion_defaillante = Adhesion.objects.select_related("utilisateur").get(
            pk=adhesion_id,
            tontine_id=tontine_id,
            statut=Adhesion.Statut.ACTIF,
        )
    except Adhesion.DoesNotExist as erreur:
        raise LookupError("Adhesion active introuvable dans cette tontine.") from erreur

    return cycle, adhesion_defaillante


def _solde_reserve_disponible(tontine_id, exclure_demande_id=None):
    mouvements = MouvementReserve.objects.filter(tontine_id=tontine_id)
    soldes = mouvements.aggregate(
        entrees=Sum("montant", filter=Q(sens=MouvementReserve.Sens.ENTREE)),
        sorties=Sum("montant", filter=Q(sens=MouvementReserve.Sens.SORTIE)),
    )
    solde = (soldes["entrees"] or 0) - (soldes["sorties"] or 0)
    demandes = DemandePonctionReserve.objects.filter(
        defaut__cycle__tontine_id=tontine_id,
        statut=DemandePonctionReserve.Statut.EN_ATTENTE,
    )
    if exclure_demande_id is not None:
        demandes = demandes.exclude(pk=exclure_demande_id)
    montant_reserve = demandes.aggregate(total=Sum("montant"))["total"] or 0
    return max(0, solde - montant_reserve)


def _ponctions_en_attente(tontine_id, exclure_demande_id=None):
    demandes = DemandePonctionReserve.objects.filter(
        defaut__cycle__tontine_id=tontine_id,
        statut=DemandePonctionReserve.Statut.EN_ATTENTE,
    )
    if exclure_demande_id is not None:
        demandes = demandes.exclude(pk=exclure_demande_id)
    return demandes.aggregate(total=Sum("montant"))["total"] or 0


def _plafond_reserve_cycle(cycle):
    return cycle.montant_a_verser or cycle.tontine.montant_cotisation


def _calculer_simulation(cycle, adhesion_defaillante, mode_repartition):
    cotisation = (
        Cotisation.objects.filter(cycle=cycle, adhesion=adhesion_defaillante)
        .prefetch_related("paiements")
        .first()
    )
    if cotisation is None:
        raise LookupError("Cotisation introuvable pour ce cycle et ce membre.")

    montant_paye_registre = sum(paiement.montant for paiement in cotisation.paiements.all())
    montant_paye = max(montant_paye_registre, cotisation.montant_paye)
    montant_penalites = cotisation.penalites.aggregate(total=Sum("montant"))["total"] or 0
    montant_manquant = max(0, cotisation.montant_du + montant_penalites - montant_paye)
    if montant_manquant == 0:
        raise ValueError("Aucun montant manquant à couvrir pour cette cotisation.")

    ponctions_en_attente = _ponctions_en_attente(cycle.tontine_id)
    solde_reserve = min(
        _solde_reserve_disponible(cycle.tontine_id),
        max(0, _plafond_reserve_cycle(cycle) - ponctions_en_attente),
    )
    adhesions = list(
        Adhesion.objects.filter(
            tontine_id=cycle.tontine_id,
            statut=Adhesion.Statut.ACTIF,
        )
        .exclude(pk=adhesion_defaillante.pk)
        .select_related("utilisateur")
        .order_by("pk")
    )
    montant_a_repartir = max(0, montant_manquant - min(solde_reserve, montant_manquant))
    if montant_a_repartir and not adhesions:
        raise ValueError("Aucun autre membre actif ne peut contribuer à la couverture.")

    parts = calculer_couverture(
        montant_manquant,
        solde_reserve,
        [adhesion.mains for adhesion in adhesions],
        mode_repartition,
    )
    return {
        "cycle_id": cycle.pk,
        "adhesion_defaillante_id": adhesion_defaillante.pk,
        "nom_membre_defaillant": adhesion_defaillante.utilisateur.nom or "Membre",
        "montant_manquant": montant_manquant,
        "reserve_disponible": solde_reserve,
        "reserve_utilisee": min(solde_reserve, montant_manquant),
        "reste_a_repartir": montant_a_repartir,
        "mode_repartition": mode_repartition,
        "repartitions": [
            {
                "adhesion_id": adhesion.pk,
                "nom": adhesion.utilisateur.nom or "Membre",
                "mains": adhesion.mains,
                "montant": montant,
            }
            for adhesion, montant in zip(adhesions, parts)
        ],
        "double_validation_requise": min(solde_reserve, montant_manquant) > 0,
    }


def simuler_couverture_tontine(tontine_id, cycle_id, adhesion_id, mode_repartition):
    cycle, adhesion_defaillante = _obtenir_cycle_et_adhesion(
        tontine_id,
        cycle_id,
        adhesion_id,
    )
    return _calculer_simulation(cycle, adhesion_defaillante, mode_repartition)


def _creer_repartitions(defaut, repartitions):
    for repartition in repartitions:
        if repartition["montant"] > 0:
            RepartitionDefaut.objects.create(
                defaut=defaut,
                adhesion_id=repartition["adhesion_id"],
                montant_du=repartition["montant"],
            )


@transaction.atomic
def declarer_defaut_tontine(
    tontine_id,
    cycle_id,
    adhesion_id,
    mode_repartition,
    motif,
    utilisateur,
):
    try:
        tontine = Tontine.objects.select_for_update().get(pk=tontine_id)
    except Tontine.DoesNotExist as erreur:
        raise LookupError("Tontine introuvable.") from erreur

    adhesion_tresorier = Adhesion.objects.filter(
        tontine=tontine,
        utilisateur=utilisateur,
        role=Adhesion.Role.TRESORIER,
        statut=Adhesion.Statut.ACTIF,
    ).exists()
    if not adhesion_tresorier:
        raise PermissionError("Seul le tresorier actif peut declarer un defaut.")

    cycle, adhesion_defaillante = _obtenir_cycle_et_adhesion(
        tontine_id,
        cycle_id,
        adhesion_id,
    )
    if Defaut.objects.filter(cycle=cycle, adhesion=adhesion_defaillante).exclude(
        statut=Defaut.Statut.ANNULE
    ).exists():
        raise ConflitCouverture("Un defaut actif existe deja pour ce membre et ce cycle.")

    simulation = _calculer_simulation(cycle, adhesion_defaillante, mode_repartition)
    try:
        defaut = Defaut.objects.create(
            cycle=cycle,
            adhesion=adhesion_defaillante,
            montant_manquant=simulation["montant_manquant"],
            mode_repartition=mode_repartition,
        )
    except IntegrityError as erreur:
        raise ConflitCouverture("Un defaut actif existe deja pour ce membre et ce cycle.") from erreur

    demande_ponction = None
    if simulation["reserve_utilisee"] > 0:
        demande_ponction = DemandePonctionReserve.objects.create(
            defaut=defaut,
            montant=simulation["reserve_utilisee"],
            motif=motif,
            propose_par=utilisateur,
        )
    else:
        _creer_repartitions(defaut, simulation["repartitions"])

    from apps.audit.services import journaliser

    journaliser(
        "declaration_defaut",
        f"defaut:{defaut.pk}",
        utilisateur=utilisateur,
        nouvelle_valeur=f"{simulation['montant_manquant']} FCFA",
    )
    return {
        **simulation,
        "defaut_id": defaut.pk,
        "statut_defaut": defaut.statut,
        "demande_ponction": (
            {
                "id": demande_ponction.pk,
                "montant": demande_ponction.montant,
                "motif": demande_ponction.motif,
                "statut": demande_ponction.statut,
            }
            if demande_ponction
            else None
        ),
    }


@transaction.atomic
def decider_ponction_reserve(tontine_id, demande_id, decision, utilisateur):
    if decision not in {"approuver", "refuser"}:
        raise ValueError("Decision de ponction inconnue.")

    try:
        tontine = Tontine.objects.select_for_update().get(pk=tontine_id)
    except Tontine.DoesNotExist as erreur:
        raise LookupError("Tontine introuvable.") from erreur

    try:
        demande = (
            DemandePonctionReserve.objects.select_for_update()
            .select_related("defaut__cycle", "defaut__adhesion")
            .get(pk=demande_id, defaut__cycle__tontine=tontine)
        )
    except DemandePonctionReserve.DoesNotExist as erreur:
        raise LookupError("Demande de ponction introuvable.") from erreur

    est_president = Adhesion.objects.filter(
        tontine=tontine,
        utilisateur=utilisateur,
        role=Adhesion.Role.PRESIDENT,
        statut=Adhesion.Statut.ACTIF,
    ).exists()
    if not est_president:
        raise PermissionError("Seul le president actif peut decider une ponction.")
    if demande.propose_par_id == utilisateur.pk:
        raise PermissionError("Le tresorier qui propose ne peut pas valider sa propre demande.")
    if demande.statut != DemandePonctionReserve.Statut.EN_ATTENTE:
        raise ConflitCouverture("Cette demande a deja ete traitee.")

    est_tresorier = Adhesion.objects.filter(
        tontine=tontine,
        utilisateur_id=demande.propose_par_id,
        role=Adhesion.Role.TRESORIER,
        statut=Adhesion.Statut.ACTIF,
    ).exists()
    if not est_tresorier:
        raise ValueError("Le tresorier initiateur n'est plus actif dans cette tontine.")

    if decision == "refuser":
        demande.statut = DemandePonctionReserve.Statut.REFUSEE
        demande.decide_par = utilisateur
        demande.date_decision = timezone.now()
        demande.save(update_fields=["statut", "decide_par", "date_decision"])
        defaut = demande.defaut
        defaut.statut = Defaut.Statut.ANNULE
        defaut.save(update_fields=["statut"])
        from apps.audit.services import journaliser

        journaliser(
            "refus_ponction_reserve",
            f"demande_ponction:{demande.pk}",
            utilisateur=utilisateur,
            nouvelle_valeur=demande.motif,
        )
        return demande

    cycle = demande.defaut.cycle
    ponctions_en_attente = _ponctions_en_attente(
        tontine_id,
        exclure_demande_id=demande.pk,
    )
    disponible = min(
        _solde_reserve_disponible(tontine_id, exclure_demande_id=demande.pk),
        max(0, _plafond_reserve_cycle(cycle) - ponctions_en_attente),
    )
    if demande.montant > disponible:
        raise ValueError("Le solde disponible ne permet plus cette ponction.")

    MouvementReserve.objects.create(
        tontine=tontine,
        cycle=cycle,
        sens=MouvementReserve.Sens.SORTIE,
        montant=demande.montant,
        motif=demande.motif,
        enregistre_par=utilisateur,
    )
    montant_a_repartir = max(0, demande.defaut.montant_manquant - demande.montant)
    adhesions = list(
        Adhesion.objects.filter(tontine=tontine, statut=Adhesion.Statut.ACTIF)
        .exclude(pk=demande.defaut.adhesion_id)
        .select_related("utilisateur")
        .order_by("pk")
    )
    if montant_a_repartir and not adhesions:
        raise ValueError("Aucun autre membre actif ne peut contribuer à la couverture.")
    parts = calculer_couverture(
        montant_a_repartir,
        0,
        [adhesion.mains for adhesion in adhesions],
        demande.defaut.mode_repartition,
    )
    repartitions = [
        {
            "adhesion_id": adhesion.pk,
            "montant": montant,
        }
        for adhesion, montant in zip(adhesions, parts)
    ]
    _creer_repartitions(demande.defaut, repartitions)
    demande.statut = DemandePonctionReserve.Statut.APPROUVEE
    demande.decide_par = utilisateur
    demande.date_decision = timezone.now()
    demande.save(update_fields=["statut", "decide_par", "date_decision"])
    defaut = demande.defaut
    defaut.statut = (
        Defaut.Statut.TRAITE
        if montant_a_repartir == 0
        else Defaut.Statut.OUVERT
    )
    defaut.save(update_fields=["statut"])

    from apps.audit.services import journaliser

    journaliser(
        "approbation_ponction_reserve",
        f"demande_ponction:{demande.pk}",
        utilisateur=utilisateur,
        nouvelle_valeur=f"{demande.montant} FCFA - {demande.motif}",
    )
    return demande
