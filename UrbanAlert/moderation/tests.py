# ==========================================
# TESTS : MODULE MODERATION ET INTERACTIONS
# Journal conservé, actions validées, redirections sûres,
# commentaires protégés contre le CSRF et le spam.
# Lancer : python manage.py test moderation
# ==========================================

from django.core.cache import cache

from interactions.models import Commentaire
from signalements.models import Signalement
from signalements.tests import BaseSignalementTestCase
from utilisateurs.models import Utilisateur
from .models import ActionModeration


class ModerationTests(BaseSignalementTestCase):

    def setUp(self):
        cache.clear()
        self.admin = Utilisateur.objects.create_superuser(
            'admin_test', 'admin@exemple.test', 'MotDePasse-Test-123'
        )
        self.client.force_login(self.admin)
        self.signalement = self.creer_signalement(titre='Doublon')

    def url(self, action):
        return f'/moderation/signalements/{self.signalement.pk}/{action}/'

    def test_journal_conserve_apres_suppression(self):
        self.client.post(self.url('moderer'), {'type_action': 'suppression', 'motif': 'Spam'})

        self.assertFalse(Signalement.objects.filter(pk=self.signalement.pk).exists())
        action = ActionModeration.objects.get()
        self.assertEqual(action.signalement_numero, self.signalement.pk)
        self.assertEqual(action.signalement_titre, 'Doublon')
        self.assertEqual(action.motif, 'Spam')

    def test_type_action_inconnu_refuse(self):
        self.client.post(self.url('moderer'), {'type_action': 'nimportequoi', 'motif': 'x'})
        self.assertFalse(ActionModeration.objects.exists())
        self.assertTrue(Signalement.objects.filter(pk=self.signalement.pk).exists())

    def test_motif_obligatoire(self):
        self.client.post(self.url('moderer'), {'type_action': 'rejet', 'motif': ''})
        self.assertFalse(ActionModeration.objects.exists())

    def test_redirection_externe_bloquee(self):
        reponse = self.client.post(self.url('statut'), {
            'statut': 'en_cours', 'next': 'https://site-pirate.example/'
        })
        self.assertRedirects(
            reponse, '/dashboard-admin/signalements/', fetch_redirect_response=False
        )

    def test_redirection_interne_acceptee(self):
        reponse = self.client.post(self.url('statut'), {
            'statut': 'en_cours', 'next': f'/signalements/{self.signalement.pk}/'
        })
        self.assertRedirects(
            reponse, f'/signalements/{self.signalement.pk}/', fetch_redirect_response=False
        )


class CommentairesTests(BaseSignalementTestCase):

    def setUp(self):
        cache.clear()
        self.citoyen = Utilisateur.objects.create_user(
            'citoyen', 'citoyen@exemple.test', 'MotDePasse-Test-123', email_verifie=True
        )
        self.client.force_login(self.citoyen)
        self.signalement = self.creer_signalement()

    def test_suppression_impossible_par_simple_lien(self):
        commentaire = Commentaire.objects.create(
            utilisateur=self.citoyen, signalement=self.signalement, contenu='x'
        )
        url = f'/commentaires/{commentaire.pk}/supprimer/'

        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertTrue(Commentaire.objects.filter(pk=commentaire.pk).exists())

        self.client.post(url)
        self.assertFalse(Commentaire.objects.filter(pk=commentaire.pk).exists())

    def test_commentaire_trop_long_refuse(self):
        self.client.post(
            f'/signalements/{self.signalement.pk}/commenter/', {'contenu': 'a' * 1001}
        )
        self.assertFalse(Commentaire.objects.exists())

    def test_limite_de_commentaires(self):
        url = f'/signalements/{self.signalement.pk}/commenter/'
        for i in range(12):
            self.client.post(url, {'contenu': f'Commentaire {i}'})
        self.assertEqual(Commentaire.objects.count(), 10)


# ==========================================
# WORKFLOW DES STATUTS (audit, section 1)
# ==========================================

from interactions.models import Vote
from signalements.models import (
    STATUT_EN_ATTENTE, STATUT_EN_COURS, STATUT_REJETE, STATUT_RESOLU, StatutSignalement,
)


class WorkflowStatutTests(BaseSignalementTestCase):

    def setUp(self):
        cache.clear()
        self.admin = Utilisateur.objects.create_superuser(
            'admin_test', 'admin@exemple.test', 'MotDePasse-Test-123'
        )
        self.client.force_login(self.admin)

    def signalement(self, code):
        return self.creer_signalement(statut=StatutSignalement.objects.get(code=code))

    def changer(self, signalement, code, note=''):
        self.client.post(
            f'/moderation/signalements/{signalement.pk}/statut/',
            {'statut': code, 'commentaire_admin': note},
        )
        signalement.refresh_from_db()
        return signalement.statut.code

    def test_progression_normale(self):
        s = self.signalement(STATUT_EN_ATTENTE)
        self.assertEqual(self.changer(s, STATUT_EN_COURS), STATUT_EN_COURS)
        self.assertEqual(self.changer(s, STATUT_RESOLU), STATUT_RESOLU)
        self.assertIsNotNone(s.date_resolution)

    def test_meme_statut_refuse(self):
        s = self.signalement(STATUT_EN_COURS)
        self.changer(s, STATUT_EN_COURS)
        self.assertEqual(s.historiques.count(), 0)

    def test_reouverture_exige_une_note(self):
        s = self.signalement(STATUT_RESOLU)
        self.assertEqual(self.changer(s, STATUT_EN_COURS), STATUT_RESOLU)
        self.assertEqual(
            self.changer(s, STATUT_EN_COURS, note='Le trou est réapparu'), STATUT_EN_COURS
        )
        self.assertIsNone(s.date_resolution)

    def test_resolu_ne_peut_pas_revenir_en_attente(self):
        s = self.signalement(STATUT_RESOLU)
        self.assertEqual(self.changer(s, STATUT_EN_ATTENTE, note='x'), STATUT_RESOLU)

    def test_rejet_impossible_par_changement_de_statut(self):
        s = self.signalement(STATUT_EN_ATTENTE)
        self.assertEqual(self.changer(s, STATUT_REJETE), STATUT_EN_ATTENTE)

    def test_signalement_resolu_ne_peut_pas_etre_rejete(self):
        s = self.signalement(STATUT_RESOLU)
        self.client.post(
            f'/moderation/signalements/{s.pk}/moderer/',
            {'type_action': 'rejet', 'motif': 'Doublon'},
        )
        s.refresh_from_db()
        self.assertEqual(s.statut.code, STATUT_RESOLU)
        self.assertFalse(ActionModeration.objects.exists())

    def test_suppression_douce(self):
        s = self.signalement(STATUT_EN_ATTENTE)
        self.client.post(
            f'/moderation/signalements/{s.pk}/moderer/',
            {'type_action': 'suppression', 'motif': 'Spam'},
        )
        self.assertFalse(Signalement.objects.filter(pk=s.pk).exists())
        self.assertIsNotNone(Signalement.tous.get(pk=s.pk).date_suppression)

    def test_selecteur_rapide_ne_propose_que_les_etapes_autorisees(self):
        self.signalement(STATUT_EN_COURS)
        html = self.client.get('/dashboard-admin/signalements/').content.decode()
        selecteur = html[html.index('name="statut" data-envoi-auto'):]
        selecteur = selecteur[:selecteur.index('</select>')]
        self.assertIn(f'value="{STATUT_RESOLU}"', selecteur)
        self.assertNotIn(f'value="{STATUT_EN_ATTENTE}"', selecteur)
        self.assertNotIn(f'value="{STATUT_REJETE}"', selecteur)


# ==========================================
# VOTES : pas d'auto-confirmation (audit, section 1)
# ==========================================

class VotesTests(BaseSignalementTestCase):

    def setUp(self):
        self.auteur = Utilisateur.objects.create_user(
            'auteur', 'auteur@exemple.test', 'MotDePasse-Test-123', email_verifie=True
        )
        self.voisin = Utilisateur.objects.create_user(
            'voisin', 'voisin@exemple.test', 'MotDePasse-Test-123', email_verifie=True
        )
        self.signalement = self.creer_signalement(utilisateur=self.auteur)
        self.url = f'/signalements/{self.signalement.pk}/voter/'

    def test_auteur_ne_peut_pas_voter_pour_son_signalement(self):
        self.client.force_login(self.auteur)
        reponse = self.client.post(self.url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(reponse.status_code, 403)
        self.assertFalse(Vote.objects.exists())

    def test_autre_citoyen_peut_voter(self):
        self.client.force_login(self.voisin)
        reponse = self.client.post(self.url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertEqual(reponse.json()['nb_votes'], 1)

    def test_ancien_auto_vote_peut_etre_retire(self):
        Vote.objects.create(utilisateur=self.auteur, signalement=self.signalement)
        self.client.force_login(self.auteur)
        self.client.post(self.url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        self.assertFalse(Vote.objects.exists())
