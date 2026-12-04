import hashlib
import hmac
import uuid
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Count, Sum
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from apps.audit.services import journaliser
from apps.tontines.models import Adhesion, Cycle

from .models import Cotisation, Paiement, Penalite


class ConflitCleIdempotence(Exception):
    pass


def calculer_montant_du(mains, montant_cotisation, penalite_reportee):
    """Calcule le montant total dû pour un membre.

    Le montant dû est le nombre de mains multiplié par le montant de la cotisation de la
    tontine, puis ajoute la pénalité reportée du cycle précédent. La formule est pure : elle
    ne dépend que des paramètres fournis et est facile à tester.
    """
    if mains < 0:
        raise ValueError("Le nombre de mains ne peut pas etre negatif.")
    if montant_cotisation < 0:
        raise ValueError("Le montant de cotisation ne peut pas etre negatif.")
    if penalite_reportee < 0:
        raise ValueError("La penalite reportee ne peut pas etre negative.")
    return int(mains) * int(montant_cotisation) + int(penalite_reportee)


def calculer_penalite_retard(jours_retard, regle):
    """Retourne le montant de la pénalité pour un retard donné."""
    jours_grace = int(regle.get("jours_de_grace", 0))
    if jours_retard <= jours_grace:
        return 0

    if regle.get("type") == "pourcentage":
        return int(regle.get("valeur", 0))

    return int(regle.get("montant", 0))


def calculer_penalite_absence(montant_du, regle):
    """Retourne le montant d'une pénalité d'absence."""
    if regle.get("type") == "pourcentage":
        valeur = int(regle.get("valeur", 0))
        montant = (montant_du * valeur) // 100
        reste = (montant_du * valeur) % 100
        if reste:
            montant += 1
        return montant
    return int(regle.get("montant", 0))


def appliquer_penalites(cycle, aujourdhui):
    """Crée les pénalités manquantes pour un cycle sans duplication."""
    regles = cycle.tontine.regles_penalite or {}
    for cotisation in cycle.cotisations.select_related("adhesion").all():
        if cotisation.statut == Cotisation.Statut.PAYE:
            continue

        if cotisation.statut == Cotisation.Statut.ABSENT:
            regle = regles.get("absence", {})
            if not regle:
                continue
            montant = calculer_penalite_absence(cotisation.montant_du, regle)
            Penalite.objects.get_or_create(
                cotisation=cotisation,
                type="absence",
                defaults={
                    "montant": montant,
                    "regle_appliquee": regle,
                    "motif": "absence",
                },
            )
            continue

        if cotisation.statut in {Cotisation.Statut.EN_RETARD, Cotisation.Statut.PARTIEL}:
            regle = regles.get("retard", {})
            if not regle:
                continue
            jours_retard = (aujourdhui - cycle.date_limite).days
            montant = calculer_penalite_retard(jours_retard, regle)
            if montant <= 0:
                continue
            Penalite.objects.get_or_create(
                cotisation=cotisation,
                type="retard",
                defaults={
                    "montant": montant,
                    "regle_appliquee": regle,
                    "motif": "retard",
                },
            )

    return cycle.cotisations.count()


def valider_beneficiaire_possible(adhesion, cycle):
    if adhesion.mains <= 0:
        raise ValueError("Une adhesion doit avoir au moins une main.")
    nombre_passages = Cycle.objects.filter(
        tontine=cycle.tontine,
        beneficiaire=adhesion.utilisateur,
    ).exclude(pk=cycle.pk).count()
    if nombre_passages >= adhesion.mains:
        raise ValueError(
            "Ce membre ne peut pas etre beneficiaire plus souvent que son nombre de mains."
        )
    if cycle.beneficiaire_id is not None and cycle.beneficiaire_id != adhesion.utilisateur_id:
        if cycle.statut in {Cycle.Statut.OUVERT, Cycle.Statut.TERMINE}:
            raise ValueError("L'ordre est verrouille et ne peut plus etre change.")
    if cycle.montant_offert > 0 and cycle.interet_distribue > 0:
        raise ValueError("Un cycle ne peut pas avoir a la fois un beneficiaire d'ordre fixe et une enchere.")
    return True


def calculer_code_verification(identifiant, montant, horodatage, cle_secrete):
    message = f"{identifiant}|{montant}|{horodatage}"
    digest = hmac.new(cle_secrete.encode("utf-8"), message.encode("utf-8"), hashlib.sha256).hexdigest()
    return digest[:6].upper()


@transaction.atomic
def _creer_paiement(cotisation_id, montant, mode, enregistre_par, cle_idempotence):
    if montant <= 0:
        raise ValueError("Le montant du paiement doit etre superieur a zero.")

    if cle_idempotence is not None:
        paiement_existant = Paiement.objects.filter(cle_idempotence=cle_idempotence).first()
        if paiement_existant is not None:
            return _retourner_paiement_idempotent(
                paiement_existant,
                cotisation_id,
                montant,
                mode,
                enregistre_par,
            )

    cotisation = (
        Cotisation.objects.select_for_update()
        .select_related("cycle__tontine", "adhesion__utilisateur")
        .get(pk=cotisation_id)
    )
    if cle_idempotence is not None:
        paiement_existant = Paiement.objects.filter(cle_idempotence=cle_idempotence).first()
        if paiement_existant is not None:
            return _retourner_paiement_idempotent(
                paiement_existant,
                cotisation_id,
                montant,
                mode,
                enregistre_par,
            )

    montant_deja_paye = sum(paiement.montant for paiement in cotisation.paiements.all())
    montant_deja_paye = max(montant_deja_paye, cotisation.montant_paye)
    if montant_deja_paye + montant > cotisation.montant_du:
        raise ValueError("Le montant depasse le reste a payer pour cette cotisation.")

    paiement = Paiement.objects.create(
        cotisation=cotisation,
        montant=montant,
        mode=mode,
        cle_idempotence=cle_idempotence,
        reference_transaction=uuid.uuid4().hex,
        enregistre_par=enregistre_par,
        code_verification="000000",
    )
    code = calculer_code_verification(
        paiement.pk,
        paiement.montant,
        paiement.date.isoformat(),
        settings.SECRET_KEY,
    )
    Paiement.objects.filter(pk=paiement.pk).update(code_verification=code)
    paiement.code_verification = code

    cotisation.montant_paye = montant_deja_paye + montant
    cotisation.statut = (
        Cotisation.Statut.PAYE
        if cotisation.montant_paye == cotisation.montant_du
        else Cotisation.Statut.PARTIEL
    )
    cotisation.save(update_fields=["montant_paye", "statut"])
    journaliser(
        "enregistrement_paiement",
        f"paiement:{paiement.pk}",
        utilisateur=enregistre_par,
        nouvelle_valeur=f"{paiement.montant} FCFA",
    )
    return paiement


def _retourner_paiement_idempotent(paiement, cotisation_id, montant, mode, enregistre_par):
    if (
        paiement.cotisation_id != cotisation_id
        or paiement.montant != montant
        or paiement.mode != mode
        or paiement.enregistre_par_id != enregistre_par.pk
    ):
        raise ConflitCleIdempotence(
            "Cette cle d'idempotence a deja ete utilisee avec des donnees differentes."
        )
    return paiement


def enregistrer_paiement(cotisation_id, montant, mode, enregistre_par, cle_idempotence=None):
    if montant <= 0:
        raise ValueError("Le montant du paiement doit etre superieur a zero.")
    if cle_idempotence is None:
        return _creer_paiement(cotisation_id, montant, mode, enregistre_par, None)

    paiement_existant = Paiement.objects.filter(cle_idempotence=cle_idempotence).first()
    if paiement_existant is not None:
        return _retourner_paiement_idempotent(
            paiement_existant,
            cotisation_id,
            montant,
            mode,
            enregistre_par,
        )

    try:
        return _creer_paiement(cotisation_id, montant, mode, enregistre_par, cle_idempotence)
    except IntegrityError:
        paiement_existant = Paiement.objects.filter(cle_idempotence=cle_idempotence).first()
        if paiement_existant is None:
            raise
        return _retourner_paiement_idempotent(
            paiement_existant,
            cotisation_id,
            montant,
            mode,
            enregistre_par,
        )


def verifier_paiement(paiement):
    code_attendu = calculer_code_verification(
        paiement.pk,
        paiement.montant,
        paiement.date.isoformat(),
        settings.SECRET_KEY,
    )
    return constant_time_compare(paiement.code_verification, code_attendu)


def calculer_solde(adhesion):
    paiements_par_cotisation = {
        ligne["cotisation_id"]: (ligne["total"], ligne["nombre"])
        for ligne in Paiement.objects.filter(cotisation__adhesion=adhesion)
        .values("cotisation_id")
        .annotate(total=Sum("montant"), nombre=Count("id"))
    }
    total = 0
    for cotisation in adhesion.cotisations.all():
        total_paiements, nombre_paiements = paiements_par_cotisation.get(cotisation.pk, (0, 0))
        total += total_paiements if nombre_paiements else cotisation.montant_paye
    return int(total)


def generer_cycles(tontine, nombre_cycles=1):
    """Crée les cycles et les cotisations pour une tontine."""
    cycles = []
    for numero in range(1, nombre_cycles + 1):
        cycle, cree = Cycle.objects.get_or_create(
            tontine=tontine,
            numero=numero,
            defaults={
                "date_limite": tontine.date_debut + (timedelta(days=30) if tontine.frequence == "mensuelle" else timedelta(days=7)),
                "montant_a_verser": tontine.montant_cotisation,
                "statut": Cycle.Statut.OUVERT,
            },
        )
        if cree:
            cycle.montant_a_verser = tontine.montant_cotisation
            cycle.save(update_fields=["montant_a_verser", "statut", "date_limite"])

        for adhesion in tontine.adhesions.filter(statut="actif"):
            valider_beneficiaire_possible(adhesion, cycle)
            Cotisation.objects.get_or_create(
                cycle=cycle,
                adhesion=adhesion,
                defaults={
                    "montant_du": calculer_montant_du(adhesion.mains, tontine.montant_cotisation, 0),
                    "montant_paye": 0,
                    "statut": Cotisation.Statut.ABSENT,
                },
            )
        montant_total = (
            cycle.cotisations.filter(adhesion__statut=Adhesion.Statut.ACTIF)
            .aggregate(total=Sum("montant_du"))["total"]
            or 0
        )
        if cycle.montant_a_verser != montant_total:
            cycle.montant_a_verser = montant_total
            cycle.save(update_fields=["montant_a_verser"])
        cycles.append(cycle)
    return cycles
