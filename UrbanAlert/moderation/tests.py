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
