from django.urls import path

from .views import (
    VueEnregistrerPaiement,
    VueExporterCotisations,
    VueImprimerCotisations,
    VueRecuPaiement,
    VueVerifierRecu,
)

urlpatterns = [
    path(
        "tontines/<int:tontine_id>/cotisations/<int:cotisation_id>/paiements/",
        VueEnregistrerPaiement.as_view(),
        name="enregistrer_paiement",
    ),
    path(
        "tontines/<int:tontine_id>/paiements/<int:paiement_id>/recu/",
        VueRecuPaiement.as_view(),
        name="consulter_recu",
    ),
    path(
        "tontines/<int:tontine_id>/recu/verifier/",
        VueVerifierRecu.as_view(),
        name="verifier_recu_tontine",
    ),
    path(
        "tontines/<int:tontine_id>/export/cotisations.csv",
        VueExporterCotisations.as_view(),
        name="exporter_cotisations",
    ),
    path(
        "tontines/<int:tontine_id>/export/cotisations/imprimer/",
        VueImprimerCotisations.as_view(),
        name="imprimer_cotisations",
    ),
]
