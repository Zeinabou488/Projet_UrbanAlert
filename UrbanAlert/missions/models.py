# ==========================================
# MISSIONS ET SIGNALEURS CERTIFIÉS (lot 5)
#
# Décisions d'Ibrahima (19 et 22 décembre 2026) :
# - un service (ou l'administrateur général) publie une mission : une zone
#   sur la carte (un cercle), les types de problèmes acceptés, un bonus par
#   signalement validé, un nombre de places, un objectif et une date limite ;
# - pour chaque mission, le service choisit : ouverte à tous les citoyens
#   fiables, ou réservée aux signaleurs certifiés ;
# - le bonus est gagné quand l'agent valide le signalement pour la mission,
#   et il est disponible tout de suite ;
# - signaleur certifié : niveau Gardien du quartier, fiabilité d'au moins
#   95 %, charte acceptée, validation par l'administrateur général. Il
#   gagne × 1,5 sur ses problèmes résolus (sans cumul avec le quartier peu
#   couvert) et reçoit une attestation d'engagement citoyen en PDF.
# Règles : services.py.
# ==========================================

from django.conf import settings
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models

RAYON_MIN_M = 100
RAYON_MAX_M = 5000
BONUS_MIN = 1
BONUS_MAX = 50
PLACES_MAX = 500
OBJECTIF_MAX = 1000
DESCRIPTION_MAX = 1500
MOTIVATION_MAX = 500


class Mission(models.Model):
    """Appel d'un service aux habitants : signaler un type de problème dans une zone."""

    # Code court à donner de vive voix ou par SMS (« Code de mission : K7MPA »)
    code = models.CharField(max_length=8, unique=True)
    titre = models.CharField(max_length=120)
    description = models.TextField(validators=[MaxLengthValidator(DESCRIPTION_MAX)])
    # Service qui publie la mission et valide les signalements
    categorie = models.ForeignKey(
        'signalements.CategorieProbleme', on_delete=models.PROTECT, related_name='missions',
    )
    # Types de problèmes acceptés ; aucun = tous les types du service
    sous_categories = models.ManyToManyField('signalements.SousCategorie', blank=True, related_name='missions')
    # Zone : un cercle sur la carte
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    rayon_m = models.PositiveIntegerField(validators=[MinValueValidator(RAYON_MIN_M), MaxValueValidator(RAYON_MAX_M)])
    bonus = models.PositiveSmallIntegerField(validators=[MinValueValidator(BONUS_MIN), MaxValueValidator(BONUS_MAX)])
    places = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(PLACES_MAX)])
    # Nombre de signalements validés visé : au-delà, plus de bonus (budget borné)
    objectif = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(OBJECTIF_MAX)])
    date_limite = models.DateTimeField()
    reservee_certifies = models.BooleanField(default=False)
    creee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    # Clôture par le service (avant ou après la date limite)
    date_cloture = models.DateTimeField(null=True, blank=True)
    cloturee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    bilan = models.TextField(blank=True, validators=[MaxLengthValidator(DESCRIPTION_MAX)])

    class Meta:
        ordering = ['-date_creation', '-id']
        verbose_name = "mission"
        verbose_name_plural = "missions"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rayon_m__gte=RAYON_MIN_M, rayon_m__lte=RAYON_MAX_M), name='mission_rayon_borne',
            ),
            models.CheckConstraint(
                condition=models.Q(bonus__gte=BONUS_MIN, bonus__lte=BONUS_MAX), name='mission_bonus_borne',
            ),
            models.CheckConstraint(condition=models.Q(places__gte=1), name='mission_au_moins_une_place'),
            models.CheckConstraint(condition=models.Q(objectif__gte=1), name='mission_objectif_positif'),
        ]

    def __str__(self):
        return f"{self.code} : {self.titre}"


class Participation(models.Model):
    """Un citoyen a pris une place dans une mission."""

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name='participations')
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='participations_missions',
    )
    date_inscription = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date_inscription', 'id']
        verbose_name = "participation à une mission"
        verbose_name_plural = "participations aux missions"
        constraints = [
            models.UniqueConstraint(fields=['mission', 'utilisateur'], name='une_place_par_citoyen_et_mission'),
        ]

    def __str__(self):
        return f"{self.utilisateur} → {self.mission.code}"


class ContributionMission(models.Model):
    """Signalement envoyé pour une mission, que le service valide ou refuse."""

    A_VALIDER = 'a_valider'
    VALIDEE = 'validee'
    REFUSEE = 'refusee'
    ETATS = [
        (A_VALIDER, 'À valider'),
        (VALIDEE, 'Validé pour la mission'),
        (REFUSEE, 'Refusé pour la mission'),
    ]

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name='contributions')
    signalement = models.OneToOneField(
        'signalements.Signalement', on_delete=models.CASCADE, related_name='contribution_mission',
    )
    etat = models.CharField(max_length=10, choices=ETATS, default=A_VALIDER)
    # Bonus de la mission au moment de l'envoi
    bonus = models.PositiveSmallIntegerField()
    date_rattachement = models.DateTimeField(auto_now_add=True)
    decidee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    date_decision = models.DateTimeField(null=True, blank=True)
    motif_refus = models.TextField(blank=True, validators=[MaxLengthValidator(500)])

    class Meta:
        ordering = ['-date_rattachement', '-id']
        verbose_name = "signalement de mission"
        verbose_name_plural = "signalements de mission"
        indexes = [models.Index(fields=['mission', 'etat'])]

    def __str__(self):
        return f"{self.mission.code} : signalement n° {self.signalement_id} ({self.get_etat_display()})"


class Certification(models.Model):
    """Demande puis titre de « signaleur certifié » (une ligne par citoyen, réutilisée)."""

    DEMANDEE = 'demandee'
    CERTIFIE = 'certifie'
    REFUSEE = 'refusee'
    RETIREE = 'retiree'
    ETATS = [
        (DEMANDEE, 'Demande en attente'),
        (CERTIFIE, 'Signaleur certifié'),
        (REFUSEE, 'Demande refusée'),
        (RETIREE, 'Certification retirée'),
    ]

    utilisateur = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='certification',
    )
    etat = models.CharField(max_length=10, choices=ETATS, default=DEMANDEE)
    # Numéro de l'attestation, donné à la première certification (UA-CERT-2026-0001)
    numero = models.CharField(max_length=20, blank=True)
    version_charte = models.PositiveSmallIntegerField()
    charte_acceptee_le = models.DateTimeField()
    motivation = models.TextField(blank=True, validators=[MaxLengthValidator(MOTIVATION_MAX)])
    date_demande = models.DateTimeField()
    decidee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    date_decision = models.DateTimeField(null=True, blank=True)
    # Date de la certification en cours (vide si jamais certifié)
    certifie_le = models.DateTimeField(null=True, blank=True)
    # Motif d'un refus ou d'un retrait, envoyé au citoyen
    motif = models.TextField(blank=True, validators=[MaxLengthValidator(500)])

    class Meta:
        ordering = ['-date_demande', '-id']
        verbose_name = "certification de signaleur"
        verbose_name_plural = "certifications de signaleurs"
        constraints = [
            models.UniqueConstraint(
                fields=['numero'], condition=~models.Q(numero=''), name='numero_attestation_unique',
            ),
        ]

    def __str__(self):
        return f"{self.utilisateur} : {self.get_etat_display()}"
