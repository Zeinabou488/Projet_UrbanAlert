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
        # Lot 8 : journal complet de l'administration (sans signalement)
        ('service',      'Service créé ou modifié'),
        ('sous_categorie', 'Type de problème ajouté ou modifié'),
        ('delai',        'Délai ou priorité par défaut modifiés'),
        ('bareme',       'Barème des points modifié'),
        ('reglages',     'Réglages de la rémunération modifiés'),
        ('compte',       'Compte créé, modifié ou désactivé'),
        ('paiement',     'Demande de paiement tranchée'),
        ('certification', 'Demande de certification tranchée'),
        ('mission_gestion', 'Mission publiée ou clôturée'),
        ('annonce',      'Annonce de travaux'),
    ]
    # Lot 8 : familles du journal (filtre de la page Journal)
    ADMINISTRATION = (
        'service', 'sous_categorie', 'delai', 'bareme', 'reglages', 'compte', 'paiement',
        'certification', 'mission_gestion', 'annonce',
    )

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

    # Lot 8 : service concerné (pour le journal d'un administrateur de
    # service) et cible d'une action sans signalement (« Barème des points »,
    # « Compte ibravoir1 », « Annonce : coupure d'eau à Kipé »…)
    categorie = models.ForeignKey(
        'signalements.CategorieProbleme', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='actions_journal',
    )
    cible = models.CharField(max_length=200, blank=True, default='')

    # Type d'action effectuée
    type_action = models.CharField(
        max_length=20,
        choices=TYPE_ACTION_CHOICES
    )

    # Motif de l'action (ex: "contenu inapproprié")
    motif = models.TextField(blank=True, null=True)

    # Date de l'action
    date_action = models.DateTimeField(auto_now_add=True, db_index=True)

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


# ==========================================
# NOTES INTERNES (lot 6 bis)
# Petites remarques de l'équipe sur un dossier (« il faut une échelle »,
# « le gardien ouvre après 10 h »…). Jamais visibles du public ni de
# l'auteur : seulement du service qui traite le signalement et de
# l'administration. L'auteur de la note la corrige ou la supprime ;
# l'administrateur du service peut la supprimer (sans motif), et l'auteur
# en est prévenu.
# ==========================================

class NoteInterne(models.Model):
    TEXTE_MAX = 1000

    signalement = models.ForeignKey(Signalement, on_delete=models.CASCADE, related_name='notes_internes')
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='notes_internes'
    )
    texte = models.TextField()
    date = models.DateTimeField(auto_now_add=True)
    modifiee_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['date', 'id']
        verbose_name = "note interne"
        verbose_name_plural = "notes internes"

    def __str__(self):
        return f"Note sur le n° {self.signalement_id} par {self.auteur}"


# ==========================================
# RÉPONSES TYPES (lot 6 bis)
# Textes tout prêts pour la note de traitement (en cours, résolu), le motif
# de rejet et la réponse du service. Le site en fournit pour chaque service
# (copiés par la migration, `fournie`) ; l'administrateur du service les
# modifie, en ajoute ou en retire pour son service seulement.
# Repères remplacés à l'insertion : {numero}, {type}, {quartier},
# {commune}, {service}.
# ==========================================

class ReponseType(models.Model):
    EN_COURS = 'en_cours'
    RESOLU = 'resolu'
    REJET = 'rejet'
    REPONSE = 'reponse'
    USAGES = [
        (EN_COURS, 'Note pour « en cours »'),
        (RESOLU, 'Note pour « résolu »'),
        (REJET, 'Motif de rejet'),
        (REPONSE, 'Réponse du service'),
    ]
    TITRE_MAX = 80
    TEXTE_MAX = 1000

    categorie = models.ForeignKey(
        'signalements.CategorieProbleme', on_delete=models.CASCADE, related_name='reponses_types'
    )
    usage = models.CharField(max_length=10, choices=USAGES)
    titre = models.CharField(max_length=TITRE_MAX)
    texte = models.TextField()
    fournie = models.BooleanField(default=False)
    ordre = models.PositiveSmallIntegerField(default=0)
    modifiee_le = models.DateTimeField(auto_now=True)
    modifiee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )

    class Meta:
        ordering = ['categorie_id', 'usage', 'ordre', 'id']
        verbose_name = "réponse type"
        verbose_name_plural = "réponses types"

    def __str__(self):
        return f"{self.titre} ({self.get_usage_display()})"
