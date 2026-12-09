# ==========================================
# VUES : PAGE D'ACCUEIL
# Affiche les statistiques globales
# et les derniers signalements
# ==========================================

from django.shortcuts import render
from django.db.models import Count

from signalements.models import (
    CategorieProbleme, Signalement, STATUT_RESOLU, taux_resolution,
)


def accueil(request):
    """
    Page d'accueil avec :
    - Statistiques globales (total, résolus, urgences)
    - 6 derniers signalements les plus votés
    - Catégories disponibles
    """

    # Statistiques publiques : les signalements rejetés ne sont pas comptés
    compteurs = Signalement.objects.publics().aggregate(
        total=Count('id'),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
    )
    total = compteurs['total']
    resolus = compteurs['resolus']
    urgences = Signalement.objects.urgences_ouvertes().count()

    derniers = Signalement.objects.publics().select_related(
        'sous_categorie__categorie',
        'quartier__commune',
        'statut'
    ).annotate(nb_votes=Count('votes')).order_by(
        '-est_urgence', '-nb_votes', '-date_creation'
    )[:6]

    categories = CategorieProbleme.objects.all()[:9]

    taux = taux_resolution(resolus, total)

    context = {
        'total': total,
        'resolus': resolus,
        'urgences': urgences,
        'taux': taux,
        'derniers': derniers,
        'categories': categories,
    }
    return render(request, 'accueil/index.html', context)
