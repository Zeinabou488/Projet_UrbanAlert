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
