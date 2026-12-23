# ==========================================
# TESTS DU LOT 6 : RÔLES DES SERVICES ET FILE DE TRAITEMENT
# - Agent de terrain : prend un dossier (« Je m'en occupe »), le passe en
#   cours ou résolu, indique qu'il est sur place ; rien d'autre (Q18).
# - Administrateur de service : confie les dossiers, gère son équipe
#   (identifiant prenom.nom, mot de passe provisoire), tranche les
#   contestations (Q4), seul à voir statistiques, délais, rapports.
# - « Je suis sur place » à moins de 200 m (Q19), auteur prévenu.
# - Signaleurs vérifiés en tête de file (lot 2, point 14).
# ==========================================

import re
from datetime import timedelta

from django.utils import timezone

from interactions.models import Vote
from moderation.models import ActionModeration
from notifications.models import Notification
from points.services import NIVEAUX_VERIFIES
from signalements.models import Signalement
from utilisateurs.models import Utilisateur

from .base import MOT_DE_PASSE, ApiTestCase, image_jpeg

# Le signalement de test est à (9.55, -13.65) : 0,0009° de latitude ≈ 100 m
PRES = {'latitude': 9.5509, 'longitude': -13.65}
LOIN = {'latitude': 9.5545, 'longitude': -13.65}


class BaseEquipe(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.chef = self.admin_service('chef_voirie')
        self.service = self.chef.service
        self.agent1 = self.agent('aminata', first_name='Aminata', last_name='Bah', telephone='622000001')
        self.agent2 = self.agent('moussa', first_name='Moussa', last_name='Sylla', telephone='622000002')
        self.signalement = self.creer_signalement(utilisateur=self.auteur)

    def url(self, fin='', signalement=None):
        return f'/api/gestion/signalements/{(signalement or self.signalement).pk}/{fin}'

    def prendre(self, qui, membre='moi', signalement=None):
        self.client.force_login(qui)
        return self.post_json(self.url('prise-en-charge/', signalement), {'membre': membre})

    def statut(self, qui, code, signalement=None, **autres):
        self.client.force_login(qui)
        corps = {'statut': code, 'note': autres.pop('note', 'Équipe envoyée'), **autres}
        return self.client.post(self.url('statut/', signalement), corps)

    def recharger(self):
        self.signalement.refresh_from_db()
        return self.signalement


class DroitsAgentTests(BaseEquipe):

    def test_je_m_en_occupe_puis_rendre_le_dossier(self):
        reponse = self.prendre(self.agent1)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        fiche = reponse.json()
        self.assertEqual(fiche['prise_en_charge']['id'], self.agent1.pk)
        self.assertEqual(fiche['prise_en_charge']['nom'], 'Aminata Bah')
        self.assertTrue(fiche['peut_liberer'])
        self.assertFalse(fiche['peut_prendre'])
        self.assertFalse(fiche['peut_administrer'])
        self.assertEqual(self.recharger().pris_en_charge_par, self.agent1)
        self.assertTrue(ActionModeration.objects.filter(
            signalement=self.signalement, type_action='prise_en_charge', admin=self.agent1,
        ).exists())

        reponse = self.prendre(self.agent1, None)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertIsNone(self.recharger().pris_en_charge_par)

    def test_un_agent_ne_touche_pas_au_dossier_d_un_collegue(self):
        self.prendre(self.agent1)
        # Ni le prendre, ni le traiter, ni le libérer
        reponse = self.prendre(self.agent2)
        self.assertEqual(reponse.status_code, 403)
        self.assertIn('Aminata Bah', reponse.json()['erreur'])
        reponse = self.statut(self.agent2, 'en_cours')
        self.assertEqual(reponse.status_code, 403)
        self.assertIn('pris en charge par Aminata Bah', reponse.json()['erreur'])
        self.assertEqual(self.prendre(self.agent2, None).status_code, 403)
        # La fiche reste lisible, en lecture seule
        fiche = self.client.get(self.url()).json()
        self.assertFalse(fiche['peut_agir'])
        self.assertIsNone(fiche['actions'])
        self.assertFalse(fiche['peut_prendre'])

    def test_traiter_un_dossier_libre_le_prend_automatiquement(self):
        reponse = self.statut(self.agent1, 'en_cours')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        signalement = self.recharger()
        self.assertEqual(signalement.statut.code, 'en_cours')
        self.assertEqual(signalement.pris_en_charge_par, self.agent1)

        reponse = self.statut(self.agent1, 'resolu', note='Trou rebouché', photos=image_jpeg())
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(self.recharger().statut.code, 'resolu')

    def test_un_agent_ne_remet_pas_en_attente_ni_ne_rejette(self):
        self.statut(self.agent1, 'en_cours')
        fiche = self.client.get(self.url()).json()
        self.assertEqual([s['code'] for s in fiche['actions']['statuts_proposes']], ['resolu'])
        self.assertFalse(fiche['actions']['rejet_possible'])
        self.assertFalse(fiche['actions']['administrer'])

        # Annuler un rejet (remettre en attente) : administrateur du service seulement
        rejete = self.creer_signalement(statut='rejete')
        reponse = self.statut(self.agent1, 'en_attente', signalement=rejete, note='Rejet annulé')
        self.assertEqual(reponse.status_code, 403)
        self.assertIn('en attente', reponse.json()['erreur'])
        for url, corps in (
            ('moderation/', {'action': 'rejet', 'motif': 'Hors périmètre'}),
            ('moderation/', {'action': 'suppression', 'motif': 'Doublon'}),
            ('priorite/', {'priorite': 'eleve', 'urgence': True}),
            ('exemplaire/', {'exemplaire': True}),
            ('reponses/', {'texte': 'Merci pour ce signalement.'}),
        ):
            with self.subTest(url=url, corps=corps):
                self.assertEqual(self.post_json(self.url(url), corps).status_code, 403)
        self.assertEqual(self.client.get(self.url('dossier/')).status_code, 403)
        self.assertEqual(self.recharger().statut.code, 'en_cours')

    def test_un_agent_ne_confie_pas_un_dossier_a_un_autre(self):
        reponse = self.prendre(self.agent1, self.agent2.pk)
        self.assertEqual(reponse.status_code, 403)
        self.assertIsNone(self.recharger().pris_en_charge_par)

    def test_un_agent_ne_rouvre_que_ce_qu_il_a_resolu(self):
        self.statut(self.agent2, 'en_cours')
        self.assertEqual(self.statut(self.agent2, 'resolu', note='Fait', photos=image_jpeg()).status_code, 200)
        reponse = self.statut(self.agent1, 'en_cours', note='Pas fini')
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(self.recharger().statut.code, 'resolu')

    def test_pages_reservees_a_l_administrateur_du_service(self):
        self.client.force_login(self.agent1)
        for url in ('/api/gestion/statistiques/', '/api/gestion/delais/', '/api/gestion/rapports/', '/api/gestion/equipe/'):
            with self.subTest(url=url):
                reponse = self.client.get(url)
                self.assertEqual(reponse.status_code, 403)
                self.assertIn("administrateurs des services", reponse.json()['erreur'])
        reponse = self.post_json('/api/gestion/missions/', {'titre': 'Caniveaux'})
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(self.client.get('/api/gestion/tableau-de-bord/').status_code, 200)
        # Session : rôle et droits connus du site
        session = self.client.get('/api/session/').json()['utilisateur']
        self.assertTrue(session['est_agent'])
        self.assertTrue(session['est_membre_service'])
        self.assertFalse(session['est_responsable'])
        self.assertFalse(session['est_admin_service'])

    def test_un_agent_ne_signale_pas(self):
        self.client.force_login(self.agent1)
        reponse = self.client.post('/api/signalements/', {**self.donnees_soumission(), 'photos': image_jpeg()})
        self.assertEqual(reponse.status_code, 403)


class AttributionTests(BaseEquipe):

    def test_l_administrateur_confie_puis_remet_un_dossier_dans_la_file(self):
        """Lot 6 bis : l'administrateur propose, l'agent accepte ; il ne prend jamais pour lui."""
        reponse = self.prendre(self.chef, self.agent1.pk)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        fiche = reponse.json()
        self.assertTrue(fiche['peut_administrer'])
        # On ne confie qu'à des agents (pas à l'administrateur lui-même) ; lot 7 :
        # classés du moins chargé au plus chargé (Aminata a maintenant un dossier proposé)
        self.assertEqual([m['id'] for m in fiche['membres']], [self.agent2.pk, self.agent1.pk])
        self.assertEqual(fiche['membres'][1]['proposes'], 1)
        self.assertIsNone(self.recharger().pris_en_charge_par)
        self.assertEqual(self.signalement.propose_a, self.agent1)
        recu = Notification.objects.get(destinataire=self.agent1, type=Notification.ATTRIBUTION)
        self.assertIn('Dossier proposé', recu.titre)
        self.assertIn('/gestion/signalements/', recu.lien)
        self.accepter(self.agent1)
        self.assertEqual(self.recharger().pris_en_charge_par, self.agent1)

        # Proposé à un autre : le premier garde le dossier tant que l'autre n'a pas accepté
        self.assertEqual(self.prendre(self.chef, self.agent2.pk).status_code, 200)
        self.assertEqual(self.recharger().pris_en_charge_par, self.agent1)
        self.accepter(self.agent2)
        self.assertEqual(self.recharger().pris_en_charge_par, self.agent2)
        retire = Notification.objects.filter(destinataire=self.agent1, titre__startswith='Dossier retiré')
        self.assertEqual(retire.count(), 1)
        self.assertIn('Moussa Sylla', retire.get().message)

        # Remis dans la file par l'administrateur
        self.assertEqual(self.prendre(self.chef, None).status_code, 200)
        self.assertIsNone(self.recharger().pris_en_charge_par)
        self.assertEqual(
            ActionModeration.objects.filter(signalement=self.signalement, type_action='prise_en_charge').count(), 5
        )

    def accepter(self, agent):
        self.client.force_login(agent)
        reponse = self.post_json(self.url('proposition/'), {'decision': 'accepter'})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        return reponse

    def test_confier_seulement_a_un_membre_actif_du_service(self):
        autre_service = self.agent('agent_eau', self.categorie('Eau potable'))
        inactif = self.agent('parti', is_active=False)
        for membre in (autre_service, inactif, self.auteur):
            with self.subTest(membre=membre.username):
                self.assertEqual(self.prendre(self.chef, membre.pk).status_code, 400)
        self.assertEqual(self.prendre(self.chef, 999999).status_code, 400)
        self.assertIsNone(self.recharger().pris_en_charge_par)

    def test_un_dossier_clos_ne_se_confie_pas(self):
        signalement = self.creer_signalement(statut='resolu', utilisateur=self.auteur)
        reponse = self.prendre(self.chef, self.agent1.pk, signalement)
        self.assertEqual(reponse.status_code, 400)

    def test_un_autre_service_ne_prend_pas_le_dossier(self):
        eau = self.agent('agent_eau', self.categorie('Eau potable'))
        self.assertEqual(self.prendre(eau).status_code, 403)

    def test_transferer_vide_la_prise_en_charge(self):
        self.prendre(self.agent1)
        self.client.force_login(self.chef)
        eau = self.categorie('Eau potable')
        reponse = self.post_json(self.url('transfert/'), {
            'sous_categorie': eau.sous_categories.first().pk, 'motif': 'Fuite de conduite, pas la voirie',
        })
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertIsNone(self.recharger().pris_en_charge_par)

    def test_desactiver_un_agent_remet_ses_dossiers_dans_la_file(self):
        self.prendre(self.agent1)
        clos = self.creer_signalement(statut='resolu', pris_en_charge_par=self.agent1)
        self.client.force_login(self.chef)
        reponse = self.post_json(f'/api/gestion/equipe/{self.agent1.pk}/activation/', {'actif': False})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['dossiers_liberes'], 1)
        self.assertIsNone(self.recharger().pris_en_charge_par)
        clos.refresh_from_db()
        self.assertEqual(clos.pris_en_charge_par, self.agent1)  # l'historique reste
        self.agent1.refresh_from_db()
        self.assertFalse(self.agent1.is_active)

    def test_changer_le_service_d_un_agent_libere_ses_dossiers(self):
        self.prendre(self.agent1)
        self.client.force_login(self.administrateur())
        reponse = self.client.post(f'/api/gestion/utilisateurs/{self.agent1.pk}/', {
            'username': self.agent1.username, 'email': self.agent1.email, 'telephone': '622000001',
            'role': self.agent1.role_id, 'service': self.categorie('Eau potable').pk,
        })
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertIsNone(self.recharger().pris_en_charge_par)


class SurPlaceTests(BaseEquipe):

    def sur_place(self, qui, position=PRES, signalement=None):
        self.client.force_login(qui)
        return self.post_json(self.url('sur-place/', signalement), position)

    def test_trop_loin_refuse(self):
        reponse = self.sur_place(self.agent1, LOIN)
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('moins de 200 m', reponse.json()['erreur'])
        self.assertIsNone(self.recharger().sur_place_le)
        self.assertEqual(self.sur_place(self.agent1, {'latitude': 'abc', 'longitude': 2}).status_code, 400)

    def test_en_attente_passe_en_cours_et_le_dossier_est_pris(self):
        reponse = self.sur_place(self.agent1)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertRegex(reponse.json()['message'], r'à \d+ m du signalement')
        signalement = self.recharger()
        self.assertEqual(signalement.statut.code, 'en_cours')
        self.assertEqual(signalement.pris_en_charge_par, self.agent1)
        self.assertIsNotNone(signalement.sur_place_le)
        self.assertEqual(signalement.historiques.order_by('-date_changement').first().commentaire_admin, 'Une équipe du service est sur place.')
        self.assertTrue(ActionModeration.objects.filter(signalement=signalement, type_action='sur_place').exists())
        # L'administrateur du service le sait ; l'auteur suit le passage en cours
        self.assertTrue(Notification.objects.filter(destinataire=self.chef, type=Notification.SUR_PLACE).exists())
        self.assertTrue(Notification.objects.filter(destinataire=self.auteur, signalement=signalement).exists())
        # La page publique le montre
        self.client.logout()
        self.assertTrue(self.client.get(f'/api/signalements/{signalement.pk}/').json()['sur_place_le'])

    def test_l_auteur_est_prevenu_au_plus_une_fois_par_demi_journee(self):
        self.statut(self.agent1, 'en_cours')
        self.assertEqual(self.sur_place(self.agent1).status_code, 200)
        self.assertEqual(self.sur_place(self.agent1).status_code, 200)
        prevenu = Notification.objects.filter(destinataire=self.auteur, type=Notification.SUR_PLACE)
        self.assertEqual(prevenu.count(), 1)
        # 13 heures plus tard, il l'est de nouveau
        Signalement.objects.filter(pk=self.signalement.pk).update(sur_place_le=timezone.now() - timedelta(hours=13))
        self.assertEqual(self.sur_place(self.agent1).status_code, 200)
        self.assertEqual(prevenu.count(), 2)

    def test_pas_sur_le_dossier_d_un_collegue(self):
        self.prendre(self.agent1)
        self.assertEqual(self.sur_place(self.agent2).status_code, 403)

    def test_pas_sur_un_dossier_clos(self):
        signalement = self.creer_signalement(statut='resolu')
        self.assertEqual(self.sur_place(self.agent1, signalement=signalement).status_code, 400)


class ContestationTests(BaseEquipe):
    """Q4 : l'administrateur du service tranche ; s'il a résolu lui-même, l'administrateur général."""

    def setUp(self):
        super().setUp()
        self.voisin = self.citoyen('voisin')
        Vote.objects.create(utilisateur=self.voisin, signalement=self.signalement)

    def resoudre_puis_contester(self, qui):
        self.statut(qui, 'en_cours')
        reponse = self.statut(qui, 'resolu', note='Travaux terminés', photos=image_jpeg())
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.client.force_login(self.voisin)
        reponse = self.client.post(
            f'/api/signalements/{self.signalement.pk}/verification/',
            {'reponse': 'non', 'photo': image_jpeg(800, 600), 'commentaire': 'Toujours là',
             'motif': 'rien_fait', **PRES},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertTrue(self.recharger().conteste)

    def trancher(self, qui):
        self.client.force_login(qui)
        return self.post_json(self.url('contestation/'), {'decision': 'confirmer', 'motif': 'La photo le montre'})

    def test_resolu_par_un_agent_l_administrateur_du_service_tranche(self):
        self.resoudre_puis_contester(self.agent1)
        # L'agent est prévenu, comme l'administrateur du service
        for qui in (self.agent1, self.chef):
            self.assertTrue(Notification.objects.filter(destinataire=qui, type='contestation').exists())
        self.client.force_login(self.agent1)
        self.assertFalse(self.client.get(self.url()).json()['peut_trancher'])
        self.assertEqual(self.trancher(self.agent1).status_code, 403)
        self.client.force_login(self.chef)
        self.assertTrue(self.client.get(self.url()).json()['peut_trancher'])
        reponse = self.trancher(self.chef)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(self.recharger().statut.code, 'en_cours')

    def test_resolu_par_l_administrateur_du_service_l_administrateur_general_tranche(self):
        # Lot 7 : l'administrateur du service ne clôt lui-même que sans agent actif
        Utilisateur.objects.filter(pk__in=[self.agent1.pk, self.agent2.pk]).update(is_active=False)
        self.resoudre_puis_contester(self.chef)
        self.client.force_login(self.chef)
        self.assertFalse(self.client.get(self.url()).json()['peut_trancher'])
        self.assertEqual(self.trancher(self.chef).status_code, 403)
        reponse = self.trancher(self.administrateur())
        self.assertEqual(reponse.status_code, 200, reponse.content)


class FileDeTraitementTests(BaseEquipe):

    def test_signaleurs_verifies_en_tete_apres_les_urgences(self):
        gardien = self.citoyen('gardien')
        Utilisateur.objects.filter(pk=gardien.pk).update(niveau=NIVEAUX_VERIFIES[0])
        verifie = self.creer_signalement(utilisateur=gardien, titre='Signaleur vérifié')
        anonyme = self.creer_signalement(utilisateur=gardien, est_anonyme=True, titre='Anonyme')
        urgence = self.creer_signalement(utilisateur=self.auteur, est_urgence=True, titre='Urgence')

        self.client.force_login(self.agent1)
        resultats = self.client.get('/api/gestion/signalements/').json()['resultats']
        ordre = [s['id'] for s in resultats]
        self.assertEqual(ordre[:2], [urgence.pk, verifie.pk])
        par_id = {s['id']: s for s in resultats}
        self.assertTrue(par_id[verifie.pk]['auteur_verifie'])
        self.assertFalse(par_id[anonyme.pk]['auteur_verifie'])
        self.assertFalse(par_id[self.signalement.pk]['auteur_verifie'])
        self.assertTrue(par_id[verifie.pk]['peut_prendre'])

    def test_filtres_mes_dossiers_libres_et_par_agent(self):
        a_moi = self.creer_signalement(titre='À moi')
        au_collegue = self.creer_signalement(titre='Au collègue')
        self.prendre(self.agent1, signalement=a_moi)
        self.prendre(self.agent2, signalement=au_collegue)
        self.creer_signalement(statut='resolu', titre='Clos et libre')

        self.client.force_login(self.agent1)
        page = self.client.get('/api/gestion/signalements/', {'dossier': 'miens'}).json()
        self.assertEqual([s['id'] for s in page['resultats']], [a_moi.pk])
        self.assertEqual(page['compteurs']['miens'], 1)
        self.assertEqual(page['compteurs']['libres'], 1)
        self.assertEqual(page['membres'], [])
        libres = self.client.get('/api/gestion/signalements/', {'dossier': 'libres'}).json()['resultats']
        self.assertEqual([s['id'] for s in libres], [self.signalement.pk])
        ligne = libres[0]
        self.assertIsNone(ligne['prise_en_charge'])
        # Le dossier du collègue : visible, sans actions
        tous = {s['id']: s for s in self.client.get('/api/gestion/signalements/').json()['resultats']}
        self.assertEqual(tous[au_collegue.pk]['prise_en_charge']['nom'], 'Moussa Sylla')
        self.assertIsNone(tous[au_collegue.pk]['actions'])
        self.assertFalse(tous[au_collegue.pk]['peut_prendre'])

        # L'administrateur du service filtre par agent et voit son équipe
        self.client.force_login(self.chef)
        page = self.client.get('/api/gestion/signalements/', {'dossier': self.agent2.pk}).json()
        self.assertEqual([s['id'] for s in page['resultats']], [au_collegue.pk])
        self.assertEqual({m['id'] for m in page['membres']}, {self.chef.pk, self.agent1.pk, self.agent2.pk})

    def test_tableau_de_bord_mes_dossiers_et_equipe(self):
        self.prendre(self.agent1)
        self.client.force_login(self.agent1)
        tableau = self.client.get('/api/gestion/tableau-de-bord/').json()
        self.assertEqual(tableau['mes_dossiers']['ouverts'], 1)
        self.assertEqual([s['id'] for s in tableau['mes_dossiers']['liste']], [self.signalement.pk])
        self.assertNotIn('equipe', tableau)

        self.client.force_login(self.chef)
        equipe = {m['id']: m for m in self.client.get('/api/gestion/tableau-de-bord/').json()['equipe']}
        self.assertEqual(equipe[self.agent1.pk]['dossiers_ouverts'], 1)
        self.assertEqual(equipe[self.agent2.pk]['dossiers_ouverts'], 0)

    def test_coordonnees_de_l_auteur_pour_celui_qui_a_le_dossier(self):
        self.client.force_login(self.agent2)
        self.assertIsNone(self.client.get(self.url()).json()['contact'])
        self.prendre(self.agent1)
        self.assertEqual(self.client.get(self.url()).json()['contact']['username'], 'auteur')
        self.client.force_login(self.chef)
        self.assertEqual(self.client.get(self.url()).json()['contact']['username'], 'auteur')


class EquipeTests(BaseEquipe):

    def creer(self, qui=None, **champs):
        self.client.force_login(qui or self.chef)
        corps = {'first_name': 'Aïssatou', 'last_name': 'Camara', 'telephone': '622 11 22 33', **champs}
        return self.client.post('/api/gestion/equipe/', corps)

    def test_l_administrateur_du_service_cree_un_agent(self):
        reponse = self.creer(email='', photo_profil=image_jpeg(600, 600))
        self.assertEqual(reponse.status_code, 201, reponse.content)
        corps = reponse.json()
        self.assertEqual(corps['identifiant'], 'aissatou.camara')
        self.assertRegex(corps['mot_de_passe'], r'^[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}$')
        agent = Utilisateur.objects.get(username='aissatou.camara')
        self.assertTrue(agent.est_agent)
        self.assertEqual(agent.service, self.service)
        self.assertTrue(agent.mot_de_passe_provisoire)
        self.assertTrue(agent.email_verifie)
        self.assertTrue(agent.check_password(corps['mot_de_passe']))
        self.assertEqual(corps['membre']['nom'], 'Aïssatou Camara')
        self.assertTrue(corps['membre']['photo'])

        # Même nom : un chiffre est ajouté
        self.assertEqual(self.creer().json()['identifiant'], 'aissatou.camara2')

        # L'équipe liste les agents et leur charge
        equipe = self.client.get('/api/gestion/equipe/').json()
        self.assertEqual(equipe['service']['id'], self.service.pk)
        self.assertFalse(equipe['peut_choisir_service'])
        self.assertIn(agent.pk, [m['id'] for m in equipe['membres']])

    def test_champs_obligatoires(self):
        reponse = self.creer(first_name=' ', telephone='')
        self.assertEqual(reponse.status_code, 400)
        champs = reponse.json()['champs']
        self.assertIn('first_name', champs)
        self.assertIn('telephone', champs)

    def test_un_service_ne_cree_que_chez_lui(self):
        """Le service choisi dans la requête est ignoré : c'est celui de l'administrateur."""
        reponse = self.creer(service=self.categorie('Eau potable').pk)
        self.assertEqual(reponse.status_code, 201)
        self.assertEqual(Utilisateur.objects.get(username='aissatou.camara').service, self.service)

    def test_l_administrateur_general_choisit_le_service(self):
        admin = self.administrateur()
        self.client.force_login(admin)
        self.assertEqual(self.client.get('/api/gestion/equipe/').status_code, 400)
        eau = self.categorie('Eau potable')
        equipe = self.client.get('/api/gestion/equipe/', {'service': eau.pk}).json()
        self.assertTrue(equipe['peut_choisir_service'])
        reponse = self.creer(admin, service=eau.pk)
        self.assertEqual(reponse.status_code, 201, reponse.content)
        self.assertEqual(Utilisateur.objects.get(username='aissatou.camara').service, eau)

    def test_gerer_seulement_les_agents_de_son_service(self):
        eau = self.agent('agent_eau', self.categorie('Eau potable'))
        collegue = self.admin_service('second_chef')
        self.client.force_login(self.chef)
        for cible in (eau, collegue):
            with self.subTest(cible=cible.username):
                self.assertEqual(self.client.get(f'/api/gestion/equipe/{cible.pk}/').status_code, 403)
                self.assertEqual(
                    self.post_json(f'/api/gestion/equipe/{cible.pk}/activation/', {'actif': False}).status_code, 403
                )
        self.assertEqual(self.client.get(f'/api/gestion/equipe/{self.auteur.pk}/').status_code, 404)

    def test_modifier_un_agent(self):
        self.client.force_login(self.chef)
        reponse = self.client.post(f'/api/gestion/equipe/{self.agent1.pk}/', {
            'first_name': 'Aminata', 'last_name': 'Bah Diallo', 'telephone': '622000009', 'email': 'aminata@exemple.test',
        })
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['nom'], 'Aminata Bah Diallo')
        self.agent1.refresh_from_db()
        self.assertEqual(self.agent1.telephone, '622000009')
        self.assertEqual(self.agent1.username, 'aminata')  # l'identifiant ne change pas

    def test_premiere_connexion_avec_le_mot_de_passe_provisoire(self):
        acces = self.creer().json()
        self.client.logout()
        reponse = self.post_json('/api/compte/connexion/', {'username': acces['identifiant'], 'password': acces['mot_de_passe']})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertTrue(reponse.json()['utilisateur']['mot_de_passe_provisoire'])
        # Tout est fermé tant que le mot de passe n'est pas changé
        for url in ('/api/gestion/tableau-de-bord/', '/api/gestion/signalements/', '/api/compte/profil/'):
            with self.subTest(url=url):
                reponse = self.client.get(url)
                self.assertEqual(reponse.status_code, 403)
                self.assertEqual(reponse.json()['code'], 'mot_de_passe_provisoire')
        self.assertTrue(self.client.get('/api/session/').json()['utilisateur']['mot_de_passe_provisoire'])
        # Pas le même que l'ancien
        reponse = self.post_json('/api/compte/mot-de-passe/', {
            'old_password': acces['mot_de_passe'], 'new_password1': acces['mot_de_passe'], 'new_password2': acces['mot_de_passe'],
        })
        self.assertEqual(reponse.status_code, 400)
        reponse = self.post_json('/api/compte/mot-de-passe/', {
            'old_password': acces['mot_de_passe'], 'new_password1': MOT_DE_PASSE, 'new_password2': MOT_DE_PASSE,
        })
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertFalse(reponse.json()['utilisateur']['mot_de_passe_provisoire'])
        self.assertEqual(self.client.get('/api/gestion/tableau-de-bord/').status_code, 200)

    def test_nouveau_mot_de_passe_provisoire(self):
        self.client.force_login(self.chef)
        reponse = self.post_json(f'/api/gestion/equipe/{self.agent1.pk}/mot-de-passe/')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        nouveau = reponse.json()['mot_de_passe']
        self.agent1.refresh_from_db()
        self.assertTrue(self.agent1.mot_de_passe_provisoire)
        self.assertFalse(self.agent1.check_password(MOT_DE_PASSE))
        self.assertTrue(self.agent1.check_password(nouveau))
        self.assertTrue(re.fullmatch(r'[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}', nouveau))
        # Pas pour soi-même, ni pour un compte désactivé
        self.assertEqual(self.post_json(f'/api/gestion/equipe/{self.chef.pk}/mot-de-passe/').status_code, 403)
        self.post_json(f'/api/gestion/equipe/{self.agent2.pk}/activation/', {'actif': False})
        self.assertEqual(self.post_json(f'/api/gestion/equipe/{self.agent2.pk}/mot-de-passe/').status_code, 400)

    def test_l_administrateur_general_cree_un_administrateur_de_service_provisoire(self):
        from utilisateurs.models import Role, ROLE_ADMIN_SERVICE

        self.client.force_login(self.administrateur())
        reponse = self.post_json('/api/gestion/utilisateurs/', {
            'username': 'chef.eau', 'email': 'chef.eau@exemple.test', 'telephone': '',
            'role': Role.objects.get(nom=ROLE_ADMIN_SERVICE).pk, 'service': self.categorie('Eau potable').pk,
            'password1': 'Provisoire-Eau-2026', 'password2': 'Provisoire-Eau-2026',
        })
        self.assertEqual(reponse.status_code, 201, reponse.content)
        chef = Utilisateur.objects.get(username='chef.eau')
        self.assertTrue(chef.est_admin_service)
        self.assertTrue(chef.mot_de_passe_provisoire)
        # Un administrateur de service sans service est refusé
        reponse = self.post_json('/api/gestion/utilisateurs/', {
            'username': 'chef.sans', 'email': 'chef.sans@exemple.test', 'telephone': '',
            'role': Role.objects.get(nom=ROLE_ADMIN_SERVICE).pk, 'service': '',
            'password1': 'Provisoire-Eau-2026', 'password2': 'Provisoire-Eau-2026',
        })
        self.assertEqual(reponse.status_code, 400)
