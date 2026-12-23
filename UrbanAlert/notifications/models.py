# ==========================================
# MODULE : NOTIFICATIONS
# Messages reçus dans le site (la cloche de l'en-tête), doublés d'un
# email pour les événements importants.
# - Le citoyen est prévenu à chaque étape de son signalement
#   (et de ceux qu'il a soutenus ou suivis, lot 7), et des nouveaux
#   signalements de ses quartiers (alerte de quartier, lot 7).
# - Les agents d'un service sont prévenus des nouveaux signalements
#   de leur catégorie et des retards.
# ==========================================

from django.conf import settings
from django.db import models


class Notification(models.Model):

    # Types d'événements (l'interface choisit l'icône selon le type)
    NOUVEAU = 'nouveau'          # nouveau signalement pour un service
    STATUT = 'statut'            # en cours, résolu, rouvert
    REJET = 'rejet'
    SUPPRESSION = 'suppression'
    TRANSFERT = 'transfert'      # changé de service
    DOUBLON = 'doublon'
    COMMENTAIRE = 'commentaire'  # nouveau commentaire sur son signalement
    RETARD = 'retard'            # délai cible dépassé
    POINTS = 'points'            # points gagnés ou perdus (citoyen)
    VERIFICATION = 'verification'  # « Est-ce vraiment réparé ? » (citoyen)
    CONTESTATION = 'contestation'  # un habitant conteste une résolution (service)
    PAIEMENT = 'paiement'          # demande de paiement (administration) ou sa décision (citoyen)
    REPONSE = 'reponse'            # réponse officielle du service sur un signalement (lot 4 bis)
    REMERCIEMENT = 'remerciement'  # le signalement a permis d'identifier le responsable (lot 4 bis)
    MISSION = 'mission'            # mission terminée, signalement de mission refusé (lot 5)
    CERTIFICATION = 'certification'  # demande de certification (administration) ou sa décision (citoyen)
    ATTRIBUTION = 'attribution'    # un dossier confié à un agent par l'administrateur du service (lot 6)
    SUR_PLACE = 'sur_place'        # une équipe est sur place (auteur, administrateur du service ; lot 6)
    NOTE = 'note'                  # sa note interne retirée par l'administrateur du service (lot 6 bis)
    ALERTE = 'alerte'              # nouveau signalement dans un quartier suivi (lot 7)
    TRAVAUX = 'travaux'            # travaux annoncés dans un quartier suivi (lot 8)
    RESUME = 'resume'              # résumé quotidien du service (lot 8)
    TYPES = [
        (NOUVEAU, 'Nouveau signalement'),
        (STATUT, 'Changement de statut'),
        (REJET, 'Signalement rejeté'),
        (SUPPRESSION, 'Signalement supprimé'),
        (TRANSFERT, 'Transfert de service'),
        (DOUBLON, 'Doublon'),
        (COMMENTAIRE, 'Nouveau commentaire'),
        (RETARD, 'Retard'),
        (POINTS, 'Points'),
        (VERIFICATION, 'Vérification d\'une réparation'),
        (CONTESTATION, 'Contestation'),
        (PAIEMENT, 'Paiement'),
        (REPONSE, 'Réponse du service'),
        (REMERCIEMENT, 'Remerciement du service'),
        (MISSION, 'Mission'),
        (CERTIFICATION, 'Signaleur certifié'),
        (ATTRIBUTION, 'Dossier attribué'),
        (SUR_PLACE, 'Équipe sur place'),
        (NOTE, 'Note interne retirée'),
        (ALERTE, 'Alerte de quartier'),
        (TRAVAUX, 'Travaux annoncés'),
        (RESUME, 'Résumé du jour'),
    ]

    destinataire = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )

    # Signalement concerné (le lien de la notification y mène)
    signalement = models.ForeignKey(
        'signalements.Signalement',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications'
    )

    type = models.CharField(max_length=15, choices=TYPES)
    titre = models.CharField(max_length=200)
    message = models.TextField(blank=True, default='')

    # Adresse dans l'application (ex: /signalements/12)
    lien = models.CharField(max_length=200, blank=True, default='')

    lue = models.BooleanField(default=False)
    date_creation = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-date_creation', '-id']
        indexes = [models.Index(fields=['destinataire', 'lue', 'date_creation'])]

    def __str__(self):
        return f"{self.destinataire} : {self.titre}"
