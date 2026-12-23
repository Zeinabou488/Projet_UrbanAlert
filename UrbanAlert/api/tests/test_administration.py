# ==========================================
# TESTS DU LOT 8 : ADMINISTRATION
# - barème des points daté : seuls les gains à venir changent ;
# - services : créer, modifier, retirer un type, supprimer un service vide ;
# - annonces de travaux : publier, prévenir les quartiers, avertir
#   « Signaler », annuler ; chacun son service ;
# - journal complet et fil d'activité : périmètre, filtres, curseur, CSV ;
# - résumé quotidien ;
# - carte de chaleur, palmarès des quartiers, export Open311.
# ==========================================

from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.utils import timezone

from interactions.models import AlerteQuartier, Commentaire, Vote
from localisation.models import Quartier
from moderation.models import ActionModeration
from notifications.models import Notification
from points.models import BaremePoints, MouvementPoints
from points.services import bareme, bareme_au
from signalements.models import CategorieProbleme, SousCategorie
from travaux.models import AnnonceTravaux

from .base import ApiTestCase, image_jpeg
from .test_equipe import BaseEquipe


class BaremeTests(BaseEquipe):

    def setUp(self):
        super().setUp()
        self.general = self.administrateur('general')

    def changer(self, qui=None, **valeurs):
        self.client.force_login(qui or self.general)
        return self.post_json('/api/gestion/points/bareme/', valeurs)

    def test_l_administration_voit_le_bareme_d_origine(self):
        self.client.force_login(self.general)
        corps = self.client.get('/api/gestion/points/bareme/').json()
        self.assertEqual(len(corps['champs']), 10)
        self.assertEqual(corps['valeurs']['moyen'], 25)
        self.assertEqual(corps['valeurs']['confirmation'], 1)
        self.assertEqual(len(corps['historique']), 1)
        self.assertEqual(corps['fixes']['confirmations'], 5)

    def test_reserve_a_l_administrateur_general(self):
        for qui in (self.chef, self.agent1, self.auteur):
            self.client.force_login(qui)
            self.assertEqual(self.client.get('/api/gestion/points/bareme/').status_code, 403)
            self.assertEqual(self.changer(qui, moyen=40).status_code, 403)

    def test_une_nouvelle_version_datee_et_journalisee(self):
        reponse = self.changer(moyen=40, serie=30, motif="Plus de moyens cette année")
        self.assertEqual(reponse.status_code, 200, reponse.content)
        corps = reponse.json()
        self.assertEqual(corps['valeurs']['moyen'], 40)
        self.assertEqual(len(corps['historique']), 2)
        self.assertEqual(BaremePoints.objects.count(), 2)
        action = ActionModeration.objects.get(type_action='bareme')
        self.assertIn('25 → 40', action.motif)
        self.assertIn('Plus de moyens', action.motif)
        self.assertIsNone(action.categorie_id)

    def test_montants_controles(self):
        self.assertEqual(self.changer(moyen=25).status_code, 400)  # rien n'a changé
        self.assertEqual(self.changer(moyen=501).status_code, 400)
        self.assertEqual(self.changer(moyen='beaucoup').status_code, 400)
        self.assertEqual(self.changer(moyen=-1).status_code, 400)
        self.assertEqual(BaremePoints.objects.count(), 1)

    def test_seuls_les_gains_a_venir_changent(self):
        # Résolu et confirmé avant le changement
        ancien = self.creer_signalement(
            utilisateur=self.auteur, statut='resolu', priorite='moyen',
            date_resolution=timezone.now() - timedelta(days=2),
        )
        voisin = self.citoyen('voisin')
        vote = Vote.objects.create(utilisateur=voisin, signalement=ancien)
        Vote.objects.filter(pk=vote.pk).update(date_vote=timezone.now() - timedelta(days=3))
        call_command('recalculer_points', stdout=StringIO())
        self.auteur.refresh_from_db()
        voisin.refresh_from_db()
        points_auteur, points_voisin = self.auteur.points, voisin.points
        self.assertGreater(points_auteur, 0)
        self.assertEqual(points_voisin, 1)

        self.assertEqual(self.changer(moyen=40, confirmation=3).status_code, 200)
        call_command('recalculer_points', stdout=StringIO())
        self.auteur.refresh_from_db()
        voisin.refresh_from_db()
        self.assertEqual(self.auteur.points, points_auteur)
        self.assertEqual(voisin.points, points_voisin)
        self.assertEqual(bareme(ancien), 25)

        # Résolu après : le nouveau barème
        nouveau = self.creer_signalement(utilisateur=self.auteur, statut='resolu', priorite='moyen', date_resolution=timezone.now())
        self.assertEqual(bareme(nouveau), 40)
        self.assertEqual(bareme_au()['confirmation'], 3)

    def test_la_fiche_verification_annonce_le_montant_en_vigueur(self):
        self.changer(verification=7)
        resolu = self.creer_signalement(utilisateur=self.auteur, statut='resolu', date_resolution=timezone.now())
        self.client.force_login(self.citoyen('voisin'))
        fiche = self.client.get(f'/api/signalements/{resolu.pk}/').json()
        self.assertEqual(fiche['verification']['points_photo'], 7)


class ServicesTests(BaseEquipe):

    def setUp(self):
        super().setUp()
        self.general = self.administrateur('general')
        self.client.force_login(self.general)

    def nouveau_service(self, **champs):
        corps = {
            'nom': 'Transports publics', 'service': 'Service des transports', 'description': 'Gares et arrêts.',
            'couleur': '#3366AA', 'icone': 'camion',
            'types': [
                {'nom': 'Arrêt de bus abîmé', 'delai_jours': 10, 'priorite_defaut': 'faible'},
                {'nom': 'Taxi dangereux', 'delai_jours': 3, 'priorite_defaut': 'eleve', 'sans_reparation': True},
            ],
            **champs,
        }
        return self.post_json('/api/gestion/services/', corps)

    def test_liste_des_services_avec_leurs_chiffres(self):
        corps = self.client.get('/api/gestion/services/').json()
        self.assertEqual(len(corps['services']), 9)
        voirie = next(s for s in corps['services'] if s['id'] == self.service.pk)
        self.assertEqual(voirie['signalements'], 1)
        self.assertEqual(voirie['agents'], 2)
        self.assertEqual(voirie['responsables'], ['chef_voirie'])
        self.assertFalse(voirie['supprimable'])
        self.assertIn('camion', corps['icones'])

    def test_creer_un_dixieme_service(self):
        reponse = self.nouveau_service()
        self.assertEqual(reponse.status_code, 200, reponse.content)
        service = CategorieProbleme.objects.get(nom='Transports publics')
        self.assertEqual(service.couleur, '#3366aa')
        self.assertEqual(
            list(service.sous_categories.order_by('ordre').values_list('nom', flat=True)),
            ['Arrêt de bus abîmé', 'Taxi dangereux', 'Autre (à préciser dans la description)'],
        )
        self.assertTrue(service.sous_categories.get(nom='Taxi dangereux').sans_reparation)
        self.assertEqual(reponse.json()['cree'], service.pk)
        action = ActionModeration.objects.get(type_action='service')
        self.assertEqual(action.categorie_id, service.pk)
        # Proposé tout de suite aux habitants
        referentiel = self.client.get('/api/referentiel/').json()
        self.assertIn('Transports publics', [c['nom'] for c in referentiel['categories']])

    def test_champs_d_un_service_controles(self):
        for champs in (
            {'couleur': 'rouge'}, {'icone': 'licorne'}, {'nom': 'Routes et voirie'}, {'nom': 'ab'},
            {'types': []}, {'types': [{'nom': 'Pareil'}, {'nom': 'pareil'}]}, {'types': [{'nom': 'Ok type', 'delai_jours': 0}]},
        ):
            reponse = self.nouveau_service(**champs)
            self.assertEqual(reponse.status_code, 400, (champs, reponse.content))
        self.assertEqual(CategorieProbleme.objects.count(), 9)

    def test_reserve_a_l_administrateur_general(self):
        self.client.force_login(self.chef)
        self.assertEqual(self.client.get('/api/gestion/services/').status_code, 403)
        self.assertEqual(self.nouveau_service().status_code, 403)

    def test_modifier_un_service(self):
        reponse = self.post_json(f'/api/gestion/services/{self.service.pk}/', {'couleur': '#112233', 'icone': 'chantier'})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.service.refresh_from_db()
        self.assertEqual((self.service.couleur, self.service.icone), ('#112233', 'chantier'))
        self.assertIn('couleur', ActionModeration.objects.get(type_action='service').motif)

    def test_ajouter_un_type_avant_autre(self):
        reponse = self.post_json(f'/api/gestion/services/{self.service.pk}/types/', {'nom': 'Dos-d’âne sauvage', 'delai_jours': 5})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        noms = list(self.service.sous_categories.order_by('ordre', 'nom').values_list('nom', flat=True))
        self.assertEqual(noms[-2:], ['Dos-d’âne sauvage', 'Autre (à préciser dans la description)'])
        doublon = self.post_json(f'/api/gestion/services/{self.service.pk}/types/', {'nom': 'dos-d’âne SAUVAGE'})
        self.assertEqual(doublon.status_code, 400)

    def test_retirer_un_type_le_cache_du_formulaire_sans_rien_effacer(self):
        type_ = self.signalement.sous_categorie
        reponse = self.post_json(f'/api/gestion/types/{type_.pk}/', {'active': False})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        type_.refresh_from_db()
        self.assertFalse(type_.active)
        # Plus proposé dans « Signaler »...
        self.client.force_login(self.auteur)
        reponse = self.client.post('/api/signalements/', self.donnees_soumission(sous_categorie=type_.pk, photos=image_jpeg()))
        self.assertEqual(reponse.status_code, 400)
        self.assertIn("n'est plus proposé", reponse.json()['champs']['sous_categorie'][0])
        # ... mais ses signalements restent
        self.assertEqual(self.client.get(f'/api/signalements/{self.signalement.pk}/').status_code, 200)

    def test_un_service_garde_un_type_propose(self):
        service = self.categorie('Routes et voirie')
        types = list(service.sous_categories.all())
        for t in types[:-1]:
            self.assertEqual(self.post_json(f'/api/gestion/types/{t.pk}/', {'active': False}).status_code, 200)
        self.assertEqual(self.post_json(f'/api/gestion/types/{types[-1].pk}/', {'active': False}).status_code, 400)

    def test_supprimer_seulement_un_service_jamais_utilise(self):
        self.assertEqual(self.post_json(f'/api/gestion/services/{self.service.pk}/suppression/').status_code, 400)
        self.nouveau_service()
        vide = CategorieProbleme.objects.get(nom='Transports publics')
        reponse = self.post_json(f'/api/gestion/services/{vide.pk}/suppression/')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertFalse(CategorieProbleme.objects.filter(pk=vide.pk).exists())
        self.assertFalse(SousCategorie.objects.filter(categorie_id=vide.pk).exists())


class TravauxTests(BaseEquipe):

    def setUp(self):
        super().setUp()
        self.general = self.administrateur('general')
        self.quartier = Quartier.objects.first()
        self.abonne = self.citoyen('abonne')
        AlerteQuartier.objects.create(utilisateur=self.abonne, quartier=self.quartier)

    def publier(self, qui=None, **champs):
        self.client.force_login(qui or self.chef)
        maintenant = timezone.localtime()
        corps = {
            'nature': 'route_fermee', 'titre': 'Réfection de la route du Niger',
            'description': "La route est fermée entre le carrefour et le marché ; déviation par la corniche.",
            'lieu': 'Carrefour du marché', 'latitude': '9.550000', 'longitude': '-13.650000', 'rayon_m': 300,
            'debut': maintenant.strftime('%Y-%m-%dT%H:%M'), 'fin': (maintenant + timedelta(days=5)).strftime('%Y-%m-%d'),
            'quartiers': [self.quartier.pk], 'sous_categories': [],
            **champs,
        }
        return self.post_json('/api/gestion/travaux/', corps)

    def test_l_administrateur_du_service_publie_et_les_quartiers_sont_prevenus(self):
        reponse = self.publier()
        self.assertEqual(reponse.status_code, 201, reponse.content)
        self.assertIn('1 habitant abonné', reponse.json()['message'])
        annonce = AnnonceTravaux.objects.get()
        self.assertEqual(annonce.categorie_id, self.service.pk)
        self.assertEqual(annonce.etat, 'en_cours')
        alerte = Notification.objects.get(type=Notification.TRAVAUX)
        self.assertEqual(alerte.destinataire, self.abonne)
        self.assertEqual(alerte.lien, f'/travaux#annonce-{annonce.pk}')
        action = ActionModeration.objects.get(type_action='annonce')
        self.assertEqual(action.categorie_id, self.service.pk)
        # Publique pour tout le monde
        self.client.logout()
        publiques = self.client.get('/api/travaux/').json()['annonces']
        self.assertEqual([a['id'] for a in publiques], [annonce.pk])
        self.assertNotIn('cree_par', publiques[0])

    def test_signaler_previent_des_travaux_au_point_choisi(self):
        self.publier(sous_categories=[self.signalement.sous_categorie_id])
        self.client.logout()
        dedans = self.client.get('/api/travaux/au-point/', {'lat': '9.551', 'lng': '-13.650'}).json()['annonces']
        self.assertEqual(len(dedans), 1)
        loin = self.client.get('/api/travaux/au-point/', {'lat': '9.600', 'lng': '-13.650'}).json()['annonces']
        self.assertEqual(loin, [])
        autre_type = SousCategorie.objects.filter(categorie=self.service).exclude(pk=self.signalement.sous_categorie_id).first()
        filtre = self.client.get(
            '/api/travaux/au-point/', {'lat': '9.551', 'lng': '-13.650', 'sous_categorie': autre_type.pk},
        ).json()['annonces']
        self.assertEqual(filtre, [])
        autre_service = SousCategorie.objects.exclude(categorie=self.service).first()
        self.assertEqual(self.client.get(
            '/api/travaux/au-point/', {'lat': '9.551', 'lng': '-13.650', 'sous_categorie': autre_service.pk},
        ).json()['annonces'], [])
        self.assertEqual(self.client.get('/api/travaux/au-point/').status_code, 400)

    def test_ni_agent_ni_habitant_ne_publient(self):
        self.assertEqual(self.publier(self.agent1).status_code, 403)
        self.assertEqual(self.publier(self.auteur).status_code, 403)

    def test_chacun_son_service(self):
        self.publier()
        annonce = AnnonceTravaux.objects.get()
        autre_chef = self.admin_service('chef_eau', categorie=CategorieProbleme.objects.exclude(pk=self.service.pk).first())
        self.client.force_login(autre_chef)
        self.assertEqual(self.post_json(f'/api/gestion/travaux/{annonce.pk}/annulation/', {'motif': 'Pas chez nous'}).status_code, 403)
        self.assertEqual(self.client.get('/api/gestion/travaux/').json()['actives'], [])
        # L'administration publie pour le service choisi
        reponse = self.publier(self.general, categorie=autre_chef.service_id)
        self.assertEqual(reponse.status_code, 201, reponse.content)
        self.assertEqual(reponse.json()['annonce']['service']['id'], autre_chef.service_id)
        self.assertEqual(self.publier(self.general, categorie='').status_code, 400)

    def test_champs_controles(self):
        maintenant = timezone.localtime()
        for champs in (
            {'latitude': '10.5'}, {'rayon_m': 10}, {'rayon_m': 5000}, {'titre': 'Court'},
            {'fin': (maintenant - timedelta(days=1)).strftime('%Y-%m-%d')},
            {'fin': (maintenant + timedelta(days=120)).strftime('%Y-%m-%d')},
            {'debut': (maintenant - timedelta(days=3)).strftime('%Y-%m-%dT%H:%M')},
            {'nature': 'fete'}, {'quartiers': [999999]},
            {'sous_categories': [SousCategorie.objects.exclude(categorie=self.service).first().pk]},
        ):
            reponse = self.publier(**champs)
            self.assertEqual(reponse.status_code, 400, (champs, reponse.content))
        self.assertFalse(AnnonceTravaux.objects.exists())

    def test_annuler_avec_un_motif(self):
        self.publier()
        annonce = AnnonceTravaux.objects.get()
        url = f'/api/gestion/travaux/{annonce.pk}/annulation/'
        self.assertEqual(self.post_json(url, {'motif': ''}).status_code, 400)
        reponse = self.post_json(url, {'motif': 'Travaux reportés au mois prochain'})
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(reponse.json()['annonce']['etat'], 'annulee')
        self.assertEqual(self.post_json(url, {'motif': 'Encore une fois'}).status_code, 400)
        self.assertEqual(Notification.objects.filter(type=Notification.TRAVAUX, destinataire=self.abonne).count(), 2)
        self.assertEqual(self.client.get('/api/travaux/').json()['annonces'], [])
        self.assertEqual(len(self.client.get('/api/gestion/travaux/').json()['passees']), 1)

    def test_modifier_une_annonce(self):
        self.publier()
        annonce = AnnonceTravaux.objects.get()
        self.client.force_login(self.chef)
        reponse = self.post_json(f'/api/gestion/travaux/{annonce.pk}/', {
            'nature': 'coupure_eau', 'titre': 'Coupure d’eau à Kaloum', 'description': annonce.description,
            'latitude': '9.550000', 'longitude': '-13.650000', 'rayon_m': 800,
            'debut': timezone.localtime(annonce.debut).strftime('%Y-%m-%dT%H:%M'),
            'fin': timezone.localtime(annonce.fin).strftime('%Y-%m-%dT%H:%M'), 'quartiers': [],
        })
        self.assertEqual(reponse.status_code, 200, reponse.content)
        annonce.refresh_from_db()
        self.assertEqual((annonce.nature, annonce.rayon_m), ('coupure_eau', 800))
        self.assertEqual(ActionModeration.objects.filter(type_action='annonce').count(), 2)


class JournalTests(BaseEquipe):

    def setUp(self):
        super().setUp()
        self.general = self.administrateur('general')
        self.autre_service = CategorieProbleme.objects.exclude(pk=self.service.pk).first()
        self.ailleurs = self.creer_signalement(
            utilisateur=self.auteur, sous_categorie=self.autre_service.sous_categories.first(), titre='Ailleurs',
        )

    def fil(self, qui, **filtres):
        self.client.force_login(qui)
        reponse = self.client.get('/api/gestion/journal/', filtres)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        return reponse.json()

    def test_l_administrateur_du_service_voit_tout_son_service_et_rien_d_autre(self):
        self.assertEqual(self.prendre(self.agent1).status_code, 200)
        Commentaire.objects.create(utilisateur=self.citoyen('voisin'), signalement=self.signalement, contenu='Toujours là')
        Commentaire.objects.create(utilisateur=self.auteur, signalement=self.ailleurs, contenu='Autre service')
        evenements = self.fil(self.chef)['evenements']
        types = {e['type'] for e in evenements}
        self.assertTrue({'prise_en_charge', 'nouveau', 'commentaire'} <= types, types)
        self.assertNotIn(self.ailleurs.pk, {(e['signalement'] or {}).get('id') for e in evenements})
        prise = next(e for e in evenements if e['type'] == 'prise_en_charge')
        self.assertEqual(prise['par'], 'Aminata Bah')
        self.assertEqual(prise['famille'], 'equipe')
        # L'administration voit tout
        tout = self.fil(self.general)['evenements']
        self.assertIn(self.ailleurs.pk, {(e['signalement'] or {}).get('id') for e in tout})

    def test_auteur_anonyme_cache_au_service(self):
        anonyme = self.creer_signalement(utilisateur=self.auteur, est_anonyme=True, titre='Anonyme')
        e = next(e for e in self.fil(self.chef)['evenements'] if (e['signalement'] or {}).get('id') == anonyme.pk)
        self.assertEqual(e['par'], 'Anonyme')
        # Et le filtre par compte ne le retrouve pas
        ids = {(e['signalement'] or {}).get('id') for e in self.fil(self.chef, compte='auteur')['evenements']}
        self.assertNotIn(anonyme.pk, ids)
        self.assertIn(self.signalement.pk, ids)

    def test_actions_d_administration_du_service(self):
        self.client.force_login(self.chef)
        reponse = self.client.post('/api/gestion/equipe/', {'first_name': 'Fanta', 'last_name': 'Touré', 'telephone': '622 33 44 55'})
        self.assertEqual(reponse.status_code, 201, reponse.content)
        self.client.force_login(self.general)
        self.post_json('/api/gestion/points/bareme/', {'moyen': 30})
        admin = self.fil(self.chef, famille='administration')['evenements']
        self.assertEqual([e['type'] for e in admin], ['compte'])
        self.assertIn('Fanta Touré', admin[0]['cible'])
        self.assertNotIn(reponse.json()['mot_de_passe'], str(admin))
        general = self.fil(self.general, famille='administration')['evenements']
        self.assertEqual({e['type'] for e in general}, {'compte', 'bareme'})

    def test_filtres_numero_et_service(self):
        self.prendre(self.agent1)
        par_numero = self.fil(self.general, numero=str(self.signalement.pk))['evenements']
        self.assertTrue(par_numero)
        self.assertEqual({e['signalement']['id'] for e in par_numero}, {self.signalement.pk})
        par_service = self.fil(self.general, service=self.autre_service.pk)['evenements']
        self.assertEqual({e['signalement']['id'] for e in par_service}, {self.ailleurs.pk})
        # Un administrateur de service ne sort pas de son service
        self.assertNotIn(self.ailleurs.pk, {
            (e['signalement'] or {}).get('id') for e in self.fil(self.chef, service=self.autre_service.pk)['evenements']
        })
        self.client.force_login(self.chef)
        self.assertEqual(self.client.get('/api/gestion/journal/', {'famille': 'tout'}).status_code, 400)
        self.assertEqual(self.client.get('/api/gestion/journal/', {'du': 'hier'}).status_code, 400)

    def test_pagination_par_curseur(self):
        voisins = [self.citoyen(f'voisin{i}') for i in range(60)]
        for v in voisins:
            Commentaire.objects.create(utilisateur=v, signalement=self.signalement, contenu='Moi aussi')
        page1 = self.fil(self.chef)
        self.assertEqual(len(page1['evenements']), 50)
        self.assertIsNotNone(page1['avant'])
        page2 = self.fil(self.chef, avant=page1['avant'])
        self.assertTrue(page2['evenements'])
        self.assertLess(page2['evenements'][0]['date'], page1['evenements'][-1]['date'])
        # 60 commentaires et le nouveau signalement
        self.assertEqual(len(page1['evenements']) + len(page2['evenements']), 61)

    def test_export_csv(self):
        Commentaire.objects.create(utilisateur=self.citoyen('voisin'), signalement=self.signalement, contenu='=SOMME(A1)')
        self.client.force_login(self.chef)
        reponse = self.client.get('/api/gestion/journal/export/')
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse['Content-Type'], 'text/csv; charset=utf-8')
        texte = reponse.content.decode('utf-8-sig')
        self.assertTrue(texte.startswith('Date;Famille;Action;Par'))
        self.assertIn("'=SOMME(A1)", texte)
        self.assertNotIn('Ailleurs', texte)

    def test_reserve_aux_administrateurs(self):
        for qui in (self.agent1, self.auteur):
            self.client.force_login(qui)
            self.assertEqual(self.client.get('/api/gestion/journal/').status_code, 403)
            self.assertEqual(self.client.get('/api/gestion/journal/export/').status_code, 403)


class ResumeQuotidienTests(BaseEquipe):

    def test_resume_de_la_veille_une_seule_fois(self):
        self.prendre(self.agent1)
        hier = timezone.localdate() - timedelta(days=1)
        self.signalement.__class__.objects.filter(pk=self.signalement.pk).update(
            date_creation=timezone.now() - timedelta(days=1), pris_en_charge_le=timezone.now() - timedelta(days=1),
        )
        self.administrateur('general')
        call_command('resume_quotidien', stdout=StringIO())
        resume = Notification.objects.get(type=Notification.RESUME, destinataire=self.chef)
        self.assertIn(f"{hier:%d/%m}", resume.titre)
        self.assertIn('1 nouveau signalement', resume.message)
        self.assertIn('Aminata Bah 1', resume.message)
        self.assertEqual(resume.lien, f'/gestion/journal?du={hier.isoformat()}&au={hier.isoformat()}')
        self.assertTrue(Notification.objects.filter(type=Notification.RESUME, destinataire__username='general').exists())
        self.assertFalse(Notification.objects.filter(type=Notification.RESUME, destinataire=self.agent1).exists())
        call_command('resume_quotidien', stdout=StringIO())
        self.assertEqual(Notification.objects.filter(type=Notification.RESUME).count(), 2)

    def test_resume_sur_la_page_journal(self):
        self.client.force_login(self.chef)
        corps = self.client.get('/api/gestion/journal/resume/', {'jour': timezone.localdate().isoformat()}).json()
        self.assertEqual(corps['nouveaux'], 1)
        self.assertEqual(corps['ouverts'], 1)
        self.assertIn('nouveau signalement', corps['texte'])


class ChaleurPalmaresOpen311Tests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.auteur = self.citoyen('auteur')
        self.public = self.creer_signalement(utilisateur=self.auteur, titre='Public')
        self.rejete = self.creer_signalement(utilisateur=self.auteur, statut='rejete', titre='Rejeté')
        self.type_sensible = SousCategorie.objects.filter(sensible=True).first()
        self.sensible = self.creer_signalement(utilisateur=self.auteur, sous_categorie=self.type_sensible, titre='Sensible')

    def test_carte_de_chaleur_publique(self):
        points = self.client.get('/api/carte/chaleur/').json()['points']
        self.assertEqual(len(points), 1)
        self.assertEqual(points[0][:2], [9.55, -13.65])

    def test_carte_de_chaleur_de_la_gestion(self):
        chef = self.admin_service('chef', categorie=self.type_sensible.categorie)
        self.client.force_login(chef)
        # Son service (le sensible compris), puis tout ce que le compte peut voir
        self.assertEqual(self.client.get('/api/gestion/carte/chaleur/').json()['total'], 1)
        self.assertEqual(self.client.get('/api/gestion/carte/chaleur/', {'perimetre': 'tous'}).json()['total'], 2)
        # Le rejet d'un autre service reste invisible, même avec « tous »
        self.assertEqual(self.client.get('/api/gestion/carte/chaleur/', {'etat': 'tous', 'perimetre': 'tous'}).json()['total'], 2)
        self.client.force_login(self.auteur)
        self.assertEqual(self.client.get('/api/gestion/carte/chaleur/').status_code, 403)

    def test_palmares_des_quartiers(self):
        quartier = Quartier.objects.last()
        for i in range(5):
            s = self.creer_signalement(utilisateur=self.auteur, quartier=quartier, statut='resolu' if i < 4 else 'en_cours')
            if i < 4:
                s.__class__.objects.filter(pk=s.pk).update(date_resolution=s.date_creation + timedelta(days=2))
        corps = self.client.get('/api/transparence/quartiers/').json()
        self.assertEqual(corps['mobilises'][0]['id'], quartier.pk)
        self.assertEqual(corps['mieux_repares'], [
            {'id': quartier.pk, 'nom': quartier.nom, 'commune': quartier.commune.nom, 'total': 5, 'resolus': 4, 'taux': 80},
        ])
        self.assertEqual(corps['plus_vite'][0]['jours'], 2.0)
        self.assertNotIn('pire', str(corps).lower())
        self.assertEqual(self.client.get('/api/transparence/quartiers/', {'periode': '30'}).json()['periode'], '30')

    def test_open311_types_et_signalements_publics_seulement(self):
        services = self.client.get('/api/open311/v2/services.json').json()
        codes = {s['service_code'] for s in services}
        self.assertNotIn(str(self.type_sensible.pk), codes)
        self.assertIn(str(self.public.sous_categorie_id), codes)
        self.assertTrue(all(s['group'] for s in services))

        demandes = self.client.get('/api/open311/v2/requests.json').json()
        self.assertEqual([d['service_request_id'] for d in demandes], [str(self.public.pk)])
        self.assertEqual(demandes[0]['status'], 'open')
        self.assertNotIn('auteur', str(demandes))
        self.assertEqual(self.client.get('/api/open311/v2/requests.json', {'status': 'closed'}).json(), [])
        self.assertEqual(self.client.get('/api/open311/v2/requests.json', {'status': 'peut-etre'}).status_code, 400)
        self.assertEqual(self.client.get('/api/open311/v2/requests.json', {'start_date': 'hier'}).status_code, 400)

    def test_open311_un_signalement(self):
        une = self.client.get(f'/api/open311/v2/requests/{self.public.pk}.json')
        self.assertEqual(une.status_code, 200)
        self.assertEqual(len(une.json()), 1)
        absente = self.client.get(f'/api/open311/v2/requests/{self.sensible.pk}.json')
        self.assertEqual(absente.status_code, 404)
        self.assertEqual(absente.json()[0]['code'], 404)
        decouverte = self.client.get('/api/open311/v2/discovery.json').json()
        self.assertEqual(decouverte['endpoints'][0]['specification'], 'http://wiki.open311.org/GeoReport_v2')
        self.assertEqual(self.client.post('/api/open311/v2/requests.json').status_code, 405)

    def test_un_type_retire_sort_d_open311(self):
        type_ = self.public.sous_categorie
        SousCategorie.objects.filter(pk=type_.pk).update(active=False)
        codes = {s['service_code'] for s in self.client.get('/api/open311/v2/services.json').json()}
        self.assertNotIn(str(type_.pk), codes)
        self.assertEqual(MouvementPoints.objects.count(), 0)
