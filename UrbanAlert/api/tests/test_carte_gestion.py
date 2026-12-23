# ==========================================
# TESTS : CARTE DE GESTION (/api/gestion/carte/)
# Périmètre (son service / tous), états, retards, droits, compteurs.
# ==========================================

from datetime import timedelta

from django.utils import timezone

from signalements.models import Signalement, SousCategorie
from .base import ApiTestCase

URL = '/api/gestion/carte/'


class CarteGestionTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.voirie = SousCategorie.objects.first()
        self.autre = SousCategorie.objects.exclude(categorie=self.voirie.categorie).first()
        self.agent_voirie = self.admin_service('agent_voirie', self.voirie.categorie)

    def ids(self, reponse):
        self.assertEqual(reponse.status_code, 200)
        return {p['id'] for p in reponse.json()['points']}

    def test_visiteur_et_citoyen_refuses(self):
        self.assertEqual(self.client.get(URL).status_code, 401)
        self.client.force_login(self.citoyen())
        self.assertEqual(self.client.get(URL).status_code, 403)

    def test_agent_voit_les_ouverts_de_son_service_par_defaut(self):
        ouvert = self.creer_signalement(sous_categorie=self.voirie)
        en_cours = self.creer_signalement('en_cours', sous_categorie=self.voirie)
        resolu = self.creer_signalement('resolu', sous_categorie=self.voirie)
        rejete = self.creer_signalement('rejete', sous_categorie=self.voirie)
        ailleurs = self.creer_signalement(sous_categorie=self.autre)
        self.client.force_login(self.agent_voirie)

        self.assertEqual(self.ids(self.client.get(URL)), {ouvert.pk, en_cours.pk})
        # Son service : aussi les rejetés (invisibles du public)
        self.assertEqual(
            self.ids(self.client.get(URL, {'etat': 'tous'})), {ouvert.pk, en_cours.pk, resolu.pk, rejete.pk}
        )
        self.assertEqual(self.ids(self.client.get(URL, {'etat': 'rejete'})), {rejete.pk})
        self.assertNotIn(ailleurs.pk, self.ids(self.client.get(URL, {'etat': 'tous'})))

    def test_tous_les_services_en_lecture_seule(self):
        mien = self.creer_signalement(sous_categorie=self.voirie)
        ailleurs = self.creer_signalement(sous_categorie=self.autre)
        rejete_ailleurs = self.creer_signalement('rejete', sous_categorie=self.autre)
        self.client.force_login(self.agent_voirie)

        reponse = self.client.get(URL, {'perimetre': 'tous', 'etat': 'tous'})
        points = {p['id']: p for p in reponse.json()['points']}
        self.assertIn(mien.pk, points)
        self.assertIn(ailleurs.pk, points)
        # Un rejet d'un autre service reste caché, comme sur le site public
        self.assertNotIn(rejete_ailleurs.pk, points)
        self.assertTrue(points[mien.pk]['peut_agir'])
        self.assertFalse(points[ailleurs.pk]['peut_agir'])

    def test_retard_urgence_et_compteurs(self):
        hier = timezone.now() - timedelta(days=1)
        en_retard = self.creer_signalement(sous_categorie=self.voirie)
        Signalement.objects.filter(pk=en_retard.pk).update(date_echeance=hier)
        urgent = self.creer_signalement('en_cours', sous_categorie=self.voirie, est_urgence=True)
        self.creer_signalement('resolu', sous_categorie=self.voirie)
        self.client.force_login(self.agent_voirie)

        self.assertEqual(self.ids(self.client.get(URL, {'etat': 'retard'})), {en_retard.pk})
        self.assertEqual(self.ids(self.client.get(URL, {'etat': 'urgences'})), {urgent.pk})

        donnees = self.client.get(URL).json()
        self.assertEqual(donnees['compteurs'], {
            'tous': 3, 'ouverts': 2, 'en_attente': 1, 'en_cours': 1,
            'retard': 1, 'urgences': 1, 'resolu': 1, 'rejete': 0, 'contestes': 0,
        })
        point = next(p for p in donnees['points'] if p['id'] == en_retard.pk)
        self.assertTrue(point['en_retard'])
        self.assertEqual(point['sous_categorie'], self.voirie.nom)
        self.assertIn(point['priorite'], ('faible', 'moyen', 'eleve'))

    def test_filtre_par_type_et_zone(self):
        dedans = self.creer_signalement(sous_categorie=self.voirie)
        dehors = self.creer_signalement(sous_categorie=self.voirie, latitude='9.700000', longitude='-13.500000')
        self.client.force_login(self.agent_voirie)

        zone = {'sud': 9.5, 'nord': 9.6, 'ouest': -13.7, 'est': -13.6, 'zoom': 14}
        self.assertEqual(self.ids(self.client.get(URL, zone)), {dedans.pk})
        self.assertNotIn(dehors.pk, self.ids(self.client.get(URL, zone)))
        autre_type = SousCategorie.objects.filter(categorie=self.voirie.categorie).exclude(pk=self.voirie.pk).first()
        self.assertEqual(self.ids(self.client.get(URL, {'sous_categorie': autre_type.pk})), set())
        self.assertEqual(self.client.get(URL, {'priorite': 'enorme'}).status_code, 400)

    def test_administrateur_voit_tous_les_services(self):
        mien = self.creer_signalement(sous_categorie=self.voirie)
        ailleurs = self.creer_signalement('rejete', sous_categorie=self.autre)
        self.client.force_login(self.administrateur())
        reponse = self.client.get(URL, {'etat': 'tous'})
        self.assertEqual(self.ids(reponse), {mien.pk, ailleurs.pk})
        self.assertTrue(all(p['peut_agir'] for p in reponse.json()['points']))

    def test_carte_publique_inchangee(self):
        """Le regroupement partagé avec la carte de gestion garde le même format public."""
        public = self.creer_signalement(sous_categorie=self.voirie)
        self.creer_signalement('rejete', sous_categorie=self.voirie)
        donnees = self.client.get('/api/signalements/carte/').json()
        self.assertEqual([p['id'] for p in donnees['points']], [public.pk])
        self.assertNotIn('peut_agir', donnees['points'][0])
        self.assertEqual(set(donnees), {'points', 'groupes', 'total', 'par_categorie'})
