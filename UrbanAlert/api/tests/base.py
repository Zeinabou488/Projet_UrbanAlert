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
from signalements.models import Signalement, SousCategorie, StatutSignalement
from utilisateurs.models import Role, Utilisateur, ROLE_ADMINISTRATEUR, ROLE_MODERATEUR

MOT_DE_PASSE = 'MotDePasse-Test-123'
DOSSIER_MEDIA_TEST = tempfile.mkdtemp(prefix='urbanalert-tests-')


def image_jpeg(largeur=2400, hauteur=1800, nom='photo.jpg'):
    tampon = io.BytesIO()
    Image.new('RGB', (largeur, hauteur), (200, 80, 40)).save(tampon, 'JPEG')
    return SimpleUploadedFile(nom, tampon.getvalue(), content_type='image/jpeg')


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
    """Référentiels chargés, cache anti-spam vidé, photos dans un dossier temporaire."""

    fixtures = ['communes_quartiers.json', 'categories_statuts.json']

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(DOSSIER_MEDIA_TEST, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        cache.clear()

    # --- comptes ---
    def citoyen(self, nom='citoyen'):
        return creer_utilisateur(nom)

    def moderateur(self, nom='moderateur'):
        return creer_utilisateur(nom, ROLE_MODERATEUR)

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
            'priorite': 'moyen',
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
