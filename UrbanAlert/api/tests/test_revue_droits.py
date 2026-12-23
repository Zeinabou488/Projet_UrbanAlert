# ==========================================
# TESTS DU LOT 7 : REVUE DES DROITS PAR RÔLE ET « NON » ENCADRÉ
# (validés par Ibrahima le 23 décembre 2026)
# - « Moi aussi, je l'ai vu » : réservé aux habitants ;
# - « Je suis sur place » : réservé aux agents ;
# - « En cours » et « Résolu » : l'agent, sauf service sans agent actif ;
#   l'administrateur rouvre toujours un « résolu » ;
# - l'administrateur général ne signale plus ;
# - commentaires des comptes de service marqués de leur service ;
# - « Non, c'est toujours là » : sur place (moins de 200 m), motif,
#   simple avis après 2 refus en 90 jours, pause de 30 jours après 3.
# ==========================================

from datetime import timedelta

from django.utils import timezone

from interactions.models import Commentaire, Verification, Vote
from notifications.models import Notification

from .base import image_jpeg
from .test_equipe import BaseEquipe, PRES

LOIN_NON = {'latitude': 9.56, 'longitude': -13.65}   # à plus d'un kilomètre


class DroitsParRoleTests(BaseEquipe):

    def voter(self, qui):
        self.client.force_login(qui)
        return self.client.post(f'/api/signalements/{self.signalement.pk}/vote/')

    def test_seuls_les_habitants_confirment_un_signalement(self):
        admin = self.administrateur()
        for compte in (self.agent1, self.chef, admin):
            reponse = self.voter(compte)
            self.assertEqual(reponse.status_code, 403, compte.username)
            self.assertEqual(reponse.json()['code'], 'citoyens')
            fiche = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()
            self.assertFalse(fiche['peut_voter'])
        self.assertFalse(Vote.objects.exists())

        voisin = self.citoyen('voisin')
        self.assertEqual(self.voter(voisin).status_code, 200)
        self.assertTrue(self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['peut_voter'])

    def test_l_administrateur_general_ne_signale_plus(self):
        self.client.force_login(self.administrateur())
        reponse = self.client.post('/api/signalements/', self.donnees_soumission())
        self.assertEqual(reponse.status_code, 403)
        self.assertIn("ils n'en créent pas", reponse.json()['erreur'])

    def test_je_suis_sur_place_est_reserve_aux_agents(self):
        self.client.force_login(self.chef)
        fiche = self.client.get(self.url()).json()
        self.assertFalse(fiche['peut_sur_place'])
        reponse = self.post_json(self.url('sur-place/'), PRES)
        self.assertEqual(reponse.status_code, 403)
        self.assertIn('réservé aux agents', reponse.json()['erreur'])

        self.client.force_login(self.agent1)
        self.assertTrue(self.client.get(self.url()).json()['peut_sur_place'])
        self.assertEqual(self.post_json(self.url('sur-place/'), PRES).status_code, 200)

    def test_en_cours_et_resolu_reviennent_a_l_agent(self):
        self.client.force_login(self.chef)
        actions = self.client.get(self.url()).json()['actions']
        self.assertTrue(actions['clore_par_agent'])
        self.assertEqual(actions['statuts_proposes'], [])
        self.assertTrue(actions['administrer'])
        for code in ('en_cours', 'resolu'):
            reponse = self.statut(self.chef, code, photos=image_jpeg())
            self.assertEqual(reponse.status_code, 403, code)
            self.assertIn('confiez-le à un agent', reponse.json()['erreur'])

        # L'agent le passe en cours puis résolu ; l'administrateur peut le rouvrir
        self.assertEqual(self.statut(self.agent1, 'en_cours').status_code, 200)
        self.assertEqual(self.statut(self.agent1, 'resolu', photos=image_jpeg()).status_code, 200)
        self.client.force_login(self.chef)
        actions = self.client.get(self.url()).json()['actions']
        self.assertFalse(actions['clore_par_agent'])
        self.assertEqual([s['code'] for s in actions['statuts_proposes']], ['en_cours'])
        reponse = self.statut(self.chef, 'en_cours', note='Le trou est revenu')
        self.assertEqual(reponse.status_code, 200, reponse.content)

    def test_un_service_sans_agent_actif_clot_lui_meme(self):
        self.agent1.is_active = False
        self.agent1.save()
        self.agent2.is_active = False
        self.agent2.save()
        self.client.force_login(self.chef)
        actions = self.client.get(self.url()).json()['actions']
        self.assertFalse(actions['clore_par_agent'])
        self.assertEqual(self.statut(self.chef, 'resolu', photos=image_jpeg()).status_code, 200)

    def test_les_commentaires_des_services_portent_leur_badge(self):
        admin = self.administrateur()
        for compte, texte in ((self.auteur, 'Toujours là'), (self.agent1, 'On passe demain'), (admin, 'Suivi')):
            self.client.force_login(compte)
            self.post_json(f'/api/signalements/{self.signalement.pk}/commentaires/', {'contenu': texte})
        self.assertEqual(Commentaire.objects.count(), 3)
        commentaires = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['commentaires']
        equipes = [c['equipe'] for c in commentaires]
        self.assertIsNone(equipes[0])
        self.assertTrue(equipes[1].endswith('· agent'))
        self.assertEqual(equipes[2], 'Administration UrbanAlert')


class NonEncadreTests(BaseEquipe):

    def setUp(self):
        super().setUp()
        self.voisin = self.citoyen('voisin')
        Vote.objects.create(utilisateur=self.voisin, signalement=self.signalement)
        self.statut(self.agent1, 'en_cours')
        self.statut(self.agent1, 'resolu', photos=image_jpeg())
        self.recharger()

    def non(self, qui, position=PRES, motif='a_moitie', photo=True):
        self.client.force_login(qui)
        corps = {'reponse': 'non', 'motif': motif, **(position or {})}
        if photo:
            corps['photo'] = image_jpeg(800, 600)
        return self.client.post(f'/api/signalements/{self.signalement.pk}/verification/', corps)

    def refus_passes(self, qui, nombre, il_y_a_jours=5):
        """`nombre` contestations refusées par le service il y a `il_y_a_jours` jours."""
        for i in range(nombre):
            autre = self.creer_signalement(utilisateur=self.auteur, statut='resolu')
            quand = timezone.now() - timedelta(days=il_y_a_jours + i)
            Verification.objects.create(
                signalement=autre, utilisateur=qui, resolution_du=quand, reponse='non',
                etat=Verification.ECARTEE, decide_par=self.chef, date_decision=quand,
                motif_decision='Réparation vérifiée sur place',
            )

    def test_le_non_exige_un_motif_et_d_etre_sur_place(self):
        self.assertIn('ne va pas', self.non(self.auteur, motif='').json()['erreur'])
        self.assertIn('localisation', self.non(self.auteur, position=None).json()['erreur'])
        loin = self.non(self.auteur, position=LOIN_NON)
        self.assertEqual(loin.status_code, 400)
        self.assertIn('moins de 200 m', loin.json()['erreur'])

        reponse = self.non(self.auteur)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        v = Verification.objects.get(utilisateur=self.auteur)
        self.assertEqual((v.motif_non, v.simple_avis), ('a_moitie', False))
        self.assertLess(v.distance_m, 200)
        self.assertTrue(self.recharger().conteste)

        # Le service voit le motif, la distance et l'historique de la personne
        self.client.force_login(self.chef)
        ligne = self.client.get(self.url()).json()['verifications'][0]
        self.assertEqual(ligne['motif_non'], 'Réparé à moitié')
        self.assertEqual(ligne['historique'], {'contestations': 1, 'retenues': 0, 'refusees': 0})

    def test_apres_deux_refus_le_non_devient_un_simple_avis(self):
        self.refus_passes(self.voisin, 2)
        self.client.force_login(self.voisin)
        bloc = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['verification']
        self.assertEqual(bloc['regle_non']['mode'], 'avis')

        reponse = self.non(self.voisin)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertTrue(reponse.json()['verification']['ma_reponse']['simple_avis'])
        self.assertFalse(self.recharger().conteste)
        self.assertTrue(Notification.objects.filter(destinataire=self.chef, titre__startswith="Avis d'un habitant").exists())

        # Le service en fait une contestation
        self.client.force_login(self.chef)
        fiche = self.client.get(self.url()).json()
        self.assertTrue(fiche['peut_retenir_avis'])
        avis = next(v for v in fiche['verifications'] if v['simple_avis'])
        reponse = self.post_json(self.url(f"avis/{avis['id']}/"))
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertTrue(self.recharger().conteste)
        self.assertFalse(Verification.objects.get(pk=avis['id']).simple_avis)
        # Un agent ne le fait pas
        self.client.force_login(self.agent2)
        self.assertEqual(self.post_json(self.url(f"avis/{avis['id']}/")).status_code, 403)

    def test_un_avis_sans_suite_ne_compte_pas_comme_un_refus(self):
        from interactions.verifications import confirmer, contestations_refusees
        self.refus_passes(self.voisin, 2)
        self.non(self.voisin)
        confirmer(self.recharger())
        v = Verification.objects.get(signalement=self.signalement, utilisateur=self.voisin)
        self.assertEqual(v.etat, Verification.ECARTEE)
        self.assertIsNone(v.decide_par)
        self.assertEqual(len(contestations_refusees(self.voisin)), 2)

    def test_apres_trois_refus_pause_de_trente_jours(self):
        self.refus_passes(self.voisin, 3)
        reponse = self.non(self.voisin)
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('de nouveau répondre « non »', reponse.json()['erreur'])
        self.client.force_login(self.voisin)
        bloc = self.client.get(f'/api/signalements/{self.signalement.pk}/').json()['verification']
        self.assertEqual(bloc['regle_non']['mode'], 'pause')
        self.assertIsNotNone(bloc['regle_non']['jusqu_au'])
        # « Oui » reste possible
        self.client.force_login(self.voisin)
        oui = self.client.post(f'/api/signalements/{self.signalement.pk}/verification/', {'reponse': 'oui'})
        self.assertEqual(oui.status_code, 200, oui.content)

    def test_la_pause_finit_au_bout_de_trente_jours(self):
        from interactions.verifications import regle_du_non
        self.refus_passes(self.voisin, 3, il_y_a_jours=31)
        self.assertEqual(regle_du_non(self.voisin)['mode'], 'avis')
        self.refus_passes(self.auteur, 3, il_y_a_jours=91)
        self.assertEqual(regle_du_non(self.auteur)['mode'], 'contestation')
