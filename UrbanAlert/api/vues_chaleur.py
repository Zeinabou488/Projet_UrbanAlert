# ==========================================
# API : CARTE DE CHALEUR ET PALMARÈS DES QUARTIERS (lot 8)
# Ouverts à tout le monde (habitants, agents, administrateurs) : choix
# d'Ibrahima du 23 décembre 2026.
# - Carte de chaleur : où se concentrent les signalements publics (mêmes
#   filtres que la carte) ; la gestion voit en plus ceux de son périmètre
#   qui ne sont pas publiés (sensibles).
# - Palmarès : les quartiers qui se mobilisent le plus, les mieux réparés,
#   les plus vite réparés. Jamais de « pire quartier » : on met en avant
#   ce qui marche.
# ==========================================

from datetime import timedelta
from statistics import median

from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone

from interactions.models import Verification, Vote
from signalements.forms import FiltreSignalementForm
from signalements.models import STATUT_REJETE, STATUT_RESOLU, Signalement

from .outils import api, erreurs_formulaire
from .vues_publiques import filtrer_categories, filtrer_publics, identifiant

POINTS_MAX = 5000
PALMARES_TAILLE = 5
MINIMUM_MIEUX_REPARES = 5   # signalements, pour qu'un taux ait du sens
MINIMUM_PLUS_VITE = 3       # problèmes résolus
PERIODES = {'30': 30, '90': 90, '365': 365}


def points_de_chaleur(resultats):
    """[latitude, longitude, poids] : une urgence ou un problème confirmé par beaucoup pèse plus."""
    lignes = (
        resultats.exclude(latitude__isnull=True).exclude(longitude__isnull=True)
        .annotate(nb_confirmations=Count('votes', filter=Q(votes__par_doublon=False)))
        .values_list('latitude', 'longitude', 'est_urgence', 'nb_confirmations')[:POINTS_MAX]
    )
    return [
        [round(float(lat), 5), round(float(lng), 5), round(1 + (0.5 if urgence else 0) + min(n, 5) * 0.2, 2)]
        for lat, lng, urgence, n in lignes
    ]


@api('GET')
def chaleur(request):
    """Signalements publics (mêmes filtres que la carte, ?categories=1,4)."""
    form, resultats = filtrer_publics(request)
    if form is None:
        return resultats
    points = points_de_chaleur(filtrer_categories(request, resultats))
    return JsonResponse({'points': points, 'total': len(points)})


@api('GET', acces='gestionnaire')
def chaleur_gestion(request):
    """
    Mêmes filtres que la carte de la gestion (?perimetre=tous, ?etat=, type,
    priorité…) : le service par défaut, sensibles et rejetés compris.
    """
    from .vues_gestion import filtrer_etat, perimetre

    form = FiltreSignalementForm(request.GET)
    if not form.is_valid():
        return erreurs_formulaire(form, "Un des filtres est invalide.")
    utilisateur = request.user
    source = Signalement.objects.visibles_par(utilisateur) if request.GET.get('perimetre') == 'tous' else perimetre(utilisateur)
    resultats = filtrer_etat(form.filtrer(source), request.GET.get('etat', 'ouverts'))
    points = points_de_chaleur(filtrer_categories(request, resultats))
    return JsonResponse({'points': points, 'total': len(points)})


def quartier(q_id, quartiers):
    q = quartiers[q_id]
    return {'id': q.pk, 'nom': q.nom, 'commune': q.commune.nom}


@api('GET')
def palmares(request):
    """Trois palmarès des quartiers sur la période (?periode=30|90|365, ?region=)."""
    from localisation.models import Quartier

    periode = request.GET.get('periode', '')
    valides = Signalement.objects.exclude(statut__code=STATUT_REJETE)
    votes = Vote.objects.filter(par_doublon=False, signalement__in=valides)
    verifications = Verification.objects.filter(signalement__in=valides, etat=Verification.RETENUE)
    if periode in PERIODES:
        depuis = timezone.now() - timedelta(days=PERIODES[periode])
        valides = valides.filter(date_creation__gte=depuis)
        votes = votes.filter(date_vote__gte=depuis)
        verifications = verifications.filter(date__gte=depuis)
    else:
        periode = 'tout'
    region = identifiant(request, 'region')
    if region:      # lot 11 : les quartiers d'une seule région
        valides = valides.filter(quartier__commune__region=region)
        votes = votes.filter(signalement__quartier__commune__region=region)
        verifications = verifications.filter(signalement__quartier__commune__region=region)

    # Les plus mobilisés : signalements, confirmations et vérifications des habitants
    mobilisation = {}
    for source, nature in (
        (valides.values_list('quartier'), 'signalements'),
        (votes.values_list('signalement__quartier'), 'confirmations'),
        (verifications.values_list('signalement__quartier'), 'verifications'),
    ):
        for q_id, n in source.annotate(n=Count('id')).order_by():
            ligne = mobilisation.setdefault(q_id, {'signalements': 0, 'confirmations': 0, 'verifications': 0})
            ligne[nature] = n
    # Les mieux réparés : part des signalements résolus
    taux = (
        valides.values('quartier')
        .annotate(total=Count('id'), resolus=Count('id', filter=Q(statut__code=STATUT_RESOLU)))
        .filter(total__gte=MINIMUM_MIEUX_REPARES).order_by()
    )
    # Les plus vite réparés : délai médian (signalement → résolution)
    delais = {}
    for q_id, cree, resolu in valides.filter(statut__code=STATUT_RESOLU, date_resolution__isnull=False).values_list(
        'quartier', 'date_creation', 'date_resolution',
    ):
        delais.setdefault(q_id, []).append((resolu - cree).total_seconds() / 86400)

    ids = set(mobilisation) | {t['quartier'] for t in taux} | set(delais)
    quartiers = {q.pk: q for q in Quartier.objects.filter(pk__in=ids).select_related('commune')}

    mobilises = sorted(
        (
            {**quartier(q_id, quartiers), **v, 'total': sum(v.values())}
            for q_id, v in mobilisation.items() if q_id in quartiers
        ),
        key=lambda x: (-x['total'], x['nom']),
    )[:PALMARES_TAILLE]
    mieux = sorted(
        (
            {
                **quartier(t['quartier'], quartiers), 'total': t['total'], 'resolus': t['resolus'],
                'taux': round(100 * t['resolus'] / t['total']),
            }
            for t in taux if t['resolus'] and t['quartier'] in quartiers
        ),
        key=lambda x: (-x['taux'], -x['resolus'], x['nom']),
    )[:PALMARES_TAILLE]
    vite = sorted(
        (
            {**quartier(q_id, quartiers), 'resolus': len(liste), 'jours': round(median(liste), 1)}
            for q_id, liste in delais.items() if len(liste) >= MINIMUM_PLUS_VITE and q_id in quartiers
        ),
        key=lambda x: (x['jours'], -x['resolus'], x['nom']),
    )[:PALMARES_TAILLE]
    return JsonResponse({
        'periode': periode,
        'mobilises': mobilises,
        'mieux_repares': mieux,
        'plus_vite': vite,
        'minimums': {'mieux_repares': MINIMUM_MIEUX_REPARES, 'plus_vite': MINIMUM_PLUS_VITE},
    })
