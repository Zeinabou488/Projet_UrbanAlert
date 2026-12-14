# ==========================================
# SERVICES : MODÉRATION
# Règles métier du traitement des signalements, utilisées par l'API.
# Aucune dépendance à HTTP : chaque fonction lève ActionRefusee avec
# un message lisible quand une règle n'est pas respectée.
# ==========================================

from django.db import transaction
from django.utils import timezone

from signalements.models import (
    STATUT_REJETE,
    STATUT_RESOLU,
    HistoriqueStatut,
    StatutSignalement,
)
from .models import ActionModeration


# Actions possibles depuis « Modérer » (le rejet et la suppression
# exigent un motif, enregistré dans le journal de modération)
ACTIONS_MODERATION = ('rejet', 'suppression')


class ActionRefusee(Exception):
    """Règle métier non respectée ; le message est affiché tel quel."""


def journaliser(signalement, admin, type_action, motif):
    """
    Enregistre une action dans le journal de modération (RG7).
    Le numéro et le titre sont copiés : l'entrée reste lisible même si
    le signalement disparaît un jour de la base.
    """
    return ActionModeration.objects.create(
        signalement=signalement,
        signalement_numero=signalement.pk,
        signalement_titre=signalement.titre[:200],
        admin=admin,
        type_action=type_action,
        motif=motif or None,
    )


def changer_statut(signalement, code, note, admin):
    """
    Fait avancer un signalement dans le workflow (TRANSITIONS_STATUT).
    - Le rejet passe par moderer() : son motif doit être journalisé.
    - Rouvrir un signalement fermé exige une note.
    Retourne le nouveau statut.
    """
    note = (note or '').strip()

    if code == STATUT_REJETE:
        raise ActionRefusee(
            "Pour rejeter un signalement, utilisez « Modérer » : "
            "le motif sera enregistré dans le journal de modération."
        )
    if not signalement.peut_passer_a(code):
        raise ActionRefusee(
            f"Un signalement « {signalement.statut.nom_statut} » ne peut pas "
            f"passer à ce statut."
        )
    if signalement.note_obligatoire and not note:
        raise ActionRefusee(
            "Expliquez pourquoi ce signalement est rouvert : "
            "la note de traitement est obligatoire."
        )

    nouveau = StatutSignalement.objects.get(code=code)
    with transaction.atomic():
        HistoriqueStatut.objects.create(
            signalement=signalement,
            ancien_statut=signalement.statut,
            nouveau_statut=nouveau,
            admin=admin,
            commentaire_admin=note or None,
        )
        signalement.statut = nouveau
        signalement.date_resolution = timezone.now() if code == STATUT_RESOLU else None
        signalement.save()
    return nouveau


def moderer(signalement, action, motif, admin):
    """
    Rejette ou met à la corbeille un signalement invalide.
    La suppression est douce : le signalement reste restaurable depuis
    l'administration Django (filtre « Corbeille »).
    """
    motif = (motif or '').strip()

    if action not in ACTIONS_MODERATION:
        raise ActionRefusee("Action de modération inconnue.")
    if not motif:
        raise ActionRefusee("Le motif est obligatoire.")

    if action == 'suppression':
        with transaction.atomic():
            journaliser(signalement, admin, 'suppression', motif)
            signalement.date_suppression = timezone.now()
            signalement.save(update_fields=['date_suppression', 'date_modification'])
        return

    if not signalement.peut_passer_a(STATUT_REJETE):
        raise ActionRefusee(
            f"Un signalement « {signalement.statut.nom_statut} » ne peut pas être "
            f"rejeté. S'il est résolu, rouvrez-le d'abord."
        )

    statut_rejete = StatutSignalement.objects.get(code=STATUT_REJETE)
    with transaction.atomic():
        journaliser(signalement, admin, 'rejet', motif)
        HistoriqueStatut.objects.create(
            signalement=signalement,
            ancien_statut=signalement.statut,
            nouveau_statut=statut_rejete,
            admin=admin,
            commentaire_admin=motif,
        )
        signalement.statut = statut_rejete
        signalement.date_resolution = None
        signalement.save()
