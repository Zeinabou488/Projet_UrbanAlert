# ==========================================
# TESTS : LES 8 RÉGIONS DE GUINÉE (lot 11)
# Référentiel, zone GPS, commune et repère, filtres, classement,
# transparence, statistiques, badge et quartier peu couvert par région
# ==========================================

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import SimpleTestCase
from django.utils import timezone

from localisation.models import Commune, Quartier, Region
from localisation.zones import commune_la_plus_proche, dans_guinee
from notifications.models import Notification
from notifications.services import agents_du_service
from points.services import catalogue_badges, quartier_peu_couvert
from signalements.models import Signalement

from .base import ApiTestCase, image_jpeg

KANKAN = {'latitude': '10.385000', 'longitude': '-9.305000'}
LABE = {'latitude': '11.320000', 'longitude': '-12.285000'}


class ZoneTests(SimpleTestCase):

    def test_dans_le_pays(self):
        for lieu, lat, lng in [
            ('Kaloum', 9.51, -13.71), ('îles de Loos', 9.45, -13.80), ('Kamsar', 10.66, -14.61),
            ('Siguiri', 11.42, -9.17), ('Lola', 7.80, -8.53), ('Koundara', 12.49, -13.30),
        ]:
            self.assertTrue(dans_guinee(lat, lng), lieu)

    def test_hors_du_pays(self):
        for lieu, lat, lng in [
            ('Paris', 48.85, 2.35), ('Bamako', 12.64, -8.00), ('Freetown', 8.48, -13.23),
            ('Bissau', 11.86, -15.58), ('au large', 9.31, -13.82), ('Monrovia', 6.30, -10.80),
        ]:
            self.assertFalse(dans_guinee(lat, lng), lieu)


class RegionsTests(ApiTestCase):

    def quartier(self, commune, rang=0):
        return Quartier.objects.filter(commune__nom=commune)[rang]

    # --- Référentiel ---

    def test_huit_regions_et_leurs_communes(self):
        donnees = self.client.get('/api/referentiel/').json()
        self.assertEqual(
            [r['nom'] for r in donnees['regions']],
            ['Conakry', 'Boké', 'Kindia', 'Mamou', 'Labé', 'Faranah', 'Kankan', 'Nzérékoré'],
        )
        par_region = {r['id']: 0 for r in donnees['regions']}
        for commune in donnees['communes']:
            par_region[commune['region']] += 1
            self.assertGreaterEqual(len(commune['quartiers']), 6, commune['nom'])
            self.assertTrue(dans_guinee(commune['lat'], commune['lng']), commune['nom'])
        self.assertEqual(list(par_region.values()), [5, 5, 5, 3, 5, 4, 5, 6])
        # Conakry d'abord : l'ordre des listes suit celui des régions
        self.assertEqual(donnees['communes'][0]['region'], donnees['regions'][0]['id'])

    def test_commune_la_plus_proche(self):
        self.assertEqual(commune_la_plus_proche(10.3850, -9.3050).nom, 'Kankan')
        self.assertEqual(commune_la_plus_proche(9.5120, -13.7080).nom, 'Kaloum')

    # --- Signaler hors de Conakry ---

    def test_signaler_a_kankan(self):
        reponse = self.client.post(
            '/api/signalements/', self.donnees_soumission(quartier=self.quartier('Kankan').pk, **KANKAN)
        )
        self.assertEqual(reponse.status_code, 201, reponse.content)
        fiche = self.client.get(f"/api/signalements/{reponse.json()['id']}/").json()
        self.assertIn('Kankan', str(fiche))

    def test_repere_loin_de_la_commune_choisie(self):
        # Quartier de Kankan, repère à Conakry
        reponse = self.client.post(
            '/api/signalements/', self.donnees_soumission(quartier=self.quartier('Kankan').pk)
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('km de Kankan', reponse.json()['erreur'])
        self.assertIn('la plus proche est', reponse.json()['erreur'])

    def test_la_base_refuse_un_point_hors_de_guinee(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.creer_signalement(latitude='48.850000', longitude='2.350000')

    # --- Listes, carte, accueil ---

    def test_filtre_par_region(self):
        self.creer_signalement()
        kankan = self.creer_signalement(quartier=self.quartier('Siguiri'), latitude='11.42', longitude='-9.17')
        region = Region.objects.get(nom='Kankan')
        resultats = self.client.get(f'/api/signalements/?region={region.pk}').json()['resultats']
        self.assertEqual([r['id'] for r in resultats], [kankan.pk])
        self.assertEqual((resultats[0]['region']['nom'], resultats[0]['commune']['nom']), ('Kankan', 'Siguiri'))
        # Sans zone demandée, la carte montre tout le pays
        self.assertEqual(self.client.get('/api/signalements/carte/').json()['total'], 2)

    def test_accueil_compte_chaque_region(self):
        self.creer_signalement(quartier=self.quartier('Labé'), **LABE)
        self.creer_signalement(quartier=self.quartier('Mali'), statut='resolu', latitude='12.07', longitude='-12.29')
        self.creer_signalement(quartier=self.quartier('Labé'), statut='rejete', **LABE)
        regions = {r['nom']: r for r in self.client.get('/api/accueil/').json()['par_region']}
        self.assertEqual(len(regions), 8)
        self.assertEqual((regions['Labé']['nb'], regions['Labé']['ouverts']), (2, 1))
        self.assertEqual(regions['Boké']['nb'], 0)

    def test_accueil_en_direct_de_chaque_region(self):
        for i in range(3):
            self.creer_signalement(titre=f'Conakry {i}')
        self.creer_signalement(quartier=self.quartier('Labé'), titre='Labé', **LABE)
        self.creer_signalement(quartier=self.quartier('Labé'), titre='Labé rejeté', statut='rejete', **LABE)
        flux = self.client.get('/api/accueil/').json()['en_direct']
        # Deux par région au plus, le dernier de chaque région d'abord
        self.assertEqual([s['titre'] for s in flux], ['Labé', 'Conakry 2', 'Conakry 1'])
        self.assertEqual([s['region']['nom'] for s in flux], ['Labé', 'Conakry', 'Conakry'])

    # --- Transparence, classement, gestion ---

    def test_transparence_d_une_region(self):
        self.creer_signalement()
        self.creer_signalement(quartier=self.quartier('Labé'), **LABE)
        region = Region.objects.get(nom='Labé')
        donnees = self.client.get(f'/api/transparence/?region={region.pk}').json()
        self.assertEqual((donnees['region']['nom'], donnees['global']['total']), ('Labé', 1))
        self.assertEqual({c['nom'] for c in donnees['communes']}, {'Labé', 'Koubia', 'Lélouma', 'Mali', 'Tougué'})
        # Les régions se comparent toujours toutes les huit
        self.assertEqual(sum(r['total'] for r in donnees['regions']), 2)

    def test_classement_d_une_region(self):
        self.client.force_login(self.administrateur())
        for nom, champs in (('conakry1', {}), ('labe1', {'quartier': self.quartier('Labé'), **LABE})):
            s = self.creer_signalement(utilisateur=self.citoyen(nom), statut='en_cours', **champs)
            reponse = self.client.post(
                f'/api/gestion/signalements/{s.pk}/statut/',
                {'statut': 'resolu', 'note': 'Travaux terminés', 'photos': image_jpeg()},
            )
            self.assertEqual(reponse.status_code, 200, reponse.content)
        region = Region.objects.get(nom='Labé')
        noms = [
            l['utilisateur']['username']
            for l in self.client.get(f'/api/classement/?region={region.pk}').json()['classement']
        ]
        self.assertEqual(noms, ['labe1'])

    def test_tableau_de_bord_et_statistiques_par_region(self):
        self.creer_signalement(quartier=self.quartier('Labé'), **LABE)
        self.client.force_login(self.administrateur())
        for url in ('/api/gestion/tableau-de-bord/', '/api/gestion/statistiques/'):
            donnees = self.client.get(url).json()
            regions = {r['nom']: r['nb'] for r in donnees['par_region']}
            self.assertEqual((len(regions), regions['Labé'], regions['Conakry']), (8, 1, 0), url)

    def test_palmares_des_quartiers_d_une_region(self):
        self.creer_signalement()
        self.creer_signalement(quartier=self.quartier('Labé'), **LABE)
        labe = Region.objects.get(nom='Labé')
        url = '/api/transparence/quartiers/'
        self.assertEqual(len(self.client.get(url).json()['mobilises']), 2)
        corps = self.client.get(url, {'region': labe.pk}).json()
        self.assertEqual([q['commune'] for q in corps['mobilises']], ['Labé'])

    # --- Agents de la région ---

    def test_agents_prevenus_dans_leur_region(self):
        """L'administrateur du service, les agents de la région, et ceux sans quartier renseigné."""
        chef = self.admin_service()
        for nom, commune in (('a_kankan', 'Siguiri'), ('a_labe', 'Labé'), ('sans_quartier', None)):
            self.agent(nom, quartier=self.quartier(commune) if commune else None)
        region = Region.objects.get(nom='Kankan')
        noms = {u.username for u in agents_du_service(chef.service_id, region.pk)}
        self.assertEqual(noms, {'agent', 'a_kankan', 'sans_quartier'})
        self.assertEqual(len(agents_du_service(chef.service_id)), 4)

        self.client.post('/api/signalements/', self.donnees_soumission(quartier=self.quartier('Kankan').pk, **KANKAN))
        prevenus = set(Notification.objects.filter(type=Notification.NOUVEAU).values_list('destinataire__username', flat=True))
        self.assertEqual(prevenus, {'agent', 'a_kankan', 'sans_quartier'})

    def test_agents_de_la_region_en_tete_pour_confier(self):
        self.agent('a_labe', quartier=self.quartier('Labé'))
        charge = self.agent('z_kankan', quartier=self.quartier('Kankan'))
        self.creer_signalement(quartier=self.quartier('Kankan'), pris_en_charge_par=charge, **KANKAN)
        s = self.creer_signalement(quartier=self.quartier('Siguiri'), latitude='11.42', longitude='-9.17')
        self.client.force_login(self.admin_service())
        membres = self.client.get(f'/api/gestion/signalements/{s.pk}/').json()['membres']
        # Même avec plus de dossiers, l'agent de la région passe devant
        self.assertEqual(
            [(m['username'], m['region'], m['meme_region']) for m in membres],
            [('z_kankan', 'Kankan', True), ('a_labe', 'Labé', False)],
        )

    # --- Points ---

    def badge_communes(self, utilisateur):
        return next(b for b in catalogue_badges(utilisateur) if b['code'] == 'toutes_communes')

    def test_badge_toutes_les_communes_d_une_region(self):
        citoyen = self.citoyen()
        self.assertEqual((self.badge_communes(citoyen)['valeur'], self.badge_communes(citoyen)['seuil']), (0, 5))
        # Une commune de Conakry, puis deux des trois communes de Mamou
        self.creer_signalement(utilisateur=citoyen, statut='resolu')
        for nom in ('Mamou', 'Pita'):
            commune = Commune.objects.get(nom=nom)
            self.creer_signalement(
                utilisateur=citoyen, statut='resolu', quartier=self.quartier(nom),
                latitude=commune.latitude, longitude=commune.longitude,
            )
        badge = self.badge_communes(citoyen)
        self.assertEqual((badge['valeur'], badge['seuil']), (2, 3))

    def test_quartier_peu_couvert_se_compare_a_sa_region(self):
        for _ in range(4):
            self.creer_signalement()
        maintenant = timezone.now() + timedelta(seconds=1)
        # Aucun signalement dans la région de Labé : rien à comparer
        self.assertFalse(quartier_peu_couvert(self.quartier('Labé').pk, maintenant))
        Signalement.objects.all().delete()
        self.creer_signalement(quartier=self.quartier('Labé'), **LABE)
        self.assertFalse(quartier_peu_couvert(self.quartier('Labé').pk, timezone.now() + timedelta(seconds=1)))
        self.assertTrue(quartier_peu_couvert(self.quartier('Labé', 1).pk, timezone.now() + timedelta(seconds=1)))
