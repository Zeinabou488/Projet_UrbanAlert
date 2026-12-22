# ==========================================
# MODULE : MODERATION
# Journalise toutes les actions administratives
# sur les signalements (validation, rejet, suppression)
# ==========================================

from django.db import models
from django.conf import settings
from signalements.models import Signalement


# ==========================================
# TABLE ACTION_MODERATION
# Traçabilité des actions admin (RG7)
# ==========================================

class ActionModeration(models.Model):

    # Types d'actions possibles
    TYPE_ACTION_CHOICES = [
        ('validation',   'Validation'),
        ('rejet',        'Rejet'),
        ('suppression',  'Suppression'),
        ('restauration', 'Restauration'),
        ('invalidation', 'Invalidation'),
        ('priorite',     'Priorité ou urgence modifiée'),
        ('transfert',    'Transfert de service'),
        ('doublon',      'Doublon'),
        ('masquage',     'Commentaire masqué'),
        ('affichage',    'Commentaire rétabli'),
        ('exemplaire',   'Signalement jugé exemplaire'),
        ('contestation', 'Contestation tranchée'),
        ('suivi',        'Suivi du responsable du dégât'),
        ('video',        'Vidéo publiée ou retirée'),
        ('reponse',      'Réponse du service'),
        ('reponse_masquee', 'Réponse du service masquée'),
        ('mission',      'Signalement de mission validé ou refusé'),
        ('prise_en_charge', 'Prise en charge ou attribution'),
        ('sur_place',    'Équipe sur place'),
    ]

    # Signalement concerné par l'action.
    # SET_NULL et non CASCADE : quand un signalement est supprimé,
    # l'entrée du journal doit rester (sinon la trace disparaît).
    signalement = models.ForeignKey(
        Signalement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='actions_moderation'
    )

    # Copie du numéro et du titre au moment de l'action :
    # ils restent lisibles même après la suppression du signalement
    signalement_numero = models.PositiveIntegerField(null=True, blank=True)
    signalement_titre = models.CharField(max_length=200, blank=True)

    # Administrateur responsable de l'action
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='actions_moderation'
    )

    # Type d'action effectuée
    type_action = models.CharField(
        max_length=20,
        choices=TYPE_ACTION_CHOICES
    )

    # Motif de l'action (ex: "contenu inapproprié")
    motif = models.TextField(blank=True, null=True)

    # Date de l'action
    date_action = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Action de modération"
        verbose_name_plural = "Actions de modération"
        ordering = ['-date_action']

    def __str__(self):
        return (
            f"{self.get_type_action_display()} "
            f"sur Signalement #{self.signalement_numero} "
            f"par {self.admin}"
        )
