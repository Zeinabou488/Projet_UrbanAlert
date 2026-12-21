# Importation du module models de Django
# Permet de créer des tables dans la base de données
from django.db import models


# Importation du modèle utilisateur avancé de Django
# AbstractUser contient déjà :
# username, password, email, permissions, etc.
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator


# =========================
# NOMS DES RÔLES
# =========================
# Créés par les migrations 0002 et 0003 de cette application.
# - Citoyen : signale, vote, commente
# - Agent de service : traite les signalements de la catégorie de son
#   service (Utilisateur.service) ; lecture seule sur les autres
# - Administrateur : administrateur général, tous les droits
# Le superutilisateur Django a toujours tous les droits.
ROLE_CITOYEN = 'Citoyen'
ROLE_AGENT = 'Agent de service'
ROLE_ADMINISTRATEUR = 'Administrateur'


# Numéro guinéen : 9 chiffres (ex. 620 00 00 00), avec ou sans +224 / 00224
valider_telephone = RegexValidator(
    regex=r'^(\+224|00224)?[0-9]{9}$',
    message="Numéro invalide. Exemple : 620000000 ou +224620000000.",
)



# =========================
# TABLE ROLE


# Création de la table Role
# models.Model signifie que cette classe devient une table SQL
class Role(models.Model):

    # Champ nom du rôle
    # CharField = texte court
    # max_length=50 -> taille maximale de 50 caractères
    # unique=True -> deux rôles ne peuvent pas avoir le même nom
    nom = models.CharField(
        max_length=50,
        unique=True
    )

    # Méthode spéciale utilisée pour afficher l'objet
    # Exemple :
    # au lieu d'afficher "Role object(1)"
    # Django affichera "Administrateur"
    def __str__(self):

        # Retourne le nom du rôle
        return self.nom




# =========================
# TABLE UTILISATEUR
# =========================

# Utilisateur hérite du système utilisateur Django
# On récupère automatiquement :
# username
# password
# email
# permissions
# login
# superuser
# etc.
class Utilisateur(AbstractUser):


    class Meta(AbstractUser.Meta):
        constraints = [
            # Un seul compte par numéro de téléphone vérifié (lot 4, fraude)
            models.UniqueConstraint(
                fields=['telephone'], condition=models.Q(telephone_verifie=True),
                name='un_compte_par_telephone_verifie',
            ),
        ]

    # =========================
    # CHAMP TELEPHONE
    # =========================

    # CharField = champ texte court
    telephone = models.CharField(

        # Taille maximale du numéro
        max_length=20,

        # blank=True
        # autorise le champ vide dans les formulaires Django
        blank=True,

        # null=True
        # autorise la valeur NULL dans PostgreSQL
        null=True,

        # Format guinéen vérifié côté serveur
        validators=[valider_telephone]
    )



    # =========================
    # PHOTO DE PROFIL
    # =========================

    # ImageField permet d'enregistrer une image
    photo_profil = models.ImageField(

        # upload_to='profils/'
        # dossier où les images seront enregistrées
        # chemin final :
        # media/profils/
        upload_to='profils/',

        # champ facultatif dans les formulaires
        blank=True,

        # autorise NULL dans la base
        null=True
    )



    # =========================
    # RELATION AVEC ROLE
    # =========================

    # ForeignKey = relation plusieurs-vers-un
    # Plusieurs utilisateurs peuvent avoir le même rôle
    role = models.ForeignKey(

        # Table liée
        Role,

        # SET_NULL :
        # si le rôle est supprimé
        # le champ role devient NULL
        on_delete=models.SET_NULL,

        # le rôle peut être vide dans la base
        null=True,

        # le rôle peut être vide dans les formulaires
        blank=True
    )



    # =========================
    # DATE DE CREATION
    # =========================

    # DateTimeField = stocke date + heure
    date_creation = models.DateTimeField(

        # auto_now_add=True
        # ajoute automatiquement la date lors de la création
        auto_now_add=True
    )



    # =========================
    # VÉRIFICATION DE L'EMAIL
    # =========================

    # Passe à True quand l'utilisateur clique sur le lien
    # d'activation reçu par email après son inscription
    email_verifie = models.BooleanField(default=False)

    # Nouvelle adresse demandée depuis le profil. Elle ne remplace
    # l'adresse actuelle qu'après un clic sur le lien envoyé à la
    # nouvelle adresse : on ne peut pas s'approprier l'email d'un autre.
    nouvel_email = models.EmailField(blank=True, default='')

    # Notifications par email (suivi des signalements). Les notifications
    # dans le site restent toujours actives.
    recevoir_emails = models.BooleanField(default=True)

    # Lot 4 (rémunération) : numéro confirmé par un code reçu par SMS
    # (simulé en local). Un numéro ne peut être vérifié que sur un seul
    # compte : c'est lui qui reçoit les paiements.
    telephone_verifie = models.BooleanField(default=False)

    # Total des points gagnés (citoyens), recopié depuis l'historique
    # points.MouvementPoints à chaque mouvement : voir points/services.py
    points = models.IntegerField(default=0)
    # Recopiés par points.services.ajuster_utilisateur (affichage sans recompter) :
    # signalements résolus, signalements jugés (résolus + rejetés hors doublons
    # + retirés) pour la fiabilité, et niveau atteint.
    nb_resolus = models.PositiveIntegerField(default=0)
    nb_juges = models.PositiveIntegerField(default=0)
    niveau = models.CharField(max_length=20, default='habitant')



    # =========================
    # SERVICE (agents uniquement)
    # =========================

    # Catégorie dont l'agent traite les signalements. Un service peut
    # avoir plusieurs agents. Vide pour les citoyens et l'administrateur.
    service = models.ForeignKey(
        'signalements.CategorieProbleme',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='agents'
    )



    # =========================
    # AFFICHAGE UTILISATEUR
    # =========================

    # Méthode d'affichage de l'utilisateur
    def __str__(self):

        # retourne le username de Django
        return self.username



    # =========================
    # DROITS D'ACCÈS
    # =========================

    def _a_le_role(self, nom_role):
        return self.role_id is not None and self.role.nom == nom_role

    @property
    def est_administrateur(self):
        """Tous les droits : signalements, statistiques ET comptes utilisateurs."""
        return self.is_active and (
            self.is_superuser or self._a_le_role(ROLE_ADMINISTRATEUR)
        )

    @property
    def est_agent(self):
        """Agent d'un service : traite les signalements de sa catégorie."""
        return (
            self.is_active
            and not self.est_administrateur
            and self.service_id is not None
            and self._a_le_role(ROLE_AGENT)
        )

    @property
    def est_gestionnaire(self):
        """Accès à l'espace de gestion (administrateur général ou agent)."""
        return self.est_administrateur or self.est_agent

    def peut_gerer(self, signalement):
        """
        Peut changer le statut, la priorité, ajouter la photo « après »,
        transférer, rejeter... L'administrateur général : partout.
        L'agent : seulement dans la catégorie de son service.
        """
        if self.est_administrateur:
            return True
        return (
            self.est_agent
            and signalement.sous_categorie.categorie_id == self.service_id
        )


# =========================
# CODE DE VÉRIFICATION DU TÉLÉPHONE (lot 4)
# =========================

class CodeTelephone(models.Model):
    """
    Dernier code envoyé pour vérifier un numéro. Seule une empreinte du
    code est gardée ; il expire après 10 minutes et 5 essais.
    """

    utilisateur = models.OneToOneField(
        Utilisateur, on_delete=models.CASCADE, related_name='code_telephone',
    )
    telephone = models.CharField(max_length=9)
    empreinte = models.CharField(max_length=64)
    expire_le = models.DateTimeField()
    essais = models.PositiveSmallIntegerField(default=0)
    date_envoi = models.DateTimeField()

    class Meta:
        verbose_name = "code de vérification du téléphone"
        verbose_name_plural = "codes de vérification du téléphone"

    def __str__(self):
        return f"{self.utilisateur} : {self.telephone}"
