# Tests du lot 3 : réparation confirmée par les habitants.
# Invités (auteur + 5 premiers qui ont confirmé, Sentinelle et plus),
# réponses oui / non, photo obligatoire pour « non », contestation
# tranchée par un autre membre du service ou l'administrateur général,
# confirmation au bout de 7 jours ou quand tous les invités ont dit oui,
# points (+3 vérification avec photo, +10 faux « résolu »), notes du
# service et faux « résolus » sur la page Transparence.

from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.utils import timezone

from interactions.models import Verification, Vote
from moderation.models import ActionModeration
from notifications.models import Notification
from points.models import MouvementPoints
from signalements.models import Signalement

from .base import ApiTestCase, image_jpeg


class VerificationTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.voisin = self.citoyen('voisin')
        self.agent_voirie = self.admin_service()
        self.signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours')
        Vote.objects.create(utilisateur=self.voisin, signalement=self.signalement)

    def resoudre(self, signalement=None, agent=None):
        signalement = signalement or self.signalement
        self.client.force_login(agent or self.agent_voirie)
        reponse = self.client.post(
            f'/api/gestion/signalements/{signalement.pk}/statut/',
            {'statut': 'resolu', 'note': 'Travaux terminés', 'photos': image_jpeg()},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        signalement.refresh_from_db()

    def repondre(self, utilisateur, reponse, photo=True, **autres):
        self.client.force_login(utilisateur)
        corps = {'reponse': reponse, **autres}
        if reponse == 'non':
            # Lot 7 : « non » encadré, depuis l'endroit du problème, avec un motif
            corps = {'motif': 'rien_fait', 'latitude': 9.5501, 'longitude': -13.65, **corps}
        if photo:
            corps['photo'] = image_jpeg(800, 600)
        return self.client.post(f'/api/signalements/{self.signalement.pk}/verification/', corps)

    def points(self, utilisateur, nature):
        return sum(MouvementPoints.objects.filter(utilisateur=utilisateur, nature=nature).values_list('points', flat=True))

    def vieillir(self, jours=8):
        """Recule la résolution (et son tour de vérification) de `jours` jours."""
        quand = timezone.now() - timedelta(days=jours)
        Signalement.objects.filter(pk=self.signalement.pk).update(date_resolution=quand)
        Verification.objects.filter(signalement=self.signalement).update(resolution_du=quand)
        self.signalement.refresh_from_db()

    # --- Invitations ---

    def test_resolution_invite_l_auteur_et_les_premiers_confirmateurs(self):
        passant = self.citoyen('passant')
        self.resoudre()
        for invite in (self.auteur, self.voisin):
            notification = Notification.objects.get(destinataire=invite, type='verification')
            self.assertIn('est-ce vraiment réparé', notification.titre)
            self.assertTrue(notification.lien.endswith('#verification'))
        # Les invités ne reçoivent pas en plus « est résolu »
        self.assertFalse(Notification.objects.filter(destinataire=self.auteur, type='statut').exists())

        self.client.force_login(self.auteur)
        bloc = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['verification']
        self.assertEqual((bloc['etat'], bloc['peut_repondre'], bloc['invite'], bloc['est_auteur']),
                         ('en_cours', True, True, True))
        # Un citoyen qui n'a rien confirmé ne peut pas répondre
        self.assertEqual(self.repondre(passant, 'oui').status_code, 400)
        # Sauf à partir du niveau Sentinelle
        passant.nb_resolus = 40
        passant.save()
        self.assertEqual(self.repondre(passant, 'oui').status_code, 200)

    def test_pas_de_verification_avant_la_resolution(self):
        self.assertEqual(self.repondre(self.auteur, 'oui').status_code, 400)
        self.assertIsNone(self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['verification'])

    # --- Réponses « oui » ---

    def test_tous_les_invites_disent_oui_la_resolution_est_confirmee(self):
        self.resoudre()
        self.assertEqual(self.repondre(self.auteur, 'oui', photo=False, note='4').status_code, 200)
        self.signalement.refresh_from_db()
        self.assertIsNone(self.signalement.date_confirmation)  # le voisin n'a pas répondu
        self.assertEqual(self.repondre(self.auteur, 'oui').status_code, 400)  # une seule réponse

        reponse = self.repondre(self.voisin, 'oui')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['verification']['etat'], 'confirmee')
        self.signalement.refresh_from_db()
        self.assertIsNotNone(self.signalement.date_confirmation)
        # +3 pour le voisin (photo), rien pour l'auteur (sans photo)
        self.assertEqual(self.points(self.voisin, 'verification'), 3)
        self.assertEqual(self.points(self.auteur, 'verification'), 0)
        # Vérification terminée : plus de réponse possible
        self.assertEqual(self.repondre(self.citoyen('tard'), 'oui').status_code, 400)

    def test_confirmation_au_bout_de_sept_jours(self):
        self.resoudre()
        self.repondre(self.voisin, 'oui')
        self.assertEqual(self.points(self.voisin, 'verification'), 0)  # pas encore confirmée
        self.vieillir()
        sortie = StringIO()
        call_command('confirmer_resolutions', stdout=sortie)
        self.assertIn('1 résolution', sortie.getvalue())
        self.signalement.refresh_from_db()
        self.assertIsNotNone(self.signalement.date_confirmation)
        self.assertEqual(self.points(self.voisin, 'verification'), 3)
        # Trop tard pour répondre
        self.assertEqual(self.repondre(self.auteur, 'oui').status_code, 400)

    def test_note_reservee_a_l_auteur_et_publiee(self):
        self.resoudre()
        self.assertEqual(self.repondre(self.voisin, 'oui', note='5').status_code, 400)
        self.assertEqual(self.repondre(self.auteur, 'oui', note='9').status_code, 400)
        self.assertEqual(self.repondre(self.auteur, 'oui', note='4', commentaire='Bon travail').status_code, 200)
        services = self.client.get('/api/transparence/').json()['services']
        voirie = next(s for s in services if s['id'] == self.signalement.sous_categorie.categorie_id)
        self.assertEqual((voirie['note_moyenne'], voirie['nb_notes']), (4.0, 1))

    # --- Contestation ---

    def test_non_exige_une_photo_et_ouvre_une_contestation(self):
        self.resoudre()
        self.assertEqual(self.repondre(self.voisin, 'non', photo=False).status_code, 400)
        reponse = self.repondre(self.voisin, 'non', commentaire='Le trou est toujours là')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['verification']['etat'], 'contestee')
        self.signalement.refresh_from_db()
        self.assertTrue(self.signalement.conteste)
        self.assertTrue(Notification.objects.filter(destinataire=self.agent_voirie, type='contestation').exists())

        # Dans la file du service : tableau de bord et carte de gestion
        self.client.force_login(self.agent_voirie)
        tableau = self.client.get('/api/gestion/tableau-de-bord/').json()
        self.assertEqual(tableau['compteurs']['contestations'], 1)
        self.assertEqual([s['id'] for s in tableau['contestations']], [self.signalement.pk])
        carte = self.client.get('/api/gestion/carte/', {
            'sud': 9.4, 'nord': 9.7, 'ouest': -13.8, 'est': -13.5, 'zoom': 18, 'etat': 'contestes',
        }).json()
        self.assertEqual([p['id'] for p in carte['points']], [self.signalement.pk])
        # La fiche montre la réponse avec sa photo ; celui qui a résolu ne tranche pas
        fiche = self.client.get(f'/api/gestion/signalements/{self.signalement.pk}/').json()
        self.assertEqual(fiche['verifications'][0]['reponse'], 'non')
        self.assertTrue(fiche['verifications'][0]['photo'])
        self.assertFalse(fiche['peut_trancher'])
        reponse = self.post_json(
            f'/api/gestion/signalements/{self.signalement.pk}/contestation/',
            {'decision': 'refuser', 'motif': 'Travaux faits'},
        )
        self.assertEqual(reponse.status_code, 403)

    def test_contestation_confirmee_rouvre_et_rapporte_dix_points(self):
        self.resoudre()
        self.repondre(self.auteur, 'oui')  # ce « oui » sera écarté
        self.repondre(self.voisin, 'non')
        self.client.force_login(self.administrateur())
        url = f'/api/gestion/signalements/{self.signalement.pk}/contestation/'
        self.assertEqual(self.post_json(url, {'decision': 'confirmer', 'motif': ''}).status_code, 400)
        reponse = self.post_json(url, {'decision': 'confirmer', 'motif': 'La photo montre le trou'})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['statut']['code'], 'en_cours')

        self.signalement.refresh_from_db()
        self.assertFalse(self.signalement.conteste)
        self.assertEqual(self.points(self.voisin, 'faux_resolu'), 10)
        self.assertEqual(self.points(self.auteur, 'verification'), 0)
        self.assertEqual(
            Verification.objects.get(utilisateur=self.auteur).etat, Verification.ECARTEE,
        )
        self.assertTrue(ActionModeration.objects.filter(type_action='contestation').exists())
        self.assertTrue(Notification.objects.filter(
            destinataire=self.voisin, type='verification', titre__startswith='Contestation retenue',
        ).exists())
        voirie = next(
            s for s in self.client.get('/api/transparence/').json()['services']
            if s['id'] == self.signalement.sous_categorie.categorie_id
        )
        self.assertEqual(voirie['faux_resolus'], 1)

        # Résolu de nouveau : nouveau tour, le voisin peut répondre encore
        self.resoudre()
        self.assertEqual(self.repondre(self.voisin, 'oui').status_code, 200)

    def test_contestation_refusee_par_un_autre_agent_du_service(self):
        collegue = self.admin_service('collegue', self.signalement.sous_categorie.categorie)
        self.resoudre()
        self.repondre(self.auteur, 'oui')
        self.repondre(self.voisin, 'non')
        self.client.force_login(collegue)
        reponse = self.post_json(
            f'/api/gestion/signalements/{self.signalement.pk}/contestation/',
            {'decision': 'refuser', 'motif': 'La photo montre une autre rue'},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.signalement.refresh_from_db()
        self.assertEqual((self.signalement.conteste, self.signalement.statut.code), (False, 'resolu'))
        self.assertEqual(Verification.objects.get(utilisateur=self.voisin).etat, Verification.ECARTEE)
        self.assertEqual(self.points(self.voisin, 'faux_resolu'), 0)
        notification = Notification.objects.get(destinataire=self.voisin, titre__startswith='Contestation non retenue')
        self.assertIn('autre rue', notification.message)
        # Puis confirmée à la fin des 7 jours : le « oui » de l'auteur rapporte 3
        self.vieillir()
        call_command('confirmer_resolutions', stdout=StringIO())
        self.assertEqual(self.points(self.auteur, 'verification'), 3)

    def test_rouvrir_un_signalement_conteste_confirme_la_contestation(self):
        self.resoudre()
        self.repondre(self.voisin, 'non')
        self.client.force_login(self.agent_voirie)
        reponse = self.post_json(
            f'/api/gestion/signalements/{self.signalement.pk}/statut/',
            {'statut': 'en_cours', 'note': "Le trou n'était pas rebouché"},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(self.points(self.voisin, 'faux_resolu'), 10)

    def test_pas_de_confirmation_tant_qu_une_contestation_est_en_cours(self):
        self.resoudre()
        self.repondre(self.voisin, 'non')
        self.vieillir()
        call_command('confirmer_resolutions', stdout=StringIO())
        self.signalement.refresh_from_db()
        self.assertIsNone(self.signalement.date_confirmation)

    def test_retrait_du_site_annule_les_points_de_verification(self):
        self.resoudre()
        self.repondre(self.auteur, 'oui')
        self.repondre(self.voisin, 'oui')
        self.assertEqual(self.points(self.voisin, 'verification'), 3)
        self.client.force_login(self.agent_voirie)
        self.post_json(
            f'/api/gestion/signalements/{self.signalement.pk}/moderation/',
            {'action': 'suppression', 'motif': 'Faux signalement'},
        )
        self.assertEqual(self.points(self.voisin, 'verification'), 0)

    def test_badge_verificateur_et_bareme(self):
        self.client.force_login(self.voisin)
        donnees = self.client.get('/api/compte/points/').json()
        self.assertEqual((donnees['bareme']['verification'], donnees['bareme']['faux_resolu']), (3, 10))
        verificateur = next(b for b in donnees['badges'] if b['code'] == 'verificateur')
        self.assertEqual((verificateur['valeur'], verificateur['seuil']), (0, 20))
