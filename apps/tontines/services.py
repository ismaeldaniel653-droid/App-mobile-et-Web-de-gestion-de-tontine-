from datetime import timedelta

from django.db import transaction
from django.db.models import Case, Count, F, IntegerField, OuterRef, Q, Subquery, Sum, When
from django.utils import timezone

from .models import Adhesion, Cycle, Invitation, Tontine


@transaction.atomic
def creer_tontine(utilisateur, donnees):
    tontine = Tontine.objects.create(cree_par=utilisateur, **donnees)
    Adhesion.objects.create(
        utilisateur=utilisateur,
        tontine=tontine,
        role=Adhesion.Role.PRESIDENT,
        mains=1,
        statut=Adhesion.Statut.ACTIF,
    )
    from apps.finances.services import generer_cycles

    generer_cycles(tontine)
    return tontine


def lister_tontines_utilisateur(utilisateur):
    adhesions_actives = (
        Adhesion.objects.filter(
            tontine_id=OuterRef("pk"),
            statut=Adhesion.Statut.ACTIF,
        )
        .values("tontine_id")
        .annotate(total=Count("pk"))
        .values("total")[:1]
    )
    return (
        Tontine.objects.filter(
            adhesions__utilisateur=utilisateur,
            adhesions__statut=Adhesion.Statut.ACTIF,
        )
        .annotate(nombre_membres_actifs=Subquery(adhesions_actives, output_field=IntegerField()))
        .distinct()
    )


def creer_invitation_tontine(utilisateur, tontine, role_propose):
    adhesion = Adhesion.objects.filter(utilisateur=utilisateur, tontine=tontine).first()
    if adhesion is None or adhesion.role != "president":
        raise PermissionError("Seul le president peut inviter.")
    return Invitation.objects.create(
        tontine=tontine,
        jeton=str(__import__("uuid").uuid4()),
        role_propose=role_propose,
        expire_le=timezone.now() + timedelta(days=7),
        usage_unique=True,
    )


@transaction.atomic
def rejoindre_tontine_par_jeton(utilisateur, jeton):
    invitation = Invitation.objects.select_for_update().select_related("tontine").filter(jeton=jeton).first()
    if invitation is None:
        raise ValueError("Lien invalide.")
    Tontine.objects.select_for_update().get(pk=invitation.tontine_id)
    if invitation.expire_le <= timezone.now():
        raise ValueError("Lien expire.")
    if invitation.usage_unique and invitation.utilise_par is not None:
        raise ValueError("Lien deja utilise.")
    if Adhesion.objects.filter(utilisateur=utilisateur, tontine=invitation.tontine).exists():
        raise ValueError("Vous etes deja membre.")
    nombre_actifs = Adhesion.objects.filter(
        tontine=invitation.tontine,
        statut=Adhesion.Statut.ACTIF,
    ).count()
    if invitation.tontine.offre == Tontine.Offre.FREEMIUM and nombre_actifs >= 10:
        raise ValueError(
            "Cette tontine Freemium a atteint sa limite de 10 membres actifs. "
            "Passez a une offre Pro pour ajouter des membres."
        )

    adhesion = Adhesion.objects.create(
        utilisateur=utilisateur,
        tontine=invitation.tontine,
        role=invitation.role_propose,
        mains=1,
        statut="actif",
    )
    if invitation.usage_unique:
        invitation.utilise_par = utilisateur
        invitation.save(update_fields=["utilise_par"])
    from apps.finances.services import generer_cycles

    generer_cycles(invitation.tontine)
    return adhesion


def changer_role_membre(tontine, membre, nouveau_role):
    adhesion = Adhesion.objects.get(tontine=tontine, utilisateur=membre)
    adhesion.role = nouveau_role
    adhesion.save(update_fields=["role"])
    return adhesion


def obtenir_detail_tontine(utilisateur, tontine_id):
    adhesion_utilisateur = Adhesion.objects.filter(
        tontine_id=tontine_id,
        utilisateur=utilisateur,
        statut=Adhesion.Statut.ACTIF,
    ).first()
    if adhesion_utilisateur is None:
        return None

    tontine = Tontine.objects.annotate(
        nombre_membres_actifs=Count(
            "adhesions",
            filter=Q(adhesions__statut=Adhesion.Statut.ACTIF),
            distinct=True,
        )
    ).get(pk=tontine_id)
    cycle = (
        tontine.cycles.filter(statut=Cycle.Statut.OUVERT).first()
        or tontine.cycles.filter(statut=Cycle.Statut.A_VENIR).first()
    )
    adhesions = list(
        tontine.adhesions.filter(statut=Adhesion.Statut.ACTIF)
        .select_related("utilisateur")
        .order_by("id")
    )

    cotisations_par_adhesion = {}
    if cycle is not None:
        cotisations_par_adhesion = {
            cotisation.adhesion_id: cotisation
            for cotisation in cycle.cotisations.select_related("adhesion__utilisateur")
        }

    membres = []
    for adhesion in adhesions:
        cotisation = cotisations_par_adhesion.get(adhesion.id)
        telephone = adhesion.utilisateur.telephone
        membres.append(
            {
                "id": adhesion.utilisateur_id,
                "adhesion_id": adhesion.id,
                "cotisation_id": cotisation.id if cotisation else None,
                "nom": adhesion.utilisateur.nom or f"Membre ···{telephone[-4:]}",
                "role": adhesion.role,
                "mains": adhesion.mains,
                "montant_du": cotisation.montant_du if cotisation else 0,
                "montant_paye": cotisation.montant_paye if cotisation else 0,
                "statut_cotisation": cotisation.statut if cotisation else "a_venir",
            }
        )

    caisse_reserve = (
        tontine.mouvements_reserve.aggregate(
            solde=Sum(
                Case(
                    When(sens="entree", then=F("montant")),
                    When(sens="sortie", then=-F("montant")),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )["solde"]
        or 0
    )

    cycle_actuel = None
    if cycle is not None:
        montant_encaisse = sum(
            cotisation.montant_paye
            for cotisation in cotisations_par_adhesion.values()
        )
        cycle_actuel = {
            "id": cycle.id,
            "numero": cycle.numero,
            "statut": cycle.statut,
            "date_limite": cycle.date_limite,
            "montant_a_verser": cycle.montant_a_verser,
            "montant_encaisse": montant_encaisse,
            "beneficiaire": (
                {
                    "id": cycle.beneficiaire_id,
                    "nom": cycle.beneficiaire.nom or cycle.beneficiaire.telephone,
                }
                if cycle.beneficiaire_id
                else None
            ),
        }

    return {
        "tontine": tontine,
        "role_utilisateur": adhesion_utilisateur.role,
        "cycle_actuel": cycle_actuel,
        "membres": membres,
        "caisse_reserve": int(caisse_reserve),
    }
