# ==========================================
# TESTS : ESPACE DE GESTION (API)
# Rôles, workflow des statuts, modération, rapports PDF, comptes.
# ==========================================

from datetime import datetime

from django.conf import settings

from moderation.models import ActionModeration
from rapports.models import RapportPDF
from signalements.models import Signalement
from utilisateurs.models import Utilisateur
from .base import MOT_DE_PASSE, ApiTestCase, image_jpeg


class RolesTests(ApiTestCase):

    def test_visiteur_et_citoyen_refuses(self):
        self.assertEqual(self.client.get('/api/gestion/tableau-de-bord/').status_code, 401)
        self.client.force_login(self.citoyen())
        reponse = self.client.get('/api/gestion/tableau-de-bord/')
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(reponse.json()['code'], 'interdit')

    def test_agent_gere_son_service_mais_pas_les_comptes(self):
        self.client.force_login(self.admin_service())
        self.assertEqual(self.client.get('/api/gestion/tableau-de-bord/').status_code, 200)
        self.assertEqual(self.client.get('/api/gestion/statistiques/').status_code, 200)
        self.assertEqual(self.client.get('/api/gestion/utilisateurs/').status_code, 403)

    def test_administrateur_gere_les_comptes(self):
        self.client.force_login(self.administrateur())
        self.assertEqual(self.client.get('/api/gestion/utilisateurs/').status_code, 200)

    def test_superutilisateur_protege(self):
        chef = Utilisateur.objects.create_superuser('chef', 'chef@exemple.test', MOT_DE_PASSE)
        self.client.force_login(self.administrateur())
        reponse = self.post_json(f'/api/gestion/utilisateurs/{chef.pk}/activation/', {'actif': False})
        self.assertEqual(reponse.status_code, 403)
        chef.refresh_from_db()
        self.assertTrue(chef.is_active)

    def test_impossible_de_se_desactiver_soi_meme(self):
        admin = self.administrateur()
        self.client.force_login(admin)
        reponse = self.post_json(f'/api/gestion/utilisateurs/{admin.pk}/activation/', {'actif': False})
        self.assertEqual(reponse.status_code, 400)

    def test_desactivation_puis_reactivation(self):
        cible = self.citoyen('cible')
        self.client.force_login(self.administrateur())
        url = f'/api/gestion/utilisateurs/{cible.pk}/activation/'
        self.assertFalse(self.post_json(url, {'actif': False}).json()['est_actif'])
        self.assertTrue(self.post_json(url, {'actif': True}).json()['est_actif'])


class WorkflowStatutTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_service())

    def changer(self, signalement, statut, note=''):
        return self.post_json(
            f'/api/gestion/signalements/{signalement.pk}/statut/', {'statut': statut, 'note': note}
        )

    def test_progression_normale(self):
        signalement = self.creer_signalement()
        self.assertEqual(self.changer(signalement, 'en_cours').status_code, 200)
        # « Résolu » sans photo des travaux terminés : refusé
        self.assertEqual(self.changer(signalement, 'resolu').status_code, 400)
        reponse = self.client.post(
            f'/api/gestion/signalements/{signalement.pk}/statut/',
            {'statut': 'resolu', 'photos': image_jpeg(nom='apres.jpg')},
        )
        self.assertEqual(reponse.json()['statut']['code'], 'resolu')
        self.assertEqual(len(reponse.json()['photos_apres']), 1)
        signalement.refresh_from_db()
        self.assertIsNotNone(signalement.date_resolution)

    def test_meme_statut_refuse(self):
        signalement = self.creer_signalement(statut='en_cours')
        self.assertEqual(self.changer(signalement, 'en_cours').status_code, 400)

    def test_reouverture_exige_une_note(self):
        signalement = self.creer_signalement(statut='resolu')
        self.assertEqual(self.changer(signalement, 'en_cours').status_code, 400)
        self.assertEqual(self.changer(signalement, 'en_cours', 'Le trou est revenu').status_code, 200)

    def test_resolu_ne_revient_pas_en_attente(self):
        signalement = self.creer_signalement(statut='resolu')
        self.assertEqual(self.changer(signalement, 'en_attente', 'note').status_code, 400)

    def test_rejet_impossible_par_changement_de_statut(self):
        signalement = self.creer_signalement()
        self.assertEqual(self.changer(signalement, 'rejete').status_code, 400)

    def test_actions_proposees_suivent_le_workflow(self):
        self.creer_signalement(statut='resolu')
        actions = self.client.get('/api/gestion/signalements/').json()['resultats'][0]['actions']
        self.assertEqual([s['code'] for s in actions['statuts_proposes']], ['en_cours'])
        self.assertTrue(actions['note_obligatoire'])
        self.assertFalse(actions['rejet_possible'])


class ModerationTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_service())
        self.signalement = self.creer_signalement()
        self.url = f'/api/gestion/signalements/{self.signalement.pk}/moderation/'

    def test_motif_obligatoire(self):
        self.assertEqual(self.post_json(self.url, {'action': 'rejet', 'motif': ' '}).status_code, 400)

    def test_action_inconnue_refusee(self):
        self.assertEqual(self.post_json(self.url, {'action': 'bannir', 'motif': 'x'}).status_code, 400)

    def test_rejet_journalise(self):
        reponse = self.post_json(self.url, {'action': 'rejet', 'motif': 'Doublon du n°3'})
        self.assertEqual(reponse.json()['statut']['code'], 'rejete')
        self.assertEqual(reponse.json()['journal'][0]['motif'], 'Doublon du n°3')

    def test_resolu_ne_peut_pas_etre_rejete(self):
        resolu = self.creer_signalement(statut='resolu')
        reponse = self.post_json(
            f'/api/gestion/signalements/{resolu.pk}/moderation/', {'action': 'rejet', 'motif': 'x'}
        )
        self.assertEqual(reponse.status_code, 400)

    def test_suppression_douce_et_journal_conserve(self):
        self.assertEqual(
            self.post_json(self.url, {'action': 'suppression', 'motif': 'Faux signalement'}).json(),
            {'supprime': True},
        )
        self.assertFalse(Signalement.objects.filter(pk=self.signalement.pk).exists())
        self.assertTrue(Signalement.tous.filter(pk=self.signalement.pk).exists())
        action = ActionModeration.objects.get()
        self.assertEqual(action.signalement_numero, self.signalement.pk)


class StatistiquesPeriodeTests(ApiTestCase):
    """Lot 9 : les statistiques se limitent à une période (jours de création compris)."""

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin_service())
        for jour in ('2026-03-10', '2026-03-20', '2026-05-02'):
            s = self.creer_signalement()
            Signalement.objects.filter(pk=s.pk).update(date_creation=datetime.fromisoformat(f'{jour}T10:00:00+00:00'))

    def test_sans_periode_tout_est_compte(self):
        donnees = self.client.get('/api/gestion/statistiques/').json()
        self.assertEqual(donnees['compteurs']['total'], 3)
        self.assertEqual(donnees['periode'], {'debut': None, 'fin': None})

    def test_periode_limite_les_compteurs_et_la_repartition(self):
        donnees = self.client.get('/api/gestion/statistiques/?date_debut=2026-03-10&date_fin=2026-03-31').json()
        self.assertEqual(donnees['compteurs']['total'], 2)
        self.assertEqual(sum(t['nb'] for t in donnees['par_categorie']), 2)
        self.assertEqual(donnees['periode'], {'debut': '2026-03-10', 'fin': '2026-03-31'})
        # Une seule borne : à partir du 1er avril
        self.assertEqual(self.client.get('/api/gestion/statistiques/?date_debut=2026-04-01').json()['compteurs']['total'], 1)

    def test_date_invalide_refusee(self):
        reponse = self.client.get('/api/gestion/statistiques/?date_debut=pas-une-date')
        self.assertEqual(reponse.status_code, 400)


class RapportsTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.creer_signalement()

    def tearDown(self):
        # Ne pas laisser de fichier de test dans prive/rapports/
        for rapport in RapportPDF.objects.all():
            rapport.fichier_pdf.delete(save=False)

    def test_generation_stockee_hors_de_media(self):
        self.client.force_login(self.admin_service())
        reponse = self.post_json('/api/gestion/rapports/', {'type_rapport': 'hebdomadaire'})
        self.assertEqual(reponse.status_code, 201)
        rapport = RapportPDF.objects.get()
        self.assertTrue(rapport.fichier_pdf.path.startswith(str(settings.PRIVATE_MEDIA_ROOT)))

        telechargement = self.client.get(f'/api/gestion/rapports/{rapport.pk}/pdf/')
        self.assertEqual(telechargement['Content-Type'], 'application/pdf')
        self.assertTrue(b''.join(telechargement.streaming_content).startswith(b'%PDF'))

    def test_telechargement_refuse_aux_citoyens(self):
        self.client.force_login(self.admin_service())
        rapport_id = self.post_json('/api/gestion/rapports/', {'type_rapport': 'mensuel'}).json()['id']
        self.client.logout()
        self.assertEqual(self.client.get(f'/api/gestion/rapports/{rapport_id}/pdf/').status_code, 401)
        self.client.force_login(self.citoyen())
        self.assertEqual(self.client.get(f'/api/gestion/rapports/{rapport_id}/pdf/').status_code, 403)
