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
from signalements.models import (
    STATUT_REJETE,
    STATUT_RESOLU,
    HistoriqueStatut,
    Signalement,
    StatutSignalement,
)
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
# Workflow : voir TRANSITIONS_STATUT dans signalements/models.py
# RG7 : réservé aux modérateurs et administrateurs
# ==========================================

@moderateur_requis
@require_POST
def changer_statut(request, signalement_id):
    """
    Change le statut d'un signalement, si le workflow l'autorise.
    Enregistre l'historique du changement.
    """

    signalement = get_object_or_404(
        Signalement.objects.select_related('statut'), pk=signalement_id
    )
    nouveau_statut_code = request.POST.get('statut', '')
    commentaire_admin = request.POST.get('commentaire_admin', '').strip()

    def retour():
        return redirection_sure(request, request.POST.get('next'), 'dashboard_signalements')

    if nouveau_statut_code == STATUT_REJETE:
        messages.error(
            request,
            "Pour rejeter un signalement, utilisez « Modérer » : "
            "le motif sera enregistré dans le journal de modération."
        )
        return retour()

    if not signalement.peut_passer_a(nouveau_statut_code):
        messages.error(
            request,
            f"Changement refusé : un signalement « {signalement.statut.nom_statut} » "
            f"ne peut pas passer à ce statut."
        )
        return retour()

    if signalement.note_obligatoire and not commentaire_admin:
        messages.error(
            request,
            "Expliquez dans la note de traitement pourquoi ce signalement "
            "est rouvert : elle est obligatoire."
        )
        return retour()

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
        if nouveau_statut_code == STATUT_RESOLU:
            signalement.date_resolution = timezone.now()
        else:
            signalement.date_resolution = None

        signalement.save()

    messages.success(
        request,
        f"Statut mis à jour : {nouveau_statut.nom_statut}"
    )

    # Rediriger vers la page d'origine (dashboard ou détail), si elle est sûre
    return retour()


# ==========================================
# VUE : MODÉRER (rejeter/supprimer) UN SIGNALEMENT
# Journalise l'action dans ACTION_MODERATION
# ==========================================

@moderateur_requis
def moderer_signalement(request, signalement_id):
    """
    Rejette ou supprime un signalement invalide.
    L'action est enregistrée dans le journal de modération.
    La suppression est « douce » : le signalement disparaît du site mais
    reste dans la base (corbeille), récupérable depuis l'admin Django.
    """

    signalement = get_object_or_404(
        Signalement.objects.select_related('statut'), pk=signalement_id
    )
    rejet_possible = signalement.peut_passer_a(STATUT_REJETE)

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
                signalement.date_suppression = timezone.now()
                signalement.save(update_fields=['date_suppression', 'date_modification'])
            messages.success(request, "Signalement supprimé (placé dans la corbeille).")
            return redirect('dashboard_signalements')
        elif not rejet_possible:
            messages.error(
                request,
                f"Un signalement « {signalement.statut.nom_statut} » ne peut pas être "
                f"rejeté. S'il est résolu, rouvrez-le d'abord."
            )
        else:
            statut_rejete = get_object_or_404(StatutSignalement, code=STATUT_REJETE)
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

    context = {'signalement': signalement, 'rejet_possible': rejet_possible}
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
