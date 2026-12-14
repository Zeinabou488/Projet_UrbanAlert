# ==========================================
# API : PARTIE PUBLIQUE ET CITOYENNE
# Référentiels, accueil, liste/carte/détail des signalements,
# soumission, votes, commentaires, « mes signalements ».
# ==========================================

from datetime import timedelta

from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from interactions.models import Commentaire, Vote
from localisation.models import Commune
from signalements.forms import FiltreSignalementForm, SignalementForm, PHOTOS_MAX
from signalements.models import (
    CONAKRY_LATITUDE_MAX,
    CONAKRY_LATITUDE_MIN,
    CONAKRY_LONGITUDE_MAX,
    CONAKRY_LONGITUDE_MIN,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    TRANSITIONS_STATUT,
    CategorieProbleme,
    Signalement,
    StatutSignalement,
    taux_resolution,
)
from signalements.services import SoumissionRefusee, creer_signalement, verifier_limite
from UrbanAlert.limitation import compter, limite_atteinte
from utilisateurs.models import Role
from . import serialiseurs as ser
from .outils import api, donnees, erreur, erreurs_formulaire, paginer


SIGNALEMENTS_PAR_PAGE = 12
LONGUEUR_MAX_COMMENTAIRE = 1000
COMMENTAIRES_MAX_PAR_10_MIN = 10


def avec_details(signalements):
    """Jointures et compteurs nécessaires à resume_signalement()."""
    return signalements.select_related(
        'sous_categorie__categorie', 'quartier__commune', 'statut', 'utilisateur'
    ).prefetch_related('photos').annotate(
        nb_votes=Count('votes', distinct=True),
        nb_commentaires=Count(
            'commentaires', filter=Q(commentaires__est_modere=False), distinct=True
        ),
    )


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
    categories = CategorieProbleme.objects.prefetch_related('sous_categories')
    return JsonResponse({
        'communes': [
            {
                'id': c.pk,
                'nom': c.nom,
                'quartiers': [{'id': q.pk, 'nom': q.nom} for q in c.quartiers.all()],
            }
            for c in communes
        ],
        'categories': [
            {
                **ser.categorie(c),
                'description': c.description or '',
                'sous_categories': [{'id': s.pk, 'nom': s.nom} for s in c.sous_categories.all()],
            }
            for c in categories
        ],
        'statuts': [ser.statut(s) for s in StatutSignalement.objects.all()],
        'priorites': [ser.priorite(code) for code, _ in Signalement.PRIORITE_CHOICES],
        'transitions': {code: list(suivants) for code, suivants in TRANSITIONS_STATUT.items()},
        'roles': [{'id': r.pk, 'nom': r.nom} for r in Role.objects.order_by('nom')],
        'zone': {
            'sud_ouest': [float(CONAKRY_LATITUDE_MIN), float(CONAKRY_LONGITUDE_MIN)],
            'nord_est': [float(CONAKRY_LATITUDE_MAX), float(CONAKRY_LONGITUDE_MAX)],
        },
        'photos_max': PHOTOS_MAX,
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
            & ~Q(sous_categories__signalements__statut__code=STATUT_REJETE),
        )
    ).order_by('-nb', 'nom')

    return JsonResponse({
        'chiffres': {
            'total': compteurs['total'],
            'resolus': compteurs['resolus'],
            'en_cours': compteurs['en_cours'],
            'urgences': Signalement.objects.urgences_ouvertes().count(),
            'quartiers': compteurs['quartiers'],
            'taux_resolution': taux_resolution(compteurs['resolus'], compteurs['total']),
            'ce_mois': publics.filter(date_creation__gte=il_y_a_30_jours).count(),
        },
        'a_la_une': [ser.resume_signalement(s) for s in a_la_une],
        'derniers_resolus': [ser.resume_signalement(s) for s in resolus],
        'par_categorie': [{**ser.categorie(c), 'nb': c.nb} for c in par_categorie],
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
    return JsonResponse({
        'resultats': [ser.resume_signalement(s) for s in page],
        'pagination': pagination,
    })


def soumettre(request):
    """Nouveau signalement (citoyen connecté ou visiteur anonyme)."""
    form = SignalementForm(request.POST, request.FILES)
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
    return JsonResponse({'id': signalement.pk}, status=201)


@api('GET')
def carte(request):
    """Tous les signalements publics géolocalisés (filtres optionnels)."""
    form, resultats = filtrer_publics(request)
    if form is None:
        return resultats
    resultats = resultats.exclude(latitude=None).select_related(
        'sous_categorie__categorie', 'quartier__commune', 'statut'
    ).annotate(nb_votes=Count('votes'))
    return JsonResponse({'points': [ser.point_carte(s) for s in resultats]})


@api('GET')
def detail(request, pk):
    # Un signalement rejeté n'est visible que par son auteur et les modérateurs
    signalement = get_object_or_404(
        avec_details(Signalement.objects.visibles_par(request.user)), pk=pk
    )
    utilisateur = request.user
    est_auteur = utilisateur.is_authenticated and signalement.utilisateur_id == utilisateur.pk
    a_vote = utilisateur.is_authenticated and Vote.objects.filter(
        utilisateur=utilisateur, signalement=signalement
    ).exists()
    return JsonResponse({
        **ser.detail_signalement(signalement, utilisateur),
        'est_auteur': est_auteur,
        'a_vote': a_vote,
        # L'auteur ne peut pas confirmer son propre signalement
        'peut_voter': (
            utilisateur.is_authenticated and not est_auteur
            and signalement.statut.code != STATUT_REJETE
        ),
        'peut_gerer': utilisateur.is_authenticated and utilisateur.est_moderateur,
    })


# ==========================================
# INTERACTIONS : VOTES ET COMMENTAIRES
# ==========================================

@api('POST', acces='connecte')
def voter(request, pk):
    """Ajoute ou retire la confirmation (« moi aussi ») du citoyen."""
    signalement = get_object_or_404(Signalement.objects.publics(), pk=pk)
    vote = Vote.objects.filter(utilisateur=request.user, signalement=signalement).first()

    if vote:
        # Retirer un vote est toujours possible (même un ancien auto-vote)
        vote.delete()
        a_vote = False
    elif signalement.utilisateur_id == request.user.pk:
        return erreur(
            "Vous ne pouvez pas confirmer votre propre signalement.", 403, 'auteur'
        )
    else:
        Vote.objects.create(utilisateur=request.user, signalement=signalement)
        a_vote = True

    return JsonResponse({'a_vote': a_vote, 'nb_votes': signalement.votes.count()})


@api('POST', acces='connecte')
def commenter(request, pk):
    signalement = get_object_or_404(Signalement.objects.visibles_par(request.user), pk=pk)
    contenu = str(donnees(request).get('contenu', '')).strip()

    if limite_atteinte('commentaires', request.user.pk, COMMENTAIRES_MAX_PAR_10_MIN):
        return erreur("Vous commentez trop vite. Réessayez dans quelques minutes.", 429, 'limite')
    if not contenu:
        return erreur("Le commentaire est vide.", 400, champs={'contenu': ["Écrivez un message."]})
    if len(contenu) > LONGUEUR_MAX_COMMENTAIRE:
        message = f"{LONGUEUR_MAX_COMMENTAIRE} caractères au maximum."
        return erreur(f"Le commentaire est trop long ({message})", 400, champs={'contenu': [message]})

    compter('commentaires', request.user.pk, 10 * 60)
    nouveau = Commentaire.objects.create(
        utilisateur=request.user, signalement=signalement, contenu=contenu
    )
    return JsonResponse(ser.commentaire(nouveau, request.user), status=201)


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
    mes = Signalement.objects.filter(utilisateur=request.user)
    compteurs = mes.aggregate(
        total=Count('id'),
        en_attente=Count('id', filter=Signalement.filtre_statut('en_attente')),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        rejetes=Count('id', filter=Signalement.filtre_statut(STATUT_REJETE)),
    )
    votes_recus = Vote.objects.filter(signalement__in=mes).count()
    liste = avec_details(mes).order_by('-date_creation')
    return JsonResponse({
        'compteurs': {**compteurs, 'votes_recus': votes_recus},
        'resultats': [ser.resume_signalement(s, gestion=True) for s in liste],
    })
