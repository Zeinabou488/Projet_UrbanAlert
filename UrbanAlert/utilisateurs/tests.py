# ==========================================
# TESTS : MODULE UTILISATEURS
# Inscription, confirmation d'email, connexion (brute-force),
# déconnexion, mot de passe oublié, rôles.
# Lancer : python manage.py test utilisateurs
# ==========================================

import re

from django.core import mail
from django.core.cache import cache
from django.test import TestCase

from .models import Role, Utilisateur, ROLE_ADMINISTRATEUR, ROLE_MODERATEUR

MOT_DE_PASSE = 'MotDePasse-Test-123'


def creer_utilisateur(nom, role=None, **champs):
    utilisateur = Utilisateur.objects.create_user(
        nom, f'{nom}@exemple.test', MOT_DE_PASSE, email_verifie=True, **champs
    )
    if role:
        utilisateur.role = Role.objects.get(nom=role)
        utilisateur.save()
    return utilisateur


class InscriptionEtActivationTests(TestCase):

    def setUp(self):
        cache.clear()

    def inscrire(self, **champs):
        donnees = {
            'username': 'nouveau',
            'email': 'nouveau@exemple.test',
            'telephone': '620 00 00 00',
            'password1': 'Un-Mot-De-Passe-Solide-42',
            'password2': 'Un-Mot-De-Passe-Solide-42',
        }
        donnees.update(champs)
        return self.client.post('/inscription/', donnees)

    def test_inscription_envoie_un_lien_et_bloque_la_connexion(self):
        self.assertEqual(self.inscrire().status_code, 302)
        utilisateur = Utilisateur.objects.get(username='nouveau')
        self.assertFalse(utilisateur.email_verifie)
        self.assertEqual(utilisateur.telephone, '620000000')
        self.assertEqual(len(mail.outbox), 1)

        # Connexion refusée tant que l'email n'est pas confirmé
        reponse = self.client.post('/connexion/', {
            'username': 'nouveau', 'password': 'Un-Mot-De-Passe-Solide-42'
        })
        self.assertContains(reponse, "pas encore confirmée")
        self.assertNotIn('_auth_user_id', self.client.session)

        # Le lien reçu par email active le compte
        lien = re.search(r'https?://[^/]+(/activer/[^\s]+)', mail.outbox[0].body).group(1)
        self.client.get(lien)
        utilisateur.refresh_from_db()
        self.assertTrue(utilisateur.email_verifie)

        # Un lien déjà utilisé ne fonctionne plus
        reponse = self.client.get(lien)
        self.assertRedirects(reponse, '/activer/renvoyer/')

    def test_email_deja_utilise_refuse(self):
        creer_utilisateur('existant')
        reponse = self.inscrire(email='EXISTANT@exemple.test')
        self.assertContains(reponse, "déjà utilisée")
        self.assertFalse(Utilisateur.objects.filter(username='nouveau').exists())

    def test_telephone_invalide_refuse(self):
        reponse = self.inscrire(telephone='abc')
        self.assertContains(reponse, "Numéro invalide")


class ConnexionTests(TestCase):

    def setUp(self):
        cache.clear()
        self.citoyen = creer_utilisateur('citoyen')

    def test_blocage_apres_cinq_echecs(self):
        for _ in range(5):
            self.client.post('/connexion/', {'username': 'citoyen', 'password': 'faux'})

        # Même le bon mot de passe est refusé pendant le blocage
        reponse = self.client.post('/connexion/', {
            'username': 'citoyen', 'password': MOT_DE_PASSE
        })
        self.assertEqual(reponse.status_code, 429)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_redirection_next_externe_ignoree(self):
        reponse = self.client.post('/connexion/', {
            'username': 'citoyen', 'password': MOT_DE_PASSE,
            'next': 'https://site-pirate.example/',
        })
        self.assertRedirects(reponse, '/', fetch_redirect_response=False)

    def test_redirection_next_interne_respectee(self):
        reponse = self.client.post('/connexion/', {
            'username': 'citoyen', 'password': MOT_DE_PASSE,
            'next': '/mes-signalements/',
        })
        self.assertRedirects(reponse, '/mes-signalements/', fetch_redirect_response=False)

    def test_deconnexion_uniquement_en_post(self):
        self.client.force_login(self.citoyen)
        self.assertEqual(self.client.get('/deconnexion/').status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)

        self.client.post('/deconnexion/')
        self.assertNotIn('_auth_user_id', self.client.session)


class MotDePasseOublieTests(TestCase):

    def setUp(self):
        cache.clear()
        creer_utilisateur('citoyen')

    def test_envoi_du_lien_de_reinitialisation(self):
        reponse = self.client.post('/mot-de-passe-oublie/', {'email': 'citoyen@exemple.test'})
        self.assertRedirects(reponse, '/mot-de-passe-oublie/envoye/')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/reinitialiser/', mail.outbox[0].body)


class RolesTests(TestCase):
    """Accès selon le rôle : citoyen, modérateur, administrateur."""

    def setUp(self):
        cache.clear()
        self.citoyen = creer_utilisateur('citoyen')
        self.moderateur = creer_utilisateur('moderateur', ROLE_MODERATEUR)
        self.administrateur = creer_utilisateur('administrateur', ROLE_ADMINISTRATEUR)
        self.superutilisateur = Utilisateur.objects.create_superuser(
            'super', 'super@exemple.test', MOT_DE_PASSE
        )

    def test_roles_crees_par_la_migration(self):
        self.assertEqual(
            set(Role.objects.values_list('nom', flat=True)),
            {'Citoyen', 'Modérateur', 'Administrateur'},
        )

    def test_citoyen_refuse_du_tableau_de_bord(self):
        self.client.force_login(self.citoyen)
        self.assertRedirects(self.client.get('/dashboard-admin/'), '/')

    def test_moderateur_gere_les_signalements_mais_pas_les_comptes(self):
        self.client.force_login(self.moderateur)
        self.assertEqual(self.client.get('/dashboard-admin/').status_code, 200)
        self.assertEqual(self.client.get('/dashboard-admin/signalements/').status_code, 200)
        self.assertEqual(self.client.get('/admin/statistiques/').status_code, 200)
        self.assertRedirects(self.client.get('/dashboard-admin/utilisateurs/'), '/')

    def test_administrateur_gere_les_comptes(self):
        self.client.force_login(self.administrateur)
        self.assertEqual(self.client.get('/dashboard-admin/utilisateurs/').status_code, 200)

    def test_administrateur_ne_peut_pas_desactiver_un_superutilisateur(self):
        self.client.force_login(self.administrateur)
        self.client.post(f'/dashboard-admin/utilisateurs/supprimer/{self.superutilisateur.pk}/')
        self.superutilisateur.refresh_from_db()
        self.assertTrue(self.superutilisateur.is_active)

    def test_reactivation_uniquement_en_post(self):
        self.citoyen.is_active = False
        self.citoyen.save()
        self.client.force_login(self.administrateur)
        url = f'/dashboard-admin/utilisateurs/reactiver/{self.citoyen.pk}/'

        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.citoyen.refresh_from_db()
        self.assertTrue(self.citoyen.is_active)
