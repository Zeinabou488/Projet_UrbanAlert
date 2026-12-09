# ==========================================
# VUES : MODULE MODERATION
# Gestion des signalements par les modérateurs :
# changement de statut, rejet, suppression, journalisation
# ==========================================

from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, get_object_or_404, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from interactions.models import Commentaire
from signalements.models import Signalement, StatutSignalement, HistoriqueStatut
from utilisateurs.permissions import moderateur_requis
from .models import ActionModeration


# Actions proposées par le formulaire de modération
ACTIONS_AUTORISEES = {'rejet', 'suppression'}


def redirection_sure(request, url, par_defaut):
    """
    Redirige vers `url` seulement si elle pointe vers notre propre site.
    Empêche la redirection ouverte (?next=https://site-pirate.example).
    """
    if url and url_has_allowed_host_and_scheme(
        url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(url)
    return redirect(par_defaut)


def journaliser(signalement, admin, type_action, motif):
    """Enregistre une action dans le journal de modération (RG7)."""
    return ActionModeration.objects.create(
        signalement=signalement,
        signalement_numero=signalement.pk,
        signalement_titre=signalement.titre[:200],
        admin=admin,
        type_action=type_action,
        motif=motif or None,
    )


# ==========================================
# VUE : CHANGER LE STATUT D'UN SIGNALEMENT
# Workflow : En attente -> En cours -> Résolu
# RG7 : réservé aux modérateurs et administrateurs
# ==========================================

@moderateur_requis
@require_POST
def changer_statut(request, signalement_id):
    """
    Change le statut d'un signalement.
    Enregistre l'historique du changement.
    """

    signalement = get_object_or_404(Signalement, pk=signalement_id)
    nouveau_statut_code = request.POST.get('statut')
    commentaire_admin = request.POST.get('commentaire_admin', '').strip()

    nouveau_statut = get_object_or_404(StatutSignalement, code=nouveau_statut_code)
    ancien_statut = signalement.statut

    with transaction.atomic():
        # Enregistrer dans l'historique
        HistoriqueStatut.objects.create(
            signalement=signalement,
            ancien_statut=ancien_statut,
            nouveau_statut=nouveau_statut,
            admin=request.user,
            commentaire_admin=commentaire_admin or None
        )

        # Mettre à jour le statut courant
        signalement.statut = nouveau_statut

        # RG11 : renseigner la date de résolution si statut = Résolu
        if nouveau_statut_code == 'resolu':
            signalement.date_resolution = timezone.now()
        else:
            signalement.date_resolution = None

        signalement.save()

    messages.success(
        request,
        f"Statut mis à jour : {nouveau_statut.nom_statut}"
    )

    # Rediriger vers la page d'origine (dashboard ou détail), si elle est sûre
    return redirection_sure(request, request.POST.get('next'), 'dashboard_signalements')


# ==========================================
# VUE : MODÉRER (rejeter/supprimer) UN SIGNALEMENT
# Journalise l'action dans ACTION_MODERATION
# ==========================================

@moderateur_requis
def moderer_signalement(request, signalement_id):
    """
    Rejette ou supprime un signalement invalide.
    L'action est enregistrée dans le journal de modération, qui est
    conservé même après la suppression du signalement.
    """

    signalement = get_object_or_404(Signalement, pk=signalement_id)

    if request.method == 'POST':
        type_action = request.POST.get('type_action', '')
        motif = request.POST.get('motif', '').strip()

        if type_action not in ACTIONS_AUTORISEES:
            messages.error(request, "Action de modération inconnue.")
        elif not motif:
            messages.error(request, "Le motif est obligatoire.")
        elif type_action == 'suppression':
            with transaction.atomic():
                journaliser(signalement, request.user, 'suppression', motif)
                signalement.delete()
            messages.success(request, "Signalement supprimé.")
            return redirect('dashboard_signalements')
        else:
            statut_rejete = get_object_or_404(StatutSignalement, code='rejete')
            with transaction.atomic():
                journaliser(signalement, request.user, 'rejet', motif)
                HistoriqueStatut.objects.create(
                    signalement=signalement,
                    ancien_statut=signalement.statut,
                    nouveau_statut=statut_rejete,
                    admin=request.user,
                    commentaire_admin=motif
                )
                signalement.statut = statut_rejete
                signalement.date_resolution = None
                signalement.save()
            messages.warning(request, "Signalement rejeté.")
            return redirect('dashboard_signalements')

    context = {'signalement': signalement}
    return render(request, 'moderation/confirmer_moderation.html', context)


# ==========================================
# VUE : MODÉRER UN COMMENTAIRE
# ==========================================

@moderateur_requis
@require_POST
def moderer_commentaire(request, commentaire_id):
    """Masque un commentaire signalé comme inapproprié."""

    commentaire = get_object_or_404(Commentaire, pk=commentaire_id)
    commentaire.est_modere = True
    commentaire.save()
    messages.success(request, "Commentaire masqué.")

    return redirection_sure(
        request,
        request.POST.get('next'),
        f'/signalements/{commentaire.signalement_id}/'
    )
