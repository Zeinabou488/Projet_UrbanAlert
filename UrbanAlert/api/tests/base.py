# ==========================================
# OUTILS COMMUNS AUX TESTS DE L'API
# ==========================================

import io
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from localisation.models import Quartier
from signalements.models import CategorieProbleme, Signalement, SousCategorie, StatutSignalement
from utilisateurs.models import Role, Utilisateur, ROLE_ADMIN_SERVICE, ROLE_ADMINISTRATEUR, ROLE_AGENT

MOT_DE_PASSE = 'MotDePasse-Test-123'
DOSSIER_MEDIA_TEST = tempfile.mkdtemp(prefix='urbanalert-tests-')


def image_jpeg(largeur=2400, hauteur=1800, nom='photo.jpg'):
    tampon = io.BytesIO()
    Image.new('RGB', (largeur, hauteur), (200, 80, 40)).save(tampon, 'JPEG')
    return SimpleUploadedFile(nom, tampon.getvalue(), content_type='image/jpeg')


def image_png(largeur, hauteur, nom='image.png'):
    tampon = io.BytesIO()
    Image.new('L', (largeur, hauteur), 0).save(tampon, 'PNG')
    return SimpleUploadedFile(nom, tampon.getvalue(), content_type='image/png')


def creer_utilisateur(nom, role=None, **champs):
    champs.setdefault('email_verifie', True)
    utilisateur = Utilisateur.objects.create_user(
        nom, f'{nom}@exemple.test', MOT_DE_PASSE, **champs
    )
    if role:
        utilisateur.role = Role.objects.get(nom=role)
        utilisateur.save()
    return utilisateur


@override_settings(MEDIA_ROOT=DOSSIER_MEDIA_TEST)
class ApiTestCase(TestCase):
    """
    Référentiels créés par les migrations (communes, quartiers, 9 catégories,
    statuts), cache anti-spam vidé, photos dans un dossier temporaire.
    """

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(DOSSIER_MEDIA_TEST, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        cache.clear()

    # --- comptes ---
    def citoyen(self, nom='citoyen'):
        return creer_utilisateur(nom)

    def admin_service(self, nom='agent', categorie=None):
        """
        Administrateur du service de `categorie` (par défaut : Routes et
        voirie) : le compte qui gère un service (lot 6).
        """
        return creer_utilisateur(
            nom, ROLE_ADMIN_SERVICE, service=categorie or SousCategorie.objects.first().categorie
        )

    def agent(self, nom='agent_terrain', categorie=None, **champs):
        """Agent de terrain du service de `categorie` (lot 6)."""
        return creer_utilisateur(
            nom, ROLE_AGENT, service=categorie or SousCategorie.objects.first().categorie, **champs
        )

    def categorie(self, nom):
        return CategorieProbleme.objects.get(nom=nom)

    def sous_categorie(self, nom):
        return SousCategorie.objects.get(nom=nom)

    def administrateur(self, nom='administrateur'):
        return creer_utilisateur(nom, ROLE_ADMINISTRATEUR)

    # --- signalements ---
    def creer_signalement(self, statut='en_attente', **champs):
        valeurs = {
            'titre': 'Route dégradée',
            'description': 'Nids-de-poule profonds sur toute la largeur.',
            'sous_categorie': SousCategorie.objects.first(),
            'quartier': Quartier.objects.first(),
            'statut': StatutSignalement.objects.get(code=statut),
            'latitude': '9.550000',
            'longitude': '-13.650000',
        }
        valeurs.update(champs)
        return Signalement.objects.create(**valeurs)

    def donnees_soumission(self, **champs):
        sous_categorie = SousCategorie.objects.first()
        valeurs = {
            'titre': 'Caniveau bouché',
            'description': 'Le caniveau déborde à chaque pluie sur la route.',
            'sous_categorie': sous_categorie.pk,
            'quartier': Quartier.objects.first().pk,
            'latitude': '9.550000',
            'longitude': '-13.650000',
            'site_web': '',
        }
        valeurs.update(champs)
        return valeurs

    # --- requêtes JSON ---
    def post_json(self, url, corps=None):
        return self.client.post(url, corps or {}, content_type='application/json')
