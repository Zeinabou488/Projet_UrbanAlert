# ==========================================
# VUES : MODULE INTERACTIONS
# Votes citoyens et commentaires
# ==========================================

from django.shortcuts import redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from signalements.models import Signalement
from UrbanAlert.limitation import compter, limite_atteinte
from .models import Vote, Commentaire


# Anti-spam des commentaires
LONGUEUR_MAX_COMMENTAIRE = 1000
COMMENTAIRES_MAX_PAR_10_MIN = 10


# ==========================================
# VUE : VOTER POUR UN SIGNALEMENT
# RG8 : un seul vote par citoyen par signalement
# L'auteur ne peut pas confirmer son propre signalement
# ==========================================

@login_required(login_url='connexion')
@require_POST
def voter(request, signalement_id):
    """
    Ajoute ou retire le vote du citoyen connecté
    sur un signalement (toggle).
    Retourne JSON pour les requêtes AJAX.
    """

    # On ne vote pas pour un signalement rejeté
    signalement = get_object_or_404(Signalement.objects.publics(), pk=signalement_id)
    requete_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'

    # Vérifier si le citoyen a déjà voté (contrainte d'unicité RG8)
    vote_existant = Vote.objects.filter(
        utilisateur=request.user,
        signalement=signalement
    ).first()

    if vote_existant:
        # Toggle : retirer le vote si déjà voté (toujours permis, y compris
        # pour un ancien vote de l'auteur sur son propre signalement)
        vote_existant.delete()
        a_vote = False
        action = 'retire'
    elif signalement.utilisateur_id == request.user.pk:
        # Un vote sert à confirmer le problème signalé par quelqu'un d'autre
        erreur = "Vous ne pouvez pas confirmer votre propre signalement."
        if requete_ajax:
            return JsonResponse({'success': False, 'erreur': erreur}, status=403)
        messages.error(request, erreur)
        return redirect('detail_signalement', pk=signalement_id)
    else:
        # Créer le vote
        Vote.objects.create(
            utilisateur=request.user,
            signalement=signalement
        )
        a_vote = True
        action = 'ajoute'

    nb_votes = signalement.votes.count()

    # Réponse JSON si requête AJAX, sinon redirection
    if requete_ajax:
        return JsonResponse({
            'success': True,
            'action': action,
            'nb_votes': nb_votes,
            'a_vote': a_vote,
        })

    return redirect('detail_signalement', pk=signalement_id)


# ==========================================
# VUE : AJOUTER UN COMMENTAIRE
# RG12 : uniquement pour les citoyens connectés
# ==========================================

@login_required(login_url='connexion')
@require_POST
def ajouter_commentaire(request, signalement_id):
    """
    Soumet un commentaire sur un signalement.
    Le contenu est validé côté serveur.
    """

    signalement = get_object_or_404(Signalement, pk=signalement_id)
    contenu = request.POST.get('contenu', '').strip()

    if limite_atteinte('commentaires', request.user.pk, COMMENTAIRES_MAX_PAR_10_MIN):
        messages.error(request, "Vous commentez trop vite. Réessayez dans quelques minutes.")
    elif len(contenu) > LONGUEUR_MAX_COMMENTAIRE:
        messages.error(
            request,
            f"Le commentaire est trop long ({LONGUEUR_MAX_COMMENTAIRE} caractères maximum)."
        )
    elif contenu:
        compter('commentaires', request.user.pk, 10 * 60)
        Commentaire.objects.create(
            utilisateur=request.user,
            signalement=signalement,
            contenu=contenu
        )
        messages.success(request, "Votre commentaire a été ajouté.")
    else:
        messages.error(request, "Le commentaire ne peut pas être vide.")

    return redirect('detail_signalement', pk=signalement_id)


# ==========================================
# VUE : SUPPRIMER UN COMMENTAIRE (auteur)
# Le citoyen peut supprimer son propre commentaire
# ==========================================

@login_required(login_url='connexion')
@require_POST
def supprimer_commentaire(request, commentaire_id):
    """
    Supprime un commentaire appartenant à l'utilisateur connecté.
    POST uniquement : un simple lien ne peut plus déclencher la suppression.
    """

    commentaire = get_object_or_404(
        Commentaire,
        pk=commentaire_id,
        utilisateur=request.user  # sécurité : seul l'auteur peut supprimer
    )
    signalement_id = commentaire.signalement_id
    commentaire.delete()
    messages.success(request, "Commentaire supprimé.")

    return redirect('detail_signalement', pk=signalement_id)
