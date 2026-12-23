# ==========================================
# MODULE : INTERACTIONS
# Gère les votes citoyens et les commentaires ; lot 7 : signalements
# suivis et alertes de quartier
# ==========================================

from django.db import models
from django.conf import settings
from signalements.models import Signalement


# ==========================================
# TABLE VOTE
# Un citoyen confirme un signalement par vote
# RG8 : une seule fois par signalement
# ==========================================

class Vote(models.Model):

    # Citoyen connecté ayant voté
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='votes'
    )

    # Signalement confirmé
    signalement = models.ForeignKey(
        Signalement,
        on_delete=models.CASCADE,
        related_name='votes'
    )

    # Date du vote
    date_vote = models.DateTimeField(auto_now_add=True)

    # Soutien ajouté automatiquement quand le signalement de cette personne
    # a été regroupé avec celui-ci (doublon) : ce n'est pas une confirmation,
    # il ne compte pas parmi les 5 premières récompensées
    par_doublon = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Vote"
        verbose_name_plural = "Votes"
        # RG8 : contrainte d'unicité (un vote par citoyen par signalement)
        unique_together = ('utilisateur', 'signalement')

    def __str__(self):
        return (
            f"Vote de {self.utilisateur.username} "
            f"sur Signalement #{self.signalement_id}"
        )


# ==========================================
# TABLE COMMENTAIRE
# Les citoyens connectés commentent les signalements
# RG12 : rattaché à un utilisateur connecté
# ==========================================

class Commentaire(models.Model):

    # Auteur du commentaire (obligatoirement connecté)
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='commentaires'
    )

    # Signalement commenté
    signalement = models.ForeignKey(
        Signalement,
        on_delete=models.CASCADE,
        related_name='commentaires'
    )

    # Texte du commentaire
    contenu = models.TextField()

    # Date de publication
    date_commentaire = models.DateTimeField(auto_now_add=True)

    # True si commentaire masqué par modération
    est_modere = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Commentaire"
        verbose_name_plural = "Commentaires"
        ordering = ['date_commentaire']

    def __str__(self):
        return (
            f"Commentaire de {self.utilisateur.username} "
            f"sur Signalement #{self.signalement_id}"
        )


class Verification(models.Model):
    """
    Réponse d'un habitant à « Est-ce vraiment réparé ? » après une
    résolution (lot 3). Peuvent répondre, pendant 7 jours : l'auteur et
    les 5 premiers qui avaient confirmé le problème, ainsi que les citoyens
    de niveau Sentinelle ou plus. Un « non » exige une photo et ouvre une
    contestation que le service tranche. Règles : interactions/verifications.py.
    """

    OUI = 'oui'
    NON = 'non'
    REPONSES = [(OUI, "Oui, c'est réparé"), (NON, "Non, le problème est toujours là")]

    # Une réponse « oui » est retenue quand la résolution est confirmée ;
    # un « non » quand la contestation est confirmée (faux « résolu »).
    EN_ATTENTE = 'en_attente'
    RETENUE = 'retenue'
    ECARTEE = 'ecartee'
    ETATS = [(EN_ATTENTE, 'En attente'), (RETENUE, 'Retenue'), (ECARTEE, 'Écartée')]

    signalement = models.ForeignKey(
        'signalements.Signalement', on_delete=models.CASCADE, related_name='verifications',
    )
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='verifications',
    )
    # Date de la résolution vérifiée : un signalement rouvert puis résolu
    # de nouveau ouvre un nouveau tour de vérification
    resolution_du = models.DateTimeField()
    reponse = models.CharField(max_length=3, choices=REPONSES)
    photo = models.ImageField(upload_to='verifications/', blank=True)
    commentaire = models.TextField(blank=True, default='')
    # Note du service, de 1 à 5 étoiles (l'auteur du signalement seulement)
    note = models.PositiveSmallIntegerField(null=True, blank=True)
    etat = models.CharField(max_length=10, choices=ETATS, default=EN_ATTENTE)
    date = models.DateTimeField(auto_now_add=True)

    # Lot 7 : « non » encadré. Motif choisi, distance vérifiée du téléphone
    # au signalement (moins de 200 m), et « simple avis » : un « non » qui
    # n'ouvre pas de contestation (2 contestations refusées en 90 jours) ;
    # le service peut le transformer en contestation.
    RIEN_FAIT = 'rien_fait'
    A_MOITIE = 'a_moitie'
    REVENU = 'revenu'
    MAUVAIS_ENDROIT = 'mauvais_endroit'
    MOTIFS_NON = [
        (RIEN_FAIT, "Rien n'a été fait"),
        (A_MOITIE, "Réparé à moitié"),
        (REVENU, "Le problème est revenu"),
        (MAUVAIS_ENDROIT, "Réparé au mauvais endroit"),
    ]
    motif_non = models.CharField(max_length=20, choices=MOTIFS_NON, blank=True, default='')
    distance_m = models.PositiveIntegerField(null=True, blank=True)
    simple_avis = models.BooleanField(default=False)

    # Décision sur une contestation (réponse « non »)
    decide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    date_decision = models.DateTimeField(null=True, blank=True)
    motif_decision = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['date', 'id']
        verbose_name = "vérification d'une réparation"
        verbose_name_plural = "vérifications des réparations"
        constraints = [
            models.UniqueConstraint(
                fields=['signalement', 'utilisateur', 'resolution_du'], name='une_verification_par_tour',
            ),
        ]

    def __str__(self):
        return f"{self.utilisateur} : {self.reponse} (n° {self.signalement_id})"


# ==========================================
# LOT 7 : SUIVRE UN SIGNALEMENT
# Un habitant suit n'importe quel signalement public sans le soutenir :
# il reçoit les mêmes nouvelles que l'auteur (en cours, résolu, réponse
# du service...). L'auteur et ceux qui ont soutenu le suivent déjà.
# ==========================================

class Suivi(models.Model):
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='suivis',
    )
    signalement = models.ForeignKey(Signalement, on_delete=models.CASCADE, related_name='suivis')
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        verbose_name = "signalement suivi"
        verbose_name_plural = "signalements suivis"
        constraints = [
            models.UniqueConstraint(fields=['utilisateur', 'signalement'], name='un_suivi_par_signalement'),
        ]

    def __str__(self):
        return f"{self.utilisateur} suit le n° {self.signalement_id}"


# ==========================================
# LOT 7 : ALERTE DE QUARTIER
# Un habitant choisit jusqu'à 5 quartiers : chaque nouveau signalement
# public dans l'un d'eux lui arrive dans ses notifications.
# ==========================================

class AlerteQuartier(models.Model):
    MAXIMUM = 5

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='alertes_quartier',
    )
    quartier = models.ForeignKey('localisation.Quartier', on_delete=models.CASCADE, related_name='alertes')
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date']
        verbose_name = "alerte de quartier"
        verbose_name_plural = "alertes de quartier"
        constraints = [
            models.UniqueConstraint(fields=['utilisateur', 'quartier'], name='une_alerte_par_quartier'),
        ]

    def __str__(self):
        return f"{self.utilisateur} : alerte pour {self.quartier}"
