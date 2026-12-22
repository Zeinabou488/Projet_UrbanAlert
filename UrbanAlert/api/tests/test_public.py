# ==========================================
# TESTS : PARTIE PUBLIQUE DE L'API
# Lancer : python manage.py test api
# ==========================================

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.utils import timezone
from PIL import Image

from interactions.models import Commentaire, Vote
from signalements.models import Signalement
from .base import ApiTestCase, image_jpeg


class ReferentielEtAccueilTests(ApiTestCase):

    def test_referentiel_complet(self):
        donnees = self.client.get('/api/referentiel/').json()
        self.assertTrue(donnees['communes'][0]['quartiers'])
        self.assertTrue(donnees['categories'][0]['sous_categories'])
        self.assertEqual(
            [s['code'] for s in donnees['statuts']],
            ['en_attente', 'en_cours', 'resolu', 'rejete'],
        )
        self.assertEqual(donnees['zone']['sud_ouest'], [9.4, -13.85])

    def test_accueil_ne_compte_pas_les_rejetes(self):
        self.creer_signalement()
        self.creer_signalement(statut='rejete')
        chiffres = self.client.get('/api/accueil/').json()['chiffres']
        self.assertEqual(chiffres['total'], 1)

    def test_adresse_api_inconnue_en_json(self):
        reponse = self.client.get('/api/nexiste-pas/')
        self.assertEqual(reponse.status_code, 404)
        self.assertEqual(reponse.json()['code'], 'introuvable')


class ListeEtCarteTests(ApiTestCase):

    def test_rejetes_et_corbeille_masques_au_public(self):
        visible = self.creer_signalement()
        self.creer_signalement(statut='rejete')
        self.creer_signalement(date_suppression=timezone.now())
        ids = [s['id'] for s in self.client.get('/api/signalements/').json()['resultats']]
        self.assertEqual(ids, [visible.pk])

    def test_filtre_invalide_renvoie_400(self):
        for parametre in ('commune', 'categorie'):
            with self.subTest(parametre=parametre):
                reponse = self.client.get('/api/signalements/carte/', {parametre: 'abc'})
                self.assertEqual(reponse.status_code, 400)
                self.assertIn('erreur', reponse.json())

    def test_filtre_par_commune(self):
        signalement = self.creer_signalement()
        commune = signalement.quartier.commune_id
        self.assertEqual(
            len(self.client.get('/api/signalements/carte/', {'commune': commune}).json()['points']), 1
        )
        self.assertEqual(
            self.client.get('/api/signalements/', {'commune': 999999}).status_code, 400
        )

    def test_recherche_texte(self):
        self.creer_signalement(titre='Poteau électrique tombé')
        self.creer_signalement(titre='Ordures au marché')
        resultats = self.client.get('/api/signalements/', {'recherche': 'poteau'}).json()['resultats']
        self.assertEqual([s['titre'] for s in resultats], ['Poteau électrique tombé'])

    def test_carte_ignore_les_signalements_sans_position(self):
        self.creer_signalement(latitude=None, longitude=None)
        self.assertEqual(self.client.get('/api/signalements/carte/').json()['points'], [])

    def test_liste_sans_requete_par_signalement(self):
        for i in range(15):
            signalement = self.creer_signalement(titre=f'Signalement {i}')
            signalement.photos.create(fichier=f'signalements/test{i}.jpg')
        # comptage, page, photos : le nombre de requêtes ne dépend pas
        # du nombre de signalements
        with self.assertNumQueries(3):
            reponse = self.client.get('/api/signalements/')
        donnees = reponse.json()
        self.assertEqual(len(donnees['resultats']), 12)
        self.assertEqual(donnees['pagination']['pages'], 2)


class DetailTests(ApiTestCase):

    def test_rejete_visible_par_son_auteur_seulement(self):
        auteur = self.citoyen('auteur')
        signalement = self.creer_signalement(statut='rejete', utilisateur=auteur)
        url = f'/api/signalements/{signalement.pk}/'

        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.citoyen('autre'))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(auteur)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(self.admin_service())
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_auteur_anonyme_jamais_envoye_au_public(self):
        auteur = self.citoyen('discret')
        signalement = self.creer_signalement(utilisateur=auteur, est_anonyme=True)
        donnees = self.client.get(f'/api/signalements/{signalement.pk}/').json()
        self.assertIsNone(donnees['auteur'])
        self.assertNotIn('discret', self.client.get('/api/signalements/').content.decode())

    def test_signalement_dans_la_corbeille_introuvable(self):
        signalement = self.creer_signalement(date_suppression=timezone.now())
        self.client.force_login(self.admin_service())
        self.assertEqual(self.client.get(f'/api/signalements/{signalement.pk}/').status_code, 404)
        self.assertEqual(
            self.client.get(f'/api/gestion/signalements/{signalement.pk}/').status_code, 404
        )

    def test_commentaires_masques_absents(self):
        signalement = self.creer_signalement()
        auteur = self.citoyen()
        Commentaire.objects.create(utilisateur=auteur, signalement=signalement, contenu='Visible')
        Commentaire.objects.create(
            utilisateur=auteur, signalement=signalement, contenu='Masqué', est_modere=True
        )
        donnees = self.client.get(f'/api/signalements/{signalement.pk}/').json()
        self.assertEqual([c['contenu'] for c in donnees['commentaires']], ['Visible'])


class SoumissionTests(ApiTestCase):

    def test_soumission_anonyme_avec_photos_allegees(self):
        reponse = self.client.post(
            '/api/signalements/',
            self.donnees_soumission(photos=[image_jpeg(), image_jpeg(nom='b.jpg')]),
        )
        self.assertEqual(reponse.status_code, 201)
        signalement = Signalement.objects.get(pk=reponse.json()['id'])
        self.assertTrue(signalement.est_anonyme)
        self.assertEqual(signalement.statut.code, 'en_attente')
        self.assertEqual(signalement.historiques.count(), 1)
        self.assertEqual(signalement.photos.count(), 2)
        with Image.open(signalement.photos.first().fichier.path) as image:
            self.assertLessEqual(max(image.size), 1600)

    def test_citoyen_connecte_reste_auteur(self):
        citoyen = self.citoyen()
        self.client.force_login(citoyen)
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(est_anonyme='true'))
        signalement = Signalement.objects.get(pk=reponse.json()['id'])
        self.assertEqual(signalement.utilisateur, citoyen)
        self.assertTrue(signalement.est_anonyme)

    def test_robot_piege_par_le_champ_cache(self):
        reponse = self.client.post(
            '/api/signalements/', self.donnees_soumission(site_web='http://spam.example')
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertFalse(Signalement.objects.exists())

    def test_faux_fichier_image_refuse(self):
        # Un script déguisé en photo (.jpg, type image/jpeg)
        faux = SimpleUploadedFile('photo.jpg', b'<?php echo 1; ?>', content_type='image/jpeg')
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(photos=faux))
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('photos', reponse.json()['champs'])

    def test_cinq_photos_refusees(self):
        photos = [image_jpeg(200, 200, nom=f'{i}.jpg') for i in range(5)]
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(photos=photos))
        self.assertEqual(reponse.status_code, 400)

    def test_limite_de_signalements_anonymes(self):
        for _ in range(5):
            self.assertEqual(
                self.client.post('/api/signalements/', self.donnees_soumission()).status_code, 201
            )
        reponse = self.client.post('/api/signalements/', self.donnees_soumission())
        self.assertEqual(reponse.status_code, 429)
        self.assertEqual(Signalement.objects.count(), 5)

    def test_position_hors_de_conakry_refusee(self):
        reponse = self.client.post(
            '/api/signalements/', self.donnees_soumission(latitude='9.313485', longitude='-13.822174')
        )
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('en dehors de Conakry', reponse.json()['erreur'])

    def test_une_seule_coordonnee_refusee(self):
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(longitude=''))
        self.assertEqual(reponse.status_code, 400)
        self.assertIn('incomplète', reponse.json()['erreur'])

    def test_sans_position_accepte(self):
        reponse = self.client.post(
            '/api/signalements/', self.donnees_soumission(latitude='', longitude='', adresse_manuelle='Marché Madina')
        )
        self.assertEqual(reponse.status_code, 201)


class VotesTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.signalement = self.creer_signalement(utilisateur=self.auteur)
        self.url = f'/api/signalements/{self.signalement.pk}/vote/'

    def test_visiteur_doit_se_connecter(self):
        self.assertEqual(self.client.post(self.url).status_code, 401)

    def test_auteur_ne_peut_pas_voter(self):
        self.client.force_login(self.auteur)
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.assertFalse(Vote.objects.exists())

    def test_autre_citoyen_vote_puis_retire(self):
        self.client.force_login(self.citoyen('voisin'))
        self.assertEqual(self.client.post(self.url).json(), {'a_vote': True, 'nb_votes': 1})
        self.assertEqual(self.client.post(self.url).json(), {'a_vote': False, 'nb_votes': 0})

    def test_ancien_auto_vote_peut_etre_retire(self):
        Vote.objects.create(utilisateur=self.auteur, signalement=self.signalement)
        self.client.force_login(self.auteur)
        self.assertEqual(self.client.post(self.url).json()['a_vote'], False)


class CommentairesTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.signalement = self.creer_signalement()
        self.url = f'/api/signalements/{self.signalement.pk}/commentaires/'
        self.citoyen_connecte = self.citoyen()
        self.client.force_login(self.citoyen_connecte)

    def test_commentaire_ajoute(self):
        reponse = self.post_json(self.url, {'contenu': 'Même problème devant chez moi.'})
        self.assertEqual(reponse.status_code, 201)
        self.assertTrue(reponse.json()['est_a_moi'])

    def test_commentaire_trop_long_refuse(self):
        self.assertEqual(self.post_json(self.url, {'contenu': 'x' * 1001}).status_code, 400)

    def test_limite_de_commentaires(self):
        for i in range(10):
            self.post_json(self.url, {'contenu': f'Message {i}'})
        self.assertEqual(self.post_json(self.url, {'contenu': 'Encore'}).status_code, 429)

    def test_suppression_par_son_auteur_uniquement(self):
        commentaire = Commentaire.objects.create(
            utilisateur=self.citoyen('autre'), signalement=self.signalement, contenu='À moi'
        )
        url = f'/api/commentaires/{commentaire.pk}/'
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertTrue(Commentaire.objects.filter(pk=commentaire.pk).exists())


class SecuriteTests(ApiTestCase):

    def test_post_sans_jeton_csrf_refuse_en_json(self):
        client = Client(enforce_csrf_checks=True)
        reponse = client.post(
            '/api/compte/connexion/', {'username': 'x', 'password': 'y'},
            content_type='application/json',
        )
        self.assertEqual(reponse.status_code, 403)
        self.assertEqual(reponse.json()['code'], 'csrf')

    def test_session_depose_le_cookie_csrf(self):
        reponse = self.client.get('/api/session/')
        self.assertIn('csrftoken', reponse.cookies)
        self.assertIsNone(reponse.json()['utilisateur'])

    def test_pages_angular_servies_par_django(self):
        reponse = self.client.get('/signalements/12')
        self.assertIn(reponse.status_code, (200, 503))
        self.assertNotIn('application/json', reponse['Content-Type'])
