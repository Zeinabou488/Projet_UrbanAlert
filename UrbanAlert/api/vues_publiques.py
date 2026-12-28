# ==========================================
# API : PARTIE PUBLIQUE ET CITOYENNE
# Référentiels, accueil, liste/carte/détail des signalements,
# soumission, doublons, votes, commentaires, « mes signalements »,
# transparence (résultats par commune et par service).
# ==========================================

import math
from collections import defaultdict
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Avg, Count, F, Prefetch, Q, Window
from django.db.models.functions import RowNumber
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from interactions.models import Commentaire, Vote
from interactions.verifications import ReponseRefusee, repondre
from localisation.models import Commune, Region
from localisation.zones import (
    GUINEE_LATITUDE_MAX,
    GUINEE_LATITUDE_MIN,
    GUINEE_LONGITUDE_MAX,
    GUINEE_LONGITUDE_MIN,
)
from moderation.models import ActionModeration
from notifications.models import Notification
from notifications.services import notifier
from points.models import MouvementPoints
from points.services import PERIODES, classement as classer, gagne_des_points, niveau_de, regles
from signalements.forms import DIMENSION_MAX_PHOTO, TAILLE_MAX_PHOTO_MO, FiltreSignalementForm, SignalementForm, PHOTOS_MAX
from remuneration.services import bilan_public as bilan_remuneration
from signalements.models import (
    DESCRIPTION_LONGUEUR_MAX,
    STATUT_EN_ATTENTE,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    TRANSITIONS_STATUT,
    CategorieProbleme,
    Signalement,
    CauseDegat,
    SousCategorie,
    StatutSignalement,
    VideoSignalement,
    taux_resolution,
)
from signalements.services import (
    SoumissionRefusee,
    creer_signalement,
    signalements_proches,
    verifier_limite,
)
from UrbanAlert.images import valider_et_optimiser_image
from UrbanAlert.videos import DUREE_MAX_S as VIDEO_DUREE_MAX_S, TAILLE_MAX_MO as VIDEO_TAILLE_MAX_MO
from UrbanAlert.limitation import compter, limite_atteinte
from utilisateurs.models import Role, Utilisateur
from . import serialiseurs as ser
from .outils import RequeteInvalide, api, donnees, erreur, erreurs_formulaire, paginer, servir_fichier


SIGNALEMENTS_PAR_PAGE = 12
LONGUEUR_MAX_COMMENTAIRE = 1000
COMMENTAIRES_MAX_PAR_10_MIN = 10
VOTES_MAX_PAR_MINUTE = 30


def avec_details(signalements):
    """Jointures et compteurs nécessaires à resume_signalement()."""
    return signalements.select_related(
        'sous_categorie__categorie', 'quartier__commune__region', 'statut', 'utilisateur', 'pris_en_charge_par',
        'propose_a', 'propose_par', 'refuse_par',
    ).prefetch_related('photos').annotate(
        nb_votes=Count('votes', distinct=True),
        nb_commentaires=Count(
            'commentaires', filter=Q(commentaires__est_modere=False), distinct=True
        ),
    )


def voit_identites(utilisateur):
    """Seul l'administrateur général voit l'auteur d'un signalement anonyme."""
    return utilisateur.is_authenticated and utilisateur.est_administrateur


# ==========================================
# SESSION ET RÉFÉRENTIELS
# ==========================================

@ensure_csrf_cookie
@api('GET')
def session(request):
    """Compte connecté (ou null). Dépose aussi le cookie CSRF."""
    utilisateur = request.user
    return JsonResponse({
        'utilisateur': ser.utilisateur_session(utilisateur) if utilisateur.is_authenticated else None,
    })


@api('GET')
def referentiel(request):
    """Listes de référence, chargées une fois au démarrage de l'application."""
    communes = Commune.objects.prefetch_related('quartiers')
    categories = CategorieProbleme.objects.prefetch_related(
        Prefetch('sous_categories', queryset=SousCategorie.objects.order_by('ordre', 'nom'))
    )
    return JsonResponse({
        # Lot 11 : les 8 régions, puis les communes rangées par région
        'regions': [ser.region(r) for r in Region.objects.all()],
        'communes': [
            {
                'id': c.pk,
                'nom': c.nom,
                'region': c.region_id,
                'lat': float(c.latitude),
                'lng': float(c.longitude),
                'quartiers': [{'id': q.pk, 'nom': q.nom} for q in c.quartiers.all()],
            }
            for c in communes
        ],
        'categories': [
            {
                **ser.categorie(c),
                'description': c.description or '',
                'sous_categories': [ser.sous_categorie(s) for s in c.sous_categories.all()],
            }
            for c in categories
        ],
        'statuts': [ser.statut(s) for s in StatutSignalement.objects.all()],
        'priorites': [ser.priorite(code) for code, _ in Signalement.PRIORITE_CHOICES],
        'transitions': {code: list(suivants) for code, suivants in TRANSITIONS_STATUT.items()},
        'roles': [{'id': r.pk, 'nom': r.nom} for r in Role.objects.order_by('nom')],
        'zone': {
            'sud_ouest': [float(GUINEE_LATITUDE_MIN), float(GUINEE_LONGITUDE_MIN)],
            'nord_est': [float(GUINEE_LATITUDE_MAX), float(GUINEE_LONGITUDE_MAX)],
        },
        'photos_max': PHOTOS_MAX,
        'description_max': DESCRIPTION_LONGUEUR_MAX,
        # Lot 4 bis : « Je sais ce qui a causé ce dégât » et vidéo
        'vehicules': [{'code': code, 'nom': nom} for code, nom in CauseDegat.VEHICULES],
        'video': {'duree_max': VIDEO_DUREE_MAX_S, 'taille_max_mo': VIDEO_TAILLE_MAX_MO},
    })


# ==========================================
# ACCUEIL
# ==========================================

@api('GET')
def accueil(request):
    publics = Signalement.objects.publics()
    compteurs = publics.aggregate(
        total=Count('id'),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        quartiers=Count('quartier', distinct=True),
    )
    il_y_a_30_jours = timezone.now() - timedelta(days=30)

    a_la_une = avec_details(publics).order_by('-est_urgence', '-nb_votes', '-date_creation')[:6]
    resolus = avec_details(publics.filter(statut__code=STATUT_RESOLU)).order_by(
        '-date_resolution'
    )[:3]
    par_categorie = CategorieProbleme.objects.annotate(
        nb=Count(
            'sous_categories__signalements',
            filter=Q(sous_categories__signalements__date_suppression__isnull=True)
            & Q(sous_categories__sensible=False)
            & ~Q(sous_categories__signalements__statut__code=STATUT_REJETE),
        )
    ).order_by('-nb', 'ordre')
    # Lot 11 : ce qui se passe dans chaque région (carte qui clignote)
    par_region = {
        ligne['quartier__commune__region']: ligne
        for ligne in publics.values('quartier__commune__region').annotate(
            nb=Count('id'), ouverts=Count('id', filter=~Signalement.filtre_statut(STATUT_RESOLU)),
        ).order_by()
    }
    # Lot 11 : le flux de l'accueil fait le tour du pays, avec les deux
    # derniers signalements de chaque région (le plus récent de chacune d'abord)
    rangs = dict(
        publics.annotate(rang=Window(
            RowNumber(), partition_by=F('quartier__commune__region'),
            order_by=[F('date_creation').desc(), F('pk').desc()],
        )).filter(rang__lte=2).values_list('pk', 'rang')
    )
    en_direct = sorted(
        avec_details(publics.filter(pk__in=rangs)), key=lambda s: (rangs[s.pk], -s.date_creation.timestamp()),
    )

    return JsonResponse({
        'chiffres': {
            'total': compteurs['total'],
            'resolus': compteurs['resolus'],
            'en_cours': compteurs['en_cours'],
            'urgences': publics.urgences_ouvertes().count(),
            'quartiers': compteurs['quartiers'],
            'taux_resolution': taux_resolution(compteurs['resolus'], compteurs['total']),
            'ce_mois': publics.filter(date_creation__gte=il_y_a_30_jours).count(),
        },
        'a_la_une': [ser.resume_signalement(s) for s in a_la_une],
        'derniers_resolus': [ser.resume_signalement(s) for s in resolus],
        'par_categorie': [{**ser.categorie(c), 'nb': c.nb} for c in par_categorie],
        'par_region': [
            {
                **ser.region(r),
                'nb': par_region.get(r.pk, {}).get('nb', 0),
                'ouverts': par_region.get(r.pk, {}).get('ouverts', 0),
            }
            for r in Region.objects.all()
        ],
        'en_direct': [ser.resume_signalement(s) for s in en_direct],
    })


# ==========================================
# SIGNALEMENTS : LISTE, CARTE, DÉTAIL, SOUMISSION
# ==========================================

def filtrer_publics(request):
    """Signalements publics filtrés selon ?commune=&categorie=... (ou erreur 400)."""
    form = FiltreSignalementForm(request.GET, public=True)
    if not form.is_valid():
        return None, erreurs_formulaire(form, "Un des filtres est invalide.")
    return form, form.filtrer(Signalement.objects.publics())


@api('GET', 'POST')
def signalements(request):
    if request.method == 'POST':
        return soumettre(request)

    form, resultats = filtrer_publics(request)
    if form is None:
        return resultats
    resultats = form.ordonner(avec_details(resultats))
    page, pagination = paginer(request, resultats, SIGNALEMENTS_PAR_PAGE)
    # Lot 7 : « près de moi » donne la distance de chaque résultat
    ecarts = getattr(form, 'ecarts', None) or {}
    return JsonResponse({
        'resultats': [
            {**ser.resume_signalement(s), **({'distance_m': ecarts[s.pk]} if s.pk in ecarts else {})}
            for s in page
        ],
        'pagination': pagination,
    })


def soumettre(request):
    """Nouveau signalement (citoyen connecté ou visiteur anonyme)."""
    # Les services et l'administration suivent et traitent les signalements :
    # ils n'en créent pas (lot 7 : l'administrateur général non plus)
    if request.user.is_authenticated and request.user.est_gestionnaire:
        return erreur(
            "Les comptes des services et de l'administration suivent et traitent "
            "les signalements : ils n'en créent pas.", 403, 'interdit',
        )
    form = SignalementForm(request.POST, request.FILES, utilisateur=request.user)
    try:
        verifier_limite(request)
    except SoumissionRefusee as e:
        return erreur(str(e), e.statut_http, 'limite')
    if not form.is_valid():
        return erreurs_formulaire(form)
    try:
        signalement = creer_signalement(request, form)
    except SoumissionRefusee as e:
        return erreur(str(e), e.statut_http)
    return JsonResponse({
        'id': signalement.pk,
        'publie': not signalement.sous_categorie.sensible,
        'service': signalement.sous_categorie.categorie.service,
        'echeance': ser.date_iso(signalement.date_echeance),
    }, status=201)


# ------------------------------------------
# Carte : seulement la zone affichée, points proches regroupés
# ------------------------------------------

POINTS_SANS_REGROUPEMENT = 300   # en dessous : tous les points, sans groupes
ZOOM_SANS_REGROUPEMENT = 17      # à ce zoom (rue), plus de groupes
POINTS_PAR_CASE = 3              # case de la grille avec plus de points → un groupe
POINTS_MAX = 1500


def lire_nombre(request, nom, defaut, minimum, maximum):
    valeur = request.GET.get(nom)
    if valeur in (None, ''):
        return defaut
    try:
        nombre = float(valeur)
    except ValueError:
        raise RequeteInvalide(f"Paramètre « {nom} » invalide.")
    if math.isnan(nombre) or math.isinf(nombre):
        raise RequeteInvalide(f"Paramètre « {nom} » invalide.")
    return min(max(nombre, minimum), maximum)


def zone_demandee(request):
    """Zone affichée (?sud=&ouest=&nord=&est=&zoom=), toute la Guinée par défaut."""
    return {
        'sud': lire_nombre(request, 'sud', float(GUINEE_LATITUDE_MIN), -90, 90),
        'nord': lire_nombre(request, 'nord', float(GUINEE_LATITUDE_MAX), -90, 90),
        'ouest': lire_nombre(request, 'ouest', float(GUINEE_LONGITUDE_MIN), -180, 180),
        'est': lire_nombre(request, 'est', float(GUINEE_LONGITUDE_MAX), -180, 180),
        'zoom': int(lire_nombre(request, 'zoom', 7, 1, 20)),
    }


def dans_la_zone(signalements, zone):
    return signalements.exclude(latitude=None).filter(
        latitude__gte=zone['sud'], latitude__lte=zone['nord'],
        longitude__gte=zone['ouest'], longitude__lte=zone['est'],
    )


def compter_par_categorie(signalements):
    return {
        str(k): v for k, v in
        signalements.values_list('sous_categorie__categorie').annotate(nb=Count('id')).order_by()
    }


def filtrer_categories(request, signalements):
    """?categories=1,4,7 : seulement ces catégories (0 = aucune)."""
    categories = request.GET.get('categories', '')
    if not categories:
        return signalements
    ids = [int(c) for c in categories.split(',')[:20] if c.isdigit()]
    return signalements.filter(sous_categorie__categorie__in=ids)


def regrouper(signalements, zoom):
    """
    Avec beaucoup de signalements, les points proches sont regroupés sur
    une grille dont la taille dépend du zoom : la carte reste rapide même
    avec des dizaines de milliers de signalements.
    Retourne (ids des points à montrer un par un, groupes, total).
    """
    positions = list(signalements.values_list('id', 'latitude', 'longitude'))
    total = len(positions)

    groupes, ids_points = [], []
    if total <= POINTS_SANS_REGROUPEMENT or zoom >= ZOOM_SANS_REGROUPEMENT:
        ids_points = [p[0] for p in positions]
    else:
        # Case de la grille : un quart de tuile de carte à ce zoom
        taille = 360 / (2 ** zoom) / 4
        cases = defaultdict(list)
        for pk, lat, lng in positions:
            cases[(math.floor(float(lat) / taille), math.floor(float(lng) / taille))].append(
                (pk, float(lat), float(lng))
            )
        for contenu in cases.values():
            if len(contenu) <= POINTS_PAR_CASE:
                ids_points.extend(pk for pk, _, _ in contenu)
            else:
                groupes.append({
                    'lat': round(sum(c[1] for c in contenu) / len(contenu), 6),
                    'lng': round(sum(c[2] for c in contenu) / len(contenu), 6),
                    'nb': len(contenu),
                })
    return ids_points[:POINTS_MAX], groupes, total


def points_de_carte(ids):
    return Signalement.objects.filter(pk__in=ids).select_related(
        'sous_categorie__categorie', 'quartier__commune__region', 'statut'
    ).annotate(nb_votes=Count('votes'))


@api('GET')
def carte(request):
    """
    Signalements publics géolocalisés de la zone affichée
    (?sud=&ouest=&nord=&est=&zoom=, filtres optionnels ;
    ?categories=1,4,7 : seulement ces catégories, 0 = aucune).
    Les points proches sont regroupés (voir regrouper).
    """
    form, resultats = filtrer_publics(request)
    if form is None:
        return resultats
    zone = zone_demandee(request)
    resultats = dans_la_zone(resultats, zone)
    # Nombre par catégorie dans la zone (cases à cocher de la carte)
    par_categorie = compter_par_categorie(resultats)
    ids_points, groupes, total = regrouper(filtrer_categories(request, resultats), zone['zoom'])
    return JsonResponse({
        'points': [ser.point_carte(s) for s in points_de_carte(ids_points)],
        'groupes': groupes,
        'total': total,
        'par_categorie': par_categorie,
    })


@api('GET')
def proches(request):
    """
    Signalements ouverts à moins de 100 m du point choisi, dans la même
    catégorie : proposés avant l'envoi pour éviter les doublons.
    """
    latitude = lire_nombre(request, 'lat', None, -90, 90)
    longitude = lire_nombre(request, 'lng', None, -180, 180)
    if latitude is None or longitude is None:
        return erreur("Position manquante.", 400)
    categorie = request.GET.get('categorie') or None
    if categorie is not None and not str(categorie).isdigit():
        return erreur("Catégorie invalide.", 400)

    trouves = signalements_proches(latitude, longitude, categorie)
    details = {s.pk: s for s in avec_details(Signalement.objects.filter(pk__in=[s.pk for s in trouves]))}
    utilisateur = request.user
    deja_votes = set()
    if utilisateur.is_authenticated:
        deja_votes = set(Vote.objects.filter(
            utilisateur=utilisateur, signalement_id__in=details
        ).values_list('signalement_id', flat=True))
    return JsonResponse({
        'resultats': [
            {
                **ser.resume_signalement(details[s.pk]),
                'distance_m': s.distance_m,
                'a_vote': s.pk in deja_votes,
                'est_auteur': utilisateur.is_authenticated and s.utilisateur_id == utilisateur.pk,
            }
            for s in trouves if s.pk in details
        ],
    })


def suivi_du_detail(signalement, utilisateur):
    """Lot 7 : bloc « Suivre » (rien sur un signalement rejeté ou sensible)."""
    from .vues_citoyens import etat_suivi
    if signalement.statut.code == STATUT_REJETE or signalement.sous_categorie.sensible:
        return None
    return etat_suivi(signalement, utilisateur)


@api('GET')
def detail(request, pk):
    # Rejetés et sensibles : visibles seulement par l'auteur, le service et l'administration
    utilisateur = request.user
    signalement = get_object_or_404(
        avec_details(Signalement.objects.visibles_par(utilisateur)), pk=pk
    )
    est_auteur = utilisateur.is_authenticated and signalement.utilisateur_id == utilisateur.pk
    a_vote = utilisateur.is_authenticated and Vote.objects.filter(
        utilisateur=utilisateur, signalement=signalement
    ).exists()
    peut_gerer = utilisateur.is_authenticated and utilisateur.du_service(signalement)
    return JsonResponse({
        **ser.detail_signalement(
            signalement, utilisateur, gestion=peut_gerer, identite=voit_identites(utilisateur)
        ),
        'est_auteur': est_auteur,
        'a_vote': a_vote,
        # L'auteur ne peut pas soutenir son propre signalement ; lot 7 : seuls
        # les habitants confirment (pas les services ni l'administration)
        'peut_voter': (
            utilisateur.is_authenticated and gagne_des_points(utilisateur) and not est_auteur
            and signalement.statut.code != STATUT_REJETE
            and not signalement.sous_categorie.sensible
        ),
        'peut_gerer': peut_gerer,
        # Lot 7 : « Suivre » (habitants ; l'auteur et les soutiens suivent déjà)
        'suivi': suivi_du_detail(signalement, utilisateur),
    })


@api('GET')
def video(request, pk):
    """
    Vidéo d'un signalement (lot 4 bis). Publique une fois validée par le
    service ; avant, seuls l'auteur, le service et l'administration la voient.
    """
    utilisateur = request.user
    signalement = get_object_or_404(
        Signalement.objects.visibles_par(utilisateur).select_related('sous_categorie__categorie'), pk=pk
    )
    fichier = get_object_or_404(VideoSignalement, signalement=signalement)
    autorise = fichier.publique or (
        utilisateur.is_authenticated
        and (signalement.utilisateur_id == utilisateur.pk or utilisateur.du_service(signalement))
    )
    if not autorise:
        raise Http404
    return servir_fichier(request, fichier.fichier, fichier.type_mime)


# ==========================================
# INTERACTIONS : VOTES ET COMMENTAIRES
# ==========================================

@api('POST', acces='connecte')
def voter(request, pk):
    """
    Ajoute ou retire le soutien (« moi aussi ») du citoyen.
    Un double clic ou deux onglets ne provoquent plus d'erreur serveur :
    le vote en double est refusé par la base et traité comme déjà fait.
    """
    signalement = get_object_or_404(Signalement.objects.publics(), pk=pk)
    if not gagne_des_points(request.user):
        return erreur(
            "Ce sont les habitants qui confirment un signalement : les comptes des "
            "services et de l'administration ne le font pas.", 403, 'citoyens',
        )
    if limite_atteinte('votes', request.user.pk, VOTES_MAX_PAR_MINUTE):
        return erreur("Trop de votes en peu de temps. Réessayez dans une minute.", 429, 'limite')
    compter('votes', request.user.pk, 60)

    supprimes, _ = Vote.objects.filter(utilisateur=request.user, signalement=signalement).delete()
    if supprimes:
        a_vote = False
    elif signalement.utilisateur_id == request.user.pk:
        return erreur(
            "Vous ne pouvez pas soutenir votre propre signalement.", 403, 'auteur'
        )
    else:
        try:
            with transaction.atomic():
                Vote.objects.create(utilisateur=request.user, signalement=signalement)
        except IntegrityError:
            pass  # une requête simultanée a déjà enregistré ce vote
        a_vote = True

    return JsonResponse({'a_vote': a_vote, 'nb_votes': signalement.votes.count()})


@api('POST', acces='connecte')
def verifier(request, pk):
    """
    « Est-ce vraiment réparé ? » : oui (photo facultative, +3 avec photo
    quand la résolution est confirmée) ou non (photo obligatoire : ouvre une
    contestation). L'auteur peut noter le service de 1 à 5.
    """
    signalement = get_object_or_404(
        Signalement.objects.visibles_par(request.user).select_related('statut', 'utilisateur'), pk=pk
    )
    photo = request.FILES.get('photo')
    if photo:
        try:
            photo = valider_et_optimiser_image(photo, TAILLE_MAX_PHOTO_MO, DIMENSION_MAX_PHOTO)
        except ValidationError as e:
            return erreur(e.messages[0], 400, 'photo')
    note = request.POST.get('note', '')
    try:
        repondre(
            signalement, request.user, request.POST.get('reponse', ''), photo=photo,
            commentaire=request.POST.get('commentaire', ''),
            note=int(note) if note.isdigit() else None,
            # Lot 7 : « non » encadré (motif, position du téléphone)
            motif=request.POST.get('motif', ''),
            latitude=request.POST.get('latitude'), longitude=request.POST.get('longitude'),
        )
    except ReponseRefusee as e:
        return erreur(str(e), 400, 'verification')
    signalement.refresh_from_db()
    return JsonResponse({'verification': ser.verification_publique(signalement, request.user)})


@api('POST', acces='connecte')
def commenter(request, pk):
    signalement = get_object_or_404(
        Signalement.objects.visibles_par(request.user).select_related('utilisateur'), pk=pk
    )
    contenu = str(donnees(request).get('contenu', '')).strip()

    if limite_atteinte('commentaires', request.user.pk, COMMENTAIRES_MAX_PAR_10_MIN):
        return erreur("Vous commentez trop vite. Réessayez dans quelques minutes.", 429, 'limite')
    if not contenu:
        return erreur("Le commentaire est vide.", 400, champs={'contenu': ["Écrivez un message."]})
    if len(contenu) > LONGUEUR_MAX_COMMENTAIRE:
        message = f"{LONGUEUR_MAX_COMMENTAIRE} caractères au maximum."
        return erreur(f"Le commentaire est trop long ({message})", 400, champs={'contenu': [message]})

    compter('commentaires', request.user.pk, 10 * 60)
    with transaction.atomic():
        nouveau = Commentaire.objects.create(
            utilisateur=request.user, signalement=signalement, contenu=contenu
        )
        # L'auteur du signalement est prévenu dans le site (pas d'email)
        if signalement.utilisateur_id:
            notifier(
                [signalement.utilisateur], Notification.COMMENTAIRE,
                f"Nouveau commentaire sur « {signalement.titre[:80]} »",
                message=contenu[:200], signalement=signalement, email=False,
                sauf=request.user,
            )
    return JsonResponse(
        ser.commentaire(nouveau, request.user, signalement, identite=voit_identites(request.user)),
        status=201,
    )


@api('DELETE', acces='connecte')
def supprimer_commentaire(request, pk):
    # Seul l'auteur peut supprimer son commentaire
    commentaire = get_object_or_404(Commentaire, pk=pk, utilisateur=request.user)
    commentaire.delete()
    return JsonResponse({'supprime': True})


# ==========================================
# ESPACE CITOYEN
# ==========================================

@api('GET', acces='connecte')
def mes_signalements(request):
    """
    Signalements du citoyen, y compris ceux retirés du site par un
    service : il voit pourquoi au lieu de les voir disparaître.
    """
    mes = Signalement.tous.filter(utilisateur=request.user)
    actifs = mes.filter(date_suppression__isnull=True)
    compteurs = actifs.aggregate(
        total=Count('id'),
        en_attente=Count('id', filter=Signalement.filtre_statut(STATUT_EN_ATTENTE)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        rejetes=Count('id', filter=Signalement.filtre_statut(STATUT_REJETE)),
    )
    votes_recus = Vote.objects.filter(signalement__in=actifs).count()
    motifs = dict(
        ActionModeration.objects.filter(
            signalement__in=mes.filter(date_suppression__isnull=False), type_action='suppression'
        ).order_by('date_action').values_list('signalement_id', 'motif')
    )
    liste = avec_details(mes).order_by('-date_creation')
    return JsonResponse({
        'compteurs': {
            **compteurs,
            'votes_recus': votes_recus,
            'supprimes': mes.filter(date_suppression__isnull=False).count(),
        },
        'resultats': [
            {
                **ser.resume_signalement(s, identite=True),
                'supprime': s.date_suppression is not None,
                'motif_suppression': motifs.get(s.pk) or '' if s.date_suppression else '',
            }
            for s in liste
        ],
    })


# ==========================================
# TRANSPARENCE : résultats par commune et par service
# ==========================================

PERIODES_TRANSPARENCE = {'30': 30, '90': 90, '365': 365}


def mesures():
    """Compteurs, taux, délais et retards (expressions d'agrégation)."""
    maintenant = timezone.now()
    return dict(
        total=Count('id'),
        resolus=Count('id', filter=Q(statut__code=STATUT_RESOLU)),
        en_cours=Count('id', filter=Q(statut__code=STATUT_EN_COURS)),
        en_attente=Count('id', filter=Q(statut__code=STATUT_EN_ATTENTE)),
        dans_les_delais=Count('id', filter=Q(
            statut__code=STATUT_RESOLU, date_resolution__lte=F('date_echeance')
        )),
        resolus_avec_echeance=Count('id', filter=Q(
            statut__code=STATUT_RESOLU, date_echeance__isnull=False
        )),
        en_retard=Count('id', filter=Q(
            statut__code__in=(STATUT_EN_ATTENTE, STATUT_EN_COURS), date_echeance__lt=maintenant
        )),
        delai_moyen=Avg(
            F('date_resolution') - F('date_creation'), filter=Q(statut__code=STATUT_RESOLU)
        ),
    )


def mise_en_forme(ligne):
    delai = ligne['delai_moyen']
    return {
        'total': ligne['total'],
        'resolus': ligne['resolus'],
        'en_cours': ligne['en_cours'],
        'en_attente': ligne['en_attente'],
        'en_retard': ligne['en_retard'],
        'taux_resolution': taux_resolution(ligne['resolus'], ligne['total']),
        'delai_moyen_jours': round(delai.total_seconds() / 86400, 1) if delai else None,
        'respect_des_delais': (
            round(ligne['dans_les_delais'] / ligne['resolus_avec_echeance'] * 100)
            if ligne['resolus_avec_echeance'] else None
        ),
    }


def indicateurs(groupe_par, signalements):
    """Indicateurs regroupés par `groupe_par` (commune, catégorie...)."""
    return {
        ligne[groupe_par]: mise_en_forme(ligne)
        for ligne in signalements.values(groupe_par).annotate(**mesures()).order_by()
    }


VIDE = {
    'total': 0, 'resolus': 0, 'en_cours': 0, 'en_attente': 0, 'en_retard': 0,
    'taux_resolution': 0, 'delai_moyen_jours': None, 'respect_des_delais': None,
}


def avis_des_habitants(signalements):
    """
    Par service (et pour toute la ville) : faux « résolus » démasqués
    (contestations confirmées) et note moyenne donnée par les auteurs.
    """
    from interactions.models import Verification

    reponses = Verification.objects.filter(signalement__in=signalements)
    faux = defaultdict(set)
    for service, signalement, tour in (
        reponses.filter(reponse=Verification.NON, etat=Verification.RETENUE)
        .values_list('signalement__sous_categorie__categorie', 'signalement', 'resolution_du')
    ):
        faux[service].add((signalement, tour))
    notes = {
        service: (moyenne, nombre)
        for service, moyenne, nombre in reponses.exclude(note=None)
        .values_list('signalement__sous_categorie__categorie')
        .annotate(moyenne=Avg('note'), nombre=Count('id')).order_by()
    }

    def avis(service):
        moyenne, nombre = notes.get(service, (None, 0))
        return {
            'faux_resolus': len(faux.get(service, ())),
            'note_moyenne': round(moyenne, 1) if moyenne else None,
            'nb_notes': nombre,
        }

    tout = reponses.exclude(note=None).aggregate(moyenne=Avg('note'), nombre=Count('id'))
    global_ = {
        'faux_resolus': sum(len(v) for v in faux.values()),
        'note_moyenne': round(tout['moyenne'], 1) if tout['moyenne'] else None,
        'nb_notes': tout['nombre'],
    }
    return avis, global_


def degats_causes_par_des_tiers(valides):
    """
    Lot 4 bis : dégâts dont l'auteur connaît la cause, responsables
    identifiés, dégâts réparés aux frais du responsable, conduites
    dangereuses signalées. Aucune plaque, aucun nom : des totaux seulement.
    """
    causes = CauseDegat.objects.filter(signalement__in=valides)
    totaux = causes.aggregate(
        declares=Count('pk', filter=Q(signalement__sous_categorie__sans_reparation=False)),
        identifies=Count('pk', filter=Q(responsable_identifie=True)),
        repares=Count('pk', filter=Q(reparation_payee=True)),
        immobilises=Count('pk', filter=Q(vehicule_immobilise=True)),
    )
    par_vehicule = dict(
        causes.values_list('vehicule').annotate(n=Count('pk')).order_by()
    )
    return {
        **totaux,
        'conduites_dangereuses': valides.filter(sous_categorie__sans_reparation=True).count(),
        'vehicules': [
            {'code': code, 'nom': nom, 'total': par_vehicule[code]}
            for code, nom in CauseDegat.VEHICULES if par_vehicule.get(code)
        ],
    }


@api('GET')
def transparence(request):
    """
    Page publique « Transparence » : ce que fait chaque service et ce qui
    se passe dans chaque région et chaque commune (?region= pour n'en
    regarder qu'une). Les signalements rejetés ne comptent pas.
    Les signalements sensibles comptent dans les totaux (jamais détaillés).
    """
    periode = request.GET.get('periode', '')
    valides = Signalement.objects.exclude(statut__code=STATUT_REJETE)
    if periode in PERIODES_TRANSPARENCE:
        valides = valides.filter(
            date_creation__gte=timezone.now() - timedelta(days=PERIODES_TRANSPARENCE[periode])
        )

    # Lot 11 : les régions se comparent toujours toutes ; le reste de la page
    # suit la région choisie
    par_region = indicateurs('quartier__commune__region', valides)
    region = Region.objects.filter(pk=identifiant(request, 'region') or 0).first()
    communes = Commune.objects.all()
    if region:
        valides = valides.filter(quartier__commune__region=region)
        communes = communes.filter(region=region)

    global_ = mise_en_forme(valides.aggregate(**mesures()))
    par_commune = indicateurs('quartier__commune', valides)
    par_service = indicateurs('sous_categorie__categorie', valides)
    avis, avis_global = avis_des_habitants(valides)
    degats = degats_causes_par_des_tiers(valides)

    return JsonResponse({
        'periode': periode if periode in PERIODES_TRANSPARENCE else 'tout',
        'global': {**global_, **avis_global},
        # Lot 4 : paiements (simulés) versés aux citoyens, toutes périodes
        'remuneration': bilan_remuneration(),
        # Lot 4 bis : dégâts causés par un véhicule, suivi « casseur-payeur »
        'degats': degats,
        'region': ser.region(region) if region else None,
        'regions': [{**ser.region(r), **par_region.get(r.pk, VIDE)} for r in Region.objects.all()],
        'communes': sorted(
            [
                {'id': c.pk, 'nom': c.nom, 'region': c.region_id, **par_commune.get(c.pk, VIDE)}
                for c in communes
            ],
            key=lambda c: (-c['total'], c['nom']),
        ),
        'services': [
            {**ser.categorie(c), **par_service.get(c.pk, VIDE), **avis(c.pk)}
            for c in CategorieProbleme.objects.all()
        ],
    })


# ------------------------------------------
# Classement des citoyens (points gagnés par des problèmes résolus)
# ------------------------------------------

CLASSEMENT_TAILLE = 20


def identifiant(request, nom):
    """Paramètre numérique facultatif (?commune=3) ; invalide = ignoré."""
    valeur = request.GET.get(nom, '')
    return int(valeur) if valeur.isdigit() else None


@api('GET')
def classement(request):
    """
    Les citoyens qui ont fait régler le plus de problèmes, sur toute la
    période ou le mois en cours, dans tout le pays ou une région, une
    commune, un quartier, un service. Le classement montre le nom d'utilisateur, le
    niveau et les points, jamais quels signalements (un signalement
    anonyme compte sans être révélé).
    """
    periode = request.GET.get('periode', 'tout')
    if periode not in PERIODES:
        periode = 'tout'
    filtres = {nom: identifiant(request, nom) for nom in ('region', 'commune', 'quartier', 'service')}
    lignes = classer(periode, **filtres)

    tete = lignes[:CLASSEMENT_TAILLE]
    comptes = Utilisateur.objects.select_related('role').in_bulk([l['utilisateur'] for l in tete])
    moi_connecte = request.user.is_authenticated and gagne_des_points(request.user)
    resultat = []
    for l in tete:
        u = comptes[l['utilisateur']]
        resultat.append({
            'rang': l['rang'],
            'utilisateur': ser.utilisateur_public(u),
            'points': l['points'],
            'resolus': l['resolus'],
            'niveau': niveau_de(u),
            'est_moi': moi_connecte and u.pk == request.user.pk,
        })

    moi = None
    if moi_connecte:
        ligne = next((l for l in lignes if l['utilisateur'] == request.user.pk), None)
        moi = {
            'points': ligne['points'] if ligne else 0,
            'niveau': niveau_de(request.user),
            'rang': ligne['rang'] if ligne else None,
        }
    return JsonResponse({
        'classement': resultat,
        'participants': len(lignes),
        'moi': moi,
        'periode': periode,
        'filtres': filtres,
        **regles(),
    })
