# ==========================================
# VUES : TABLEAU DE BORD ADMINISTRATEUR
# Vue d'ensemble, gestion des signalements,
# gestion des utilisateurs
# ==========================================

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from localisation.models import Commune
from signalements.forms import FiltreSignalementForm
from signalements.models import (
    STATUT_EN_ATTENTE, STATUT_EN_COURS, STATUT_REJETE, STATUT_RESOLU,
    Signalement, StatutSignalement, compter_signalements, taux_resolution,
)
from utilisateurs.forms import ModifierUtilisateurForm
from utilisateurs.models import Utilisateur
from utilisateurs.permissions import administrateur_requis, moderateur_requis


SIGNALEMENTS_PAR_PAGE = 20


def peut_gerer(request, utilisateur):
    """
    Un compte superutilisateur ne peut être modifié ou désactivé que par
    un autre superutilisateur (un administrateur « simple » ne peut pas
    prendre la main sur le compte principal).
    """
    if utilisateur.is_superuser and not request.user.is_superuser:
        messages.error(request, "Seul un superutilisateur peut gérer ce compte.")
        return False
    return True


# ==========================================
# VUE : DASHBOARD PRINCIPAL
# Vue d'ensemble en temps réel
# ==========================================

@moderateur_requis
def dashboard_admin(request):
    """
    Tableau de bord principal :
    - Statistiques du jour et globales
    - Signalements urgents récents
    - Répartition par commune et statut
    """

    aujourd_hui = timezone.localdate()

    compteurs = Signalement.objects.aggregate(
        total=Count('id'),
        en_attente=Count('id', filter=Signalement.filtre_statut(STATUT_EN_ATTENTE)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        rejetes=Count('id', filter=Signalement.filtre_statut(STATUT_REJETE)),
    )

    signalements_jour = Signalement.objects.filter(
        date_creation__date=aujourd_hui
    ).count()

    # Urgences encore ouvertes (ni résolues, ni rejetées)
    urgences_ouvertes = Signalement.objects.urgences_ouvertes()

    signalements_urgents = urgences_ouvertes.select_related(
        'sous_categorie__categorie', 'quartier__commune', 'statut'
    ).annotate(nb_votes=Count('votes')).order_by('-date_creation')[:5]

    # 10 derniers signalements
    derniers_signalements = Signalement.objects.select_related(
        'sous_categorie__categorie', 'quartier__commune', 'statut', 'utilisateur'
    ).annotate(nb_votes=Count('votes')).order_by('-date_creation')[:10]

    # Répartition par commune
    par_commune = Commune.objects.annotate(
        nb=compter_signalements('quartiers__signalements')
    ).order_by('-nb')

    context = {
        'utilisateur': request.user,
        'total_signalements': compteurs['total'],
        'signalements_jour': signalements_jour,
        'en_attente': compteurs['en_attente'],
        'en_cours': compteurs['en_cours'],
        'resolus': compteurs['resolus'],
        'urgences': urgences_ouvertes.count(),
        'taux_resolution': taux_resolution(
            compteurs['resolus'], compteurs['total'] - compteurs['rejetes']
        ),
        'signalements_urgents': signalements_urgents,
        'derniers_signalements': derniers_signalements,
        'par_commune': par_commune,
        'total_utilisateurs': Utilisateur.objects.filter(is_active=True).count(),
        'total_admins': Utilisateur.objects.filter(is_superuser=True).count(),
    }

    return render(request, 'tableau_de_bord/dashboard.html', context)


# ==========================================
# VUE : LISTE DES SIGNALEMENTS (admin)
# Filtres complets + actions de statut
# ==========================================

@moderateur_requis
def dashboard_signalements(request):
    """
    Liste complète des signalements avec filtres avancés.
    L'admin peut changer les statuts directement.
    """

    signalements = Signalement.objects.select_related(
        'sous_categorie__categorie',
        'quartier__commune',
        'statut',
        'utilisateur'
    ).annotate(nb_votes=Count('votes')).order_by(
        '-est_urgence', '-date_creation'
    )

    form = FiltreSignalementForm(request.GET)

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
        'statuts': StatutSignalement.objects.all(),
    }

    return render(request, 'tableau_de_bord/signalements.html', context)


# ==========================================
# VUE : DÉTAIL SIGNALEMENT (admin)
# Avec panneau de gestion complet
# ==========================================

@moderateur_requis
def detail_signalement_admin(request, pk):
    """Vue admin du détail d'un signalement avec actions."""

    signalement = get_object_or_404(
        Signalement.objects.select_related(
            'sous_categorie__categorie',
            'quartier__commune',
            'statut',
            'utilisateur'
        ).annotate(nb_votes=Count('votes')),
        pk=pk
    )

    statuts = StatutSignalement.objects.all()
    historique = signalement.historiques.select_related(
        'ancien_statut', 'nouveau_statut', 'admin'
    ).order_by('date_changement')
    photos = signalement.photos.all()
    commentaires = signalement.commentaires.select_related('utilisateur')

    context = {
        'signalement': signalement,
        'statuts': statuts,
        'historique': historique,
        'photos': photos,
        'commentaires': commentaires,
    }
    return render(request, 'tableau_de_bord/detail_signalement.html', context)


# ==========================================
# VUE : LISTE DES UTILISATEURS
# ==========================================

@administrateur_requis
def liste_utilisateurs(request):
    """Liste et gestion des comptes utilisateurs."""

    utilisateurs = Utilisateur.objects.select_related('role').order_by('-id')

    context = {'utilisateurs': utilisateurs}
    return render(request, 'tableau_de_bord/utilisateurs.html', context)


# ==========================================
# VUE : DÉSACTIVER UN UTILISATEUR
# ==========================================

@administrateur_requis
def supprimer_utilisateur(request, user_id):
    """Désactive le compte d'un utilisateur (soft delete)."""

    utilisateur = get_object_or_404(Utilisateur, id=user_id)

    # Un admin ne peut pas se désactiver lui-même
    if utilisateur == request.user:
        messages.error(request, "Vous ne pouvez pas désactiver votre propre compte.")
        return redirect('liste_utilisateurs')

    if not peut_gerer(request, utilisateur):
        return redirect('liste_utilisateurs')

    if request.method == 'POST':
        utilisateur.is_active = False
        utilisateur.save()
        messages.success(request, f"Compte de {utilisateur.username} désactivé.")
        return redirect('liste_utilisateurs')

    return render(
        request,
        'tableau_de_bord/confirmer_suppression.html',
        {'utilisateur': utilisateur}
    )


# ==========================================
# VUE : RÉACTIVER UN UTILISATEUR
# POST uniquement (protégé par le jeton CSRF)
# ==========================================

@administrateur_requis
@require_POST
def reactiver_utilisateur(request, user_id):
    """Réactive un compte utilisateur désactivé."""

    utilisateur = get_object_or_404(Utilisateur, id=user_id)

    if not peut_gerer(request, utilisateur):
        return redirect('liste_utilisateurs')

    utilisateur.is_active = True
    utilisateur.save()
    messages.success(request, f"Compte de {utilisateur.username} réactivé.")
    return redirect('liste_utilisateurs')


# ==========================================
# VUE : MODIFIER UN UTILISATEUR
# ==========================================

@administrateur_requis
def modifier_utilisateur(request, user_id):
    """Modification des informations d'un utilisateur par l'admin."""

    utilisateur = get_object_or_404(Utilisateur, id=user_id)

    if not peut_gerer(request, utilisateur):
        return redirect('liste_utilisateurs')

    if request.method == 'POST':
        form = ModifierUtilisateurForm(
            request.POST, request.FILES, instance=utilisateur
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Utilisateur modifié avec succès.")
            return redirect('liste_utilisateurs')
    else:
        form = ModifierUtilisateurForm(instance=utilisateur)

    return render(
        request,
        'tableau_de_bord/modifier_utilisateur.html',
        {'form': form, 'utilisateur': utilisateur}
    )
