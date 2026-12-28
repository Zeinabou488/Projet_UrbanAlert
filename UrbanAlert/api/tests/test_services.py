# ==========================================
# TESTS : SERVICES PAR CATÉGORIE, DÉLAIS, DOUBLONS, NOTIFICATIONS
# et correctifs du pen test du 14/12/2026.
# ==========================================

import time
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from interactions.models import Commentaire, Vote
from moderation.models import ActionModeration
from notifications.models import Notification
from signalements.models import PhotoSignalement, Signalement
from utilisateurs.models import Role, Utilisateur, ROLE_AGENT, ROLE_ADMINISTRATEUR
from .base import MOT_DE_PASSE, ApiTestCase, image_jpeg, image_png


class ServicesTests(ApiTestCase):
    """Chaque service ne traite que sa catégorie ; lecture seule ailleurs."""

    def setUp(self):
        super().setUp()
        self.routes = self.categorie('Routes et voirie')
        self.eau = self.categorie('Eau potable')
        self.agent_routes = self.admin_service('voirie', self.routes)
        self.agent_eau = self.admin_service('eau', self.eau)
        self.nid = self.creer_signalement(sous_categorie=self.sous_categorie("Nid-de-poule ou chaussée dégradée"))
        self.fuite = self.creer_signalement(
            titre='Fuite rue KA-020', sous_categorie=self.sous_categorie("Fuite sur une conduite")
        )

    def test_file_de_traitement_limitee_au_service(self):
        self.client.force_login(self.agent_routes)
        reponse = self.client.get('/api/gestion/signalements/').json()
        self.assertEqual([s['id'] for s in reponse['resultats']], [self.nid.pk])
        self.assertEqual(reponse['compteurs']['total'], 1)

    def test_compteurs_suivent_le_perimetre_affiche(self):
        self.client.force_login(self.agent_routes)
        reponse = self.client.get('/api/gestion/signalements/?perimetre=tous').json()
        self.assertEqual(reponse['compteurs']['total'], 2)

    def test_autres_services_en_lecture_seule(self):
        self.client.force_login(self.agent_routes)
        liste = self.client.get('/api/gestion/signalements/?perimetre=tous').json()['resultats']
        droits = {s['id']: s['peut_agir'] for s in liste}
        self.assertEqual(droits, {self.nid.pk: True, self.fuite.pk: False})

        detail = self.client.get(f'/api/gestion/signalements/{self.fuite.pk}/').json()
        self.assertFalse(detail['peut_agir'])
        self.assertIsNone(detail['actions'])

        reponse = self.post_json(f'/api/gestion/signalements/{self.fuite.pk}/statut/', {'statut': 'en_cours'})
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(reponse.json()['code'], 'hors_service')
        self.fuite.refresh_from_db()
        self.assertEqual(self.fuite.statut.code, 'en_attente')

    def test_administrateur_agit_partout(self):
        self.client.force_login(self.administrateur())
        reponse = self.post_json(f'/api/gestion/signalements/{self.fuite.pk}/statut/', {'statut': 'en_cours'})
        self.assertEqual(reponse.status_code, 200)

    def test_tableau_de_bord_du_service(self):
        self.client.force_login(self.agent_eau)
        tableau = self.client.get('/api/gestion/tableau-de-bord/').json()
        self.assertEqual(tableau['service']['nom'], 'Eau potable')
        self.assertEqual(tableau['compteurs']['total'], 1)
        self.assertNotIn('services', tableau)

    def test_tableau_de_bord_general_liste_les_9_services(self):
        self.client.force_login(self.administrateur())
        tableau = self.client.get('/api/gestion/tableau-de-bord/').json()
        self.assertEqual(len(tableau['services']), 9)
        routes = next(s for s in tableau['services'] if s['nom'] == 'Routes et voirie')
        self.assertEqual(routes['agents'], 1)

    def test_agent_sans_service_n_a_pas_acces(self):
        sans_service = Utilisateur.objects.create_user('orphelin', 'o@exemple.test', MOT_DE_PASSE)
        sans_service.role = Role.objects.get(nom=ROLE_AGENT)
        sans_service.save()
        self.client.force_login(sans_service)
        self.assertEqual(self.client.get('/api/gestion/tableau-de-bord/').status_code, 403)

    def test_priorite_et_urgence_decidees_par_le_service(self):
        self.client.force_login(self.agent_routes)
        url = f'/api/gestion/signalements/{self.nid.pk}/priorite/'
        reponse = self.post_json(url, {'priorite': 'eleve', 'urgence': True})
        self.assertEqual(reponse.json()['priorite']['code'], 'eleve')
        self.assertTrue(reponse.json()['urgence'])
        self.assertEqual(ActionModeration.objects.get().type_action, 'priorite')
        # Hors de son service : interdit
        reponse = self.post_json(f'/api/gestion/signalements/{self.fuite.pk}/priorite/', {'priorite': 'eleve', 'urgence': False})
        self.assertEqual(reponse.status_code, 403)

    def test_transfert_vers_le_bon_service(self):
        self.client.force_login(self.agent_routes)
        url = f'/api/gestion/signalements/{self.nid.pk}/transfert/'
        self.assertEqual(self.post_json(url, {'sous_categorie': self.sous_categorie("Fuite sur une conduite").pk}).status_code, 400)
        reponse = self.post_json(url, {
            'sous_categorie': self.sous_categorie("Fuite sur une conduite").pk,
            'motif': "C'est une conduite SEG qui a cassé la chaussée",
        })
        self.assertEqual(reponse.status_code, 200)
        self.assertFalse(reponse.json()['peut_agir'])  # n'est plus de son ressort
        self.nid.refresh_from_db()
        self.assertEqual(self.nid.sous_categorie.categorie, self.eau)
        # Le service de l'eau est prévenu ; la voirie ne peut plus agir
        self.assertTrue(Notification.objects.filter(destinataire=self.agent_eau, type='transfert').exists())
        reponse = self.post_json(f'/api/gestion/signalements/{self.nid.pk}/statut/', {'statut': 'en_cours'})
        self.assertEqual(reponse.status_code, 403)

    def test_masquage_de_commentaire_journalise(self):
        commentaire = Commentaire.objects.create(
            utilisateur=self.citoyen(), signalement=self.nid, contenu='Message insultant'
        )
        self.client.force_login(self.agent_routes)
        url = f'/api/gestion/commentaires/{commentaire.pk}/masquer/'
        self.assertEqual(self.post_json(url, {'masque': True}).status_code, 400)  # motif obligatoire
        self.assertTrue(self.post_json(url, {'masque': True, 'motif': 'Insulte'}).json()['masque'])
        action = ActionModeration.objects.get(type_action='masquage')
        self.assertIn('Insulte', action.motif)
        self.assertEqual(action.admin, self.agent_routes)

    def test_booleens_lus_strictement(self):
        commentaire = Commentaire.objects.create(
            utilisateur=self.citoyen(), signalement=self.nid, contenu='Bonjour'
        )
        self.client.force_login(self.agent_routes)
        url = f'/api/gestion/commentaires/{commentaire.pk}/masquer/'
        # « false » en texte ne masque plus le commentaire
        self.assertFalse(self.client.post(url, {'masque': 'false'}).json()['masque'])
        self.assertEqual(self.client.post(url, {'masque': 'peut-être'}).status_code, 400)


class ResolutionTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.soutien = self.citoyen('soutien')
        self.signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours')
        Vote.objects.create(utilisateur=self.soutien, signalement=self.signalement)
        self.client.force_login(self.admin_service())
        self.url = f'/api/gestion/signalements/{self.signalement.pk}/statut/'

    def test_photo_apres_obligatoire(self):
        reponse = self.post_json(self.url, {'statut': 'resolu'})
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('photo', reponse.json()['erreur'])

    def test_resolution_avec_photo_previent_auteur_et_soutiens(self):
        with self.captureOnCommitCallbacks(execute=True):
            reponse = self.client.post(self.url, {'statut': 'resolu', 'note': 'Rebouché', 'photos': image_jpeg()})
        self.assertEqual(reponse.status_code, 200)
        photo = PhotoSignalement.objects.get(signalement=self.signalement)
        self.assertEqual(photo.moment, 'apres')
        # Auteur et premiers soutiens : une seule notification, « Est-ce vraiment réparé ? »
        destinataires = set(Notification.objects.filter(type='verification').values_list('destinataire__username', flat=True))
        self.assertEqual(destinataires, {'auteur', 'soutien'})
        self.assertFalse(Notification.objects.filter(type='statut').exists())
        self.assertEqual(len(mail.outbox), 2)

    def test_image_piegee_refusee_sans_etre_decodee(self):
        for largeur in (13000, 7000):  # au-delà de 2 × la limite, puis juste au-dessus
            debut = time.monotonic()
            reponse = self.client.post(self.url, {'statut': 'resolu', 'photos': image_png(largeur, largeur)})
            self.assertEqual(reponse.status_code, 400)
            self.assertIn('trop grande', reponse.json()['erreur'])
            self.assertLess(time.monotonic() - debut, 3)


class SoumissionTests(ApiTestCase):

    def test_le_citoyen_ne_choisit_ni_priorite_ni_urgence(self):
        agent = self.admin_service()
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(
            priorite='eleve', est_urgence='on',
            sous_categorie=self.sous_categorie("Trottoir dégradé ou absent").pk,
        ))
        self.assertEqual(reponse.status_code, 201)
        signalement = Signalement.objects.get(pk=reponse.json()['id'])
        self.assertEqual(signalement.priorite, 'faible')  # priorité de départ de la sous-catégorie
        self.assertFalse(signalement.est_urgence)
        attendu = signalement.date_creation + timedelta(days=60)
        self.assertAlmostEqual(signalement.date_echeance, attendu, delta=timedelta(seconds=5))
        # Le service est prévenu
        self.assertTrue(Notification.objects.filter(destinataire=agent, type='nouveau').exists())

    def test_description_limitee_a_3000_caracteres(self):
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(description='x' * 3001))
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('description', reponse.json()['champs'])

    def test_sous_categorie_sensible_non_publiee(self):
        auteur = self.citoyen('auteur')
        self.client.force_login(auteur)
        cas = self.sous_categorie("Cas suspects de maladie contagieuse")
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(sous_categorie=cas.pk))
        self.assertFalse(reponse.json()['publie'])
        pk = reponse.json()['id']
        self.assertEqual(self.client.get(f'/api/signalements/{pk}/').status_code, 200)  # l'auteur le voit

        self.client.force_login(self.citoyen('voisin'))
        self.assertEqual(self.client.get(f'/api/signalements/{pk}/').status_code, 404)
        self.assertEqual(self.client.get('/api/signalements/').json()['pagination']['total'], 0)

        self.client.force_login(self.admin_service('sante', cas.categorie))
        self.assertEqual(self.client.get(f'/api/signalements/{pk}/').status_code, 200)

    def test_signalements_proches_proposes(self):
        nid = self.sous_categorie("Nid-de-poule ou chaussée dégradée")
        proche = self.creer_signalement(sous_categorie=nid, latitude='9.550300', longitude='-13.650000')
        self.creer_signalement(sous_categorie=nid, latitude='9.560000', longitude='-13.650000')  # ~1 km
        self.creer_signalement(
            sous_categorie=self.sous_categorie("Fuite sur une conduite"),
            latitude='9.550100', longitude='-13.650000',
        )  # autre catégorie
        reponse = self.client.get(
            f'/api/signalements/proches/?lat=9.55&lng=-13.65&categorie={nid.categorie_id}'
        ).json()
        self.assertEqual([s['id'] for s in reponse['resultats']], [proche.pk])
        self.assertLess(reponse['resultats'][0]['distance_m'], 50)


class DoublonTests(ApiTestCase):

    def test_doublon_rejete_et_soutiens_transferes(self):
        nid = self.sous_categorie("Nid-de-poule ou chaussée dégradée")
        original = self.creer_signalement(sous_categorie=nid, utilisateur=self.citoyen('premier'))
        second = self.citoyen('second')
        copie = self.creer_signalement(sous_categorie=nid, utilisateur=second)
        self.client.force_login(self.admin_service())
        reponse = self.post_json(f'/api/gestion/signalements/{copie.pk}/doublon/', {'original': original.pk})
        self.assertEqual(reponse.json()['statut']['code'], 'rejete')
        self.assertEqual(reponse.json()['doublon_de']['id'], original.pk)
        self.assertTrue(Vote.objects.filter(utilisateur=second, signalement=original).exists())
        self.assertTrue(Notification.objects.filter(destinataire=second, type='doublon').exists())

    def test_doublon_de_lui_meme_refuse(self):
        signalement = self.creer_signalement()
        self.client.force_login(self.admin_service())
        reponse = self.post_json(f'/api/gestion/signalements/{signalement.pk}/doublon/', {'original': signalement.pk})
        self.assertEqual(reponse.status_code, 400)


class AnonymatTests(ApiTestCase):

    def test_auteur_anonyme_non_trahi_par_son_commentaire(self):
        auteur = self.citoyen('auteur_discret')
        signalement = self.creer_signalement(utilisateur=auteur, est_anonyme=True)
        Commentaire.objects.create(utilisateur=auteur, signalement=signalement, contenu='Toujours là')
        for compte in (None, self.admin_service()):
            if compte:
                self.client.force_login(compte)
            detail = self.client.get(f'/api/signalements/{signalement.pk}/').json()
            self.assertIsNone(detail['auteur'])
            self.assertEqual(detail['commentaires'][0]['auteur']['username'], 'Auteur du signalement')
        # L'administrateur général peut voir l'identité (abus)
        self.client.force_login(self.administrateur())
        detail = self.client.get(f'/api/signalements/{signalement.pk}/').json()
        self.assertEqual(detail['commentaires'][0]['auteur']['username'], 'auteur_discret')


class CompteTests(ApiTestCase):

    def test_nouvel_email_confirme_par_lien(self):
        utilisateur = self.citoyen('marie')
        self.client.force_login(utilisateur)
        reponse = self.client.post('/api/compte/profil/', {
            'username': 'marie', 'email': 'marie.nouvelle@exemple.test', 'telephone': '620000000',
        })
        self.assertEqual(reponse.json()['email_a_confirmer'], 'marie.nouvelle@exemple.test')
        utilisateur.refresh_from_db()
        self.assertEqual(utilisateur.email, 'marie@exemple.test')  # pas encore changé
        self.assertEqual(mail.outbox[-1].to, ['marie.nouvelle@exemple.test'])

        jeton = mail.outbox[-1].body.split('/compte/email/')[1].split()[0]
        self.assertEqual(self.post_json('/api/compte/email/confirmer/', {'jeton': jeton}).status_code, 200)
        utilisateur.refresh_from_db()
        self.assertEqual(utilisateur.email, 'marie.nouvelle@exemple.test')
        # Le lien ne sert qu'une fois
        self.assertEqual(self.post_json('/api/compte/email/confirmer/', {'jeton': jeton}).status_code, 400)

    def test_jeton_falsifie_refuse(self):
        self.assertEqual(self.post_json('/api/compte/email/confirmer/', {'jeton': 'abc:def'}).status_code, 400)

    def test_preference_emails(self):
        utilisateur = self.citoyen('paul')
        self.client.force_login(utilisateur)
        self.client.post('/api/compte/profil/', {
            'username': 'paul', 'email': 'paul@exemple.test', 'telephone': '620000000',
            'recevoir_emails': 'false',
        })
        utilisateur.refresh_from_db()
        self.assertFalse(utilisateur.recevoir_emails)

    def test_administrateur_cree_un_agent(self):
        self.client.force_login(Utilisateur.objects.create_superuser('chef', 'chef@exemple.test', MOT_DE_PASSE))
        agent_role = Role.objects.get(nom=ROLE_AGENT)
        donnees = {
            'username': 'agent_voirie', 'email': 'voirie@exemple.test',
            'role': agent_role.pk, 'password1': 'Voirie-2026-Conakry', 'password2': 'Voirie-2026-Conakry',
        }
        sans_service = self.post_json('/api/gestion/utilisateurs/', donnees)
        self.assertEqual(sans_service.status_code, 400)
        self.assertIn('service', sans_service.json()['champs'])

        donnees['service'] = self.categorie('Routes et voirie').pk
        reponse = self.post_json('/api/gestion/utilisateurs/', donnees)
        self.assertEqual(reponse.status_code, 201)
        self.assertEqual(reponse.json()['service']['nom'], 'Routes et voirie')
        cree = Utilisateur.objects.get(username='agent_voirie')
        self.assertTrue(cree.est_agent and cree.email_verifie)
        # L'agent se connecte avec le mot de passe donné
        self.client.logout()
        connexion = self.post_json('/api/compte/connexion/', {'username': 'agent_voirie', 'password': 'Voirie-2026-Conakry'})
        self.assertTrue(connexion.json()['utilisateur']['est_agent'])

    def test_seul_un_superutilisateur_nomme_un_administrateur(self):
        self.client.force_login(self.administrateur())
        reponse = self.post_json('/api/gestion/utilisateurs/', {
            'username': 'nouveau_chef', 'email': 'nc@exemple.test',
            'role': Role.objects.get(nom=ROLE_ADMINISTRATEUR).pk,
            'password1': 'Chef-2026-Conakry', 'password2': 'Chef-2026-Conakry',
        })
        self.assertEqual(reponse.status_code, 403)


class DelaisTests(ApiTestCase):

    def test_le_service_regle_ses_delais(self):
        agent = self.admin_service()
        self.client.force_login(agent)
        categories = self.client.get('/api/gestion/delais/').json()['categories']
        self.assertEqual([c['nom'] for c in categories], ['Routes et voirie'])
        nid = self.sous_categorie("Nid-de-poule ou chaussée dégradée")
        reponse = self.post_json(f'/api/gestion/delais/{nid.pk}/', {'delai_jours': 21, 'priorite_defaut': 'eleve'})
        self.assertEqual(reponse.json()['delai_jours'], 21)
        fuite = self.sous_categorie("Fuite sur une conduite")
        self.assertEqual(self.post_json(f'/api/gestion/delais/{fuite.pk}/', {'delai_jours': 2}).status_code, 403)
        self.assertEqual(self.post_json(f'/api/gestion/delais/{nid.pk}/', {'delai_jours': 0}).status_code, 400)

    def test_administrateur_regle_tout(self):
        self.client.force_login(self.administrateur())
        self.assertEqual(len(self.client.get('/api/gestion/delais/').json()['categories']), 9)

    def test_alerte_des_retards_une_seule_fois(self):
        agent = self.admin_service()
        signalement = self.creer_signalement()
        Signalement.objects.filter(pk=signalement.pk).update(date_echeance=timezone.now() - timedelta(days=2))
        call_command('alerter_retards', stdout=StringIO())
        call_command('alerter_retards', stdout=StringIO())
        self.assertEqual(Notification.objects.filter(destinataire=agent, type='retard').count(), 1)


class PublicTests(ApiTestCase):

    def test_transparence(self):
        self.creer_signalement(statut='resolu', date_resolution=timezone.now())
        donnees = self.client.get('/api/transparence/').json()
        self.assertEqual(len(donnees['services']), 9)
        self.assertEqual((len(donnees['regions']), len(donnees['communes'])), (8, 38))
        self.assertEqual(donnees['global']['resolus'], 1)

    def test_carte_regroupe_les_points_proches(self):
        for i in range(12):
            self.creer_signalement(latitude=f'9.55{i:02d}00', longitude='-13.650000')
        with mock.patch('api.vues_publiques.POINTS_SANS_REGROUPEMENT', 5):
            reponse = self.client.get('/api/signalements/carte/?zoom=12').json()
        self.assertEqual(reponse['total'], 12)
        self.assertEqual(sum(g['nb'] for g in reponse['groupes']) + len(reponse['points']), 12)
        self.assertTrue(reponse['groupes'])
        # Zone affichée sans signalement
        vide = self.client.get('/api/signalements/carte/?sud=9.70&nord=9.75&ouest=-13.60&est=-13.55').json()
        self.assertEqual(vide['total'], 0)

    def test_notification_lue_seulement_a_l_ouverture(self):
        citoyen = self.citoyen()
        premiere = Notification.objects.create(destinataire=citoyen, type='statut', titre='Test')
        Notification.objects.create(destinataire=citoyen, type='statut', titre='Autre')
        autrui = Notification.objects.create(destinataire=self.citoyen('autre'), type='statut', titre='Pas à lui')
        self.client.force_login(citoyen)
        self.assertEqual(self.client.get('/api/session/').json()['utilisateur']['notifications_non_lues'], 2)
        # Ouvrir une notification ne marque qu'elle
        self.assertEqual(self.post_json(f'/api/notifications/{premiere.pk}/ouverte/', {}).json()['non_lues'], 1)
        # Plus de « tout marquer comme lu »
        self.assertEqual(self.post_json('/api/notifications/lues/', {}).status_code, 404)
        # Ouvrir la notification d'un autre compte ne change rien
        self.post_json(f'/api/notifications/{autrui.pk}/ouverte/', {})
        autrui.refresh_from_db()
        self.assertFalse(autrui.lue)

    def test_un_agent_ne_peut_pas_signaler(self):
        self.client.force_login(self.admin_service())
        reponse = self.client.post('/api/signalements/', {'titre': 'Essai'})
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(Signalement.objects.count(), 0)

    def test_mes_signalements_montre_les_retires_avec_le_motif(self):
        auteur = self.citoyen('auteur')
        signalement = self.creer_signalement(utilisateur=auteur)
        self.client.force_login(self.admin_service())
        self.post_json(f'/api/gestion/signalements/{signalement.pk}/moderation/', {'action': 'suppression', 'motif': 'Photo sans rapport'})
        self.client.force_login(auteur)
        mes = self.client.get('/api/mes-signalements/').json()
        self.assertTrue(mes['resultats'][0]['supprime'])
        self.assertEqual(mes['resultats'][0]['motif_suppression'], 'Photo sans rapport')
        retrait = Notification.objects.get(destinataire=auteur, type='suppression')
        # Le lien mène à une vraie page de l'application
        self.assertEqual(retrait.lien, '/mes-signalements')
