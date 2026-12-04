from django.urls import path

from .views import (
    VueDeciderPonctionReserve,
    VueDeclarerDefaut,
    VueListerPonctionsEnAttente,
    VueSimulerCouverture,
)

urlpatterns = [
    path(
        "tontines/<int:tontine_id>/defauts/",
        VueDeclarerDefaut.as_view(),
        name="declarer_defaut",
    ),
    path(
        "tontines/<int:tontine_id>/couverture/simuler/",
        VueSimulerCouverture.as_view(),
        name="simuler_couverture",
    ),
    path(
        "tontines/<int:tontine_id>/couverture/ponctions/",
        VueListerPonctionsEnAttente.as_view(),
        name="lister_ponctions_en_attente",
    ),
    path(
        "tontines/<int:tontine_id>/couverture/ponctions/<int:demande_id>/decision/",
        VueDeciderPonctionReserve.as_view(),
        name="decider_ponction_reserve",
    ),
]
