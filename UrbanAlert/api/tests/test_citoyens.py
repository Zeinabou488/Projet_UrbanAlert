# ==========================================
# TESTS DU LOT 7 : CITOYENS
# - suivre n'importe quel signalement public (et les nouvelles qui suivent) ;
# - alertes de quartier (5 quartiers au plus) ;
# - recherche rapide (numéro, mots, quartiers) ;
# - profil public (sans les signalements anonymes, masquable) ;
# - « près de moi » (100 m, 500 m, 1 km), quartier, « en attente ou en cours » ;
# - charge des agents dans « Confier à… ».
# ==========================================

import tempfile
from pathlib import Path

from django.test import override_settings

from interactions.models import AlerteQuartier, Suivi, Vote
from localisation.models import Quartier
from notifications.models import Notification
from signalements.models import PhotoSignalement, SousCategorie

from .base import image_jpeg
from .test_equipe import BaseEquipe


class SuivreTests(BaseEquipe):

    def suivre(self, qui, methode='post', signalement=None):
        self.client.force_login(qui)
        url = f'/api/signalements/{(signalement or self.signalement).pk}/suivi/'
        return getattr(self.client, methode)(url)

    def test_un_habitant_suit_puis_ne_suit_plus(self):
        voisin = self.citoyen('voisin')
        self.client.force_login(voisin)
        fiche = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()
        self.assertEqual(fiche['suivi'], {'suit': False, 'automatique': None})

        reponse = self.suivre(voisin)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertTrue(reponse.json()['suivi']['suit'])
        self.assertTrue(Suivi.objects.filter(utilisateur=voisin, signalement=self.signalement).exists())
        # Deux fois : pas de doublon
        self.assertEqual(self.suivre(voisin).status_code, 200)
        self.assertEqual(Suivi.objects.count(), 1)

        liste = self.client.get('/api/compte/suivis/').json()
        self.assertEqual([s['id'] for s in liste['resultats']], [self.signalement.pk])

        reponse = self.suivre(voisin, 'delete')
        self.assertFalse(reponse.json()['suivi']['suit'])
        self.assertFalse(Suivi.objects.exists())

    def test_l_auteur_et_les_soutiens_suivent_d_office(self):
        self.client.force_login(self.auteur)
        fiche = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()
        self.assertEqual(fiche['suivi'], {'suit': True, 'automatique': 'auteur'})
        reponse = self.suivre(self.auteur)
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(reponse.json()['code'], 'deja_suivi')

        voisin = self.citoyen('voisin')
        Vote.objects.create(utilisateur=voisin, signalement=self.signalement)
        self.client.force_login(voisin)
        fiche = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()
        self.assertEqual(fiche['suivi']['automatique'], 'soutien')

    def test_les_comptes_des_services_ne_suivent_pas(self):
        for compte in (self.agent1, self.chef, self.administrateur()):
            reponse = self.suivre(compte)
            self.assertEqual(reponse.status_code, 403, compte.username)
            self.assertEqual(reponse.json()['code'], 'citoyens')
            self.assertIsNone(self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['suivi'])
        self.client.logout()
        self.assertIsNone(self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['suivi'])

    def test_pas_de_suivi_d_un_signalement_rejete(self):
        rejete = self.creer_signalement(statut='rejete', utilisateur=self.auteur)
        self.assertEqual(self.suivre(self.citoyen('voisin'), signalement=rejete).status_code, 404)

    def test_le_suiveur_recoit_les_nouvelles(self):
        voisin = self.citoyen('voisin')
        self.suivre(voisin)
        self.assertEqual(self.statut(self.agent1, 'en_cours').status_code, 200)
        self.assertTrue(Notification.objects.filter(
            destinataire=voisin, signalement=self.signalement, type=Notification.STATUT,
        ).exists())

    def test_un_doublon_fait_suivre_l_original(self):
        voisin = self.citoyen('voisin')
        doublon = self.creer_signalement(utilisateur=self.citoyen('autre'))
        self.suivre(voisin, signalement=doublon)
        self.client.force_login(self.chef)
        reponse = self.post_json(self.url('doublon/', doublon), {'original': self.signalement.pk})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertTrue(Suivi.objects.filter(utilisateur=voisin, signalement=self.signalement).exists())
        # Un simple suiveur ne devient pas un soutien de l'original
        self.assertFalse(Vote.objects.filter(utilisateur=voisin, signalement=self.signalement).exists())
        self.assertTrue(Notification.objects.filter(
            destinataire=voisin, type=Notification.DOUBLON, signalement=self.signalement,
        ).exists())


class AlertesQuartierTests(BaseEquipe):

    def test_ajouter_lister_retirer(self):
        voisin = self.citoyen('voisin')
        self.client.force_login(voisin)
        quartier = Quartier.objects.first()
        reponse = self.post_json('/api/compte/alertes/', {'quartier': quartier.pk})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual([a['quartier']['id'] for a in reponse.json()['alertes']], [quartier.pk])
        # Deux fois le même quartier : une seule alerte
        self.post_json('/api/compte/alertes/', {'quartier': quartier.pk})
        self.assertEqual(AlerteQuartier.objects.count(), 1)

        reponse = self.client.delete(f'/api/compte/alertes/{quartier.pk}/')
        self.assertEqual(reponse.json()['alertes'], [])

    def test_cinq_quartiers_au_maximum(self):
        voisin = self.citoyen('voisin')
        self.client.force_login(voisin)
        for q in Quartier.objects.all()[:5]:
            self.assertEqual(self.post_json('/api/compte/alertes/', {'quartier': q.pk}).status_code, 200)
        sixieme = Quartier.objects.all()[5]
        reponse = self.post_json('/api/compte/alertes/', {'quartier': sixieme.pk})
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(reponse.json()['code'], 'maximum')
        self.assertEqual(self.post_json('/api/compte/alertes/', {}).status_code, 400)

    def test_reserve_aux_habitants(self):
        self.client.force_login(self.agent1)
        reponse = self.post_json('/api/compte/alertes/', {'quartier': Quartier.objects.first().pk})
        self.assertEqual(reponse.status_code, 403)

    def test_un_nouveau_signalement_previent_le_quartier(self):
        abonne, autre = self.citoyen('abonne'), self.citoyen('ailleurs')
        quartier = Quartier.objects.first()
        AlerteQuartier.objects.create(utilisateur=abonne, quartier=quartier)
        AlerteQuartier.objects.create(utilisateur=autre, quartier=Quartier.objects.exclude(pk=quartier.pk).first())
        # L'auteur abonné à son propre quartier n'est pas prévenu de son envoi
        AlerteQuartier.objects.create(utilisateur=self.auteur, quartier=quartier)

        self.client.force_login(self.auteur)
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(quartier=quartier.pk, photos=image_jpeg()))
        self.assertEqual(reponse.status_code, 201, reponse.content)
        alertes = Notification.objects.filter(type=Notification.ALERTE)
        self.assertEqual(list(alertes.values_list('destinataire__username', flat=True)), ['abonne'])
        self.assertIn(quartier.nom, alertes.first().titre)

    def test_pas_d_alerte_pour_un_signalement_sensible(self):
        abonne = self.citoyen('abonne')
        quartier = Quartier.objects.first()
        AlerteQuartier.objects.create(utilisateur=abonne, quartier=quartier)
        sensible = SousCategorie.objects.filter(sensible=True).first()
        self.assertIsNotNone(sensible)
        self.client.force_login(self.auteur)
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(
            quartier=quartier.pk, sous_categorie=sensible.pk, photos=image_jpeg(),
        ))
        self.assertEqual(reponse.status_code, 201, reponse.content)
        self.assertFalse(Notification.objects.filter(type=Notification.ALERTE).exists())


class RechercheTests(BaseEquipe):

    def test_par_numero(self):
        reponse = self.client.get('/api/recherche/', {'q': f'n° {self.signalement.pk}'})
        self.assertEqual([s['id'] for s in reponse.json()['signalements']], [self.signalement.pk])
        # Un rejeté n'est pas trouvé par un visiteur
        rejete = self.creer_signalement(statut='rejete')
        self.assertEqual(self.client.get('/api/recherche/', {'q': str(rejete.pk)}).json()['signalements'], [])

    def test_par_mots_et_quartiers(self):
        quartier = self.signalement.quartier
        reponse = self.client.get('/api/recherche/', {'q': 'dégradée'}).json()
        self.assertEqual([s['id'] for s in reponse['signalements']], [self.signalement.pk])
        reponse = self.client.get('/api/recherche/', {'q': quartier.nom[:5]}).json()
        self.assertIn(quartier.pk, [q['id'] for q in reponse['quartiers']])
        ligne = next(q for q in reponse['quartiers'] if q['id'] == quartier.pk)
        self.assertEqual(ligne['ouverts'], 1)
        # Trop court : rien
        self.assertEqual(self.client.get('/api/recherche/', {'q': 'd'}).json(), {'signalements': [], 'quartiers': []})


class ProfilPublicTests(BaseEquipe):

    def test_profil_sans_les_signalements_anonymes(self):
        anonyme = self.creer_signalement(utilisateur=self.auteur, est_anonyme=True, titre='Envoi anonyme')
        self.creer_signalement(utilisateur=self.auteur, statut='resolu', titre='Lampadaire réparé')
        reponse = self.client.get(f'/api/citoyens/{self.auteur.username}/')
        self.assertEqual(reponse.status_code, 200)
        profil = reponse.json()
        self.assertEqual(profil['compteurs'], {'total': 2, 'resolus': 1, 'ouverts': 1})
        self.assertNotIn(anonyme.pk, [s['id'] for s in profil['signalements']])
        self.assertIsNone(profil['fiabilite'])
        self.assertFalse(profil['est_moi'])
        # Le nom mène au profil : dans le détail d'un signalement non anonyme
        fiche = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()
        self.assertTrue(fiche['auteur']['profil'])
        self.assertIsNone(self.client.get(f'/api/signalements/{anonyme.pk}/').json()['auteur'])

    def test_profil_masque_ou_compte_de_service(self):
        self.auteur.profil_public = False
        self.auteur.save(update_fields=['profil_public'])
        self.assertEqual(self.client.get(f'/api/citoyens/{self.auteur.username}/').status_code, 404)
        self.assertFalse(self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['auteur']['profil'])
        self.assertEqual(self.client.get(f'/api/citoyens/{self.agent1.username}/').status_code, 404)
        self.assertEqual(self.client.get('/api/citoyens/inconnu/').status_code, 404)

    def test_masquer_son_profil_depuis_mon_profil(self):
        self.client.force_login(self.auteur)
        reponse = self.client.post('/api/compte/profil/', {
            'username': self.auteur.username, 'email': self.auteur.email, 'telephone': '', 'profil_public': 'false',
        })
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.auteur.refresh_from_db()
        self.assertFalse(self.auteur.profil_public)
        # Sans le champ, la préférence ne change pas
        self.client.post('/api/compte/profil/', {'username': self.auteur.username, 'email': self.auteur.email, 'telephone': ''})
        self.auteur.refresh_from_db()
        self.assertFalse(self.auteur.profil_public)


class FiltresCitoyensTests(BaseEquipe):

    def test_pres_de_moi_trie_par_distance(self):
        # 9.55,-13.65 (le signalement du setUp) ; un autre à ~330 m ; un troisième à ~2 km
        proche = self.creer_signalement(latitude='9.553000', longitude='-13.650000', titre='Proche')
        self.creer_signalement(latitude='9.570000', longitude='-13.650000', titre='Loin')
        reponse = self.client.get('/api/signalements/', {'lat': 9.5531, 'lng': -13.65, 'rayon': 500})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        resultats = reponse.json()['resultats']
        self.assertEqual([s['id'] for s in resultats], [proche.pk, self.signalement.pk])
        self.assertLess(resultats[0]['distance_m'], resultats[1]['distance_m'])
        self.assertEqual(len(self.client.get('/api/signalements/', {'lat': 9.5531, 'lng': -13.65, 'rayon': 100}).json()['resultats']), 1)
        # Rayon sans position, ou rayon inconnu : refusé
        self.assertEqual(self.client.get('/api/signalements/', {'rayon': 500}).status_code, 400)
        self.assertEqual(self.client.get('/api/signalements/', {'lat': 9.55, 'lng': -13.65, 'rayon': 300}).status_code, 400)

    def test_quartier_et_ouverts(self):
        autre_quartier = Quartier.objects.exclude(pk=self.signalement.quartier_id).first()
        ailleurs = self.creer_signalement(quartier=autre_quartier)
        resolu = self.creer_signalement(statut='resolu')
        ids = [s['id'] for s in self.client.get('/api/signalements/', {'quartier': self.signalement.quartier_id}).json()['resultats']]
        self.assertIn(self.signalement.pk, ids)
        self.assertNotIn(ailleurs.pk, ids)
        ids = [s['id'] for s in self.client.get('/api/signalements/', {'statut': 'ouverts'}).json()['resultats']]
        self.assertIn(self.signalement.pk, ids)
        self.assertNotIn(resolu.pk, ids)


class ChargeDesAgentsTests(BaseEquipe):

    def test_le_moins_charge_en_premier(self):
        # Aminata tient deux dossiers ouverts, Moussa aucun
        for _ in range(2):
            s = self.creer_signalement()
            s.pris_en_charge_par = self.agent1
            s.save(update_fields=['pris_en_charge_par'])
        self.client.force_login(self.chef)
        membres = self.client.get(self.url()).json()['membres']
        self.assertEqual([m['id'] for m in membres], [self.agent2.pk, self.agent1.pk])
        self.assertTrue(membres[0]['moins_charge'])
        self.assertFalse(membres[1]['moins_charge'])
        self.assertEqual(membres[1]['dossiers_ouverts'], 2)
        agents = self.client.get('/api/gestion/signalements/').json()['agents']
        self.assertEqual(agents[0]['id'], self.agent2.pk)


PAGE_ANGULAR = """<!doctype html>
<html lang="fr">
<head>
  <title>UrbanAlert — Signalez les problèmes urbains à Conakry</title>
  <meta name="description" content="Signalez un problème dans votre quartier.">
</head>
<body><ua-racine></ua-racine></body>
</html>"""


class ApercuDuLienTests(BaseEquipe):
    """WhatsApp et Facebook lisent le titre, la photo, le quartier et le statut dans la page."""

    def setUp(self):
        super().setUp()
        dossier = Path(tempfile.mkdtemp())
        (dossier / 'index.html').write_text(PAGE_ANGULAR, encoding='utf-8')
        reglage = override_settings(SPA_ROOT=dossier)
        reglage.enable()
        self.addCleanup(reglage.disable)

    def test_apercu_d_un_signalement_public(self):
        self.signalement.titre = 'Route "dégradée" <près du marché>'
        self.signalement.save(update_fields=['titre'])
        PhotoSignalement.objects.create(signalement=self.signalement, fichier=image_jpeg())
        page = self.client.get(f'/signalements/{self.signalement.pk}').content.decode()
        self.assertIn('<meta property="og:title" content="Route &quot;dégradée&quot; &lt;près du marché&gt;">', page)
        self.assertIn(f'content="http://testserver/signalements/{self.signalement.pk}"', page)
        self.assertIn(self.signalement.quartier.nom, page)
        self.assertIn('En attente', page)
        self.assertRegex(page, r'og:image" content="http://testserver/media/[^"]+\.jpg"')
        self.assertIn('<title>Route &quot;dégradée&quot; &lt;près du marché&gt; · UrbanAlert</title>', page)

    def test_pas_d_apercu_pour_un_rejete_ou_une_autre_page(self):
        rejete = self.creer_signalement(statut='rejete')
        for adresse in (f'/signalements/{rejete.pk}', '/signalements/999999', '/carte', '/'):
            page = self.client.get(adresse).content.decode()
            self.assertNotIn('og:title', page, adresse)
            self.assertIn('<title>UrbanAlert — Signalez', page)
