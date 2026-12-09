# ==========================================
# MODULE : SIGNALEMENTS
# Entité centrale du système UrbanAlert
# Gère les catégories, sous-catégories,
# statuts, signalements, photos et historique
# ==========================================

from decimal import Decimal

from django.db import models
from django.conf import settings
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

    # Icône FontAwesome pour l'affichage
    # ex: fa-road, fa-tint, fa-bolt
    icone = models.CharField(
        max_length=50,
        default='fa-exclamation-circle'
    )

    class Meta:
        verbose_name = "Catégorie de problème"
        verbose_name_plural = "Catégories de problèmes"
        ordering = ['nom']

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

    # Description optionnelle
    description = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Sous-catégorie"
        verbose_name_plural = "Sous-catégories"
        ordering = ['categorie__nom', 'nom']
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

    def dans_la_corbeille(self):
        """Signalements supprimés par la modération (récupérables)."""
        return self.filter(date_suppression__isnull=False)

    def publics(self):
        """Signalements visibles par le public : tous sauf les rejetés."""
        return self.exclude(statut__code=STATUT_REJETE)

    def visibles_par(self, utilisateur):
        """
        - Modérateurs : tout
        - Citoyen connecté : les publics + ses propres signalements rejetés
        - Visiteur : les publics
        """
        if utilisateur.is_authenticated and utilisateur.est_moderateur:
            return self
        if utilisateur.is_authenticated:
            return self.filter(
                models.Q(utilisateur=utilisateur) | ~models.Q(statut__code=STATUT_REJETE)
            )
        return self.publics()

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
    PRIORITE_CHOICES = [
        (PRIORITE_FAIBLE, 'Faible'),
        (PRIORITE_MOYENNE, 'Moyenne'),
        (PRIORITE_ELEVEE, 'Élevée'),
    ]

    # Titre court du problème
    titre = models.CharField(max_length=200)

    # Description détaillée
    description = models.TextField()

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

    class Meta:
        verbose_name = "Signalement"
        verbose_name_plural = "Signalements"
        ordering = ['-date_creation']
        indexes = [
            # Index pour les filtres fréquents du dashboard
            # (la clé étrangère quartier a déjà son propre index)
            models.Index(fields=['statut', 'date_creation']),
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

    @property
    def est_supprime(self):
        return self.date_suppression is not None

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

    @property
    def note_obligatoire(self):
        """Rouvrir un signalement fermé doit être justifié."""
        return self.est_clos

    @property
    def classe_priorite(self):
        """Classe Bootstrap du badge de priorité."""
        return {
            PRIORITE_ELEVEE: 'bg-danger',
            PRIORITE_MOYENNE: 'bg-warning text-dark',
        }.get(self.priorite, 'bg-secondary')

    @property
    def urgence_active(self):
        """
        Le badge URGENCE n'a de sens que si le problème est encore ouvert :
        on ne l'affiche plus une fois le signalement résolu ou rejeté.
        """
        return self.est_urgence and self.statut.code not in STATUTS_CLOS

    def nombre_votes(self):
        """Retourne le nombre de votes confirmant ce signalement."""
        return self.votes.count()

    def delai_traitement_jours(self):
        """Calcule le délai de traitement en jours si résolu."""
        if self.date_resolution:
            delta = self.date_resolution - self.date_creation
            return delta.days
        return None

    def get_commune(self):
        """Retourne la commune du signalement."""
        return self.quartier.commune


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

    class Meta:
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
