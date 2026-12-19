# Tests du système de points et de niveaux des citoyens :
# barème, une seule fois par signalement, pénalité du retrait, restauration,
# rien pour les rejets ni pour les comptes des services, classement public,
# historique, commande de recalcul.

from io import StringIO

from django.core.management import call_command
from django.urls import reverse

from notifications.models import Notification
from points.models import MouvementPoints
from points.services import niveau
from utilisateurs.models import ROLE_ADMINISTRATEUR

from .base import ApiTestCase, creer_utilisateur, image_jpeg


class PointsTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.agent_voirie = self.agent()

    def resoudre(self, signalement):
        self.client.force_login(self.agent_voirie)
        reponse = self.client.post(
            f'/api/gestion/signalements/{signalement.pk}/statut/',
            {'statut': 'resolu', 'note': 'Travaux terminés', 'photos': image_jpeg()},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)

    def points_de(self, utilisateur):
        utilisateur.refresh_from_db()
        return utilisateur.points

    def test_resolution_rapporte_selon_la_gravite(self):
        grave = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='eleve', est_urgence=True)
        self.resoudre(grave)
        self.assertEqual(self.points_de(self.auteur), 75)  # élevée 50 + urgence 25
        mouvement = MouvementPoints.objects.get(utilisateur=self.auteur)
        self.assertEqual((mouvement.motif, mouvement.points), ('resolution', 75))
        # Prévenu dans le site (pas d'email), avec son nouveau niveau
        notification = Notification.objects.get(destinataire=self.auteur, type='points')
        self.assertIn('+75 points', notification.titre)
        self.assertIn('Vigilant', notification.message)
        # La session porte les points et le niveau
        self.client.force_login(self.auteur)
        moi = self.client.get('/api/session/').json()['utilisateur']
        self.assertEqual((moi['points'], moi['niveau']['code'], moi['gagne_des_points']), (75, 'vigilant', True))

    def test_bareme_faible_et_moyenne(self):
        faible = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='faible')
        moyenne = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='moyen')
        self.resoudre(faible)
        self.resoudre(moyenne)
        self.assertEqual(self.points_de(self.auteur), 35)

    def test_une_seule_fois_meme_rouvert_puis_resolu(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='moyen')
        self.resoudre(signalement)
        url = f'/api/gestion/signalements/{signalement.pk}/statut/'
        self.assertEqual(self.post_json(url, {'statut': 'en_cours', 'note': 'Le trou est revenu'}).status_code, 200)
        self.assertEqual(self.points_de(self.auteur), 25)  # rouvert : il garde ses points
        self.assertEqual(self.post_json(url, {'statut': 'resolu', 'note': 'Refait'}).status_code, 200)
        self.assertEqual(self.points_de(self.auteur), 25)
        self.assertEqual(MouvementPoints.objects.filter(utilisateur=self.auteur).count(), 1)

    def test_retrait_penalise_puis_restauration_retablit(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='moyen')
        self.resoudre(signalement)
        reponse = self.post_json(
            f'/api/gestion/signalements/{signalement.pk}/moderation/',
            {'action': 'suppression', 'motif': 'Faux signalement'},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        # Gain annulé et pénalité : 25 − 50 = −25
        self.assertEqual(self.points_de(self.auteur), -25)
        retrait = MouvementPoints.objects.get(utilisateur=self.auteur, motif='retrait')
        self.assertEqual(retrait.points, -50)

        # Remis en ligne depuis l'administration Django : tout est rétabli
        superutilisateur = creer_utilisateur('racine', is_staff=True, is_superuser=True)
        self.client.force_login(superutilisateur)
        reponse = self.client.post(
            reverse('admin:signalements_signalement_changelist'),
            {'action': 'restaurer', '_selected_action': [signalement.pk]},
        )
        self.assertEqual(reponse.status_code, 302)
        self.assertEqual(self.points_de(self.auteur), 25)
        self.assertTrue(MouvementPoints.objects.filter(utilisateur=self.auteur, motif='restauration', points=50).exists())

    def test_rejet_ne_rapporte_ni_ne_coute(self):
        signalement = self.creer_signalement(utilisateur=self.auteur)
        self.client.force_login(self.agent_voirie)
        reponse = self.post_json(
            f'/api/gestion/signalements/{signalement.pk}/moderation/',
            {'action': 'rejet', 'motif': 'Hors de la compétence de la ville'},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(self.points_de(self.auteur), 0)
        self.assertFalse(MouvementPoints.objects.exists())

    def test_les_comptes_des_services_ne_gagnent_rien(self):
        administrateur = creer_utilisateur('chef', ROLE_ADMINISTRATEUR)
        signalement = self.creer_signalement(utilisateur=administrateur, statut='en_cours')
        self.resoudre(signalement)
        self.assertEqual(self.points_de(administrateur), 0)
        self.assertFalse(MouvementPoints.objects.exists())

    def test_anonyme_compte_sans_reveler_l_auteur(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', est_anonyme=True)
        self.resoudre(signalement)
        self.assertEqual(self.points_de(self.auteur), 25)
        self.client.logout()
        self.assertIsNone(self.client.get(f'/api/signalements/{signalement.pk}/').json()['auteur'])

    def test_historique_de_mes_points(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', titre='Fuite rue KA-020')
        self.resoudre(signalement)
        self.client.force_login(self.auteur)
        donnees = self.client.get('/api/compte/points/').json()
        self.assertEqual((donnees['points'], donnees['resolus']), (25, 1))
        ligne = donnees['historique'][0]
        self.assertEqual((ligne['points'], ligne['signalement']), (25, signalement.pk))
        self.assertIn('Fuite rue KA-020', ligne['libelle'])
        self.assertEqual(donnees['bareme']['urgence'], 25)
        self.client.logout()
        self.assertIn(self.client.get('/api/compte/points/').status_code, (401, 403))

    def test_classement_public(self):
        second = self.citoyen('second')
        for utilisateur, priorite in ((self.auteur, 'eleve'), (second, 'faible')):
            self.resoudre(self.creer_signalement(utilisateur=utilisateur, statut='en_cours', priorite=priorite))
        self.citoyen('sans_points')
        self.client.force_login(second)
        donnees = self.client.get('/api/classement/').json()
        noms = [ligne['utilisateur']['username'] for ligne in donnees['classement']]
        self.assertEqual(noms, ['auteur', 'second'])  # ni l'agent ni un compte à 0 point
        self.assertEqual([ligne['rang'] for ligne in donnees['classement']], [1, 2])
        self.assertTrue(donnees['classement'][1]['est_moi'])
        self.assertEqual((donnees['moi']['rang'], donnees['moi']['points']), (2, 10))
        # Le classement ne dit pas quels signalements
        self.assertNotIn('signalements', donnees['classement'][0])
        self.assertEqual(len(donnees['niveaux']), 5)

    def test_niveaux(self):
        self.assertEqual(niveau(0)['code'], 'habitant')
        self.assertEqual((niveau(49)['code'], niveau(49)['suivant']['manque']), ('habitant', 1))
        self.assertEqual(niveau(50)['code'], 'vigilant')
        self.assertEqual(niveau(350)['progression'], 50)  # à mi-chemin de 200 à 500
        self.assertEqual(niveau(-25)['code'], 'habitant')
        self.assertIsNone(niveau(1000)['suivant'])
        self.assertEqual(niveau(1000)['nom'], 'Pilier de la ville')

    def test_recalcul_des_donnees_existantes_sans_double_compte(self):
        self.creer_signalement(utilisateur=self.auteur, statut='resolu', priorite='eleve')
        for _ in range(2):
            call_command('recalculer_points', stdout=StringIO())
        self.assertEqual(self.points_de(self.auteur), 50)
        self.assertEqual(MouvementPoints.objects.count(), 1)
        self.assertFalse(Notification.objects.filter(type='points').exists())
