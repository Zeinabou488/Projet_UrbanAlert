# ==========================================
# TESTS : COMMANDE generer_demo (données de démonstration)
# ==========================================

import shutil
import tempfile
from datetime import datetime
from io import BytesIO, StringIO
from pathlib import Path

from django.core.management import call_command
from django.db import models
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from notifications.models import Notification
from signalements.management.commands._textes_demo import COMMUNES_COTIERES
from signalements.management.commands.generer_demo import CITOYENS_REGIONS, COMPTE_VITRINE, du_quartier
from signalements.models import CategorieProbleme, HistoriqueStatut, Signalement
from utilisateurs.models import Utilisateur

DOSSIER_MEDIA = tempfile.mkdtemp(prefix='urbanalert-demo-')
DOSSIER_PRIVE = tempfile.mkdtemp(prefix='urbanalert-demo-prive-')
DEMO = '@demo.urbanalert.test'


@override_settings(MEDIA_ROOT=DOSSIER_MEDIA, PRIVATE_MEDIA_ROOT=DOSSIER_PRIVE)
class GenererDemoTests(TestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(DOSSIER_MEDIA, ignore_errors=True)
        shutil.rmtree(DOSSIER_PRIVE, ignore_errors=True)
        super().tearDownClass()

    def lancer(self, *options):
        with override_settings(DEBUG=True):
            call_command('generer_demo', '--par-service', '3', *options, stdout=StringIO())

    def test_refusee_hors_du_poste_de_developpement(self):
        with self.assertRaises(CommandError):
            call_command('generer_demo', stdout=StringIO())
        self.assertFalse(Utilisateur.objects.filter(email__endswith=DEMO).exists())

    def test_comptes_des_services_et_des_citoyens(self):
        self.lancer()
        voirie = Utilisateur.objects.get(username='ibravoir')
        self.assertTrue(voirie.est_admin_service)
        self.assertEqual(voirie.service.service, 'Service de la voirie')
        self.assertTrue(voirie.check_password('123456789'))
        self.assertEqual(
            Utilisateur.objects.get(username='ibraeaup').service.nom, 'Eau potable'
        )
        self.assertEqual(Utilisateur.objects.filter(role__nom='Administrateur de service').count(), 9)

        # Lot 6 : 2 ou 3 agents de terrain par service, même mot de passe
        agent = Utilisateur.objects.get(username='ibravoir1')
        self.assertTrue(agent.est_agent)
        self.assertEqual(agent.service_id, voirie.service_id)
        self.assertTrue(agent.first_name and agent.last_name and agent.telephone)
        self.assertTrue(agent.check_password('123456789'))
        self.assertFalse(agent.mot_de_passe_provisoire)
        agents = Utilisateur.objects.filter(role__nom='Agent de service')
        nb_agents = agents.count()
        for categorie in CategorieProbleme.objects.all():
            du_service = agents.filter(service=categorie)
            self.assertIn(du_service.filter(quartier__commune__region__nom='Conakry').count(), (2, 3))
            # Lot 11 : et un agent dans chacune des 7 autres régions
            ailleurs = du_service.exclude(quartier__commune__region__nom='Conakry')
            self.assertEqual(ailleurs.values('quartier__commune__region').distinct().count(), 7)
            self.assertEqual(ailleurs.count(), 7)

        citoyens = Utilisateur.objects.filter(username__in=['ibraa', 'ibraz', 'ibraaa', 'ibraaz'])
        self.assertEqual(citoyens.count(), 4)
        self.assertTrue(citoyens.first().check_password('1234'))
        interieur = sum(len(noms) for noms in CITOYENS_REGIONS.values())
        self.assertEqual(Utilisateur.objects.filter(email__endswith=DEMO).count(), 9 + nb_agents + 52 + interieur)

    def test_chaque_region_a_ses_habitants_et_ses_signalements(self):
        """Lot 11 : au moins 10 citoyens par région, qui n'agissent que dans leur région."""
        from interactions.models import AlerteQuartier, Commentaire, Suivi, Vote
        from localisation.models import Region
        from localisation.zones import dans_guinee, distance_km
        from travaux.models import AnnonceTravaux

        self.lancer()
        region_de = {nom: region for region, noms in CITOYENS_REGIONS.items() for nom in noms}
        self.assertEqual(len(region_de), len(set(region_de)))
        for region, noms in CITOYENS_REGIONS.items():
            self.assertGreaterEqual(len(noms), 10)
            self.assertEqual(Utilisateur.objects.filter(username__in=noms).count(), len(noms), region)

        signalements = Signalement.tous.select_related(
            'quartier__commune__region', 'utilisateur', 'pris_en_charge_par__quartier__commune__region',
        )
        for region in Region.objects.all():
            du_lieu = [s for s in signalements if s.quartier.commune.region_id == region.pk]
            # Au moins un par service
            self.assertGreaterEqual(len(du_lieu), 9, region.nom)
        for s in signalements:
            region = s.quartier.commune.region.nom
            if s.utilisateur:
                self.assertEqual(region_de.get(s.utilisateur.username, 'Conakry'), region)
            if s.pris_en_charge_par:
                self.assertEqual(s.pris_en_charge_par.quartier.commune.region.nom, region)
            position, centre = (float(s.latitude), float(s.longitude)), s.quartier.commune
            self.assertTrue(dans_guinee(*position))
            self.assertLess(distance_km(*position, float(centre.latitude), float(centre.longitude)), 20)
        for modele in (Vote, Suivi):
            for ligne in modele.objects.select_related('utilisateur', 'signalement__quartier__commune__region'):
                self.assertEqual(
                    region_de.get(ligne.utilisateur.username, 'Conakry'), ligne.signalement.quartier.commune.region.nom,
                )
        for c in Commentaire.objects.filter(utilisateur__role=None).select_related(
            'utilisateur', 'signalement__quartier__commune__region',
        ):
            self.assertEqual(region_de.get(c.utilisateur.username, 'Conakry'), c.signalement.quartier.commune.region.nom)
        for a in AlerteQuartier.objects.select_related('utilisateur', 'quartier__commune__region'):
            self.assertEqual(region_de.get(a.utilisateur.username, 'Conakry'), a.quartier.commune.region.nom)
        # Pas d'érosion côtière dans les terres ; une annonce de travaux dans chaque région
        self.assertFalse(
            Signalement.tous.filter(sous_categorie__nom='Érosion côtière').exclude(
                quartier__commune__region__nom='Conakry',
            ).exclude(quartier__commune__nom__in=COMMUNES_COTIERES).exists()
        )
        self.assertEqual(
            AnnonceTravaux.objects.values('quartiers__commune__region').distinct().count(), 8,
        )

    def test_noms_de_quartiers_dans_les_phrases(self):
        self.assertEqual(du_quartier('près du marché de {q}', 'Bordo'), 'près du marché de Bordo')
        self.assertEqual(du_quartier('près du marché de {q}', 'Abattoir 1'), 'près du marché du quartier Abattoir 1')
        self.assertEqual(du_quartier('près du marché de {q}', 'Énergie'), 'près du marché du quartier Énergie')
        self.assertEqual(du_quartier('près du marché de {q}', 'Iraya'), "près du marché d'Iraya")

    def test_prises_en_charge_coherentes(self):
        """Lot 6 : chaque dossier pris l'est par un membre du service, après sa création."""
        from moderation.models import ActionModeration

        self.lancer()
        pris = Signalement.objects.filter(pris_en_charge_par__isnull=False).select_related(
            'pris_en_charge_par__role', 'sous_categorie'
        )
        self.assertTrue(pris.exists())
        for s in pris:
            # Lot 6 bis : seul un agent a un dossier, jamais l'administrateur du service
            self.assertTrue(s.pris_en_charge_par.est_agent)
            self.assertEqual(s.pris_en_charge_par.service_id, s.sous_categorie.categorie_id)
            self.assertIsNotNone(s.pris_en_charge_le)
            self.assertGreaterEqual(s.pris_en_charge_le, s.date_creation)
        for s in Signalement.objects.filter(sur_place_le__isnull=False):
            self.assertGreaterEqual(s.sur_place_le, s.date_creation)
        self.assertTrue(ActionModeration.objects.filter(type_action='prise_en_charge').exists())

        # Lot 6 bis : propositions et refus en attente, sur des dossiers en attente et libres
        from moderation.models import NoteInterne

        proposes = Signalement.objects.filter(propose_a__isnull=False).select_related('propose_a__role', 'propose_par__role')
        refuses = Signalement.objects.filter(refuse_par__isnull=False).select_related('refuse_par__role')
        self.assertTrue(proposes.exists())
        self.assertTrue(refuses.exists())
        for s in list(proposes) + list(refuses):
            self.assertEqual(s.statut.code, 'en_attente')
            self.assertIsNone(s.pris_en_charge_par)
            self.assertFalse(s.propose_a_id and s.refuse_par_id)
        for s in proposes:
            self.assertTrue(s.propose_a.est_agent)
            self.assertEqual(s.propose_a.service_id, s.sous_categorie.categorie_id)
            self.assertTrue(s.propose_par.est_admin_service)
        for s in refuses:
            self.assertTrue(s.refuse_par.est_agent)
            self.assertGreaterEqual(s.refuse_le, s.date_creation)
        self.assertTrue(ActionModeration.objects.filter(motif__contains='a accepté le dossier').exists())
        self.assertTrue(ActionModeration.objects.filter(motif__contains='a refusé le dossier').exists())
        notes = NoteInterne.objects.select_related('auteur', 'signalement__sous_categorie')
        self.assertTrue(notes.exists())
        for n in notes:
            self.assertEqual(n.auteur.service_id, n.signalement.sous_categorie.categorie_id)
            self.assertGreaterEqual(n.date, n.signalement.date_creation)
            self.assertLessEqual(n.date, timezone.now())

    def test_signalements_coherents(self):
        self.lancer()
        for categorie in CategorieProbleme.objects.all():
            self.assertGreaterEqual(
                Signalement.objects.filter(sous_categorie__categorie=categorie).count(), 3
            )
        debut = timezone.make_aware(datetime(2026, 8, 1))
        self.assertFalse(Signalement.objects.filter(date_creation__lt=debut).exists())
        self.assertFalse(Signalement.objects.filter(date_creation__gt=timezone.now()).exists())

        # Règle du site : pas de « résolu » sans photo de fin de travaux
        # (sauf conduite dangereuse, lot 4 bis : rien à réparer, une note suffit)
        resolus = Signalement.objects.filter(statut__code='resolu')
        self.assertTrue(resolus.exists())
        self.assertFalse(
            resolus.filter(sous_categorie__sans_reparation=False).exclude(photos__moment='apres').exists()
        )
        self.assertFalse(resolus.filter(date_resolution__isnull=True).exists())

        # Chaque signalement a son historique, qui part de la création
        self.assertEqual(
            HistoriqueStatut.objects.filter(ancien_statut__isnull=True).count(),
            Signalement.objects.count(),
        )
        # Un doublon est rejeté et pointe vers son original
        for doublon in Signalement.objects.filter(doublon_de__isnull=False):
            self.assertEqual(doublon.statut.code, 'rejete')
        # Les agents sont prévenus des nouveaux signalements
        self.assertTrue(Notification.objects.filter(
            type=Notification.NOUVEAU, destinataire__username='ibravoir'
        ).exists())
        # Les photos existent sur le disque
        photo = Signalement.objects.first().photos.first()
        self.assertTrue((Path(DOSSIER_MEDIA) / photo.fichier.name).exists())

    def test_verifications_coherentes(self):
        """« Est-ce vraiment réparé ? » : mêmes règles que le site."""
        from interactions.models import Verification

        self.lancer()
        self.assertTrue(Verification.objects.exists())
        # Seuls des signalements résolus (ou rouverts puis résolus) ont des réponses
        self.assertFalse(Verification.objects.exclude(signalement__statut__code='resolu').exists())
        # Un « non » a toujours sa photo ; seul l'auteur note
        self.assertFalse(Verification.objects.filter(reponse='non', photo='').exists())
        self.assertFalse(
            Verification.objects.exclude(note=None).exclude(utilisateur=models.F('signalement__utilisateur')).exists()
        )
        # Contesté = un « non » en attente sur la dernière résolution, jamais confirmé
        for signalement in Signalement.objects.filter(conteste=True):
            self.assertIsNone(signalement.date_confirmation)
            self.assertTrue(signalement.verifications.filter(
                reponse='non', etat='en_attente', resolution_du=signalement.date_resolution,
            ).exists())
        # Une résolution confirmée n'a plus de « oui » en attente
        self.assertFalse(Verification.objects.filter(
            signalement__date_confirmation__isnull=False, reponse='oui', etat='en_attente',
            resolution_du=models.F('signalement__date_resolution'),
        ).exists())

    def test_portefeuilles_coherents(self):
        """Rémunération simulée : points en attente ou disponibles, demandes, téléphones."""
        from points.models import MouvementPoints
        from remuneration.models import DemandePaiement
        from remuneration.services import points_libres

        self.lancer()
        lignes = MouvementPoints.objects.all()
        # Bonus et faux « résolus » : disponibles ; en attente = réparation pas encore confirmée
        self.assertFalse(lignes.filter(signalement=None, disponible_le=None).exists())
        self.assertFalse(lignes.filter(disponible_le=None, signalement__date_confirmation__isnull=False).exists())
        self.assertFalse(lignes.filter(disponible_le__lt=models.F('date')).exists())
        citoyens = Utilisateur.objects.filter(role=None, email__endswith='@demo.urbanalert.test')
        telephones = [u.telephone for u in citoyens.filter(telephone_verifie=True)]
        self.assertTrue(telephones)
        self.assertEqual(len(telephones), len(set(telephones)))
        # Le compte vitrine est là avant le premier signalement
        vitrine = citoyens.get(username=COMPTE_VITRINE)
        self.assertTrue(vitrine.telephone_verifie)
        self.assertLess(vitrine.date_joined, Signalement.objects.earliest('date_creation').date_creation)
        for u in citoyens:
            self.assertGreaterEqual(points_libres(u), 0, u.username)
            self.assertLessEqual(u.demandes_paiement.filter(etat='en_attente').count(), 1)
        for d in DemandePaiement.objects.all():
            self.assertTrue(d.utilisateur.telephone_verifie)
            self.assertEqual(d.etat == 'payee', bool(d.reference))
            self.assertEqual(d.montant, d.points * d.valeur_point)

    def test_degats_causes_par_un_tiers(self):
        """Lot 4 bis : causes, suivis, conduites dangereuses, vidéos et réponses suivent les règles du site."""
        from points.models import MouvementPoints
        from signalements.models import CauseDegat, ReponseService, VideoSignalement

        with override_settings(DEBUG=True):
            call_command('generer_demo', '--par-service', '12', stdout=StringIO())
        self.assertTrue(CauseDegat.objects.exists())
        # Réparation payée seulement par un responsable identifié (contrainte de la base)
        self.assertFalse(CauseDegat.objects.filter(reparation_payee=True, responsable_identifie=False).exists())
        # Conduite dangereuse : toujours un véhicule, jamais de photo « après » ni de vérification
        for s in Signalement.objects.filter(sous_categorie__sans_reparation=True):
            self.assertTrue(CauseDegat.objects.filter(signalement=s).exists())
            self.assertFalse(s.photos.filter(moment='apres').exists())
            self.assertFalse(s.verifications.exists())
            if s.statut.code == 'resolu':
                self.assertEqual(s.date_confirmation, s.date_resolution)
        # Signalement décisif : +10 pour l'auteur de chaque responsable identifié, payables tout de suite
        for cause in CauseDegat.objects.filter(responsable_identifie=True).exclude(signalement__utilisateur=None):
            gain = MouvementPoints.objects.get(signalement=cause.signalement, nature='decisif')
            self.assertEqual((gain.points, gain.date, gain.disponible_le), (10, cause.date_identification, cause.date_identification))
        self.assertFalse(Signalement.objects.filter(cause__responsable_identifie=False, mouvements_points__nature='decisif').exists())
        # Vidéos dans le dossier privé ; publiques seulement si un agent les a validées
        for video in VideoSignalement.objects.all():
            self.assertTrue((Path(DOSSIER_PRIVE) / video.fichier.name).exists())
            self.assertEqual(video.publique, video.validee_par_id is not None)
        self.assertFalse(ReponseService.objects.exclude(signalement__statut__code__in=['en_cours', 'resolu']).exists())

    def test_missions_coherentes(self):
        """Lot 5 : signalements de mission dans la zone, du bon type, pendant la mission, d'un participant."""
        from missions.models import ContributionMission, Mission, Participation
        from missions.services import dans_la_zone
        from points.models import MouvementPoints

        with override_settings(DEBUG=True):
            call_command('generer_demo', '--par-service', '12', stdout=StringIO())
        self.assertTrue(Mission.objects.exists())
        self.assertTrue(ContributionMission.objects.filter(etat='validee').exists())
        for c in ContributionMission.objects.select_related('mission', 'signalement'):
            m, s = c.mission, c.signalement
            self.assertTrue(dans_la_zone(m, s.latitude, s.longitude))
            self.assertTrue(m.sous_categories.filter(pk=s.sous_categorie_id).exists())
            self.assertTrue(m.date_creation < s.date_creation <= m.date_limite)
            place = Participation.objects.get(mission=m, utilisateur=s.utilisateur)
            self.assertLess(place.date_inscription, s.date_creation)
            self.assertEqual(c.date_rattachement, s.date_creation)
            if c.etat == 'a_valider':
                self.assertIsNone(c.date_decision)
            else:
                self.assertEqual(c.decidee_par.service_id, m.categorie_id)
                self.assertGreater(c.date_decision, s.date_creation)
            # Bonus seulement pour un signalement validé, daté de la validation, payable tout de suite
            gains = MouvementPoints.objects.filter(signalement=s, nature='mission')
            if c.etat == 'validee':
                gain = gains.get()
                self.assertEqual((gain.points, gain.date, gain.disponible_le), (c.bonus, c.date_decision, c.date_decision))
            else:
                self.assertFalse(gains.exists())
        for m in Mission.objects.all():
            self.assertLessEqual(m.participations.count(), m.places)
            self.assertLessEqual(m.contributions.filter(etat='validee').count(), m.objectif)
            if m.date_cloture:
                self.assertGreater(m.date_cloture, m.date_limite)
        # Aucun citoyen de la démo n'est certifié : la mission réservée reste sans participant
        self.assertFalse(Participation.objects.filter(mission__reservee_certifies=True).exists())

    def test_administration_coherente(self):
        """Lot 8 : annonces de travaux, barème daté, journal d'administration, résumé de la veille."""
        from moderation.models import ActionModeration
        from points.models import BaremePoints
        from points.services import bareme_au
        from travaux.models import AnnonceTravaux

        self.lancer()
        annonces = list(AnnonceTravaux.objects.select_related('cree_par'))
        self.assertGreaterEqual(len(annonces), 8)
        etats = {a.etat for a in annonces}
        self.assertTrue({'en_cours', 'a_venir', 'terminee', 'annulee'} <= etats)
        for a in annonces:
            self.assertLess(a.debut, a.fin)
            self.assertLess(a.date_creation, a.debut + (a.fin - a.debut))
            # Publiée par l'administrateur du service concerné
            self.assertEqual(a.cree_par.service_id, a.categorie_id)
            self.assertEqual(a.quartiers.count(), 1)
            if a.annulee_le:
                self.assertGreaterEqual(len(a.motif_annulation), 5)
                self.assertGreater(a.annulee_le, a.date_creation)
        # Le barème a changé en cours de route : les gains d'avant gardent l'ancien
        self.assertEqual(BaremePoints.objects.count(), 2)
        self.assertEqual(bareme_au()['verification'], 5)
        ancien = BaremePoints.objects.order_by('en_vigueur_le').first()
        self.assertEqual(bareme_au(ancien.en_vigueur_le)['verification'], 3)
        # Journal d'administration : chaque ligne (hors barème) rattachée à son service
        admin = ActionModeration.objects.filter(type_action__in=ActionModeration.ADMINISTRATION)
        self.assertTrue(admin.filter(type_action='annonce').exists())
        self.assertTrue(admin.filter(type_action='compte').exists())
        self.assertFalse(admin.exclude(type_action='bareme').filter(categorie__isnull=True).exists())
        for action in admin.exclude(type_action='bareme').select_related('admin'):
            self.assertEqual(action.admin.service_id, action.categorie_id)
        # Les habitants prévenus suivaient le quartier avant la publication
        for n in Notification.objects.filter(type=Notification.TRAVAUX).select_related('destinataire'):
            self.assertTrue(n.lien.startswith('/travaux#annonce-'))
        # Résumé de la veille : au plus un par administrateur de service
        resumes = Notification.objects.filter(type=Notification.RESUME)
        self.assertLessEqual(resumes.count(), CategorieProbleme.objects.count())
        self.assertFalse(resumes.exclude(destinataire__role__nom='Administrateur de service').exists())

    def test_relance_reinitialisation_et_suppression(self):
        self.lancer()
        with self.assertRaises(CommandError):
            self.lancer()
        self.lancer('--reinitialiser')
        self.assertEqual(Utilisateur.objects.filter(username='ibravoir').count(), 1)

        # Un signalement envoyé à la main avec un compte de démonstration (sans
        # photo de démonstration) disparaît lui aussi, au lieu de rester sans auteur
        envoye_a_la_main = Signalement.tous.filter(utilisateur__email__endswith=DEMO).first()
        envoye_a_la_main.photos.all().delete()
        self.lancer('--supprimer')
        self.assertFalse(Utilisateur.objects.filter(email__endswith=DEMO).exists())
        self.assertFalse(Signalement.tous.exists())
        from missions.models import Mission
        from moderation.models import ActionModeration
        from points.models import BaremePoints
        from travaux.models import AnnonceTravaux
        self.assertFalse(Mission.objects.exists())
        # Lot 8 : annonces, journal d'administration et barème de démonstration retirés
        self.assertFalse(AnnonceTravaux.objects.exists())
        self.assertFalse(ActionModeration.objects.exists())
        self.assertEqual(BaremePoints.objects.count(), 1)
        self.assertFalse((Path(DOSSIER_MEDIA) / 'signalements' / 'demo').exists())
        self.assertFalse((Path(DOSSIER_PRIVE) / 'videos' / 'demo').exists())

    def test_ne_touche_pas_aux_vrais_comptes(self):
        Utilisateur.objects.create_user('ibravoir', 'vrai@exemple.test', 'x')
        with self.assertRaises(CommandError):
            self.lancer()
        self.assertEqual(Utilisateur.objects.filter(username='ibravoir').count(), 1)


class IllustrationsTests(TestCase):
    """Lot 9 : une scène dessinée par type de problème, avant et réparée."""

    def test_chaque_type_a_sa_scene(self):
        from signalements.management.commands._illustrations import MOTIFS
        from signalements.models import SousCategorie

        noms = SousCategorie.objects.exclude(nom__startswith='Autre').values_list('nom', flat=True)
        self.assertTrue(noms)
        self.assertEqual([n for n in noms if n not in MOTIFS], [])

    def test_avant_et_apres_sont_deux_images_differentes(self):
        from PIL import Image
        from signalements.management.commands._illustrations import Illustrations
        from signalements.models import SousCategorie

        illustrations = Illustrations()
        for sc in SousCategorie.objects.select_related('categorie').order_by('pk')[:3]:
            avant = illustrations.image(sc, sc.categorie, False)
            apres = illustrations.image(sc, sc.categorie, True)
            self.assertNotEqual(avant, apres)
            # Même type, même image : le cache ne redessine pas
            self.assertIs(illustrations.image(sc, sc.categorie, False), avant)
            with Image.open(BytesIO(avant)) as image:
                self.assertEqual((image.format, image.size), ('JPEG', (640, 480)))
