# Tests du lot 4 : rémunération simulée.
# Points en attente (réparation pas encore confirmée) ou disponibles,
# téléphone vérifié par un code (SMS simulé, un numéro par compte),
# demandes (seuil, une à la fois, conditions), validation ou refus par
# l'administrateur général, budget du mois, fiabilité, alerte « toujours
# le même agent », relevé PDF, réglages et total versé sur la Transparence.

from datetime import timedelta

from django.test import override_settings
from django.utils import timezone

from interactions import verifications
from notifications.models import Notification
from points.models import MouvementPoints
from points.services import ecrire
from remuneration.models import DemandePaiement, Reglages
from signalements.models import HistoriqueStatut, StatutSignalement
from utilisateurs.models import CodeTelephone

from .base import ApiTestCase

NUMERO = '620123456'


@override_settings(SMS_SIMULES=True)
class RemunerationTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.habitant = self.citoyen('habitant')
        self.admin = self.administrateur('chef')

    # --- aides ---

    def donner_points(self, utilisateur, points):
        """Points disponibles tout de suite (bonus sans signalement)."""
        ecrire(utilisateur.pk, None, MouvementPoints.NIVEAU, MouvementPoints.NIVEAU, points, 'Bonus de test')
        utilisateur.refresh_from_db()

    def verifier_telephone(self, utilisateur, numero=NUMERO):
        self.client.force_login(utilisateur)
        reponse = self.post_json('/api/portefeuille/telephone/code/', {'telephone': numero})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        code = reponse.json()['code_simule']
        reponse = self.post_json('/api/portefeuille/telephone/verifier/', {'code': code})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        utilisateur.refresh_from_db()
        return reponse

    def citoyen_pret(self, nom='habitant', points=800, numero=NUMERO):
        utilisateur = self.habitant if nom == 'habitant' else self.citoyen(nom)
        self.donner_points(utilisateur, points)
        self.verifier_telephone(utilisateur, numero)
        return utilisateur

    def demander(self, utilisateur, points=500, moyen='orange_money', **autres):
        self.client.force_login(utilisateur)
        return self.post_json('/api/portefeuille/demandes/', {'points': points, 'moyen': moyen, **autres})

    def decider(self, demande, decision, motif=''):
        self.client.force_login(self.admin)
        return self.post_json(f'/api/gestion/paiements/{demande.pk}/', {'decision': decision, 'motif': motif})

    def portefeuille(self, utilisateur):
        self.client.force_login(utilisateur)
        return self.client.get('/api/portefeuille/').json()

    # --- Points en attente ou disponibles ---

    def test_points_en_attente_jusqu_a_la_confirmation(self):
        signalement = self.creer_signalement(utilisateur=self.habitant, statut='resolu')
        ecrire(self.habitant.pk, signalement, MouvementPoints.RESOLUTION, MouvementPoints.RESOLUTION, 60, 'Résolu')
        self.donner_points(self.habitant, 50)
        soldes = self.portefeuille(self.habitant)['soldes']
        self.assertEqual((soldes['gagnes'], soldes['en_attente'], soldes['disponibles']), (110, 60, 50))

        verifications.confirmer(signalement)
        soldes = self.portefeuille(self.habitant)['soldes']
        self.assertEqual((soldes['en_attente'], soldes['disponibles']), (0, 110))
        # Une fois disponibles, ils le restent (rouvrir ne les reprend pas)
        signalement.date_confirmation = None
        signalement.save()
        self.assertEqual(self.portefeuille(self.habitant)['soldes']['disponibles'], 110)

    def test_une_reprise_libere_les_gains_qu_elle_annule(self):
        signalement = self.creer_signalement(utilisateur=self.habitant, statut='resolu')
        ecrire(self.habitant.pk, signalement, MouvementPoints.RESOLUTION, MouvementPoints.RESOLUTION, 60, 'Résolu')
        ecrire(self.habitant.pk, signalement, MouvementPoints.RESOLUTION, MouvementPoints.RETRAIT, -60, 'Retiré')
        soldes = self.portefeuille(self.habitant)['soldes']
        self.assertEqual((soldes['gagnes'], soldes['en_attente'], soldes['disponibles']), (0, 0, 0))
        self.assertFalse(MouvementPoints.objects.filter(utilisateur=self.habitant, disponible_le=None).exists())

    # --- Téléphone vérifié ---

    def test_verification_du_telephone_par_code(self):
        self.client.force_login(self.habitant)
        reponse = self.post_json('/api/portefeuille/telephone/code/', {'telephone': '+224 620 12 34 56'})
        self.assertEqual(reponse.status_code, 200)
        code = reponse.json()['code_simule']
        self.assertEqual((len(code), reponse.json()['telephone']), (6, NUMERO))
        # Seule une empreinte est gardée en base
        self.assertNotEqual(CodeTelephone.objects.get(utilisateur=self.habitant).empreinte, code)

        faux = '000000' if code != '000000' else '111111'
        reponse = self.post_json('/api/portefeuille/telephone/verifier/', {'code': faux})
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('Encore 4 essais', reponse.json()['erreur'])
        self.assertEqual(CodeTelephone.objects.get(utilisateur=self.habitant).essais, 1)  # l'essai est bien compté
        reponse = self.post_json('/api/portefeuille/telephone/verifier/', {'code': code})
        self.assertEqual(reponse.status_code, 200)
        self.assertTrue(reponse.json()['telephone']['verifie'])
        self.habitant.refresh_from_db()
        self.assertEqual((self.habitant.telephone, self.habitant.telephone_verifie), (NUMERO, True))

        # Un numéro vérifié, un seul compte
        voisin = self.citoyen('voisin')
        self.client.force_login(voisin)
        reponse = self.post_json('/api/portefeuille/telephone/code/', {'telephone': NUMERO})
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('un seul compte', reponse.json()['erreur'])

        # Changer de numéro dans le profil : il faut le vérifier de nouveau
        self.client.force_login(self.habitant)
        self.client.post('/api/compte/profil/', {
            'username': 'habitant', 'email': 'habitant@exemple.test', 'telephone': '621000000',
        })
        self.habitant.refresh_from_db()
        self.assertFalse(self.habitant.telephone_verifie)

    def test_pas_de_code_affiche_hors_du_poste_de_developpement(self):
        self.client.force_login(self.habitant)
        with override_settings(SMS_SIMULES=False):
            reponse = self.post_json('/api/portefeuille/telephone/code/', {'telephone': NUMERO})
        self.assertEqual(reponse.status_code, 503)
        self.assertNotIn('code_simule', reponse.json())
        self.assertFalse(CodeTelephone.objects.exists())

    def test_code_expire_ou_trop_d_essais(self):
        self.client.force_login(self.habitant)
        self.post_json('/api/portefeuille/telephone/code/', {'telephone': NUMERO})
        # Pas de nouveau code avant une minute
        self.assertEqual(self.post_json('/api/portefeuille/telephone/code/', {'telephone': NUMERO}).status_code, 400)
        CodeTelephone.objects.filter(utilisateur=self.habitant).update(essais=5)
        reponse = self.post_json('/api/portefeuille/telephone/verifier/', {'code': '123456'})
        self.assertIn('plus valable', reponse.json()['erreur'])
        self.assertFalse(CodeTelephone.objects.filter(utilisateur=self.habitant).exists())

        self.assertEqual(self.post_json('/api/portefeuille/telephone/code/', {'telephone': '12'}).status_code, 400)
        # Les agents ne vérifient pas de numéro (pas de paiement)
        self.client.force_login(self.admin_service())
        self.assertEqual(self.post_json('/api/portefeuille/telephone/code/', {'telephone': NUMERO}).status_code, 403)

    # --- Demandes ---

    def test_conditions_d_une_demande(self):
        self.donner_points(self.habitant, 800)
        # Téléphone pas vérifié
        reponse = self.demander(self.habitant)
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('téléphone vérifié', reponse.json()['erreur'])
        self.verifier_telephone(self.habitant)

        self.assertIn('au moins 500', self.demander(self.habitant, points=400).json()['erreur'])
        self.assertIn('800 points disponibles', self.demander(self.habitant, points=900).json()['erreur'])
        self.assertEqual(self.demander(self.habitant, moyen='virement').status_code, 400)
        self.assertEqual(self.demander(self.habitant, moyen='cagnotte').status_code, 400)  # sans quartier

        reponse = self.demander(self.habitant, points=600)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        corps = reponse.json()
        self.assertEqual(corps['en_cours']['montant'], 6000)
        self.assertEqual((corps['soldes']['disponibles'], corps['soldes']['reserves']), (200, 600))
        self.assertTrue(Notification.objects.filter(destinataire=self.admin, type='paiement').exists())
        # Une seule demande à la fois
        self.donner_points(self.habitant, 500)
        self.assertIn('déjà en attente', self.demander(self.habitant).json()['erreur'])

        # Email non confirmé : pas de demande
        autre = self.citoyen_pret('autre', numero='622000000')
        autre.email_verifie = False
        autre.save()
        self.assertIn('email confirmée', self.demander(autre).json()['erreur'])

    def test_les_agents_ne_demandent_pas_de_paiement(self):
        agent = self.admin_service()
        self.donner_points(agent, 800)
        self.assertEqual(self.demander(agent).status_code, 403)
        self.assertFalse(self.portefeuille(agent)['citoyen'])

    def test_annulation_par_le_citoyen(self):
        self.citoyen_pret()
        self.demander(self.habitant)
        demande = DemandePaiement.objects.get()
        reponse = self.post_json(f'/api/portefeuille/demandes/{demande.pk}/annulation/')
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse.json()['soldes']['disponibles'], 800)
        demande.refresh_from_db()
        self.assertEqual(demande.etat, 'annulee')
        self.assertEqual(self.post_json(f'/api/portefeuille/demandes/{demande.pk}/annulation/').status_code, 400)
        # La demande d'un autre : introuvable
        self.client.force_login(self.citoyen('curieux'))
        self.assertEqual(self.post_json(f'/api/portefeuille/demandes/{demande.pk}/annulation/').status_code, 404)

    # --- Validation par l'administrateur général ---

    def test_validation_par_l_administrateur_general(self):
        self.citoyen_pret()
        self.demander(self.habitant, points=500, moyen='mtn_momo')
        demande = DemandePaiement.objects.get()

        # Les agents n'ont pas accès aux paiements
        self.client.force_login(self.admin_service())
        self.assertEqual(self.client.get('/api/gestion/paiements/').status_code, 403)
        self.assertEqual(self.post_json(f'/api/gestion/paiements/{demande.pk}/', {'decision': 'valider'}).status_code, 403)

        self.client.force_login(self.admin)
        liste = self.client.get('/api/gestion/paiements/').json()
        self.assertEqual(liste['compteurs']['en_attente'], 1)
        ligne = liste['demandes'][0]
        self.assertEqual((ligne['telephone'], ligne['blocages'], ligne['alertes']), (NUMERO, [], []))

        reponse = self.decider(demande, 'valider')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        demande.refresh_from_db()
        self.assertEqual((demande.etat, demande.traitee_par), ('payee', self.admin))
        self.assertRegex(demande.reference, r'^SIM-MM-\d{6}-\d{5}$')
        self.assertEqual(reponse.json()['budget']['verse'], 5000)
        notification = Notification.objects.get(destinataire=self.habitant, type='paiement')
        self.assertIn('simulé', notification.titre)
        self.assertIn('aucun argent réel', notification.message)
        soldes = self.portefeuille(self.habitant)['soldes']
        self.assertEqual((soldes['disponibles'], soldes['payes'], soldes['verse_gnf']), (300, 500, 5000))
        # Déjà traitée
        self.assertEqual(self.decider(demande, 'valider').status_code, 400)

    def test_refus_avec_motif(self):
        self.citoyen_pret()
        self.demander(self.habitant)
        demande = DemandePaiement.objects.get()
        self.assertEqual(self.decider(demande, 'refuser', motif='').status_code, 400)
        self.assertEqual(self.decider(demande, 'refuser', motif='Doublons répétés ce mois-ci').status_code, 200)
        demande.refresh_from_db()
        self.assertEqual((demande.etat, demande.motif_refus), ('refusee', 'Doublons répétés ce mois-ci'))
        notification = Notification.objects.get(destinataire=self.habitant, type='paiement')
        self.assertIn('Doublons répétés', notification.message)
        self.assertEqual(self.portefeuille(self.habitant)['soldes']['disponibles'], 800)

    def test_budget_du_mois_epuise(self):
        reglages = Reglages.charger()
        reglages.budget_mensuel = 4000
        reglages.save()
        self.citoyen_pret()
        self.demander(self.habitant)  # 5 000 GNF
        self.assertTrue(self.portefeuille(self.habitant)['budget_epuise'])
        demande = DemandePaiement.objects.get()
        reponse = self.decider(demande, 'valider')
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('attendra le mois prochain', reponse.json()['erreur'])
        demande.refresh_from_db()
        self.assertEqual(demande.etat, 'en_attente')

        # Le mois suivant, le budget repart de zéro
        reglages.budget_mensuel = 6000
        reglages.save()
        DemandePaiement.objects.create(
            utilisateur=self.citoyen('ancien'), points=500, valeur_point=10, montant=5000, moyen='credit',
            etat='payee', date_traitement=timezone.now() - timedelta(days=40),
        )
        self.assertEqual(self.decider(demande, 'valider').status_code, 200)

    def test_fiabilite_insuffisante(self):
        self.citoyen_pret()
        self.demander(self.habitant)
        demande = DemandePaiement.objects.get()
        # La fiabilité baisse avant la validation (2 résolus sur 10 jugés)
        self.habitant.nb_resolus, self.habitant.nb_juges = 2, 10
        self.habitant.save()
        reponse = self.decider(demande, 'valider')
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('fiabilité est tombée à 20 %', reponse.json()['erreur'])
        self.assertEqual(self.decider(demande, 'refuser', motif='Fiabilité trop basse').status_code, 200)
        # Et une nouvelle demande est impossible
        reponse = self.demander(self.habitant)
        self.assertIn('fiabilité', reponse.json()['erreur'].lower())

    def test_alerte_toujours_le_meme_agent_sans_blocage(self):
        agent = self.admin_service('agent_unique')
        resolu = StatutSignalement.objects.get(code='resolu')
        for _ in range(5):
            s = self.creer_signalement(utilisateur=self.habitant, statut='resolu')
            HistoriqueStatut.objects.create(signalement=s, nouveau_statut=resolu, admin=agent)
        self.citoyen_pret()
        self.demander(self.habitant)
        self.client.force_login(self.admin)
        ligne = self.client.get('/api/gestion/paiements/').json()['demandes'][0]
        self.assertEqual(len(ligne['alertes']), 1)
        self.assertIn('5 de ses 5 problèmes résolus', ligne['alertes'][0]['texte'])
        self.assertIn('agent_unique', ligne['alertes'][0]['texte'])
        self.assertEqual(ligne['blocages'], [])
        self.assertEqual(self.decider(DemandePaiement.objects.get(), 'valider').status_code, 200)

    # --- Réglages, relevé, transparence ---

    def test_reglages_par_l_administrateur(self):
        self.client.force_login(self.admin)
        reponse = self.post_json('/api/gestion/paiements/reglages/', {'valeur_point': 20, 'seuil_points': 300})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['reglages']['modifie_par'], 'chef')
        self.assertEqual(self.post_json('/api/gestion/paiements/reglages/', {'seuil_points': 10}).status_code, 400)
        self.assertEqual(self.post_json('/api/gestion/paiements/reglages/', {'valeur_point': 'dix'}).status_code, 400)
        self.client.force_login(self.admin_service())
        self.assertEqual(self.post_json('/api/gestion/paiements/reglages/', {'valeur_point': 5}).status_code, 403)

        self.citoyen_pret()
        reponse = self.demander(self.habitant, points=300)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['en_cours']['montant'], 6000)

    def test_releve_pdf_du_mois(self):
        self.citoyen_pret()
        self.client.force_login(self.habitant)
        mois = self.client.get('/api/portefeuille/').json()['releves'][0]['mois']
        reponse = self.client.get(f'/api/portefeuille/releve/?mois={mois}')
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse['Content-Type'], 'application/pdf')
        self.assertTrue(reponse.content.startswith(b'%PDF'))
        self.assertEqual(self.client.get('/api/portefeuille/releve/?mois=1999-01').status_code, 404)

    def test_total_verse_sur_la_page_transparence(self):
        self.citoyen_pret()
        self.demander(self.habitant, points=500, moyen='cagnotte', quartier=self.creer_signalement().quartier_id)
        self.decider(DemandePaiement.objects.get(), 'valider')
        bilan = self.client.get('/api/transparence/').json()['remuneration']
        self.assertTrue(bilan['simulation'])
        self.assertEqual((bilan['total'], bilan['dons'], bilan['citoyens']), (5000, 5000, 1))
        self.assertEqual(bilan['par_mois'][-1]['total'], 5000)
        self.assertEqual(len(bilan['par_mois']), 12)
        self.assertEqual(bilan['cagnottes'][0]['total'], 5000)
