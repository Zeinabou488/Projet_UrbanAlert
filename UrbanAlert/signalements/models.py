# ==========================================
# MODULE : SIGNALEMENTS
# Entité centrale du système UrbanAlert
# Gère les catégories, sous-catégories,
# statuts, signalements, photos et historique
# ==========================================

import os
from datetime import timedelta
from decimal import Decimal

from django.core.files.storage import FileSystemStorage
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.conf import settings
from django.utils import timezone
from localisation.models import Quartier


# ==========================================
# CODES DES STATUTS (utilisés partout dans le code)
# ==========================================
STATUT_EN_ATTENTE = 'en_attente'
STATUT_EN_COURS = 'en_cours'
STATUT_RESOLU = 'resolu'
STATUT_REJETE = 'rejete'

# Statuts « fermés » : le problème n'est plus à traiter
STATUTS_CLOS = (STATUT_RESOLU, STATUT_REJETE)

# ==========================================
# WORKFLOW : changements de statut autorisés
# ==========================================
# statut actuel -> statuts possibles ensuite. Tout autre changement est
# refusé (ex. « résolu → rejeté » ou « en cours → en cours »).
# - Le rejet passe par la page de modération (motif obligatoire, journalisé).
# - Revenir d'un statut fermé (réouverture, réexamen) exige une note.
TRANSITIONS_STATUT = {
    STATUT_EN_ATTENTE: (STATUT_EN_COURS, STATUT_RESOLU, STATUT_REJETE),
    STATUT_EN_COURS: (STATUT_RESOLU, STATUT_REJETE),
    STATUT_RESOLU: (STATUT_EN_COURS,),   # le problème est réapparu
    STATUT_REJETE: (STATUT_EN_ATTENTE,), # rejet annulé après réexamen
}

# ==========================================
# NIVEAUX DE PRIORITÉ
# ==========================================
# La priorité mesure l'importance du problème. Le « danger immédiat »
# est un concept distinct, porté uniquement par le champ est_urgence.
PRIORITE_FAIBLE = 'faible'
PRIORITE_MOYENNE = 'moyen'
PRIORITE_ELEVEE = 'eleve'

PRIORITES = [
    (PRIORITE_FAIBLE, 'Faible'),
    (PRIORITE_MOYENNE, 'Moyenne'),
    (PRIORITE_ELEVEE, 'Élevée'),
]

# Description d'un signalement : au-delà, le texte est refusé
DESCRIPTION_LONGUEUR_MAX = 3000

# ==========================================
# ZONE COUVERTE : CONAKRY
# ==========================================
# Rectangle englobant les 5 communes et les îles de Loos.
# Un point en dehors (en mer, à Paris...) est refusé.
CONAKRY_LATITUDE_MIN = Decimal('9.40')
CONAKRY_LATITUDE_MAX = Decimal('9.80')
CONAKRY_LONGITUDE_MIN = Decimal('-13.85')
CONAKRY_LONGITUDE_MAX = Decimal('-13.40')


def dans_conakry(latitude, longitude):
    """True si le point GPS se trouve dans la zone couverte."""
    return (
        CONAKRY_LATITUDE_MIN <= Decimal(str(latitude)) <= CONAKRY_LATITUDE_MAX
        and CONAKRY_LONGITUDE_MIN <= Decimal(str(longitude)) <= CONAKRY_LONGITUDE_MAX
    )


def compter_signalements(chemin, **filtres):
    """
    Count() des signalements atteints par une relation, ex. :
        Commune.objects.annotate(nb=compter_signalements('quartiers__signalements'))

    À utiliser à la place de Count('...__signalements') : un Count passant
    par une relation ignore le manager par défaut, il compterait donc aussi
    les signalements mis à la corbeille.
    """
    condition = models.Q(**{f'{chemin}__date_suppression__isnull': True})
    for champ, valeur in filtres.items():
        condition &= models.Q(**{f'{chemin}__{champ}': valeur})
    return models.Count(chemin, filter=condition)


def taux_resolution(resolus, total_hors_rejetes):
    """
    Pourcentage de signalements résolus, calculé sur les signalements
    valides uniquement : les signalements rejetés (doublons, faux
    signalements) ne doivent pas faire baisser le taux.
    """
    if not total_hors_rejetes:
        return 0
    return round(resolus / total_hors_rejetes * 100, 1)


# ==========================================
# TABLE CATEGORIE_PROBLEME
# Les 9 grandes familles de problèmes urbains
# ==========================================

class CategorieProbleme(models.Model):

    # Nom de la catégorie (ex: Voirie, Eau...)
    nom = models.CharField(max_length=100, unique=True)

    # Description détaillée
    description = models.TextField(blank=True, null=True)

    # Couleur hexadécimale pour la carte Leaflet
    # ex: #e74c3c pour rouge
    couleur = models.CharField(
        max_length=7,
        default='#2ecc71',
        help_text="Couleur hexadécimale ex: #e74c3c"
    )

    # Nom de l'icône affichée par l'application (ex: route, gouttes)
    icone = models.CharField(
        max_length=50,
        default='alerte'
    )

    # Service qui traite les signalements de cette catégorie
    # (ex: « Service de la voirie »). Ses agents sont les comptes dont
    # Utilisateur.service pointe vers cette catégorie.
    service = models.CharField(max_length=120, blank=True, default='')

    # Ordre d'affichage dans les listes
    ordre = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "Catégorie de problème"
        verbose_name_plural = "Catégories de problèmes"
        ordering = ['ordre', 'nom']

    def __str__(self):
        return self.nom


# ==========================================
# TABLE SOUS_CATEGORIE
# Précise la nature exacte du problème
# ==========================================

class SousCategorie(models.Model):

    # Catégorie mère (relation N,1)
    categorie = models.ForeignKey(
        CategorieProbleme,
        on_delete=models.CASCADE,
        related_name='sous_categories'
    )

    # Nom de la sous-catégorie
    nom = models.CharField(max_length=100)

    # Description optionnelle (texte d'aide affiché au citoyen)
    description = models.TextField(blank=True, null=True)

    # Délai cible de traitement : au-delà, le signalement est « en retard ».
    # Réglable par l'administrateur général et par le service concerné.
    delai_jours = models.PositiveSmallIntegerField(
        default=15,
        validators=[MinValueValidator(1), MaxValueValidator(365)],
    )

    # Priorité donnée à l'arrivée d'un signalement. Le citoyen ne choisit
    # pas la priorité : le service peut la changer ensuite.
    priorite_defaut = models.CharField(
        max_length=10, choices=PRIORITES, default=PRIORITE_MOYENNE
    )

    # Signalement sensible (cas de maladie, racket...) : jamais publié
    # sur le site, seuls son auteur, son service et l'administration le voient
    sensible = models.BooleanField(default=False)

    # Lot 4 bis : rien à réparer (conduite dangereuse). Le véhicule doit
    # être décrit ; « résolu » demande une note au lieu d'une photo de fin
    # de travaux, et il n'y a pas de vérification par les habitants.
    sans_reparation = models.BooleanField(default=False)

    # Ordre d'affichage dans la catégorie (« Autre » en dernier)
    ordre = models.PositiveSmallIntegerField(default=0)

    # Lot 8 : un type retiré n'est plus proposé dans « Signaler » ; ses
    # signalements restent visibles et traités (jamais d'effacement)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Sous-catégorie"
        verbose_name_plural = "Sous-catégories"
        ordering = ['categorie__ordre', 'ordre', 'nom']
        unique_together = ('categorie', 'nom')

    def __str__(self):
        return f"{self.categorie.nom} > {self.nom}"


# ==========================================
# TABLE STATUT_SIGNALEMENT
# Référentiel du workflow : En attente -> Résolu
# ==========================================

class StatutSignalement(models.Model):

    # Valeurs possibles des statuts
    STATUTS = [
        (STATUT_EN_ATTENTE, 'En attente'),
        (STATUT_EN_COURS, 'En cours'),
        (STATUT_RESOLU, 'Résolu'),
        (STATUT_REJETE, 'Rejeté'),
    ]

    # Code unique du statut (slug)
    code = models.CharField(
        max_length=20,
        unique=True,
        choices=STATUTS
    )

    # Libellé lisible
    nom_statut = models.CharField(max_length=50)

    # Ordre logique dans le workflow
    ordre = models.PositiveSmallIntegerField(default=0)

    # Couleur d'affichage pour les badges
    couleur = models.CharField(
        max_length=20,
        default='secondary',
        help_text="Classe CSS de couleur (primary, success, danger...)"
    )

    class Meta:
        verbose_name = "Statut de signalement"
        verbose_name_plural = "Statuts de signalement"
        ordering = ['ordre']

    def __str__(self):
        return self.nom_statut


# ==========================================
# REQUÊTES RÉUTILISABLES SUR LES SIGNALEMENTS
# ==========================================

class SignalementQuerySet(models.QuerySet):

    def publics(self):
        """
        Signalements publiés sur le site : ni rejetés, ni sensibles
        (les sous-catégories sensibles ne sont jamais publiées).
        """
        return self.exclude(statut__code=STATUT_REJETE).exclude(sous_categorie__sensible=True)

    def gerables_par(self, utilisateur):
        """
        Signalements du périmètre de ce compte :
        - administrateur général : tous
        - membre d'un service (administrateur ou agent) : ceux de sa catégorie
        - autres : aucun
        """
        if not utilisateur.is_authenticated:
            return self.none()
        if utilisateur.est_administrateur:
            return self
        if utilisateur.est_membre_service:
            return self.filter(sous_categorie__categorie_id=utilisateur.service_id)
        return self.none()

    def visibles_par(self, utilisateur):
        """
        - Administrateur général : tout
        - Membre d'un service : les publics + tous ceux de sa catégorie
        - Citoyen connecté : les publics + ses propres signalements
        - Visiteur : les publics
        """
        if not utilisateur.is_authenticated:
            return self.publics()
        if utilisateur.est_administrateur:
            return self
        condition = (
            ~models.Q(statut__code=STATUT_REJETE) & ~models.Q(sous_categorie__sensible=True)
        ) | models.Q(utilisateur=utilisateur)
        if utilisateur.est_membre_service:
            condition |= models.Q(sous_categorie__categorie_id=utilisateur.service_id)
        return self.filter(condition)

    def ouverts(self):
        """Signalements ni résolus ni rejetés."""
        return self.exclude(statut__code__in=STATUTS_CLOS)

    def en_retard(self, maintenant=None):
        """Signalements ouverts dont le délai cible est dépassé."""
        return self.ouverts().filter(date_echeance__lt=maintenant or timezone.now())

    def urgences_ouvertes(self):
        """Urgences qui ne sont ni résolues ni rejetées."""
        return self.filter(est_urgence=True).exclude(statut__code__in=STATUTS_CLOS)


class SignalementManager(models.Manager.from_queryset(SignalementQuerySet)):
    """
    Manager par défaut : ignore les signalements mis à la corbeille.
    Toutes les pages (liste, carte, API, statistiques, PDF...) passent
    par lui, donc un signalement supprimé disparaît partout.
    """

    def get_queryset(self):
        return super().get_queryset().filter(date_suppression__isnull=True)


# ==========================================
# TABLE SIGNALEMENT
# Entité centrale : problème urbain soumis
# ==========================================

class Signalement(models.Model):

    # Signalements actifs (déclaré en premier : manager par défaut)
    objects = SignalementManager()
    # Tous les signalements, corbeille comprise (admin Django)
    tous = SignalementQuerySet.as_manager()

    # --- Niveaux de priorité ---
    PRIORITE_CHOICES = PRIORITES

    # Titre court du problème
    titre = models.CharField(max_length=200)

    # Description détaillée
    description = models.TextField(
        validators=[MaxLengthValidator(DESCRIPTION_LONGUEUR_MAX)]
    )

    # Niveau de priorité : Faible / Moyenne / Élevée
    priorite = models.CharField(
        max_length=10,
        choices=PRIORITE_CHOICES,
        default=PRIORITE_MOYENNE
    )

    # Bouton urgence : danger immédiat
    est_urgence = models.BooleanField(default=False)

    # True si soumis sans compte (citoyen anonyme)
    est_anonyme = models.BooleanField(default=False)

    # Auteur connecté (nullable pour les anonymes)
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='signalements'
    )

    # Nature du problème (sous-catégorie)
    sous_categorie = models.ForeignKey(
        SousCategorie,
        on_delete=models.PROTECT,
        related_name='signalements'
    )

    # Localisation administrative (quartier)
    quartier = models.ForeignKey(
        Quartier,
        on_delete=models.PROTECT,
        related_name='signalements'
    )

    # Coordonnées GPS optionnelles
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    # Adresse saisie manuellement en complément
    adresse_manuelle = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    # Statut courant du signalement
    statut = models.ForeignKey(
        StatutSignalement,
        on_delete=models.PROTECT,
        related_name='signalements'
    )

    # Date de création automatique
    date_creation = models.DateTimeField(auto_now_add=True)

    # Date de résolution (renseignée quand statut = Résolu)
    date_resolution = models.DateTimeField(null=True, blank=True)

    # Date de dernière modification (mise à jour automatique)
    date_modification = models.DateTimeField(auto_now=True)

    # Suppression douce : renseignée quand la modération supprime le
    # signalement. Il disparaît du site mais reste récupérable.
    date_suppression = models.DateTimeField(null=True, blank=True)

    # Date limite de traitement : date d'arrivée chez le service + délai
    # cible de la sous-catégorie. Fixée à l'arrivée (et lors d'un
    # transfert) : changer un délai ne modifie pas les signalements reçus.
    date_echeance = models.DateTimeField(null=True, blank=True)

    # Le service a déjà été alerté du retard (commande alerter_retards)
    retard_signale = models.BooleanField(default=False)

    # Jugé exemplaire par le service (photo nette, position exacte,
    # description utile) : 5 points de plus pour l'auteur à la résolution
    est_exemplaire = models.BooleanField(default=False)

    # Quartier moins signalé que la moyenne de la ville sur les 30 jours
    # précédant l'envoi : points de résolution × 1,5. Calculé une fois
    # (None : pas encore calculé, anciens signalements).
    quartier_peu_couvert = models.BooleanField(null=True, blank=True)

    # Lot 5 : l'auteur était signaleur certifié à l'envoi : points de
    # résolution × 1,5 (sans cumul avec le quartier peu couvert). Fixé une fois.
    auteur_certifie = models.BooleanField(default=False)

    # Lot 6 : membre du service qui s'en occupe (« Je m'en occupe »), un
    # seul à la fois ; l'administrateur du service peut le réattribuer.
    # Gardé après la clôture (qui a traité quoi) ; vidé par un transfert.
    pris_en_charge_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dossiers',
    )
    pris_en_charge_le = models.DateTimeField(null=True, blank=True)

    # Lot 6 bis : l'administrateur du service ne prend pas de dossier, il le
    # propose à un agent, qui l'accepte (le dossier devient le sien) ou le
    # refuse. Un dossier libre refusé attend la décision de l'administrateur
    # (le confier à un autre agent, ou le remettre dans la file).
    propose_a = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dossiers_proposes',
    )
    propose_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    propose_le = models.DateTimeField(null=True, blank=True)
    refuse_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    refuse_le = models.DateTimeField(null=True, blank=True)
    motif_refus = models.CharField(max_length=300, blank=True, default='')

    # Lot 6 : dernière fois qu'une équipe a dit « Je suis sur place »,
    # position vérifiée à moins de 200 m du signalement (question Q19)
    sur_place_le = models.DateTimeField(null=True, blank=True)

    # Vérification de la réparation par les habitants (lot 3) :
    # - date_confirmation : la résolution est confirmée (7 jours sans
    #   contestation, ou « oui » de tous les habitants invités) ;
    # - conteste : un habitant a répondu « non », photo à l'appui, et le
    #   service n'a pas encore tranché.
    date_confirmation = models.DateTimeField(null=True, blank=True)
    conteste = models.BooleanField(default=False)

    # Doublon : signalement d'origine, si ce signalement en est une copie
    doublon_de = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='doublons'
    )

    class Meta:
        verbose_name = "Signalement"
        verbose_name_plural = "Signalements"
        ordering = ['-date_creation']
        indexes = [
            # Index pour les filtres fréquents du dashboard
            # (la clé étrangère quartier a déjà son propre index)
            models.Index(fields=['statut', 'date_creation']),
            # Recherche des retards
            models.Index(fields=['date_echeance']),
            # Carte et recherche de doublons par zone
            models.Index(fields=['latitude', 'longitude']),
        ]
        constraints = [
            # Coordonnées GPS : toutes les deux vides, ou toutes les deux
            # renseignées et situées à Conakry
            models.CheckConstraint(
                condition=(
                    models.Q(latitude__isnull=True, longitude__isnull=True)
                    | models.Q(
                        latitude__isnull=False,
                        longitude__isnull=False,
                        latitude__gte=CONAKRY_LATITUDE_MIN,
                        latitude__lte=CONAKRY_LATITUDE_MAX,
                        longitude__gte=CONAKRY_LONGITUDE_MIN,
                        longitude__lte=CONAKRY_LONGITUDE_MAX,
                    )
                ),
                name='signalement_gps_dans_conakry',
                violation_error_message="La position GPS doit se trouver à Conakry.",
            ),
        ]

    def __str__(self):
        return f"[{self.id}] {self.titre}"

    @staticmethod
    def filtre_statut(code):
        """Condition « statut = code », utilisable dans Count(filter=...)."""
        return models.Q(statut__code=code)

    @property
    def est_clos(self):
        """True si le signalement est résolu ou rejeté."""
        return self.statut.code in STATUTS_CLOS

    def statuts_suivants(self):
        """Codes des statuts vers lesquels on peut passer (workflow)."""
        return TRANSITIONS_STATUT.get(self.statut.code, ())

    def peut_passer_a(self, code):
        return code in self.statuts_suivants()

    @property
    def statuts_proposes(self):
        """
        Statuts proposés dans le formulaire « Changer le statut ».
        Le rejet n'y figure pas : il se fait depuis la page de modération.
        """
        return tuple(c for c in self.statuts_suivants() if c != STATUT_REJETE)

    def oublier_proposition(self):
        """
        Lot 6 bis : plus de proposition ni de refus en attente (dossier clos,
        transféré ou remis dans la file). Ne sauvegarde pas.
        """
        self.propose_a = self.propose_par = self.propose_le = None
        self.refuse_par = self.refuse_le = None
        self.motif_refus = ''

    @property
    def note_obligatoire(self):
        """Rouvrir un signalement fermé doit être justifié."""
        return self.est_clos

    @property
    def urgence_active(self):
        """
        Le badge URGENCE n'a de sens que si le problème est encore ouvert :
        on ne l'affiche plus une fois le signalement résolu ou rejeté.
        """
        return self.est_urgence and self.statut.code not in STATUTS_CLOS

    @property
    def en_retard(self):
        """Ouvert et délai cible dépassé."""
        return (
            self.date_echeance is not None
            and not self.est_clos
            and self.date_echeance < timezone.now()
        )

    def fixer_echeance(self, depart=None):
        """Échéance = départ (maintenant par défaut) + délai de la sous-catégorie."""
        depart = depart or timezone.now()
        self.date_echeance = depart + timedelta(days=self.sous_categorie.delai_jours)
        self.retard_signale = False


# ==========================================
# TABLE PHOTO_SIGNALEMENT
# Images jointes à un signalement (JPG/PNG)
# ==========================================

class PhotoSignalement(models.Model):

    # Signalement auquel appartient la photo
    signalement = models.ForeignKey(
        Signalement,
        on_delete=models.CASCADE,
        related_name='photos'
    )

    # Fichier image (stocké dans media/signalements/)
    fichier = models.ImageField(
        upload_to='signalements/',
        help_text="Format JPG ou PNG uniquement"
    )

    # Date d'ajout automatique
    date_upload = models.DateTimeField(auto_now_add=True)

    # « avant » : photo du citoyen ; « après » : photo de fin de travaux
    # ajoutée par le service (obligatoire pour passer à « résolu »)
    MOMENT_AVANT = 'avant'
    MOMENT_APRES = 'apres'
    moment = models.CharField(
        max_length=5,
        choices=[(MOMENT_AVANT, 'Avant'), (MOMENT_APRES, 'Après travaux')],
        default=MOMENT_AVANT,
    )

    # Compte qui a ajouté la photo (agent pour une photo « après »)
    ajoutee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+'
    )

    class Meta:
        ordering = ['date_upload', 'id']
        verbose_name = "Photo de signalement"
        verbose_name_plural = "Photos de signalement"

    def __str__(self):
        return f"Photo #{self.id} - Signalement #{self.signalement_id}"


# ==========================================
# TABLE HISTORIQUE_STATUT
# Trace chaque changement de statut
# Assure la traçabilité complète (RG6, RG7, RG11)
# ==========================================

class HistoriqueStatut(models.Model):

    # Signalement concerné
    signalement = models.ForeignKey(
        Signalement,
        on_delete=models.CASCADE,
        related_name='historiques'
    )

    # Ancien statut (null si c'est le premier enregistrement)
    ancien_statut = models.ForeignKey(
        StatutSignalement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='+'
    )

    # Nouveau statut appliqué
    nouveau_statut = models.ForeignKey(
        StatutSignalement,
        on_delete=models.PROTECT,
        related_name='+'
    )

    # Administrateur responsable du changement
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='historiques_statuts'
    )

    # Date du changement
    date_changement = models.DateTimeField(auto_now_add=True)

    # Note de traitement optionnelle
    commentaire_admin = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Historique de statut"
        verbose_name_plural = "Historiques de statuts"
        ordering = ['-date_changement']

    def __str__(self):
        return (
            f"Signalement #{self.signalement_id} : "
            f"{self.ancien_statut} -> {self.nouveau_statut}"
        )


# ==========================================
# LOT 4 BIS : DÉGÂTS CAUSÉS PAR UN TIERS
# Cause d'un dégât (véhicule), vidéo, réponse du service
# ==========================================

class StockagePrive(FileSystemStorage):
    """
    Fichiers privés (dossier prive/, hors de /media/) : les vidéos ne sont
    servies que par une vue qui vérifie les droits. Le dossier est relu dans
    les réglages à chaque fois (les tests le remplacent par un dossier temporaire).
    """

    @property
    def base_location(self):
        return str(settings.PRIVATE_MEDIA_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)


def stockage_prive():
    return StockagePrive()


class CauseDegat(models.Model):
    """
    « Je sais ce qui a causé ce dégât » : le véhicule en cause, et le suivi
    « casseur-payeur » tenu par le service. La plaque et le récit ne sont
    jamais publiés : seuls l'auteur, le service et l'administration les voient.
    Le site ne donne aucune amende : il garde seulement la trace.
    """

    CAMION = 'camion'
    VOITURE = 'voiture'
    MINIBUS = 'minibus'
    MOTO = 'moto'
    ENGIN = 'engin'
    AUTRE = 'autre'
    VEHICULES = [
        (CAMION, 'Camion (benne, toupie, remorque)'),
        (VOITURE, 'Voiture ou taxi'),
        (MINIBUS, 'Minibus ou magbana'),
        (MOTO, 'Moto ou taxi-moto'),
        (ENGIN, 'Engin de chantier'),
        (AUTRE, 'Autre véhicule'),
    ]

    signalement = models.OneToOneField(Signalement, on_delete=models.CASCADE, related_name='cause')
    vehicule = models.CharField(max_length=10, choices=VEHICULES)
    # Plaque d'immatriculation, si le citoyen l'a vue (indication, pas accusation)
    plaque = models.CharField(max_length=20, blank=True)
    # Date et heure des faits (peut précéder l'envoi du signalement)
    date_faits = models.DateTimeField(null=True, blank=True)
    # Ce que le citoyen a vu
    recit = models.TextField(blank=True, validators=[MaxLengthValidator(500)])

    # --- Suivi « casseur-payeur » (service) ---
    responsable_identifie = models.BooleanField(default=False)
    date_identification = models.DateTimeField(null=True, blank=True)
    identifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    vehicule_immobilise = models.BooleanField(default=False)
    # Référence du procès-verbal (police, AGEROUTE)
    proces_verbal = models.CharField(max_length=100, blank=True)
    # Montant du préjudice estimé par le service, en francs guinéens
    montant_prejudice = models.PositiveBigIntegerField(null=True, blank=True)
    reparation_payee = models.BooleanField(default=False)
    note_suivi = models.TextField(blank=True, validators=[MaxLengthValidator(1000)])
    suivi_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    date_suivi = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "cause d'un dégât"
        verbose_name_plural = "causes des dégâts"
        constraints = [
            # On ne peut pas dire « réparé aux frais du responsable » sans responsable
            models.CheckConstraint(
                condition=models.Q(reparation_payee=False) | models.Q(responsable_identifie=True),
                name='reparation_payee_par_un_responsable_identifie',
            ),
        ]

    def __str__(self):
        return f"Signalement #{self.signalement_id} : {self.get_vehicule_display()}"


class VideoSignalement(models.Model):
    """
    Vidéo envoyée avec un signalement (60 secondes et 45 Mo au plus).
    Privée au départ (auteur, service, administration) ; elle ne devient
    publique qu'une fois validée par un agent du service.
    """

    signalement = models.OneToOneField(Signalement, on_delete=models.CASCADE, related_name='video')
    fichier = models.FileField(storage=stockage_prive, upload_to='videos/%Y/%m/')
    type_mime = models.CharField(max_length=30)
    taille = models.PositiveBigIntegerField()
    duree = models.FloatField(help_text="Durée en secondes")
    date_upload = models.DateTimeField(auto_now_add=True)
    publique = models.BooleanField(default=False)
    validee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    date_validation = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "vidéo de signalement"
        verbose_name_plural = "vidéos de signalement"

    def __str__(self):
        return f"Vidéo du signalement #{self.signalement_id}"


class ReponseService(models.Model):
    """
    Réponse officielle du service, visible de tous sur la fiche : l'équivalent
    d'un communiqué, mais à côté du problème. L'administrateur général peut
    la masquer (motif obligatoire, journalisé).
    """

    signalement = models.ForeignKey(Signalement, on_delete=models.CASCADE, related_name='reponses_service')
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='+'
    )
    texte = models.TextField(validators=[MaxLengthValidator(1500)])
    date = models.DateTimeField(auto_now_add=True)
    masquee = models.BooleanField(default=False)
    masquee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+'
    )
    motif_masquage = models.TextField(blank=True)
    date_masquage = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['date', 'id']
        verbose_name = "réponse du service"
        verbose_name_plural = "réponses des services"

    def __str__(self):
        return f"Réponse au signalement #{self.signalement_id}"
