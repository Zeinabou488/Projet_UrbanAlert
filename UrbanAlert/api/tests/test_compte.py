# ==========================================
# TESTS : COMPTE UTILISATEUR (API)
# ==========================================

import re

from django.core import mail

from utilisateurs.models import Utilisateur
from .base import MOT_DE_PASSE, ApiTestCase


class InscriptionEtActivationTests(ApiTestCase):

    def inscrire(self, **champs):
        donnees = {
            'username': 'nouveau',
            'email': 'nouveau@exemple.test',
            'telephone': '620 00 00 00',
            'password1': MOT_DE_PASSE,
            'password2': MOT_DE_PASSE,
        }
        donnees.update(champs)
        return self.client.post('/api/compte/inscription/', donnees)

    def test_inscription_puis_activation_par_le_lien(self):
        self.assertEqual(self.inscrire().status_code, 201)
        utilisateur = Utilisateur.objects.get(username='nouveau')
        self.assertFalse(utilisateur.email_verifie)
        self.assertEqual(utilisateur.telephone, '620000000')

        # Connexion refusée tant que l'email n'est pas confirmé
        reponse = self.post_json('/api/compte/connexion/', {'username': 'nouveau', 'password': MOT_DE_PASSE})
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(reponse.json()['code'], 'email_non_verifie')

        # Le lien pointe vers la page Angular d'activation
        uid, jeton = re.search(
            r'/compte/activation/([^/\s]+)/([^/\s]+)', mail.outbox[0].body
        ).groups()
        reponse = self.post_json('/api/compte/activation/', {'uid': uid, 'jeton': jeton})
        self.assertEqual(reponse.status_code, 200)
        utilisateur.refresh_from_db()
        self.assertTrue(utilisateur.email_verifie)

        # Un lien déjà utilisé ne fonctionne plus
        reponse = self.post_json('/api/compte/activation/', {'uid': uid, 'jeton': jeton})
        self.assertEqual(reponse.json()['code'], 'lien_invalide')

    def test_email_deja_utilise_refuse(self):
        self.citoyen('existant')
        reponse = self.inscrire(email='EXISTANT@exemple.test')
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('email', reponse.json()['champs'])

    def test_telephone_invalide_refuse(self):
        reponse = self.inscrire(telephone='abc')
        self.assertIn('telephone', reponse.json()['champs'])


class ConnexionTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.citoyen('citoyen')

    def connecter(self, mot_de_passe=MOT_DE_PASSE):
        return self.post_json('/api/compte/connexion/', {'username': 'citoyen', 'password': mot_de_passe})

    def test_connexion_renvoie_le_compte(self):
        reponse = self.connecter()
        self.assertEqual(reponse.json()['utilisateur']['username'], 'citoyen')
        self.assertEqual(self.client.get('/api/session/').json()['utilisateur']['role'], 'Citoyen')

    def test_blocage_apres_cinq_echecs(self):
        for _ in range(5):
            self.assertEqual(self.connecter('faux').status_code, 400)
        # Même le bon mot de passe est refusé pendant le blocage
        reponse = self.connecter()
        self.assertEqual(reponse.status_code, 429)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_deconnexion_uniquement_en_post(self):
        self.connecter()
        self.assertEqual(self.client.get('/api/compte/deconnexion/').status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)
        self.post_json('/api/compte/deconnexion/')
        self.assertNotIn('_auth_user_id', self.client.session)


class MotDePasseTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.utilisateur = self.citoyen('citoyen')

    def test_reinitialisation_par_email(self):
        self.post_json('/api/compte/mot-de-passe/oublie/', {'email': 'citoyen@exemple.test'})
        self.assertEqual(len(mail.outbox), 1)
        uid, jeton = re.search(
            r'/compte/mot-de-passe/nouveau/([^/\s]+)/([^/\s]+)', mail.outbox[0].body
        ).groups()

        nouveau = 'Nouveau-Secret-456'
        corps = {'uid': uid, 'jeton': jeton, 'new_password1': nouveau, 'new_password2': nouveau}
        self.assertEqual(self.post_json('/api/compte/mot-de-passe/reinitialiser/', corps).status_code, 200)
        self.utilisateur.refresh_from_db()
        self.assertTrue(self.utilisateur.check_password(nouveau))

        # Le lien ne sert qu'une fois
        reponse = self.post_json('/api/compte/mot-de-passe/reinitialiser/', corps)
        self.assertEqual(reponse.json()['code'], 'lien_invalide')

    def test_adresse_inconnue_meme_reponse(self):
        reponse = self.post_json('/api/compte/mot-de-passe/oublie/', {'email': 'personne@exemple.test'})
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_changement_garde_la_session(self):
        self.client.force_login(self.utilisateur)
        nouveau = 'Encore-Un-Secret-789'
        reponse = self.post_json('/api/compte/mot-de-passe/', {
            'old_password': MOT_DE_PASSE, 'new_password1': nouveau, 'new_password2': nouveau,
        })
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(self.client.get('/api/session/').json()['utilisateur']['username'], 'citoyen')

    def test_profil_modifie(self):
        self.client.force_login(self.utilisateur)
        reponse = self.client.post('/api/compte/profil/', {
            'username': 'citoyen', 'email': 'citoyen@exemple.test', 'telephone': '+224 621 00 00 00',
        })
        self.assertEqual(reponse.json()['utilisateur']['telephone'], '+224621000000')
