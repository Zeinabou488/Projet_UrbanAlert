# ==========================================
# TESTS DU LOT 6 BIS : CONFORT DE LA FILE DE TRAITEMENT
# - L'administrateur du service ne prend pas de dossier : il le propose à
#   un agent, qui l'accepte ou le refuse ; il est prévenu de la réponse.
# - Notes internes : l'auteur les corrige ou les supprime ;
#   l'administrateur du service peut les supprimer (l'auteur est prévenu).
# - Réponses types : fournies à chaque service, gérées par son administrateur.
# - Actions groupées, export CSV, feuille de tournée.
# ==========================================

import csv
import io

from moderation.models import NoteInterne, ReponseType
from notifications.models import Notification

from .test_equipe import BaseEquipe, PRES


class PropositionTests(BaseEquipe):

    def proposer(self, agent, signalement=None):
        reponse = self.prendre(self.chef, agent.pk, signalement)
        self.assertEqual(reponse.status_code, 200, reponse.content)
        return reponse

    def repondre(self, agent, decision, motif=''):
        self.client.force_login(agent)
        return self.post_json(self.url('proposition/'), {'decision': decision, 'motif': motif})

    def test_l_administrateur_ne_prend_pas_de_dossier_lui_meme(self):
        reponse = self.prendre(self.chef)
        self.assertEqual(reponse.status_code, 403)
        self.assertIn('confie', reponse.json()['erreur'])
        self.client.force_login(self.chef)
        fiche = self.client.get(self.url()).json()
        self.assertFalse(fiche['peut_prendre'])
        self.assertTrue(fiche['peut_proposer'])

    def test_l_agent_accepte_le_dossier_propose(self):
        reponse = self.proposer(self.agent1)
        self.assertIn('qui doit l', reponse.json()['message'])
        # Réservé : un autre agent ne le prend pas, l'agent concerné doit d'abord accepter
        autre = self.prendre(self.agent2)
        self.assertEqual(autre.status_code, 403)
        self.assertIn('proposé à Aminata Bah', autre.json()['erreur'])
        avant = self.statut(self.agent1, 'en_cours')
        self.assertEqual(avant.status_code, 403)
        self.assertIn('acceptez-le', avant.json()['erreur'])
        self.client.force_login(self.agent1)
        fiche = self.client.get(self.url()).json()
        self.assertTrue(fiche['peut_repondre'])
        self.assertEqual(fiche['proposition']['id'], self.agent1.pk)

        reponse = self.repondre(self.agent1, 'accepter')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        self.assertEqual(self.recharger().pris_en_charge_par, self.agent1)
        self.assertIsNone(self.signalement.propose_a)
        prevenu = Notification.objects.get(destinataire=self.chef, titre__startswith='Dossier accepté')
        self.assertIn('Aminata Bah', prevenu.message)
        self.assertEqual(self.statut(self.agent1, 'en_cours').status_code, 200)

    def test_un_refus_attend_la_decision_de_l_administrateur(self):
        self.proposer(self.agent1)
        reponse = self.repondre(self.agent1, 'refuser', 'En congé cette semaine')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        s = self.recharger()
        self.assertIsNone(s.pris_en_charge_par)
        self.assertEqual(s.refuse_par, self.agent1)
        self.assertEqual(s.motif_refus, 'En congé cette semaine')
        prevenu = Notification.objects.get(destinataire=self.chef, titre__startswith='Dossier refusé')
        self.assertIn('En congé cette semaine', prevenu.message)
        self.assertIn('Proposez-le à un autre agent', prevenu.message)

        # Personne ne le prend en attendant ; il n'est pas « non pris en charge »
        bloque = self.prendre(self.agent2)
        self.assertEqual(bloque.status_code, 403)
        self.assertIn('décision', bloque.json()['erreur'])
        self.client.force_login(self.agent2)
        self.assertEqual(self.client.get('/api/gestion/signalements/?dossier=libres').json()['pagination']['total'], 0)
        self.client.force_login(self.chef)
        file = self.client.get('/api/gestion/signalements/?dossier=refuses').json()
        self.assertEqual([r['id'] for r in file['resultats']], [s.pk])
        self.assertEqual(file['resultats'][0]['refus']['motif'], 'En congé cette semaine')
        self.assertEqual(file['compteurs']['refuses'], 1)

        # L'administrateur le remet dans la file : tout agent peut le prendre
        self.assertEqual(self.prendre(self.chef, None).status_code, 200)
        self.assertIsNone(self.recharger().refuse_par)
        self.assertEqual(self.prendre(self.agent2).status_code, 200)

    def test_un_nouvel_agent_propose_efface_le_refus(self):
        self.proposer(self.agent1)
        self.repondre(self.agent1, 'refuser')
        self.proposer(self.agent2)
        s = self.recharger()
        self.assertIsNone(s.refuse_par)
        self.assertEqual(s.propose_a, self.agent2)

    def test_refuser_un_dossier_deja_pris_le_laisse_a_son_agent(self):
        self.prendre(self.agent1)
        self.proposer(self.agent2)
        self.repondre(self.agent2, 'refuser')
        s = self.recharger()
        self.assertEqual(s.pris_en_charge_par, self.agent1)
        self.assertIsNone(s.refuse_par)

    def test_seul_l_agent_concerne_repond(self):
        self.proposer(self.agent1)
        reponse = self.repondre(self.agent2, 'accepter')
        self.assertEqual(reponse.status_code, 400)
        self.assertEqual(self.repondre(self.agent1, 'peut-etre').status_code, 400)
        self.assertEqual(self.recharger().propose_a, self.agent1)

    def test_on_ne_propose_qu_a_un_agent_du_service(self):
        autre_chef = self.admin_service('chef_bis', self.service)
        for personne in (autre_chef, self.agent('agent_eau', self.categorie('Eau potable')), self.auteur):
            with self.subTest(personne=personne.username):
                self.assertEqual(self.prendre(self.chef, personne.pk).status_code, 400)
        self.client.force_login(self.agent1)
        reponse = self.post_json(self.url('prise-en-charge/'), {'membre': self.agent2.pk})
        self.assertEqual(reponse.status_code, 403)

    def test_annuler_une_proposition_previent_l_agent(self):
        self.proposer(self.agent1)
        self.assertEqual(self.prendre(self.chef, None).status_code, 200)
        self.assertIsNone(self.recharger().propose_a)
        annule = Notification.objects.filter(destinataire=self.agent1, titre__startswith='Proposition annulée')
        self.assertEqual(annule.count(), 1)

    def test_resoudre_ou_desactiver_efface_la_proposition(self):
        self.proposer(self.agent1)
        self.client.force_login(self.chef)
        self.assertEqual(self.post_json(self.url('moderation/'), {
            'action': 'rejet', 'motif': 'Terrain privé, hors du domaine public',
        }).status_code, 200)
        self.assertIsNone(self.recharger().propose_a)

        autre = self.creer_signalement(utilisateur=self.auteur)
        self.proposer(self.agent2, autre)
        self.client.force_login(self.chef)
        self.post_json(f'/api/gestion/equipe/{self.agent2.pk}/activation/', {'actif': False})
        autre.refresh_from_db()
        self.assertIsNone(autre.propose_a)

    def test_l_agent_retrouve_ses_dossiers_proposes(self):
        self.proposer(self.agent1)
        self.client.force_login(self.agent1)
        file = self.client.get('/api/gestion/signalements/?dossier=proposes').json()
        self.assertEqual([r['id'] for r in file['resultats']], [self.signalement.pk])
        self.assertTrue(file['resultats'][0]['pour_moi'])
        self.assertEqual(file['compteurs']['proposes'], 1)
        tableau = self.client.get('/api/gestion/tableau-de-bord/').json()
        self.assertEqual(tableau['mes_dossiers']['proposes'], 1)


class NotesInternesTests(BaseEquipe):

    def ecrire(self, qui, texte='Il faut une échelle de 4 m.'):
        self.client.force_login(qui)
        return self.post_json(self.url('notes/'), {'texte': texte})

    def test_le_service_ecrit_des_notes_que_le_public_ne_voit_pas(self):
        reponse = self.ecrire(self.agent1)
        self.assertEqual(reponse.status_code, 201, reponse.content)
        note = reponse.json()['notes'][0]
        self.assertEqual(note['auteur']['nom'], 'Aminata Bah')
        self.assertTrue(note['peut_modifier'])
        # Le collègue la lit sans pouvoir la changer
        self.client.force_login(self.agent2)
        vue = self.client.get(self.url()).json()['notes'][0]
        self.assertFalse(vue['peut_modifier'])
        self.assertFalse(vue['peut_supprimer'])
        self.client.force_login(self.agent2)
        file = self.client.get('/api/gestion/signalements/').json()
        self.assertEqual(file['resultats'][0]['nb_notes'], 1)
        # Ni le public, ni l'auteur, ni un autre service
        self.client.force_login(self.auteur)
        public = self.client.get(f'/api/signalements/{self.signalement.pk}/')
        self.assertNotIn('échelle', public.content.decode())
        eau = self.agent('agent_eau', self.categorie('Eau potable'))
        self.client.force_login(eau)
        self.assertIsNone(self.client.get(self.url()).json()['notes'])
        self.assertEqual(self.ecrire(eau).status_code, 403)
        self.assertEqual(self.ecrire(self.auteur).status_code, 403)

    def test_l_auteur_corrige_ou_supprime_sa_note(self):
        note_id = self.ecrire(self.agent1).json()['notes'][0]['id']
        self.client.force_login(self.agent2)
        self.assertEqual(self.post_json(f'/api/gestion/notes/{note_id}/', {'texte': 'Changé'}).status_code, 403)
        self.assertEqual(self.client.delete(f'/api/gestion/notes/{note_id}/').status_code, 403)
        self.client.force_login(self.agent1)
        corrigee = self.post_json(f'/api/gestion/notes/{note_id}/', {'texte': 'Il faut une échelle de 6 m.'})
        self.assertEqual(corrigee.status_code, 200)
        self.assertIsNotNone(corrigee.json()['notes'][0]['modifiee_le'])
        self.assertEqual(self.client.delete(f'/api/gestion/notes/{note_id}/').status_code, 200)
        self.assertFalse(NoteInterne.objects.exists())
        self.assertFalse(Notification.objects.filter(type=Notification.NOTE).exists())

    def test_l_administrateur_supprime_sans_modifier_et_l_auteur_est_prevenu(self):
        note_id = self.ecrire(self.agent1).json()['notes'][0]['id']
        self.client.force_login(self.chef)
        self.assertEqual(self.post_json(f'/api/gestion/notes/{note_id}/', {'texte': 'Corrigé'}).status_code, 403)
        self.assertEqual(self.client.delete(f'/api/gestion/notes/{note_id}/').status_code, 200)
        prevenu = Notification.objects.get(destinataire=self.agent1, type=Notification.NOTE)
        self.assertIn('échelle', prevenu.message)

    def test_note_vide_ou_trop_longue_refusee(self):
        self.assertEqual(self.ecrire(self.agent1, '   ').status_code, 400)
        self.assertEqual(self.ecrire(self.agent1, 'x' * 1001).status_code, 400)


class ReponsesTypesTests(BaseEquipe):

    def test_chaque_service_a_ses_reponses_fournies(self):
        for categorie in (self.service, self.categorie('Eau potable')):
            usages = set(ReponseType.objects.filter(categorie=categorie).values_list('usage', flat=True))
            self.assertEqual(usages, {'en_cours', 'resolu', 'rejet', 'reponse'})
        premiere = ReponseType.objects.filter(categorie=self.categorie('Eau potable'), usage='resolu').first()
        self.assertEqual(premiere.titre, 'Fuite réparée')
        # Les agents s'en servent dans la fiche
        self.client.force_login(self.agent1)
        fiche = self.client.get(self.url()).json()
        self.assertTrue(any(r['usage'] == 'rejet' for r in fiche['reponses_types']))

    def test_l_administrateur_du_service_gere_les_siennes(self):
        self.client.force_login(self.agent1)
        self.assertEqual(self.client.get('/api/gestion/reponses-types/').status_code, 200)
        refuse = self.post_json('/api/gestion/reponses-types/', {'usage': 'rejet', 'titre': 'X', 'texte': 'Un texte assez long'})
        self.assertEqual(refuse.status_code, 403)

        self.client.force_login(self.chef)
        liste = self.client.get('/api/gestion/reponses-types/').json()
        self.assertTrue(liste['peut_modifier'])
        cree = self.post_json('/api/gestion/reponses-types/', {
            'usage': 'en_cours', 'titre': 'Saison des pluies', 'texte': 'Travaux reportés après les pluies.',
        })
        self.assertEqual(cree.status_code, 201, cree.content)
        rid = cree.json()['reponse']['id']
        self.assertFalse(cree.json()['reponse']['fournie'])
        self.assertEqual(self.post_json(f'/api/gestion/reponses-types/{rid}/', {
            'usage': 'en_cours', 'titre': 'Pluies', 'texte': 'Travaux reportés après la saison des pluies.',
        }).status_code, 200)
        fournie = ReponseType.objects.filter(categorie=self.service, fournie=True).first()
        self.assertEqual(self.client.delete(f'/api/gestion/reponses-types/{fournie.pk}/').status_code, 200)
        incomplet = self.post_json('/api/gestion/reponses-types/', {'usage': 'inconnu', 'titre': '', 'texte': 'court'})
        self.assertEqual(incomplet.status_code, 400)
        self.assertEqual(set(incomplet.json()['champs']), {'usage', 'titre', 'texte'})

        # Celles d'un autre service ne le regardent pas
        eau = ReponseType.objects.filter(categorie=self.categorie('Eau potable')).first()
        self.assertEqual(self.client.delete(f'/api/gestion/reponses-types/{eau.pk}/').status_code, 404)

    def test_l_administrateur_general_choisit_le_service(self):
        self.client.force_login(self.administrateur())
        self.assertEqual(self.client.get('/api/gestion/reponses-types/').status_code, 400)
        eau = self.categorie('Eau potable')
        liste = self.client.get(f'/api/gestion/reponses-types/?service={eau.pk}').json()
        self.assertEqual(liste['service']['id'], eau.pk)
        self.assertTrue(liste['peut_modifier'])


class ActionsGroupeesTests(BaseEquipe):

    def setUp(self):
        super().setUp()
        self.autres = [self.creer_signalement(utilisateur=self.auteur) for _ in range(2)]
        self.ids = [self.signalement.pk] + [s.pk for s in self.autres]

    def groupe(self, qui, action, ids=None, **autres):
        self.client.force_login(qui)
        return self.post_json('/api/gestion/signalements/groupe/', {'action': action, 'ids': ids or self.ids, **autres})

    def test_l_agent_prend_plusieurs_dossiers_d_un_coup(self):
        self.prendre(self.agent2, signalement=self.autres[0])
        reponse = self.groupe(self.agent1, 'prendre')
        self.assertEqual(reponse.status_code, 200, reponse.content)
        corps = reponse.json()
        self.assertEqual(corps['reussis'], [self.signalement.pk, self.autres[1].pk])
        self.assertEqual(corps['echecs'][0]['id'], self.autres[0].pk)
        self.assertIn('Moussa Sylla', corps['echecs'][0]['erreur'])
        self.assertIn('2 dossiers pris en charge', corps['message'])
        # L'administrateur, lui, ne prend pas
        self.assertEqual(self.groupe(self.chef, 'prendre').json()['reussis'], [])

    def test_proposer_puis_accepter_en_groupe_une_seule_notification(self):
        reponse = self.groupe(self.chef, 'proposer', membre=self.agent1.pk)
        self.assertEqual(reponse.json()['reussis'], self.ids)
        recues = Notification.objects.filter(destinataire=self.agent1, type=Notification.ATTRIBUTION)
        self.assertEqual(recues.count(), 1)
        self.assertIn('3 dossiers proposés', recues.get().titre)
        self.assertIn('dossier=proposes', recues.get().lien)

        reponse = self.groupe(self.agent1, 'accepter')
        self.assertEqual(reponse.json()['reussis'], self.ids)
        recues = Notification.objects.filter(destinataire=self.chef, type=Notification.ATTRIBUTION)
        self.assertEqual(recues.count(), 1)
        self.assertIn('3 dossiers acceptés par Aminata Bah', recues.get().titre)

    def test_refuser_en_groupe_avec_un_motif(self):
        self.groupe(self.chef, 'proposer', membre=self.agent1.pk)
        self.groupe(self.agent1, 'refuser', motif='Trop loin de mon secteur')
        recue = Notification.objects.get(destinataire=self.chef, titre__contains='refusés')
        self.assertIn('Trop loin de mon secteur', recue.message)
        self.assertEqual(self.groupe(self.chef, 'remettre').json()['reussis'], self.ids)

    def test_limites(self):
        self.assertEqual(self.groupe(self.agent1, 'supprimer').status_code, 400)
        self.assertEqual(self.groupe(self.agent1, 'prendre', ids=list(range(1, 60))).status_code, 400)
        self.assertEqual(self.groupe(self.auteur, 'prendre').status_code, 403)


class ExportEtTourneeTests(BaseEquipe):

    def lire_csv(self, reponse):
        texte = reponse.content.decode('utf-8')
        self.assertTrue(texte.startswith('﻿'))
        return list(csv.reader(io.StringIO(texte[1:]), delimiter=';'))

    def test_export_csv_sans_l_identite_des_auteurs(self):
        self.creer_signalement(titre='=HYPERLINK("http://x")', utilisateur=self.auteur)
        self.client.force_login(self.agent1)
        reponse = self.client.get('/api/gestion/signalements/export/')
        self.assertEqual(reponse.status_code, 200)
        self.assertIn('text/csv', reponse['Content-Type'])
        lignes = self.lire_csv(reponse)
        self.assertEqual(lignes[0][0], 'N°')
        self.assertEqual(len(lignes), 3)
        contenu = reponse.content.decode('utf-8')
        self.assertNotIn(self.auteur.username, contenu)
        self.assertNotIn(self.auteur.email, contenu)
        self.assertIn("'=HYPERLINK", contenu)
        # Une sélection
        choisi = self.lire_csv(self.client.get(f'/api/gestion/signalements/export/?ids={self.signalement.pk}'))
        self.assertEqual([l[0] for l in choisi[1:]], [str(self.signalement.pk)])
        self.client.force_login(self.auteur)
        self.assertEqual(self.client.get('/api/gestion/signalements/export/').status_code, 403)

    def test_tournee_dans_l_ordre_le_plus_court(self):
        # Quatre points alignés vers le nord, donnés dans le désordre
        points = [self.creer_signalement(latitude=f'{9.55 + 0.003 * i:.6f}', utilisateur=self.auteur) for i in (1, 3, 2)]
        sans_gps = self.creer_signalement(latitude=None, longitude=None, utilisateur=self.auteur)
        eau = self.creer_signalement(sous_categorie=self.categorie('Eau potable').sous_categories.first())
        ids = [points[0].pk, sans_gps.pk, points[1].pk, self.signalement.pk, points[2].pk, eau.pk]
        self.client.force_login(self.agent1)
        reponse = self.client.get('/api/gestion/tournee/?ids=' + ','.join(map(str, ids)))
        self.assertEqual(reponse.status_code, 200, reponse.content)
        corps = reponse.json()
        ordre = [a['id'] for a in corps['arrets']]
        attendu = [self.signalement.pk, points[0].pk, points[2].pk, points[1].pk]
        self.assertIn(ordre[:4], (attendu, attendu[::-1]))
        self.assertEqual(ordre[4], sans_gps.pk)
        self.assertEqual(corps['ignores'], 1)
        self.assertIsNone(corps['arrets'][0]['distance'])
        self.assertTrue(300 < corps['arrets'][1]['distance'] < 360)
        self.assertTrue(950 < corps['distance_totale'] < 1050)

        pdf = self.client.get('/api/gestion/tournee/pdf/?ids=' + ','.join(map(str, ids)))
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b'%PDF'))

    def test_tournee_limites(self):
        self.client.force_login(self.agent1)
        self.assertEqual(self.client.get('/api/gestion/tournee/').status_code, 400)
        trop = ','.join(str(i) for i in range(1, 45))
        self.assertEqual(self.client.get(f'/api/gestion/tournee/?ids={trop}').status_code, 400)
        eau = self.creer_signalement(sous_categorie=self.categorie('Eau potable').sous_categories.first())
        self.assertEqual(self.client.get(f'/api/gestion/tournee/?ids={eau.pk}').status_code, 400)

    def test_sur_place_toujours_possible_pour_l_agent_qui_a_le_dossier(self):
        self.prendre(self.agent1)
        self.client.force_login(self.agent1)
        self.assertEqual(self.post_json(self.url('sur-place/'), PRES).status_code, 200)
