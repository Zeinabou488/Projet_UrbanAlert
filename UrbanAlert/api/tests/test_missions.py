# Tests du lot 5 : missions et signaleurs certifiés.
# Missions publiées par un service (zone, types acceptés, bonus, places,
# objectif, date limite, ouverte à tous ou réservée aux certifiés), places
# des citoyens, signalements envoyés pour une mission (code court, zone,
# type), validation par l'agent (bonus disponible tout de suite), objectif,
# clôture ; certification (Gardien du quartier, 95 %, charte, décision de
# l'administrateur général), × 1,5 sans cumul, attestation PDF.

from datetime import timedelta

from django.utils import timezone

from missions.models import Certification, ContributionMission, Mission, Participation
from missions.services import creer_mission, est_certifie
from moderation.models import ActionModeration
from notifications.models import Notification
from points.models import MouvementPoints
from points.services import ajuster
from signalements.models import Signalement, SousCategorie, StatutSignalement

from .base import ApiTestCase


class MissionsTests(ApiTestCase):

    def setUp(self):
        super().setUp()
        self.type_voirie = SousCategorie.objects.first()
        self.voirie = self.type_voirie.categorie
        self.agent_voirie = self.admin_service()
        self.autre_service = SousCategorie.objects.exclude(categorie=self.voirie).first().categorie
        self.agent_autre = self.admin_service('agent_autre', self.autre_service)
        self.habitant = self.citoyen('habitant')

    # --- outils ---
    def valeurs_mission(self, **champs):
        valeurs = {
            'titre': 'Recenser les nids-de-poule',
            'description': 'Signalez chaque nid-de-poule de la zone, photo à l’appui, avant la saison des pluies.',
            'sous_categories': [],
            'latitude': '9.550000', 'longitude': '-13.650000', 'rayon_m': 500,
            'bonus': 5, 'places': 10, 'objectif': 20,
            'date_limite': (timezone.localdate() + timedelta(days=10)).isoformat(),
            'reservee_certifies': False,
        }
        valeurs.update(champs)
        return valeurs

    def mission(self, **champs):
        return creer_mission(self.valeurs_mission(**champs), self.agent_voirie)

    def rejoindre(self, mission, utilisateur):
        self.client.force_login(utilisateur)
        return self.post_json(f'/api/missions/{mission.code}/participation/', {'participer': True})

    def envoyer(self, utilisateur, code, **champs):
        self.client.force_login(utilisateur)
        return self.client.post('/api/signalements/', self.donnees_soumission(mission=code, **champs))

    def contribution(self, mission, utilisateur=None):
        utilisateur = utilisateur or self.habitant
        if not Participation.objects.filter(mission=mission, utilisateur=utilisateur).exists():
            self.assertEqual(self.rejoindre(mission, utilisateur).status_code, 200)
        r = self.envoyer(utilisateur, mission.code)
        self.assertEqual(r.status_code, 201, r.content)
        return ContributionMission.objects.get(signalement_id=r.json()['id'])

    def decider(self, contribution, decision, motif='', qui=None):
        self.client.force_login(qui or self.agent_voirie)
        return self.post_json(f'/api/gestion/contributions/{contribution.pk}/', {'decision': decision, 'motif': motif})

    def rendre_gardien(self, utilisateur, resolus=80, juges=82):
        """Niveau Gardien du quartier et fiabilité de 98 % (statistiques recopiées sur le compte)."""
        type(utilisateur).objects.filter(pk=utilisateur.pk).update(
            nb_resolus=resolus, nb_juges=juges, niveau='gardien', points=2000,
        )
        utilisateur.refresh_from_db()

    def certifier(self, utilisateur):
        self.rendre_gardien(utilisateur)
        self.client.force_login(utilisateur)
        self.assertEqual(self.post_json('/api/certification/', {'charte': True}).status_code, 200)
        admin = self.administrateur('admin_certif')
        self.client.force_login(admin)
        c = Certification.objects.get(utilisateur=utilisateur)
        r = self.post_json(f'/api/gestion/certifications/{c.pk}/', {'decision': 'certifier'})
        self.assertEqual(r.status_code, 200, r.content)
        utilisateur.refresh_from_db()
        return admin

    # --- publier une mission ---
    def test_publication_par_un_service(self):
        self.client.force_login(self.agent_voirie)
        r = self.post_json('/api/gestion/missions/', self.valeurs_mission(sous_categories=[self.type_voirie.pk]))
        self.assertEqual(r.status_code, 201, r.content)
        m = Mission.objects.get(pk=r.json()['id'])
        self.assertEqual(len(m.code), 5)
        self.assertEqual(m.categorie, self.voirie)  # l'agent publie pour son service
        self.assertEqual(list(m.sous_categories.all()), [self.type_voirie])
        self.assertEqual(timezone.localtime(m.date_limite).hour, 23)

        erreurs = [
            {'rayon_m': 50},
            {'bonus': 80},
            {'places': 0},
            {'date_limite': timezone.localdate().isoformat()},
            {'date_limite': (timezone.localdate() + timedelta(days=400)).isoformat()},
            {'latitude': '48.85', 'longitude': '2.35'},
            {'titre': 'Rue'},
            {'sous_categories': [SousCategorie.objects.filter(categorie=self.autre_service).first().pk]},
        ]
        for champs in erreurs:
            r = self.post_json('/api/gestion/missions/', self.valeurs_mission(**champs))
            self.assertEqual(r.status_code, 400, champs)
        self.assertEqual(Mission.objects.count(), 1)

        # Un citoyen ne publie pas ; l'administrateur choisit le service
        self.client.force_login(self.habitant)
        self.assertEqual(self.post_json('/api/gestion/missions/', self.valeurs_mission()).status_code, 403)
        self.client.force_login(self.administrateur())
        self.assertEqual(self.post_json('/api/gestion/missions/', self.valeurs_mission()).status_code, 400)
        r = self.post_json('/api/gestion/missions/', self.valeurs_mission(categorie=self.autre_service.pk))
        self.assertEqual(Mission.objects.get(pk=r.json()['id']).categorie, self.autre_service)

    # --- places ---
    def test_participation_et_conditions(self):
        m = self.mission(places=1)
        r = self.rejoindre(m, self.habitant)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['mission']['places_restantes'], 0)
        self.assertEqual(self.rejoindre(m, self.habitant).status_code, 400)  # déjà inscrit
        self.assertEqual(self.rejoindre(m, self.citoyen('second')).status_code, 400)  # plus de place

        # Fiabilité mesurée sous 80 % : refusé ; pas encore mesurée : accepté
        m2 = self.mission()
        peu_fiable = self.citoyen('peu_fiable')
        type(peu_fiable).objects.filter(pk=peu_fiable.pk).update(nb_resolus=3, nb_juges=6)
        r = self.rejoindre(m2, peu_fiable)
        self.assertEqual(r.status_code, 400)
        self.assertIn('80 %', r.json()['erreur'])
        self.assertEqual(self.rejoindre(m2, self.citoyen('nouveau')).status_code, 200)

        # Un agent ne prend pas de place
        self.client.force_login(self.agent_voirie)
        self.assertEqual(self.post_json(f'/api/missions/{m2.code}/participation/').status_code, 400)

        # Quitter : possible tant qu'on n'a rien envoyé
        self.client.force_login(self.habitant)
        r = self.post_json(f'/api/missions/{m.code}/participation/', {'participer': False})
        self.assertEqual(r.status_code, 200)
        self.contribution(m)
        r = self.post_json(f'/api/missions/{m.code}/participation/', {'participer': False})
        self.assertEqual(r.status_code, 400)

    def test_mission_reservee_aux_certifies(self):
        m = self.mission(reservee_certifies=True)
        r = self.rejoindre(m, self.habitant)
        self.assertEqual(r.status_code, 400)
        self.assertIn('certifié', r.json()['erreur'])
        self.certifier(self.habitant)
        self.assertEqual(self.rejoindre(m, self.habitant).status_code, 200)

    # --- signaler pour une mission ---
    def test_signalement_de_mission(self):
        m = self.mission(sous_categories=[self.type_voirie.pk])
        # Pas encore participant : refusé, avec l'erreur sur le champ « mission »
        r = self.envoyer(self.habitant, m.code)
        self.assertEqual(r.status_code, 400)
        self.assertIn('mission', r.json()['champs'])
        self.rejoindre(m, self.habitant)

        # Code tapé en minuscules avec un tiret : accepté
        code = m.code.lower()[:2] + '-' + m.code.lower()[2:]
        r = self.envoyer(self.habitant, code)
        self.assertEqual(r.status_code, 201, r.content)
        c = ContributionMission.objects.get(signalement_id=r.json()['id'])
        self.assertEqual((c.mission, c.etat, c.bonus), (m, ContributionMission.A_VALIDER, 5))
        notification = Notification.objects.get(destinataire=self.agent_voirie, type=Notification.NOUVEAU)
        self.assertIn(m.titre, notification.message)

        # Hors de la zone, autre type, sans repère, code inconnu : refusés
        autre_type = SousCategorie.objects.filter(categorie=self.voirie).exclude(pk=self.type_voirie.pk).first()
        cas = [
            {'latitude': '9.600000', 'longitude': '-13.600000'},
            {'sous_categorie': autre_type.pk},
            {'latitude': '', 'longitude': ''},
        ]
        for champs in cas:
            r = self.envoyer(self.habitant, m.code, **champs)
            self.assertEqual(r.status_code, 400, champs)
            self.assertIn('mission', r.json()['champs'], champs)
        self.assertEqual(self.envoyer(self.habitant, 'ZZZZZ').status_code, 400)
        # Un visiteur sans compte ne participe pas
        self.client.logout()
        r = self.client.post('/api/signalements/', self.donnees_soumission(mission=m.code))
        self.assertEqual(r.status_code, 400)
        # Sans code, rien ne change
        self.assertEqual(self.envoyer(self.habitant, '').status_code, 201)
        self.assertEqual(ContributionMission.objects.count(), 1)

        # Mes missions (formulaire « Signaler »)
        self.client.force_login(self.habitant)
        miennes = self.client.get('/api/missions/miennes/').json()['missions']
        self.assertEqual([x['code'] for x in miennes], [m.code])
        self.assertEqual(miennes[0]['sous_categories'], [self.type_voirie.pk])

    # --- validation par l'agent ---
    def test_validation_bonus_disponible_tout_de_suite(self):
        m = self.mission(bonus=7)
        c = self.contribution(m)
        self.assertEqual(self.decider(c, 'valider', qui=self.agent_autre).status_code, 403)
        self.client.force_login(self.habitant)
        self.assertEqual(self.post_json(f'/api/gestion/contributions/{c.pk}/', {'decision': 'valider'}).status_code, 403)

        r = self.decider(c, 'valider')
        self.assertEqual(r.status_code, 200, r.content)
        ligne = MouvementPoints.objects.get(utilisateur=self.habitant, nature=MouvementPoints.MISSION)
        self.assertEqual(ligne.points, 7)
        self.assertIsNotNone(ligne.disponible_le)  # payable tout de suite
        self.assertIn(m.titre, ligne.libelle)
        self.assertTrue(Notification.objects.filter(destinataire=self.habitant, type=Notification.POINTS).exists())
        self.assertTrue(ActionModeration.objects.filter(signalement=c.signalement, type_action='mission').exists())
        # Déjà examiné ; ajuster de nouveau ne compte rien deux fois
        self.assertEqual(self.decider(c, 'valider').status_code, 400)
        ajuster(c.signalement)
        self.assertEqual(MouvementPoints.objects.filter(utilisateur=self.habitant, nature=MouvementPoints.MISSION).count(), 1)

        # Refus : motif obligatoire, l'auteur est prévenu, aucun point
        c2 = self.contribution(m)
        self.assertEqual(self.decider(c2, 'refuser', motif='').status_code, 400)
        self.assertEqual(self.decider(c2, 'refuser', motif='Photo prise hors de la zone').status_code, 200)
        avis = Notification.objects.get(destinataire=self.habitant, type=Notification.MISSION)
        self.assertIn('Photo prise hors de la zone', avis.message)
        self.assertEqual(MouvementPoints.objects.filter(utilisateur=self.habitant, nature=MouvementPoints.MISSION).count(), 1)

        # Signalement rejeté par le service : il ne peut plus être validé
        c3 = self.contribution(m)
        Signalement.objects.filter(pk=c3.signalement_id).update(statut=StatutSignalement.objects.get(code='rejete'))
        self.assertEqual(self.decider(c3, 'valider').status_code, 400)

    def test_objectif_et_cloture(self):
        m = self.mission(objectif=1)
        c1, c2 = self.contribution(m), self.contribution(m)
        self.assertEqual(self.decider(c1, 'valider').status_code, 200)
        # Objectif atteint : plus de bonus, plus d'envoi
        r = self.decider(c2, 'valider')
        self.assertEqual(r.status_code, 400)
        self.assertIn('objectif', r.json()['erreur'])
        self.assertEqual(self.envoyer(self.habitant, m.code).status_code, 400)
        self.client.logout()
        publiques = self.client.get('/api/missions/').json()
        self.assertEqual(publiques['missions'], [])
        terminees = self.client.get('/api/missions/?etat=terminees').json()['missions']
        self.assertEqual(terminees[0]['etat'], 'complete')

        # Clôture : seuls le service ou l'administration ; participants prévenus
        m2 = self.mission()
        c3 = self.contribution(m2)
        self.client.force_login(self.agent_autre)
        self.assertEqual(self.post_json(f'/api/gestion/missions/{m2.pk}/cloture/').status_code, 403)
        self.client.force_login(self.agent_voirie)
        r = self.post_json(f'/api/gestion/missions/{m2.pk}/cloture/', {'bilan': 'Merci à tous.'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['mission']['etat'], 'cloturee')
        self.assertEqual(r.json()['message'], 'Mission clôturée : le participant est prévenu.')
        fin = Notification.objects.get(destinataire=self.habitant, type=Notification.MISSION)
        self.assertIn('Merci à tous.', fin.message)
        self.assertEqual(self.post_json(f'/api/gestion/missions/{m2.pk}/cloture/').status_code, 400)
        self.assertEqual(self.envoyer(self.habitant, m2.code).status_code, 400)
        # Un signalement encore à valider peut toujours l'être
        self.assertEqual(self.decider(c3, 'valider').status_code, 200)

    def test_date_limite_passee(self):
        m = self.mission()
        self.rejoindre(m, self.habitant)
        Mission.objects.filter(pk=m.pk).update(date_limite=timezone.now() - timedelta(minutes=1))
        r = self.envoyer(self.habitant, m.code)
        self.assertEqual(r.status_code, 400)
        self.assertIn('date limite', r.json()['champs']['mission'][0])
        self.assertEqual(self.rejoindre(m, self.citoyen('tardif')).status_code, 400)

    # --- ce que chacun voit ---
    def test_fiche_publique_auteur_et_service(self):
        m = self.mission()
        c = self.contribution(m)
        url = f'/api/signalements/{c.signalement_id}/'
        self.client.logout()
        self.assertIsNone(self.client.get(url).json()['mission'])  # pas encore validé
        self.client.force_login(self.habitant)
        self.assertEqual(self.client.get(url).json()['mission']['etat'], 'a_valider')
        self.client.force_login(self.agent_voirie)
        gestion = self.client.get(f'/api/gestion/signalements/{c.signalement_id}/').json()
        self.assertTrue(gestion['mission']['peut_decider'])
        self.decider(c, 'valider')
        self.client.logout()
        publique = self.client.get(url).json()['mission']
        self.assertEqual(publique, {'code': m.code, 'titre': m.titre})

        # Fiche publique de la mission : progression et signalement validé sur la carte
        fiche = self.client.get(f'/api/missions/{m.code.lower()}/').json()
        self.assertEqual(fiche['mission']['validees'], 1)
        self.assertEqual([s['id'] for s in fiche['signalements']], [c.signalement_id])
        self.assertFalse(fiche['peut_participer'])  # pas connecté
        self.assertEqual(self.client.get('/api/missions/AAAAA/').status_code, 404)

    def test_tableau_de_suivi_et_anonymat(self):
        m = self.mission(bonus=4, objectif=10)
        c = self.contribution(m)
        self.decider(c, 'valider')
        r = self.envoyer(self.habitant, m.code, est_anonyme='on')
        anonyme = ContributionMission.objects.get(signalement_id=r.json()['id'])

        self.client.force_login(self.agent_voirie)
        tableau = self.client.get(f'/api/gestion/missions/{m.pk}/').json()
        self.assertTrue(tableau['peut_gerer'])
        self.assertEqual(tableau['paiement']['points_verses'], 4)
        self.assertEqual(tableau['paiement']['budget_points'], 40)
        participant = tableau['participants'][0]
        self.assertEqual((participant['username'], participant['envoyes'], participant['validees']), ('habitant', 1, 1))
        envois = {x['id']: x for x in tableau['contributions']}
        self.assertIsNone(envois[anonyme.pk]['signalement']['auteur'])  # anonyme : jamais pour l'agent
        self.assertEqual(envois[c.pk]['signalement']['auteur']['username'], 'habitant')
        # L'administrateur général voit l'auteur d'un envoi anonyme
        self.client.force_login(self.administrateur())
        tableau = self.client.get(f'/api/gestion/missions/{m.pk}/').json()
        envois = {x['id']: x for x in tableau['contributions']}
        self.assertEqual(envois[anonyme.pk]['signalement']['auteur']['username'], 'habitant')
        # Un autre service : lecture seule, et sa liste ne montre pas cette mission
        self.client.force_login(self.agent_autre)
        self.assertFalse(self.client.get(f'/api/gestion/missions/{m.pk}/').json()['peut_gerer'])
        self.assertEqual(self.client.get('/api/gestion/missions/').json()['missions'], [])

    # --- signaleurs certifiés ---
    def test_demande_de_certification(self):
        self.client.force_login(self.habitant)
        etat = self.client.get('/api/certification/').json()
        self.assertEqual(etat['statut'], 'aucune')
        self.assertFalse(etat['peut_demander'])
        self.assertEqual(len(etat['charte']), 6)
        self.assertEqual(self.post_json('/api/certification/', {'charte': True}).status_code, 400)

        self.rendre_gardien(self.habitant)
        self.assertTrue(self.client.get('/api/certification/').json()['peut_demander'])
        self.assertEqual(self.post_json('/api/certification/', {'charte': False}).status_code, 400)
        admin = self.administrateur()
        r = self.post_json('/api/certification/', {'charte': True, 'motivation': 'Je signale chaque semaine.'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['statut'], 'demandee')
        self.assertTrue(Notification.objects.filter(destinataire=admin, type=Notification.CERTIFICATION).exists())
        self.assertEqual(self.post_json('/api/certification/', {'charte': True}).status_code, 400)

        # Fiabilité sous 95 % : pas de demande
        autre = self.citoyen('autre')
        self.rendre_gardien(autre, resolus=80, juges=90)
        self.client.force_login(autre)
        self.assertEqual(self.post_json('/api/certification/', {'charte': True}).status_code, 400)
        # Un agent n'est pas certifié
        self.client.force_login(self.agent_voirie)
        self.assertEqual(self.post_json('/api/certification/', {'charte': True}).status_code, 403)

    def test_decision_attestation_suspension_et_retrait(self):
        self.rendre_gardien(self.habitant)
        self.client.force_login(self.habitant)
        self.post_json('/api/certification/', {'charte': True})
        c = Certification.objects.get(utilisateur=self.habitant)
        self.assertEqual(self.client.get('/api/certification/attestation/').status_code, 403)

        # Agent : pas d'accès ; refus sans motif impossible
        self.client.force_login(self.agent_voirie)
        self.assertEqual(self.client.get('/api/gestion/certifications/').status_code, 403)
        admin = self.administrateur()
        self.client.force_login(admin)
        liste = self.client.get('/api/gestion/certifications/').json()
        self.assertEqual(liste['certifications'][0]['citoyen']['username'], 'habitant')
        self.assertEqual(self.post_json(f'/api/gestion/certifications/{c.pk}/', {'decision': 'refuser'}).status_code, 400)
        r = self.post_json(f'/api/gestion/certifications/{c.pk}/', {'decision': 'certifier'})
        self.assertEqual(r.status_code, 200)
        c.refresh_from_db()
        self.assertEqual(c.numero, f"UA-CERT-{timezone.localdate().year}-0001")
        self.assertTrue(Notification.objects.filter(destinataire=self.habitant, type=Notification.CERTIFICATION).exists())

        self.client.force_login(self.habitant)
        r = self.client.get('/api/certification/attestation/')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/pdf')
        self.assertTrue(r.content.startswith(b'%PDF'))
        session = self.client.get('/api/session/').json()
        self.assertEqual(session['utilisateur']['certification'], 'certifie')

        # Fiabilité sous 95 % : certification suspendue, avantages aussi
        type(self.habitant).objects.filter(pk=self.habitant.pk).update(nb_juges=90)
        self.habitant.refresh_from_db()
        self.assertFalse(est_certifie(self.habitant))
        self.assertEqual(self.client.get('/api/certification/').json()['statut'], 'suspendue')
        self.assertEqual(self.client.get('/api/certification/attestation/').status_code, 403)
        type(self.habitant).objects.filter(pk=self.habitant.pk).update(nb_juges=82)

        # Retrait par l'administrateur, avec motif ; nouvelle demande dans 30 jours
        self.client.force_login(admin)
        r = self.post_json(f'/api/gestion/certifications/{c.pk}/', {'decision': 'retirer', 'motif': 'Photos réutilisées'})
        self.assertEqual(r.status_code, 200)
        self.client.force_login(self.habitant)
        etat = self.client.get('/api/certification/').json()
        self.assertEqual(etat['statut'], 'retiree')
        self.assertFalse(etat['peut_demander'])
        self.assertEqual(self.client.get('/api/certification/attestation/').status_code, 403)

    def test_certifie_gagne_une_fois_et_demie_sans_cumul(self):
        self.certifier(self.habitant)
        self.client.force_login(self.habitant)
        r = self.client.post('/api/signalements/', self.donnees_soumission())
        s = Signalement.objects.get(pk=r.json()['id'])
        self.assertTrue(s.auteur_certifie)
        resolu = StatutSignalement.objects.get(code='resolu')
        for quartier_peu_couvert in (False, True):
            Signalement.objects.filter(pk=s.pk).update(statut=resolu, priorite='moyen', quartier_peu_couvert=quartier_peu_couvert)
            s.refresh_from_db()
            from points.services import bareme
            self.assertEqual(bareme(s), 38)  # 25 × 1,5, une seule fois
        ajuster(s)
        ligne = MouvementPoints.objects.get(signalement=s, nature=MouvementPoints.RESOLUTION)
        self.assertEqual(ligne.points, 38)
        self.assertIn('sans cumul', ligne.libelle)
        # Un citoyen non certifié : 25
        voisin = self.citoyen('voisin')
        self.client.force_login(voisin)
        r = self.client.post('/api/signalements/', self.donnees_soumission())
        self.assertFalse(Signalement.objects.get(pk=r.json()['id']).auteur_certifie)

    def test_liste_publique_des_missions(self):
        m = self.mission()
        Mission.objects.filter(pk=self.mission(titre='Mission ancienne').pk).update(date_cloture=timezone.now())
        self.client.logout()
        r = self.client.get('/api/missions/').json()
        self.assertEqual([x['code'] for x in r['missions']], [m.code])
        self.assertEqual(r['compteurs'], {'ouvertes': 1, 'terminees': 1})
        self.assertEqual(r['regles']['fiabilite_missions'], 80)
        self.assertIsNone(r['certification'])
        self.rejoindre(m, self.habitant)
        r = self.client.get('/api/missions/').json()
        self.assertTrue(r['missions'][0]['ma_participation'])
        self.assertEqual(r['certification'], 'aucune')
