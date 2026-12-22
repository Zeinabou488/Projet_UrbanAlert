# Tests du lot 4 bis : dégâts causés par un tiers et conduites dangereuses.
# « Je sais ce qui a causé ce dégât » (plaque visible du service seulement),
# vidéo (60 s, 45 Mo, privée puis publique après validation de l'agent,
# position GPS effacée), suivi « casseur-payeur », signalement décisif
# (+10 et remerciement), réponse officielle du service, conduite dangereuse
# traitée sans photo de fin de travaux, dossier PDF, page Transparence.

import shutil
import struct
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from interactions.models import Vote
from moderation.models import ActionModeration
from notifications.models import Notification
from points.models import MouvementPoints
from signalements.models import CauseDegat, ReponseService, Signalement, SousCategorie, VideoSignalement

from .base import ApiTestCase, image_jpeg

DOSSIER_PRIVE_TEST = tempfile.mkdtemp(prefix='urbanalert-prive-')
LIEU = b'+09.5123-013.6789/'


def boite(nature, contenu):
    return struct.pack('>I', 8 + len(contenu)) + nature + contenu


def video_mp4(duree=10, nom='video.mp4', marque=b'isom', remplissage=2000):
    """Petite vidéo MP4 valide pour le contrôle : en-tête, durée et position GPS dans « udta »."""
    ftyp = boite(b'ftyp', marque + struct.pack('>I', 512) + b'isomiso2mp41')
    mvhd = boite(b'mvhd', b'\0\0\0\0' + struct.pack('>IIII', 0, 0, 1000, int(duree * 1000)) + b'\0' * 80)
    udta = boite(b'udta', boite(b'\xa9xyz', struct.pack('>HH', len(LIEU), 0) + LIEU))
    moov = boite(b'moov', mvhd + udta)
    mdat = boite(b'mdat', b'\x11' * remplissage)
    return SimpleUploadedFile(nom, ftyp + moov + mdat, content_type='video/mp4')


CONDUITE = "Conduite dangereuse (trottoir, contresens, vitesse…)"


@override_settings(PRIVATE_MEDIA_ROOT=DOSSIER_PRIVE_TEST)
class DegatsTests(ApiTestCase):

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(DOSSIER_PRIVE_TEST, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.voisin = self.citoyen('voisin')
        self.agent_voirie = self.admin_service()
        self.securite = self.categorie('Sécurité et tranquillité publique')
        self.agent_securite = self.admin_service('agent_securite', self.securite)

    # --- outils ---
    def envoyer(self, utilisateur=None, **champs):
        if utilisateur:
            self.client.force_login(utilisateur)
        return self.client.post('/api/signalements/', self.donnees_soumission(**champs))

    def avec_cause(self, **champs):
        """Signalement de voirie dont l'auteur a vu le camion responsable."""
        valeurs = {
            'cause_connue': 'true', 'cause_vehicule': 'camion', 'cause_plaque': 'rc 1234  ab',
            'cause_date': (timezone.localtime() - timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M'),
            'cause_recit': "Le camion a roulé sur le trottoir pour éviter le bouchon.",
        }
        valeurs.update(champs)
        reponse = self.envoyer(self.auteur, **valeurs)
        self.assertEqual(reponse.status_code, 201, reponse.content)
        return Signalement.objects.get(pk=reponse.json()['id'])

    def detail(self, signalement, utilisateur=None):
        self.client.logout()
        if utilisateur:
            self.client.force_login(utilisateur)
        return self.client.get(f'/api/signalements/{signalement.pk}/').json()

    def suivre(self, signalement, agent=None, **champs):
        valeurs = {
            'responsable_identifie': True, 'vehicule_immobilise': False, 'reparation_payee': False,
            'proces_verbal': '', 'montant_prejudice': None, 'note': '',
        }
        valeurs.update(champs)
        self.client.force_login(agent or self.agent_voirie)
        return self.post_json(f'/api/gestion/signalements/{signalement.pk}/suivi/', valeurs)

    def points(self, utilisateur, nature):
        return sum(MouvementPoints.objects.filter(utilisateur=utilisateur, nature=nature).values_list('points', flat=True))

    # --- envoi ---
    def test_envoi_avec_cause_et_video_position_effacee(self):
        s = self.avec_cause(video=video_mp4())
        cause = s.cause
        self.assertEqual((cause.vehicule, cause.plaque), ('camion', 'RC 1234 AB'))
        self.assertIn('trottoir', cause.recit)
        self.assertIsNotNone(cause.date_faits)
        video = s.video
        self.assertFalse(video.publique)
        self.assertEqual((video.type_mime, video.duree), ('video/mp4', 10.0))
        self.assertTrue(video.fichier.path.startswith(DOSSIER_PRIVE_TEST))
        with video.fichier.open('rb') as f:
            contenu = f.read()
        self.assertNotIn(LIEU, contenu)            # position GPS effacée
        self.assertIn(b'free', contenu)            # la boîte reste, vidée
        self.assertNotIn('video', video.fichier.name.split('/')[-1])  # nom aléatoire

    def test_cause_incomplete_ou_impossible_refusee(self):
        reponse = self.envoyer(self.auteur, cause_connue='true', cause_vehicule='')
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('cause_vehicule', reponse.json()['champs'])
        futur = (timezone.localtime() + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')
        reponse = self.envoyer(self.auteur, cause_connue='true', cause_vehicule='moto', cause_date=futur)
        self.assertIn('cause_date', reponse.json()['champs'])
        reponse = self.envoyer(self.auteur, cause_connue='true', cause_vehicule='moto', cause_plaque='RC<script>')
        self.assertIn('cause_plaque', reponse.json()['champs'])
        # Case décochée : les champs de la cause sont ignorés
        reponse = self.envoyer(self.auteur, cause_connue='false', cause_vehicule='camion')
        self.assertEqual(reponse.status_code, 201)
        self.assertFalse(CauseDegat.objects.exists())

    def test_videos_refusees(self):
        trop_longue = self.envoyer(self.auteur, video=video_mp4(duree=75))
        self.assertEqual(trop_longue.status_code, 400)
        self.assertIn('trop longue', trop_longue.json()['champs']['video'][0])
        pas_une_video = self.envoyer(self.auteur, video=SimpleUploadedFile('v.mp4', b'\x89PNG' + b'0' * 50))
        self.assertIn("n'est pas une vidéo", pas_une_video.json()['champs']['video'][0])
        with override_settings():
            from UrbanAlert import videos
            ancien = videos.TAILLE_MAX_MO
            videos.TAILLE_MAX_MO = 0.001
            try:
                trop_lourde = self.envoyer(self.auteur, video=video_mp4())
            finally:
                videos.TAILLE_MAX_MO = ancien
        self.assertIn('trop lourde', trop_lourde.json()['champs']['video'][0])
        # Une vidéo MOV (iPhone) est acceptée
        self.assertEqual(self.envoyer(self.auteur, video=video_mp4(nom='a.mov', marque=b'qt  ')).status_code, 201)
        self.assertEqual(VideoSignalement.objects.get().type_mime, 'video/quicktime')

    def test_conduite_dangereuse_exige_le_vehicule_et_une_preuve(self):
        conduite = SousCategorie.objects.get(nom=CONDUITE)
        self.assertTrue(conduite.sans_reparation)
        self.assertEqual(conduite.categorie, self.securite)
        sans_vehicule = self.envoyer(self.auteur, sous_categorie=conduite.pk)
        self.assertIn('cause_vehicule', sans_vehicule.json()['champs'])
        sans_preuve = self.envoyer(self.auteur, sous_categorie=conduite.pk, cause_vehicule='camion')
        self.assertIn('video', sans_preuve.json()['champs'])
        ok = self.envoyer(self.auteur, sous_categorie=conduite.pk, cause_vehicule='camion', video=video_mp4())
        self.assertEqual(ok.status_code, 201, ok.content)
        s = Signalement.objects.get(pk=ok.json()['id'])
        self.assertEqual(s.cause.vehicule, 'camion')   # case cochée d'office

    # --- confidentialité ---
    def test_plaque_et_recit_visibles_de_l_auteur_et_du_service_seulement(self):
        s = self.avec_cause()
        public = self.detail(s)['cause']
        self.assertEqual(public['vehicule_libelle'], 'Camion (benne, toupie, remorque)')
        self.assertIsNone(public['prive'])
        self.assertIsNone(public['suivi'])
        self.assertIsNone(self.detail(s, self.voisin)['cause']['prive'])
        self.assertEqual(self.detail(s, self.auteur)['cause']['prive']['plaque'], 'RC 1234 AB')
        self.client.force_login(self.agent_voirie)
        gestion = self.client.get(f'/api/gestion/signalements/{s.pk}/').json()['cause']
        self.assertEqual(gestion['prive']['plaque'], 'RC 1234 AB')
        self.assertIsNotNone(gestion['suivi'])
        # Un agent d'un autre service consulte, sans la plaque
        self.client.force_login(self.agent_securite)
        autre = self.client.get(f'/api/gestion/signalements/{s.pk}/').json()['cause']
        self.assertIsNone(autre['prive'])
        self.assertNotIn(b'RC 1234 AB', self.client.get(f'/api/gestion/signalements/{s.pk}/').content)

    def test_video_privee_puis_publique_apres_validation(self):
        s = self.avec_cause(video=video_mp4())
        url = f'/api/signalements/{s.pk}/video/'
        self.assertIsNone(self.detail(s)['video'])
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.voisin)
        self.assertEqual(self.client.get(url).status_code, 404)
        # L'auteur la voit, par morceaux (lecteur vidéo)
        self.client.force_login(self.auteur)
        morceau = self.client.get(url, HTTP_RANGE='bytes=0-99')
        self.assertEqual(morceau.status_code, 206)
        self.assertEqual(morceau['Content-Range'].split('/')[0], 'bytes 0-99')
        self.assertEqual(len(b''.join(morceau.streaming_content)), 100)
        self.assertFalse(self.detail(s, self.auteur)['video']['publique'])
        # Un autre service ne peut pas la publier ; le service concerné, oui
        self.client.force_login(self.agent_securite)
        self.assertEqual(self.post_json(f'/api/gestion/signalements/{s.pk}/video/', {'publique': True}).status_code, 403)
        self.client.force_login(self.agent_voirie)
        reponse = self.post_json(f'/api/gestion/signalements/{s.pk}/video/', {'publique': True})
        self.assertTrue(reponse.json()['video']['publique'])
        self.assertTrue(ActionModeration.objects.filter(signalement=s, type_action='video').exists())
        self.client.logout()
        complete = self.client.get(url)
        self.assertEqual(complete.status_code, 200)
        self.assertEqual(complete['Content-Type'], 'video/mp4')
        self.assertEqual(self.detail(s)['video']['url'], url)

    def test_video_d_un_signalement_sensible_jamais_publique(self):
        sensible = SousCategorie.objects.filter(sensible=True).first()
        self.client.force_login(self.auteur)
        reponse = self.envoyer(self.auteur, sous_categorie=sensible.pk, video=video_mp4())
        s = Signalement.objects.get(pk=reponse.json()['id'])
        agent = self.admin_service('agent_sensible', sensible.categorie)
        self.client.force_login(agent)
        refus = self.post_json(f'/api/gestion/signalements/{s.pk}/video/', {'publique': True})
        self.assertEqual(refus.status_code, 400)
        self.assertFalse(VideoSignalement.objects.get(signalement=s).publique)

    # --- suivi « casseur-payeur » et signalement décisif ---
    def test_suivi_casseur_payeur_et_signalement_decisif(self):
        s = self.avec_cause()
        reponse = self.suivre(
            s, vehicule_immobilise=True, proces_verbal='PV-2026-118', montant_prejudice='4 500 000',
            reparation_payee=True, note="Le transporteur paie la réfection du trottoir.",
        )
        self.assertEqual(reponse.status_code, 200, reponse.content)
        suivi = reponse.json()['cause']
        self.assertTrue(suivi['responsable_identifie'] and suivi['reparation_payee'] and suivi['vehicule_immobilise'])
        self.assertEqual(suivi['suivi']['montant_prejudice'], 4_500_000)
        self.assertEqual(suivi['suivi']['identifie_par'], 'agent')
        # +10 pour l'auteur, payables tout de suite, et un merci du service
        self.assertEqual(self.points(self.auteur, MouvementPoints.DECISIF), 10)
        self.assertIsNotNone(MouvementPoints.objects.get(nature=MouvementPoints.DECISIF).disponible_le)
        merci = Notification.objects.get(destinataire=self.auteur, type=Notification.REMERCIEMENT)
        self.assertIn('identifier le responsable', merci.titre)
        journal = ActionModeration.objects.get(signalement=s, type_action='suivi')
        self.assertIn('PV-2026-118', journal.motif)
        # Une seule fois, et l'identification ne se retire pas
        self.assertEqual(self.suivre(s, note="Relance", reparation_payee=True).status_code, 200)
        self.assertEqual(self.points(self.auteur, MouvementPoints.DECISIF), 10)
        self.assertEqual(self.suivre(s, responsable_identifie=False).status_code, 400)
        # Le public voit l'issue, pas le détail
        public = self.detail(s)['cause']
        self.assertTrue(public['reparation_payee'])
        self.assertIsNone(public['suivi'])

    def test_suivi_refuse(self):
        s = self.avec_cause()
        self.assertEqual(self.suivre(s, responsable_identifie=False, reparation_payee=True).status_code, 400)
        self.assertEqual(self.suivre(s, agent=self.agent_securite).status_code, 403)
        self.assertEqual(self.suivre(s, montant_prejudice='beaucoup').status_code, 400)
        sans_cause = self.creer_signalement(utilisateur=self.auteur)
        refus = self.suivre(sans_cause)
        self.assertEqual(refus.status_code, 400)
        self.assertIn("n'a pas indiqué", refus.json()['erreur'])
        self.client.force_login(self.voisin)
        self.assertEqual(self.post_json(f'/api/gestion/signalements/{s.pk}/suivi/', {}).status_code, 403)
        self.assertEqual(self.points(self.auteur, MouvementPoints.DECISIF), 0)

    # --- réponse officielle du service ---
    def test_reponse_du_service_publique_et_masquable_par_l_administrateur(self):
        s = self.creer_signalement(utilisateur=self.auteur)
        Vote.objects.create(utilisateur=self.voisin, signalement=s)
        self.client.force_login(self.agent_voirie)
        trop_court = self.post_json(f'/api/gestion/signalements/{s.pk}/reponses/', {'texte': 'Merci'})
        self.assertEqual(trop_court.status_code, 400)
        texte = "Le camion a été identifié ; la réfection du trottoir est prévue lundi."
        self.assertEqual(self.post_json(f'/api/gestion/signalements/{s.pk}/reponses/', {'texte': texte}).status_code, 200)
        public = self.detail(s)['reponses_service']
        self.assertEqual(public[0]['texte'], texte)
        self.assertEqual(public[0]['service'], s.sous_categorie.categorie.service)
        self.assertIsNone(public[0]['auteur'])     # le nom de l'agent n'est pas publié
        for personne in (self.auteur, self.voisin):
            self.assertTrue(Notification.objects.filter(destinataire=personne, type=Notification.REPONSE).exists())
        self.assertTrue(ActionModeration.objects.filter(signalement=s, type_action='reponse').exists())
        # Seul l'administrateur général masque, avec un motif
        reponse = ReponseService.objects.get()
        url = f'/api/gestion/reponses/{reponse.pk}/masquage/'
        self.client.force_login(self.agent_voirie)
        self.assertEqual(self.post_json(url, {'masquee': True, 'motif': 'Erreur de fiche'}).status_code, 403)
        self.client.force_login(self.administrateur())
        self.assertEqual(self.post_json(url, {'masquee': True, 'motif': ''}).status_code, 400)
        masquee = self.post_json(url, {'masquee': True, 'motif': 'Réponse publiée sur la mauvaise fiche'})
        self.assertEqual(masquee.status_code, 200)
        self.assertTrue(masquee.json()['reponses_service'][0]['masquee'])
        self.assertEqual(self.detail(s)['reponses_service'], [])
        self.assertTrue(ActionModeration.objects.filter(signalement=s, type_action='reponse_masquee').exists())

    # --- conduite dangereuse : rien à réparer ---
    def test_conduite_dangereuse_traitee_avec_une_note_sans_verification(self):
        conduite = SousCategorie.objects.get(nom=CONDUITE)
        reponse = self.envoyer(self.auteur, sous_categorie=conduite.pk, cause_vehicule='moto', photos=image_jpeg())
        s = Signalement.objects.get(pk=reponse.json()['id'])
        self.client.force_login(self.agent_securite)
        url = f'/api/gestion/signalements/{s.pk}/statut/'
        sans_note = self.client.post(url, {'statut': 'resolu', 'note': ''})
        self.assertEqual(sans_note.status_code, 400)
        self.assertIn('note est obligatoire', sans_note.json()['erreur'])
        ok = self.client.post(url, {'statut': 'resolu', 'note': 'Conducteur identifié et verbalisé par la police.'})
        self.assertEqual(ok.status_code, 200, ok.content)
        s.refresh_from_db()
        self.assertIsNotNone(s.date_confirmation)         # rien à faire vérifier
        self.assertIsNone(self.detail(s, self.auteur)['verification'])
        resolution = MouvementPoints.objects.get(utilisateur=self.auteur, nature=MouvementPoints.RESOLUTION)
        self.assertIsNotNone(resolution.disponible_le)    # payables tout de suite
        self.assertFalse(Notification.objects.filter(destinataire=self.auteur, type=Notification.VERIFICATION).exists())
        statut = Notification.objects.filter(destinataire=self.auteur, type=Notification.STATUT).first()
        self.assertIn('a été traité', statut.titre)

    # --- dossier PDF ---
    def test_dossier_pdf_reserve_au_service(self):
        s = self.avec_cause(video=video_mp4(), photos=image_jpeg(800, 600))
        self.suivre(s, proces_verbal='PV-77')
        url = f'/api/gestion/signalements/{s.pk}/dossier/'
        reponse = self.client.get(url)
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse['Content-Type'], 'application/pdf')
        self.assertTrue(reponse.content.startswith(b'%PDF-'))
        self.assertIn(f'dossier-signalement-{s.pk}.pdf', reponse['Content-Disposition'])
        self.client.force_login(self.agent_securite)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.auteur)
        self.assertEqual(self.client.get(url).status_code, 403)

    # --- transparence et référentiel ---
    def test_transparence_et_referentiel(self):
        s = self.avec_cause()
        self.avec_cause(cause_vehicule='moto', titre='Poteau renversé par une moto')
        self.suivre(s, reparation_payee=True, vehicule_immobilise=True)
        conduite = SousCategorie.objects.get(nom=CONDUITE)
        self.envoyer(self.auteur, sous_categorie=conduite.pk, cause_vehicule='voiture', video=video_mp4())
        degats = self.client.get('/api/transparence/').json()['degats']
        self.assertEqual(
            (degats['declares'], degats['identifies'], degats['repares'], degats['immobilises'], degats['conduites_dangereuses']),
            (2, 1, 1, 1, 1),
        )
        self.assertEqual({v['code']: v['total'] for v in degats['vehicules']}, {'camion': 1, 'moto': 1, 'voiture': 1})
        self.assertNotIn(b'RC 1234', self.client.get('/api/transparence/').content)
        referentiel = self.client.get('/api/referentiel/').json()
        self.assertEqual(referentiel['video'], {'duree_max': 60, 'taille_max_mo': 45})
        self.assertIn('camion', [v['code'] for v in referentiel['vehicules']])
        sous_categories = [sc for c in referentiel['categories'] for sc in c['sous_categories']]
        self.assertTrue(next(sc for sc in sous_categories if sc['nom'] == CONDUITE)['sans_reparation'])
        self.assertIn('decisif', self.client.get('/api/classement/').json()['bareme'])
