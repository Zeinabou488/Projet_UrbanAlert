# ==========================================
# VUES : MODULE SIGNALEMENTS
# Soumission, liste, détail, mes signalements,
# carte interactive, API JSON pour filtres
# ==========================================

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

from interactions.models import Vote
from localisation.models import Commune, Quartier
from UrbanAlert.limitation import adresse_ip, compter, limite_atteinte
from .models import (
    CONAKRY_LATITUDE_MAX,
    CONAKRY_LATITUDE_MIN,
    CONAKRY_LONGITUDE_MAX,
    CONAKRY_LONGITUDE_MIN,
    STATUT_EN_ATTENTE,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    CategorieProbleme,
    SousCategorie,
    Signalement,
    StatutSignalement,
    PhotoSignalement,
    HistoriqueStatut,
)
from .forms import SignalementForm, FiltreSignalementForm


SIGNALEMENTS_PAR_PAGE = 12

# Anti-spam : nombre maximal de signalements par heure
SIGNALEMENTS_MAX_ANONYME = 5      # par adresse IP, sans compte
SIGNALEMENTS_MAX_CONNECTE = 20    # par compte


def limite_signalements(request):
    """Identifiant et plafond utilisés pour limiter les soumissions."""
    if request.user.is_authenticated:
        return f'compte:{request.user.pk}', SIGNALEMENTS_MAX_CONNECTE
    return f'ip:{adresse_ip(request)}', SIGNALEMENTS_MAX_ANONYME


# ==========================================
# VUE : SOUMISSION D'UN SIGNALEMENT
# Accessible aux citoyens connectés ET anonymes
# ==========================================

def soumettre_signalement(request):
    """
    Formulaire de soumission d'un nouveau signalement.
    - Citoyen connecté : auteur enregistré
    - Visiteur anonyme : est_anonyme = True
    """

    statut_initial = StatutSignalement.objects.filter(code=STATUT_EN_ATTENTE).first()
    if statut_initial is None:
        messages.error(
            request,
            "Le service de signalement n'est pas encore configuré. "
            "Merci de réessayer plus tard."
        )
        return redirect('accueil')

    identifiant, maximum = limite_signalements(request)

    if request.method == 'POST':

        form = SignalementForm(request.POST, request.FILES)

        if limite_atteinte('signalements', identifiant, maximum):
            form.add_error(
                None,
                "Vous avez envoyé beaucoup de signalements en peu de temps. "
                "Merci de réessayer dans une heure."
            )

        elif form.is_valid():

            signalement = form.save(commit=False)

            # Associer l'utilisateur connecté s'il existe
            if request.user.is_authenticated:
                signalement.utilisateur = request.user
            else:
                # Forcer le flag anonyme si non connecté
                signalement.est_anonyme = True

            # Attribuer le statut initial "En attente"
            signalement.statut = statut_initial

            # Tout ou rien : signalement, historique et photo sont
            # enregistrés ensemble (pas de signalement à moitié créé)
            with transaction.atomic():
                signalement.save()

                # Enregistrer la première entrée d'historique
                HistoriqueStatut.objects.create(
                    signalement=signalement,
                    ancien_statut=None,
                    nouveau_statut=statut_initial,
                    commentaire_admin="Signalement créé"
                )

                # Sauvegarder la photo (déjà vérifiée et allégée par le formulaire)
                photo = form.cleaned_data.get('photo')
                if photo:
                    PhotoSignalement.objects.create(
                        signalement=signalement,
                        fichier=photo
                    )

            compter('signalements', identifiant, 3600)

            messages.success(
                request,
                "Votre signalement a été soumis avec succès !"
            )
            return redirect('detail_signalement', pk=signalement.pk)

    else:
        form = SignalementForm()

    # Contexte enrichi pour la page
    context = {
        'form': form,
        # Zone couverte, pour limiter la carte du formulaire à Conakry
        'zone_gps': [
            [float(CONAKRY_LATITUDE_MIN), float(CONAKRY_LONGITUDE_MIN)],
            [float(CONAKRY_LATITUDE_MAX), float(CONAKRY_LONGITUDE_MAX)],
        ],
        'communes': Commune.objects.all(),
        'categories': CategorieProbleme.objects.prefetch_related('sous_categories').all(),
    }
    return render(request, 'signalements/soumettre.html', context)


# ==========================================
# VUE : LISTE DES SIGNALEMENTS (publique)
# Avec filtres par commune, catégorie, statut
# ==========================================

def liste_signalements(request):
    """
    Liste publique de tous les signalements avec filtres.
    Les signalements les plus votés remontent en priorité.
    """

    # Les signalements rejetés ne sont pas affichés au public.
    # prefetch_related('photos') : les photos de toute la page sont chargées
    # en 1 requête au lieu d'une requête par signalement.
    signalements = Signalement.objects.publics().select_related(
        'sous_categorie__categorie',
        'quartier__commune',
        'statut',
        'utilisateur'
    ).prefetch_related(
        'photos'
    ).annotate(
        nb_votes=Count('votes')
    ).order_by('-est_urgence', '-nb_votes', '-date_creation')

    form = FiltreSignalementForm(request.GET, public=True)

    if form.is_valid():
        signalements = form.filtrer(signalements)

    page = Paginator(signalements, SIGNALEMENTS_PAR_PAGE).get_page(request.GET.get('page'))

    # Paramètres de filtre conservés dans les liens de pagination
    parametres = request.GET.copy()
    parametres.pop('page', None)

    context = {
        'signalements': page,
        'page': page,
        'parametres_filtre': parametres.urlencode(),
        'form': form,
        'total': page.paginator.count,
    }
    return render(request, 'signalements/liste.html', context)


# ==========================================
# VUE : DÉTAIL D'UN SIGNALEMENT
# Avec commentaires, votes, historique
# ==========================================

def detail_signalement(request, pk):
    """
    Page de détail d'un signalement.
    Affiche les photos, commentaires, votes et historique.
    """

    # Un signalement rejeté n'est visible que par son auteur et les modérateurs
    signalement = get_object_or_404(
        Signalement.objects.visibles_par(request.user).select_related(
            'sous_categorie__categorie',
            'quartier__commune',
            'statut',
            'utilisateur'
        ).annotate(nb_votes=Count('votes')),
        pk=pk
    )

    # Vérifier si l'utilisateur connecté a déjà voté
    a_vote = False
    if request.user.is_authenticated:
        a_vote = Vote.objects.filter(
            utilisateur=request.user,
            signalement=signalement
        ).exists()

    # Commentaires non modérés uniquement
    commentaires = signalement.commentaires.filter(
        est_modere=False
    ).select_related('utilisateur').order_by('date_commentaire')

    # Historique des statuts
    historique = signalement.historiques.select_related(
        'ancien_statut', 'nouveau_statut', 'admin'
    ).order_by('date_changement')

    # Photos
    photos = signalement.photos.all()

    context = {
        'signalement': signalement,
        'a_vote': a_vote,
        # L'auteur ne peut pas confirmer son propre signalement
        'est_auteur': (
            request.user.is_authenticated
            and signalement.utilisateur_id == request.user.pk
        ),
        'commentaires': commentaires,
        'historique': historique,
        'photos': photos,
    }
    if request.user.is_authenticated and request.user.est_moderateur:
        # Pour le formulaire « Changer le statut »
        context['statuts'] = StatutSignalement.objects.all()
    return render(request, 'signalements/detail.html', context)


# ==========================================
# VUE : MES SIGNALEMENTS (espace citoyen)
# Historique personnel des signalements soumis
# ==========================================

@login_required(login_url='connexion')
def mes_signalements(request):
    """
    Espace personnel : liste des signalements soumis
    par le citoyen connecté, avec statut et délai.
    """

    signalements = Signalement.objects.filter(
        utilisateur=request.user
    ).select_related(
        'sous_categorie__categorie',
        'quartier__commune',
        'statut'
    ).annotate(nb_votes=Count('votes')).order_by('-date_creation')

    compteurs = Signalement.objects.filter(utilisateur=request.user).aggregate(
        total=Count('id'),
        en_attente=Count('id', filter=Signalement.filtre_statut(STATUT_EN_ATTENTE)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
    )

    context = {
        'signalements': signalements,
        **compteurs,
    }
    return render(request, 'signalements/mes_signalements.html', context)


# ==========================================
# VUE : CARTE INTERACTIVE
# Leaflet.js avec marqueurs colorés
# ==========================================

def carte_signalements(request):
    """
    Carte interactive Leaflet.js centrée sur Conakry.
    Les signalements sont chargés via l'API JSON.
    """

    communes = Commune.objects.all()
    categories = CategorieProbleme.objects.all()
    # Les signalements rejetés ne sont pas affichés sur la carte publique
    statuts = StatutSignalement.objects.exclude(code=STATUT_REJETE)

    context = {
        'communes': communes,
        'categories': categories,
        'statuts': statuts,
    }
    return render(request, 'signalements/carte.html', context)


# ==========================================
# API JSON : DONNÉES CARTE
# Retourne les signalements en GeoJSON simplifié
# ==========================================

def api_signalements_json(request):
    """
    Endpoint JSON pour alimenter la carte Leaflet.
    Supporte les filtres via paramètres GET.
    """

    signalements = Signalement.objects.publics().select_related(
        'sous_categorie__categorie',
        'quartier__commune',
        'statut'
    ).annotate(nb_votes=Count('votes'))

    # Appliquer les filtres optionnels.
    # Les identifiants doivent être des entiers : une valeur comme
    # ?commune=abc provoquait une erreur 500 (et la page de debug Django).
    commune_id = request.GET.get('commune')
    categorie_id = request.GET.get('categorie')
    for nom, valeur in (('commune', commune_id), ('categorie', categorie_id)):
        if valeur and not valeur.isdecimal():
            return JsonResponse(
                {'erreur': f"Le paramètre '{nom}' doit être un identifiant numérique."},
                status=400
            )

    if commune_id:
        signalements = signalements.filter(quartier__commune_id=int(commune_id))

    if categorie_id:
        signalements = signalements.filter(sous_categorie__categorie_id=int(categorie_id))

    statut_code = request.GET.get('statut')
    if statut_code:
        signalements = signalements.filter(statut__code=statut_code)

    # Ne conserver que les signalements géolocalisés
    signalements = signalements.exclude(latitude=None).exclude(longitude=None)

    features = []
    for s in signalements:
        features.append({
            'id': s.id,
            'titre': s.titre,
            'description': s.description[:200],
            'priorite': s.priorite,
            # Le marqueur clignote seulement si l'urgence est encore ouverte
            'est_urgence': s.urgence_active,
            'categorie': s.sous_categorie.categorie.nom,
            'categorie_couleur': s.sous_categorie.categorie.couleur,
            'commune': s.quartier.commune.nom,
            'quartier': s.quartier.nom,
            'statut': s.statut.nom_statut,
            'statut_couleur': s.statut.couleur,
            'nb_votes': s.nb_votes,
            'date_creation': s.date_creation.strftime('%d/%m/%Y'),
            'lat': float(s.latitude),
            'lng': float(s.longitude),
            'url': f'/signalements/{s.id}/',
        })

    return JsonResponse({'signalements': features})


# ==========================================
# API JSON : SOUS-CATÉGORIES PAR CATÉGORIE
# Utilisé pour le formulaire dynamique
# ==========================================

def api_sous_categories(request, categorie_id):
    """Retourne les sous-catégories d'une catégorie."""
    sous_cats = SousCategorie.objects.filter(
        categorie_id=categorie_id
    ).values('id', 'nom')
    return JsonResponse({'sous_categories': list(sous_cats)})


# ==========================================
# API JSON : QUARTIERS PAR COMMUNE
# Utilisé pour le formulaire dynamique
# ==========================================

def api_quartiers(request, commune_id):
    """Retourne les quartiers d'une commune."""
    quartiers = Quartier.objects.filter(
        commune_id=commune_id
    ).values('id', 'nom')
    return JsonResponse({'quartiers': list(quartiers)})
