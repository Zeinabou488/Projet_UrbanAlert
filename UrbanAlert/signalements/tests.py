# ==========================================
# TESTS : MODULE SIGNALEMENTS
# Tests de non-régression des correctifs de sécurité
# Lancer : python manage.py test signalements
# ==========================================

from django.test import TestCase

from localisation.models import Quartier
from .models import Signalement, SousCategorie, StatutSignalement


TITRE_MALVEILLANT = '<img src=x onerror=alert(1)>'


class BaseSignalementTestCase(TestCase):
    """Charge les référentiels (communes, catégories, statuts)."""

    fixtures = ['communes_quartiers.json', 'categories_statuts.json']

    def creer_signalement(self, **champs):
        valeurs = {
            'titre': 'Route dégradée',
            'description': 'Description',
            'sous_categorie': SousCategorie.objects.first(),
            'quartier': Quartier.objects.first(),
            'statut': StatutSignalement.objects.get(code='en_attente'),
            'latitude': '9.550000',
            'longitude': '-13.650000',
        }
        valeurs.update(champs)
        return Signalement.objects.create(**valeurs)


class ApiSignalementsTests(BaseSignalementTestCase):
    """L'API de la carte doit refuser proprement les paramètres invalides."""

    def test_identifiant_non_numerique_renvoie_400(self):
        for parametre in ('commune', 'categorie'):
            with self.subTest(parametre=parametre):
                reponse = self.client.get('/api/signalements/', {parametre: 'abc'})
                self.assertEqual(reponse.status_code, 400)
                self.assertIn('erreur', reponse.json())

    def test_identifiant_numerique_filtre_les_resultats(self):
        signalement = self.creer_signalement()
        commune_id = signalement.quartier.commune_id

        reponse = self.client.get('/api/signalements/', {'commune': commune_id})
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(len(reponse.json()['signalements']), 1)

        reponse = self.client.get('/api/signalements/', {'commune': 999999})
        self.assertEqual(reponse.json()['signalements'], [])


class EchappementXssTests(BaseSignalementTestCase):
    """Un titre contenant du HTML ne doit jamais être interprété."""

    def test_popup_detail_echappe_le_titre(self):
        signalement = self.creer_signalement(titre=TITRE_MALVEILLANT)
        html = self.client.get(f'/signalements/{signalement.pk}/').content.decode()

        # Le titre arrive dans la chaîne JS déjà échappé en HTML (&lt;img...)
        self.assertIn('\\u0026lt\\u003Bimg src', html)
        # ... et jamais sous une forme que Leaflet transformerait en balise
        self.assertNotIn('\\u003Cimg src', html)

    def test_coordonnees_gps_avec_point_decimal(self):
        # En français, Django affiche 9,55 : le JavaScript lisait alors
        # [9, 550000, -13, 650000] et la mini-carte était fausse.
        signalement = self.creer_signalement()
        html = self.client.get(f'/signalements/{signalement.pk}/').content.decode()
        self.assertIn('[9.550000, -13.650000]', html)

    def test_carte_echappe_les_donnees_de_l_api(self):
        html = self.client.get('/carte/').content.decode()
        self.assertIn('function echapperHtml', html)
        self.assertIn('echapperHtml(s.titre)', html)
        self.assertNotIn('<strong>${s.titre}</strong>', html)


# ==========================================
# SOUMISSION : anti-spam, photo, transaction
# ==========================================

import io
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from localisation.models import Commune
from .models import STATUT_REJETE

DOSSIER_MEDIA_TEST = tempfile.mkdtemp(prefix='urbanalert-tests-')


def image_jpeg(largeur=2400, hauteur=1800):
    tampon = io.BytesIO()
    Image.new('RGB', (largeur, hauteur), (200, 80, 40)).save(tampon, 'JPEG')
    return SimpleUploadedFile('photo.jpg', tampon.getvalue(), content_type='image/jpeg')


@override_settings(MEDIA_ROOT=DOSSIER_MEDIA_TEST)
class SoumissionTests(BaseSignalementTestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(DOSSIER_MEDIA_TEST, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        cache.clear()

    def donnees(self, **champs):
        sous_categorie = SousCategorie.objects.first()
        quartier = Quartier.objects.first()
        valeurs = {
            'titre': 'Caniveau bouché',
            'description': 'Le caniveau déborde à chaque pluie.',
            'priorite': 'moyen',
            'categorie': sous_categorie.categorie_id,
            'sous_categorie': sous_categorie.pk,
            'commune': quartier.commune_id,
            'quartier': quartier.pk,
            'latitude': '9.550000',
            'longitude': '-13.650000',
            'site_web': '',
        }
        valeurs.update(champs)
        return valeurs

    def test_soumission_anonyme_avec_photo_allegee(self):
        reponse = self.client.post('/signaler/', self.donnees(photo=image_jpeg()))
        signalement = Signalement.objects.get()
        self.assertRedirects(reponse, f'/signalements/{signalement.pk}/')
        self.assertTrue(signalement.est_anonyme)
        self.assertEqual(signalement.statut.code, 'en_attente')
        self.assertEqual(signalement.historiques.count(), 1)

        # Photo redimensionnée à 1600 px maximum
        with Image.open(signalement.photos.get().fichier.path) as image:
            self.assertLessEqual(max(image.size), 1600)

    def test_robot_piege_par_le_champ_cache(self):
        self.client.post('/signaler/', self.donnees(site_web='http://spam.example'))
        self.assertFalse(Signalement.objects.exists())

    def test_faux_fichier_image_refuse(self):
        faux = SimpleUploadedFile('photo.jpg', b'pas une image', content_type='image/jpeg')
        self.client.post('/signaler/', self.donnees(photo=faux))
        self.assertFalse(Signalement.objects.exists())

    def test_limite_de_signalements_anonymes(self):
        for i in range(7):
            self.client.post('/signaler/', self.donnees(titre=f'Problème {i}'))
        self.assertEqual(Signalement.objects.count(), 5)


# ==========================================
# VISIBILITÉ ET PERFORMANCE DE LA LISTE
# ==========================================

class VisibiliteTests(BaseSignalementTestCase):

    def test_signalement_rejete_masque_au_public(self):
        rejete = self.creer_signalement(
            titre='Signalement rejeté',
            statut=StatutSignalement.objects.get(code=STATUT_REJETE),
        )
        self.creer_signalement(titre='Signalement visible')

        liste = self.client.get('/signalements/').content.decode()
        self.assertIn('Signalement visible', liste)
        self.assertNotIn('Signalement rejeté', liste)

        self.assertEqual(self.client.get(f'/signalements/{rejete.pk}/').status_code, 404)
        api = self.client.get('/api/signalements/').json()['signalements']
        self.assertEqual(len(api), 1)

    def test_liste_paginee_sans_requete_par_signalement(self):
        for i in range(30):
            self.creer_signalement(titre=f'Signalement {i}')

        # Le nombre de requêtes ne dépend pas du nombre de signalements
        # affichés (avant : 45 requêtes pour 41 signalements). 5 requêtes :
        # comptage, communes, catégories, page de signalements, photos
        with self.assertNumQueries(5):
            reponse = self.client.get('/signalements/')
        self.assertEqual(len(reponse.context['signalements']), 12)
        self.assertContains(reponse, 'Page 1 / 3')

        reponse = self.client.get('/signalements/', {'page': 3})
        self.assertEqual(len(reponse.context['signalements']), 6)


# ==========================================
# RÈGLES MÉTIER (audit, section 1)
# ==========================================

from django.db import IntegrityError, transaction

from .models import compter_signalements


class PositionGpsTests(BaseSignalementTestCase):

    def setUp(self):
        cache.clear()

    def test_formulaire_refuse_une_position_hors_de_conakry(self):
        donnees = SoumissionTests.donnees(self, latitude='48.856600', longitude='2.352200')
        reponse = self.client.post('/signaler/', donnees)
        self.assertContains(reponse, 'en dehors de Conakry')
        self.assertFalse(Signalement.objects.exists())

    def test_base_refuse_une_position_en_mer(self):
        # Le n°8 de la base de démonstration était à (9.313485, -13.822174)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.creer_signalement(latitude='9.313485', longitude='-13.822174')

    def test_base_refuse_une_seule_coordonnee(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.creer_signalement(latitude='9.550000', longitude=None)

    def test_signalement_sans_position_accepte(self):
        self.creer_signalement(latitude=None, longitude=None)
        self.assertEqual(Signalement.objects.count(), 1)


class CorbeilleTests(BaseSignalementTestCase):

    def test_signalement_supprime_invisible_partout(self):
        from django.utils import timezone

        supprime = self.creer_signalement(titre='Signalement supprimé')
        supprime.date_suppression = timezone.now()
        supprime.save()
        self.creer_signalement(titre='Signalement actif')

        self.assertEqual(Signalement.objects.count(), 1)
        self.assertEqual(Signalement.tous.count(), 2)
        self.assertNotContains(self.client.get('/signalements/'), 'Signalement supprimé')
        self.assertEqual(self.client.get(f'/signalements/{supprime.pk}/').status_code, 404)
        self.assertEqual(len(self.client.get('/api/signalements/').json()['signalements']), 1)

        # Les comptages par commune ignorent aussi la corbeille
        commune = Commune.objects.annotate(
            nb=compter_signalements('quartiers__signalements')
        ).get(pk=supprime.quartier.commune_id)
        self.assertEqual(commune.nb, 1)
