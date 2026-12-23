# ==========================================
# API : CITOYENS (lot 7)
# - suivre n'importe quel signalement public
# - recherche rapide (numéro, mots, quartier)
# - profil public d'un citoyen
# - alertes de quartier et signalements suivis (compte)
# Les comptes des services et de l'administration ne suivent pas et ne
# s'abonnent pas : ils ont leur file de traitement.
# ==========================================

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404

from interactions.models import AlerteQuartier, Suivi, Vote
from localisation.models import Quartier
from points.models import BadgeObtenu
from points.services import BADGES, FIABILITE_MINIMUM_JUGES, fiabilite, gagne_des_points, niveau_de
from signalements.models import STATUT_RESOLU, Signalement
from utilisateurs.models import Utilisateur

from . import serialiseurs as ser
from .outils import api, donnees, erreur, paginer
from .vues_publiques import avec_details

RECHERCHE_MIN = 2
RECHERCHE_SIGNALEMENTS = 6
RECHERCHE_QUARTIERS = 4
PROFIL_SIGNALEMENTS = 12
SUIVIS_PAR_PAGE = 12

MESSAGE_CITOYENS = (
    "Suivre un signalement et recevoir les alertes d'un quartier, c'est pour les habitants : "
    "les comptes des services et de l'administration ont leur file de traitement."
)


def reserve_aux_citoyens(utilisateur):
    if not gagne_des_points(utilisateur):
        return erreur(MESSAGE_CITOYENS, 403, 'citoyens')
    return None


# ==========================================
# SUIVRE UN SIGNALEMENT
# ==========================================

def etat_suivi(signalement, utilisateur):
    """
    Bloc « Suivre » du détail. L'auteur et ceux qui ont soutenu suivent
    déjà (automatique) ; les autres habitants peuvent suivre.
    """
    if not utilisateur.is_authenticated or not gagne_des_points(utilisateur):
        return None
    if signalement.utilisateur_id == utilisateur.pk:
        return {'suit': True, 'automatique': 'auteur'}
    if Vote.objects.filter(utilisateur=utilisateur, signalement=signalement).exists():
        return {'suit': True, 'automatique': 'soutien'}
    suit = Suivi.objects.filter(utilisateur=utilisateur, signalement=signalement).exists()
    return {'suit': suit, 'automatique': None}


@api('POST', 'DELETE', acces='connecte')
def suivre(request, pk):
    utilisateur = request.user
    refus = reserve_aux_citoyens(utilisateur)
    if refus:
        return refus
    signalement = get_object_or_404(Signalement.objects.publics(), pk=pk)
    etat = etat_suivi(signalement, utilisateur)
    if etat['automatique']:
        return erreur(
            "Vous suivez déjà ce signalement : vous l'avez envoyé." if etat['automatique'] == 'auteur'
            else "Vous suivez déjà ce signalement : vous l'avez confirmé avec « Moi aussi ».",
            400, 'deja_suivi',
        )
    if request.method == 'POST':
        try:
            with transaction.atomic():
                Suivi.objects.get_or_create(utilisateur=utilisateur, signalement=signalement)
        except IntegrityError:
            pass  # double clic : le suivi existe déjà
    else:
        Suivi.objects.filter(utilisateur=utilisateur, signalement=signalement).delete()
    return JsonResponse({'suivi': etat_suivi(signalement, utilisateur)})


@api('GET', acces='connecte')
def mes_suivis(request):
    """Signalements suivis avec « Suivre » (hors les siens et ceux soutenus)."""
    refus = reserve_aux_citoyens(request.user)
    if refus:
        return refus
    suivis = avec_details(
        Signalement.objects.publics().filter(suivis__utilisateur=request.user)
    ).order_by('-suivis__date')
    page, pagination = paginer(request, suivis, SUIVIS_PAR_PAGE)
    return JsonResponse({
        'resultats': [ser.resume_signalement(s) for s in page],
        'pagination': pagination,
    })


# ==========================================
# RECHERCHE RAPIDE (en-tête du site)
# ==========================================

@api('GET')
def recherche(request):
    """
    « 204 » ou « n° 204 » : ce signalement. Sinon des mots : signalements
    publics (titre, description, quartier, adresse) et quartiers.
    """
    texte = request.GET.get('q', '').strip()[:100]
    numero = texte.lstrip('#').replace('n°', '').replace('N°', '').strip()
    if numero.isdigit():
        trouve = avec_details(Signalement.objects.visibles_par(request.user)).filter(pk=int(numero)).first()
        return JsonResponse({
            'signalements': [ser.resume_signalement(trouve)] if trouve else [],
            'quartiers': [],
        })
    if len(texte) < RECHERCHE_MIN:
        return JsonResponse({'signalements': [], 'quartiers': []})

    signalements = avec_details(Signalement.objects.publics().filter(
        Q(titre__icontains=texte) | Q(description__icontains=texte)
        | Q(quartier__nom__icontains=texte) | Q(adresse_manuelle__icontains=texte)
        | Q(sous_categorie__nom__icontains=texte)
    )).order_by('-date_creation')[:RECHERCHE_SIGNALEMENTS]
    quartiers = (
        Quartier.objects.filter(nom__icontains=texte).select_related('commune')
        .annotate(ouverts=Count(
            'signalements', distinct=True,
            filter=Q(signalements__in=Signalement.objects.publics().ouverts()),
        ))
        .order_by('nom')[:RECHERCHE_QUARTIERS]
    )
    return JsonResponse({
        'signalements': [ser.resume_signalement(s) for s in signalements],
        'quartiers': [
            {'id': q.pk, 'nom': q.nom, 'commune': {'id': q.commune_id, 'nom': q.commune.nom}, 'ouverts': q.ouverts}
            for q in quartiers
        ],
    })


# ==========================================
# PROFIL PUBLIC D'UN CITOYEN
# ==========================================

def profil_visible(utilisateur):
    """Seuls les habitants qui l'ont laissé public ont un profil public."""
    return utilisateur.is_active and gagne_des_points(utilisateur) and utilisateur.profil_public


@api('GET')
def citoyen(request, username):
    """
    Niveau, fiabilité, badges obtenus et signalements publics non anonymes
    (les anonymes ne sont jamais montrés ni comptés ici).
    """
    utilisateur = Utilisateur.objects.filter(username=username).select_related('role').first()
    if utilisateur is None or not profil_visible(utilisateur):
        raise Http404
    publics = Signalement.objects.publics().filter(utilisateur=utilisateur, est_anonyme=False)
    compteurs = publics.aggregate(
        total=Count('id'),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        ouverts=Count('id', filter=Q(pk__in=Signalement.objects.ouverts())),
    )
    obtenus = dict(BadgeObtenu.objects.filter(utilisateur=utilisateur).values_list('code', 'date'))
    juges = utilisateur.nb_juges
    recents = avec_details(publics).order_by('-date_creation')[:PROFIL_SIGNALEMENTS]
    moi = request.user.is_authenticated and request.user.pk == utilisateur.pk
    return JsonResponse({
        **ser.utilisateur_public(utilisateur),
        'niveau': niveau_de(utilisateur),
        'certifie': (ser.niveau_public(utilisateur) or {}).get('certifie', False),
        'points': utilisateur.points,
        'membre_depuis': ser.date_iso(utilisateur.date_creation),
        # Fiabilité affichée à partir de 5 signalements jugés (comme les niveaux)
        'fiabilite': (
            fiabilite(utilisateur.nb_resolus, juges) if juges >= FIABILITE_MINIMUM_JUGES else None
        ),
        'compteurs': compteurs,
        'badges': [
            {'code': code, 'nom': nom, 'date': obtenus[code].isoformat()}
            for code, nom, *_ in BADGES if code in obtenus
        ],
        'badges_total': len(BADGES),
        'signalements': [ser.resume_signalement(s) for s in recents],
        'est_moi': moi,
    })


# ==========================================
# ALERTES DE QUARTIER (compte)
# ==========================================

def liste_alertes(utilisateur):
    alertes = AlerteQuartier.objects.filter(utilisateur=utilisateur).select_related('quartier__commune')
    ouverts = dict(
        Signalement.objects.publics().ouverts()
        .filter(quartier__in=[a.quartier_id for a in alertes])
        .values_list('quartier').annotate(nb=Count('id')).order_by()
    )
    return JsonResponse({
        'alertes': [
            {
                'quartier': {'id': a.quartier_id, 'nom': a.quartier.nom},
                'commune': {'id': a.quartier.commune_id, 'nom': a.quartier.commune.nom},
                'ouverts': ouverts.get(a.quartier_id, 0),
                'depuis': ser.date_iso(a.date),
            }
            for a in alertes
        ],
        'maximum': AlerteQuartier.MAXIMUM,
    })


@api('GET', 'POST', acces='connecte')
def alertes(request):
    utilisateur = request.user
    refus = reserve_aux_citoyens(utilisateur)
    if refus:
        return refus
    if request.method == 'POST':
        quartier_id = donnees(request).get('quartier')
        if not str(quartier_id or '').isdigit():
            return erreur("Choisissez un quartier.", 400, champs={'quartier': ["Choisissez un quartier."]})
        quartier = get_object_or_404(Quartier, pk=int(quartier_id))
        with transaction.atomic():
            existantes = AlerteQuartier.objects.select_for_update().filter(utilisateur=utilisateur)
            if not existantes.filter(quartier=quartier).exists():
                if existantes.count() >= AlerteQuartier.MAXIMUM:
                    return erreur(
                        f"{AlerteQuartier.MAXIMUM} quartiers au maximum : retirez-en un pour en ajouter un autre.",
                        400, 'maximum',
                    )
                AlerteQuartier.objects.create(utilisateur=utilisateur, quartier=quartier)
    return liste_alertes(utilisateur)


@api('DELETE', acces='connecte')
def alerte(request, quartier):
    refus = reserve_aux_citoyens(request.user)
    if refus:
        return refus
    AlerteQuartier.objects.filter(utilisateur=request.user, quartier_id=quartier).delete()
    return liste_alertes(request.user)
