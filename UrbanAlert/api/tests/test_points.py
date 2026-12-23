# Tests du système de points, de fiabilité, de niveaux et de badges :
# barème, une seule fois par signalement, aucun point retiré (retrait,
# rejet, doublon), anciennes pénalités rendues, confirmations des 5
# premiers, signalement exemplaire, quartier peu couvert, séries, bonus de
# niveau, badges, classements par période et par zone, recalcul.

from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from interactions.models import Vote
from localisation.models import Quartier
from notifications.models import Notification
from points.models import BadgeObtenu, MouvementPoints
from points.services import ajuster_utilisateur, bareme, fiabilite, niveau, quartier_peu_couvert, series
from signalements.models import Signalement
from utilisateurs.models import ROLE_ADMINISTRATEUR

from .base import ApiTestCase, creer_utilisateur, image_jpeg


class PointsTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.agent_voirie = self.admin_service()

    def resoudre(self, signalement):
        self.client.force_login(self.agent_voirie)
        reponse = self.client.post(
            f'/api/gestion/signalements/{signalement.pk}/statut/',
            {'statut': 'resolu', 'note': 'Travaux terminés', 'photos': image_jpeg()},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)

    def moderer(self, signalement, action, motif='Faux signalement'):
        self.client.force_login(self.agent_voirie)
        reponse = self.post_json(
            f'/api/gestion/signalements/{signalement.pk}/moderation/', {'action': action, 'motif': motif},
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)

    def points_de(self, utilisateur):
        utilisateur.refresh_from_db()
        return utilisateur.points

    def resolus_en_masse(self, nombre, **champs):
        """Signalements déjà résolus (données existantes), puis recalcul."""
        for _ in range(nombre):
            self.creer_signalement(utilisateur=self.auteur, statut='resolu', **champs)
        call_command('recalculer_points', stdout=StringIO())

    # --- Barème ---

    def test_resolution_rapporte_selon_la_gravite(self):
        grave = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='eleve', est_urgence=True)
        self.resoudre(grave)
        self.assertEqual(self.points_de(self.auteur), 75)  # élevée 50 + urgence 25
        mouvement = MouvementPoints.objects.get(utilisateur=self.auteur, signalement=grave)
        self.assertEqual((mouvement.motif, mouvement.nature, mouvement.points), ('resolution', 'resolution', 75))
        # Prévenu dans le site (pas d'email), avec le badge du premier problème résolu
        notification = Notification.objects.get(destinataire=self.auteur, type='points')
        self.assertIn('+75 points', notification.titre)
        self.assertIn('Premier problème résolu', notification.message)
        self.assertTrue(BadgeObtenu.objects.filter(utilisateur=self.auteur, code='premier_resolu').exists())
        # La session porte les points et le niveau (par nombre de résolus : 1)
        self.client.force_login(self.auteur)
        moi = self.client.get('/api/session/').json()['utilisateur']
        self.assertEqual((moi['points'], moi['niveau']['code'], moi['gagne_des_points']), (75, 'habitant', True))
        self.assertEqual(moi['niveau']['suivant']['manque'], 19)

    def test_bareme_faible_et_moyenne(self):
        self.resoudre(self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='faible'))
        self.resoudre(self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='moyen'))
        self.assertEqual(self.points_de(self.auteur), 35)

    def test_quartier_peu_couvert_multiplie_par_un_et_demi(self):
        quartiers = list(Quartier.objects.all()[:2])
        for _ in range(4):
            self.creer_signalement(quartier=quartiers[0])
        maintenant = timezone.now() + timedelta(seconds=1)
        self.assertFalse(quartier_peu_couvert(quartiers[0].pk, maintenant))
        self.assertTrue(quartier_peu_couvert(quartiers[1].pk, maintenant))
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', quartier_peu_couvert=True)
        self.assertEqual(bareme(signalement), 38)  # 25 × 1,5 arrondi
        self.resoudre(signalement)
        self.assertEqual(self.points_de(self.auteur), 38)
        self.assertIn('quartier peu couvert', MouvementPoints.objects.get(signalement=signalement).libelle)

    def test_une_seule_fois_meme_rouvert_puis_resolu(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='moyen')
        self.resoudre(signalement)
        url = f'/api/gestion/signalements/{signalement.pk}/statut/'
        self.assertEqual(self.post_json(url, {'statut': 'en_cours', 'note': 'Le trou est revenu'}).status_code, 200)
        self.assertEqual(self.points_de(self.auteur), 25)  # rouvert : il garde ses points
        self.assertEqual(self.post_json(url, {'statut': 'resolu', 'note': 'Refait'}).status_code, 200)
        self.assertEqual(self.points_de(self.auteur), 25)
        self.assertEqual(MouvementPoints.objects.filter(utilisateur=self.auteur, signalement=signalement).count(), 1)

    # --- On ne retire jamais de points ---

    def test_retrait_annule_les_gains_sans_penalite_puis_restauration(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='moyen')
        autre = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', priorite='faible')
        self.resoudre(signalement)
        self.resoudre(autre)
        self.moderer(signalement, 'suppression')
        # Seuls les 25 points de ce signalement sont annulés, rien de plus
        self.assertEqual(self.points_de(self.auteur), 10)
        retrait = MouvementPoints.objects.get(utilisateur=self.auteur, motif='retrait')
        self.assertEqual(retrait.points, -25)

        # Remis en ligne depuis l'administration Django : tout est rétabli
        superutilisateur = creer_utilisateur('racine', is_staff=True, is_superuser=True)
        self.client.force_login(superutilisateur)
        reponse = self.client.post(
            reverse('admin:signalements_signalement_changelist'),
            {'action': 'restaurer', '_selected_action': [signalement.pk]},
        )
        self.assertEqual(reponse.status_code, 302)
        self.assertEqual(self.points_de(self.auteur), 35)
        self.assertTrue(MouvementPoints.objects.filter(motif='restauration', points=25).exists())

    def test_retrait_d_un_signalement_non_resolu_ne_coute_rien(self):
        signalement = self.creer_signalement(utilisateur=self.auteur)
        self.moderer(signalement, 'suppression')
        self.assertEqual(self.points_de(self.auteur), 0)
        self.assertFalse(MouvementPoints.objects.exists())
        self.auteur.refresh_from_db()
        self.assertEqual(self.auteur.nb_juges, 1)  # compte dans la fiabilité

    def test_anciennes_penalites_rendues_au_recalcul(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, date_suppression=timezone.now())
        MouvementPoints.objects.create(
            utilisateur=self.auteur, signalement=signalement, motif='retrait', points=-25, libelle='Ancienne pénalité',
        )
        self.auteur.points = -25
        self.auteur.save(update_fields=['points'])
        for _ in range(2):
            call_command('recalculer_points', stdout=StringIO())
        self.assertEqual(self.points_de(self.auteur), 0)
        correction = MouvementPoints.objects.get(motif='correction')
        self.assertEqual(correction.points, 25)
        self.assertIn('Fin des pénalités', correction.libelle)

    def test_rejet_ne_coute_rien_mais_compte_dans_la_fiabilite(self):
        signalement = self.creer_signalement(utilisateur=self.auteur)
        self.moderer(signalement, 'rejet', 'Hors de la compétence de la ville')
        self.assertEqual(self.points_de(self.auteur), 0)
        self.assertFalse(MouvementPoints.objects.exists())
        self.auteur.refresh_from_db()
        self.assertEqual((self.auteur.nb_resolus, self.auteur.nb_juges), (0, 1))

    def test_doublon_ne_coute_rien_ni_en_points_ni_en_fiabilite(self):
        original = self.creer_signalement(statut='en_cours', titre='Trou rue KA-001')
        doublon = self.creer_signalement(utilisateur=self.auteur, titre='Le même trou')
        self.client.force_login(self.agent_voirie)
        reponse = self.post_json(f'/api/gestion/signalements/{doublon.pk}/doublon/', {'original': original.pk})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.auteur.refresh_from_db()
        self.assertEqual((self.auteur.points, self.auteur.nb_juges), (0, 0))
        # Son soutien ajouté automatiquement n'est pas une confirmation
        self.assertTrue(Vote.objects.get(utilisateur=self.auteur, signalement=original).par_doublon)
        message = Notification.objects.get(destinataire=self.auteur, type='doublon').message
        self.assertIn('regarder la carte', message)

    def test_les_comptes_des_services_ne_gagnent_rien(self):
        administrateur = creer_utilisateur('chef', ROLE_ADMINISTRATEUR)
        signalement = self.creer_signalement(utilisateur=administrateur, statut='en_cours')
        Vote.objects.create(utilisateur=self.admin_service(nom='agent2'), signalement=signalement)
        self.resoudre(signalement)
        self.assertEqual(self.points_de(administrateur), 0)
        self.assertFalse(MouvementPoints.objects.exists())

    def test_anonyme_compte_sans_reveler_l_auteur(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', est_anonyme=True)
        self.resoudre(signalement)
        self.assertEqual(self.points_de(self.auteur), 25)
        self.client.logout()
        self.assertIsNone(self.client.get(f'/api/signalements/{signalement.pk}/').json()['auteur'])

    # --- Confirmations ---

    def test_les_cinq_premiers_qui_confirment_gagnent_un_point(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours')
        votants = [self.citoyen(f'voisin{i}') for i in range(7)]
        debut = timezone.now() - timedelta(days=3)
        par_doublon = Vote.objects.create(utilisateur=votants[0], signalement=signalement, par_doublon=True)
        Vote.objects.filter(pk=par_doublon.pk).update(date_vote=debut)
        for i, votant in enumerate(votants[1:], start=1):
            vote = Vote.objects.create(utilisateur=votant, signalement=signalement)
            Vote.objects.filter(pk=vote.pk).update(date_vote=debut + timedelta(hours=i))
        self.resoudre(signalement)

        gagnants = set(
            MouvementPoints.objects.filter(motif='confirmation').values_list('utilisateur__username', flat=True)
        )
        self.assertEqual(gagnants, {'voisin1', 'voisin2', 'voisin3', 'voisin4', 'voisin5'})
        self.assertEqual(self.points_de(votants[1]), 1)
        self.assertEqual(self.points_de(votants[0]), 0)  # soutien venu d'un doublon
        self.assertEqual(self.points_de(votants[6]), 0)  # sixième
        notification = Notification.objects.get(destinataire=votants[1], type='points')
        self.assertIn("Vous l'aviez confirmé", notification.message)

        # Rouvert puis résolu : rien en double ; retiré : annulé
        url = f'/api/gestion/signalements/{signalement.pk}/statut/'
        self.post_json(url, {'statut': 'en_cours', 'note': 'Revenu'})
        self.post_json(url, {'statut': 'resolu', 'note': 'Refait'})
        self.assertEqual(MouvementPoints.objects.filter(motif='confirmation').count(), 5)
        self.moderer(signalement, 'suppression')
        self.assertEqual(self.points_de(votants[1]), 0)

    def test_confirmation_apres_la_resolution_ne_compte_pas(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours')
        self.resoudre(signalement)
        Vote.objects.create(utilisateur=self.citoyen('tardif'), signalement=signalement)
        call_command('recalculer_points', stdout=StringIO())
        self.assertFalse(MouvementPoints.objects.filter(motif='confirmation').exists())

    # --- Signalement exemplaire ---

    def test_signalement_exemplaire_rapporte_cinq_points_a_la_resolution(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours')
        url = f'/api/gestion/signalements/{signalement.pk}/exemplaire/'
        self.client.force_login(self.auteur)
        self.assertEqual(self.post_json(url, {'exemplaire': True}).status_code, 403)

        self.client.force_login(self.agent_voirie)
        reponse = self.post_json(url, {'exemplaire': True})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertTrue(reponse.json()['est_exemplaire'])
        self.assertEqual(self.points_de(self.auteur), 0)  # pas encore résolu
        self.resoudre(signalement)
        self.assertEqual(self.points_de(self.auteur), 30)
        self.assertTrue(MouvementPoints.objects.filter(motif='exemplaire', points=5).exists())
        # Le bonus est versé : on ne peut plus le retirer
        self.assertEqual(self.post_json(url, {'exemplaire': False}).status_code, 400)

    def test_exemplaire_apres_resolution_versé_tout_de_suite(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours')
        self.resoudre(signalement)
        self.post_json(f'/api/gestion/signalements/{signalement.pk}/exemplaire/', {'exemplaire': True})
        self.assertEqual(self.points_de(self.auteur), 30)

    # --- Niveaux, séries, badges ---

    def test_niveaux_par_nombre_de_resolus_et_fiabilite(self):
        self.assertEqual(niveau(0)['code'], 'habitant')
        self.assertEqual((niveau(19)['code'], niveau(19)['suivant']['manque']), ('habitant', 1))
        self.assertEqual(niveau(20)['code'], 'vigilant')
        self.assertEqual(niveau(30)['progression'], 50)  # à mi-chemin de 20 à 40
        self.assertEqual(niveau(80, 89)['code'], 'sentinelle')  # fiabilité insuffisante
        self.assertEqual(niveau(80, 90)['code'], 'gardien')
        self.assertEqual(niveau(150, 94)['code'], 'gardien')
        self.assertEqual(niveau(150, 95)['nom'], 'Pilier de la ville')
        self.assertIsNone(niveau(150, 95)['suivant'])
        self.assertIsNone(fiabilite(4, 4))  # trop peu pour juger
        self.assertEqual(fiabilite(9, 10), 90)

    def test_bonus_de_niveau_une_seule_fois(self):
        self.resolus_en_masse(20)
        self.assertEqual(self.points_de(self.auteur), 20 * 25 + 5)
        self.assertEqual(self.auteur.niveau, 'vigilant')
        call_command('recalculer_points', stdout=StringIO())
        self.assertEqual(MouvementPoints.objects.filter(motif='niveau').count(), 1)
        obtenus = set(BadgeObtenu.objects.filter(utilisateur=self.auteur).values_list('code', flat=True))
        self.assertTrue({'premier_resolu', 'dix_resolus'} <= obtenus)

    def test_serie_de_quatre_semaines(self):
        self.assertEqual(series([3, 4, 5, 9]), [3, 1])
        maintenant = timezone.now()
        for semaine in range(9):
            self.creer_signalement(
                utilisateur=self.auteur, statut='resolu', date_resolution=maintenant - timedelta(weeks=semaine),
            )
        ajuster_utilisateur(self.auteur.pk)
        ajuster_utilisateur(self.auteur.pk)
        # 9 semaines de suite : deux séries complètes de 4
        self.assertEqual(MouvementPoints.objects.filter(motif='serie').count(), 2)
        self.client.force_login(self.auteur)
        donnees = self.client.get('/api/compte/points/').json()
        self.assertEqual(donnees['serie'], {'en_cours': 9, 'record': 9})

    def test_mes_points(self):
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours', titre='Fuite rue KA-020')
        self.resoudre(signalement)
        self.client.force_login(self.auteur)
        donnees = self.client.get('/api/compte/points/').json()
        self.assertEqual((donnees['points'], donnees['resolus']), (25, 1))
        ligne = donnees['historique'][0]
        self.assertEqual((ligne['points'], ligne['signalement']), (25, signalement.pk))
        self.assertIn('Fuite rue KA-020', ligne['libelle'])
        self.assertEqual(donnees['bareme']['exemplaire'], 5)
        self.assertNotIn('retrait', donnees['bareme'])
        self.assertEqual(donnees['fiabilite'], {'pourcentage': None, 'resolus': 1, 'juges': 1})
        self.assertEqual(len(donnees['badges']), 8)
        self.assertEqual([n['resolus'] for n in donnees['niveaux']], [0, 20, 40, 80, 150])
        self.assertTrue(donnees['niveaux'][3]['avantages'])
        self.client.logout()
        self.assertIn(self.client.get('/api/compte/points/').status_code, (401, 403))

    # --- Classements ---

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
        self.assertEqual(donnees['participants'], 2)
        # Le classement ne dit pas quels signalements
        self.assertNotIn('signalements', donnees['classement'][0])
        self.assertEqual(len(donnees['niveaux']), 5)

    def test_classement_du_mois_et_par_zone(self):
        quartier = Quartier.objects.first()
        ailleurs = Quartier.objects.exclude(commune=quartier.commune).first()
        voisin = self.citoyen('voisin')
        self.resoudre(self.creer_signalement(utilisateur=self.auteur, statut='en_cours', quartier=quartier))
        ancien = self.creer_signalement(utilisateur=voisin, statut='en_cours', priorite='eleve', quartier=ailleurs)
        self.resoudre(ancien)
        MouvementPoints.objects.filter(signalement=ancien).update(date=timezone.now() - timedelta(days=40))

        def noms(**parametres):
            reponse = self.client.get('/api/classement/', parametres).json()
            return [l['utilisateur']['username'] for l in reponse['classement']]

        self.assertEqual(noms(), ['voisin', 'auteur'])
        self.assertEqual(noms(periode='mois'), ['auteur'])
        self.assertEqual(noms(commune=ailleurs.commune_id), ['voisin'])
        self.assertEqual(noms(quartier=quartier.pk), ['auteur'])
        self.assertEqual(noms(service=quartier.pk + 999), [])
        self.assertEqual(noms(periode='nimporte', commune='abc'), ['voisin', 'auteur'])  # ignorés

    def test_signaleur_verifie_a_partir_de_gardien(self):
        self.auteur.points, self.auteur.nb_resolus, self.auteur.nb_juges = 2000, 80, 85
        self.auteur.save()
        signalement = self.creer_signalement(utilisateur=self.auteur, statut='en_cours')
        self.client.force_login(self.citoyen('lecteur'))
        self.client.post(f'/api/signalements/{signalement.pk}/commentaires/', {'contenu': 'Vu aussi'})
        self.client.force_login(self.auteur)
        self.post_json(f'/api/signalements/{signalement.pk}/commentaires/', {'contenu': 'Merci, toujours là'})
        reponse = self.client.get(f'/api/signalements/{signalement.pk}/').json()
        niveau_auteur = reponse['commentaires'][-1]['auteur']['niveau']
        self.assertEqual((niveau_auteur['code'], niveau_auteur['verifie']), ('gardien', True))

    # --- Recalcul ---

    def test_recalcul_des_donnees_existantes_sans_double_compte(self):
        self.creer_signalement(utilisateur=self.auteur, statut='resolu', priorite='eleve')
        for _ in range(2):
            call_command('recalculer_points', stdout=StringIO())
        self.assertEqual(self.points_de(self.auteur), 50)
        self.assertEqual(MouvementPoints.objects.count(), 1)
        self.assertFalse(Notification.objects.filter(type='points').exists())
        self.assertEqual(Signalement.objects.get().quartier_peu_couvert, False)
