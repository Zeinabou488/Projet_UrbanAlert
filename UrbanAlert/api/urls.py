# ==========================================
# ROUTES DE L'API (préfixe /api/)
# ==========================================

from django.urls import path, re_path

from . import vues_administration as administration
from . import vues_chaleur as chaleur
from . import vues_citoyens as citoyens
from . import vues_compte as compte
from . import vues_gestion as gestion
from . import vues_file as file
from . import vues_journal as journal
from . import vues_missions as missions
from . import vues_open311 as open311
from . import vues_publiques as public
from . import vues_remuneration as remuneration
from .outils import route_inconnue

urlpatterns = [
    # Session et référentiels
    path('session/', public.session, name='api_session'),
    path('referentiel/', public.referentiel, name='api_referentiel'),
    path('accueil/', public.accueil, name='api_accueil'),

    # Signalements (public)
    path('signalements/', public.signalements, name='api_signalements'),
    path('signalements/carte/', public.carte, name='api_carte'),
    path('signalements/proches/', public.proches, name='api_proches'),
    path('signalements/<int:pk>/', public.detail, name='api_signalement'),
    path('signalements/<int:pk>/vote/', public.voter, name='api_vote'),
    path('signalements/<int:pk>/commentaires/', public.commenter, name='api_commenter'),
    path('signalements/<int:pk>/verification/', public.verifier, name='api_verifier'),
    path('signalements/<int:pk>/video/', public.video, name='api_video'),
    path('commentaires/<int:pk>/', public.supprimer_commentaire, name='api_commentaire'),
    path('mes-signalements/', public.mes_signalements, name='api_mes_signalements'),
    # Lot 7 : citoyens
    path('signalements/<int:pk>/suivi/', citoyens.suivre, name='api_suivre'),
    path('recherche/', citoyens.recherche, name='api_recherche'),
    path('citoyens/<str:username>/', citoyens.citoyen, name='api_citoyen'),
    path('compte/suivis/', citoyens.mes_suivis, name='api_mes_suivis'),
    path('compte/alertes/', citoyens.alertes, name='api_alertes'),
    path('compte/alertes/<int:quartier>/', citoyens.alerte, name='api_alerte'),
    path('transparence/', public.transparence, name='api_transparence'),
    # Lot 8 : palmarès des quartiers, carte de chaleur, travaux annoncés, Open311
    path('transparence/quartiers/', chaleur.palmares, name='api_palmares'),
    path('carte/chaleur/', chaleur.chaleur, name='api_chaleur'),
    path('travaux/', administration.travaux_publics, name='api_travaux'),
    path('travaux/au-point/', administration.travaux_au_point, name='api_travaux_au_point'),
    path('open311/v2/discovery.json', open311.decouverte, name='api_open311_decouverte'),
    path('open311/v2/services.json', open311.services, name='api_open311_services'),
    path('open311/v2/requests.json', open311.demandes, name='api_open311_demandes'),
    path('open311/v2/requests/<int:pk>.json', open311.une_demande, name='api_open311_demande'),
    path('classement/', public.classement, name='api_classement'),

    # Compte
    path('compte/connexion/', compte.connexion, name='api_connexion'),
    path('compte/deconnexion/', compte.deconnexion, name='api_deconnexion'),
    path('compte/inscription/', compte.inscription, name='api_inscription'),
    path('compte/activation/', compte.activation, name='api_activation'),
    path('compte/activation/renvoyer/', compte.renvoyer_activation, name='api_renvoyer_activation'),
    path('compte/profil/', compte.profil, name='api_profil'),
    path('compte/email/confirmer/', compte.confirmer_email, name='api_confirmer_email'),
    path('notifications/', compte.notifications, name='api_notifications'),
    path('notifications/<int:pk>/ouverte/', compte.notification_ouverte, name='api_notification_ouverte'),
    path('compte/points/', compte.mes_points, name='api_mes_points'),
    path('compte/mot-de-passe/', compte.changer_mot_de_passe, name='api_mot_de_passe'),
    path('compte/mot-de-passe/oublie/', compte.mot_de_passe_oublie, name='api_mot_de_passe_oublie'),
    path('compte/mot-de-passe/reinitialiser/', compte.reinitialiser_mot_de_passe, name='api_reinitialiser'),

    # Portefeuille du citoyen (rémunération simulée, lot 4)
    path('portefeuille/', remuneration.portefeuille, name='api_portefeuille'),
    path('portefeuille/telephone/code/', remuneration.telephone_code, name='api_telephone_code'),
    path('portefeuille/telephone/verifier/', remuneration.telephone_verifier, name='api_telephone_verifier'),
    path('portefeuille/demandes/', remuneration.demandes, name='api_demandes_paiement'),
    path('portefeuille/demandes/<int:pk>/annulation/', remuneration.demande_annulation, name='api_annuler_paiement'),
    path('portefeuille/releve/', remuneration.releve, name='api_releve'),

    # Missions et signaleurs certifiés (lot 5)
    path('missions/', missions.missions, name='api_missions'),
    path('missions/miennes/', missions.mes_missions, name='api_mes_missions'),
    path('missions/<str:code>/', missions.mission, name='api_mission'),
    path('missions/<str:code>/participation/', missions.participation, name='api_participation'),
    path('certification/', missions.certification, name='api_certification'),
    path('certification/attestation/', missions.attestation, name='api_attestation'),

    # Gestion (membres des services et administrateur général)
    path('gestion/tableau-de-bord/', gestion.tableau_de_bord, name='api_tableau_de_bord'),
    path('gestion/signalements/', gestion.signalements, name='api_gestion_signalements'),
    path('gestion/carte/', gestion.carte, name='api_gestion_carte'),
    path('gestion/signalements/<int:pk>/', gestion.signalement, name='api_gestion_signalement'),
    path('gestion/signalements/<int:pk>/statut/', gestion.statut, name='api_statut'),
    path('gestion/signalements/<int:pk>/priorite/', gestion.priorite, name='api_priorite'),
    path('gestion/signalements/<int:pk>/exemplaire/', gestion.exemplaire, name='api_exemplaire'),
    path('gestion/signalements/<int:pk>/suivi/', gestion.suivi, name='api_suivi'),
    path('gestion/signalements/<int:pk>/video/', gestion.video_publique, name='api_video_publique'),
    path('gestion/signalements/<int:pk>/reponses/', gestion.reponse_service, name='api_reponse_service'),
    path('gestion/signalements/<int:pk>/dossier/', gestion.dossier, name='api_dossier'),
    path('gestion/reponses/<int:pk>/masquage/', gestion.masquage_reponse, name='api_masquage_reponse'),
    path('gestion/signalements/<int:pk>/contestation/', gestion.contestation, name='api_contestation'),
    path('gestion/signalements/<int:pk>/avis/<int:verification>/', gestion.avis, name='api_avis_contestation'),
    path('gestion/signalements/<int:pk>/prise-en-charge/', gestion.prise_en_charge, name='api_prise_en_charge'),
    path('gestion/signalements/<int:pk>/sur-place/', gestion.presence, name='api_sur_place'),
    # Lot 6 bis : proposition à un agent, notes internes, réponses types,
    # actions groupées, export CSV, feuille de tournée
    path('gestion/signalements/<int:pk>/proposition/', gestion.proposition, name='api_proposition'),
    path('gestion/signalements/<int:pk>/notes/', file.notes, name='api_notes'),
    path('gestion/notes/<int:pk>/', file.note, name='api_note'),
    path('gestion/reponses-types/', file.reponses_types, name='api_reponses_types'),
    path('gestion/reponses-types/<int:pk>/', file.reponse_type, name='api_reponse_type'),
    path('gestion/signalements/groupe/', file.groupe, name='api_groupe'),
    path('gestion/signalements/export/', file.export_csv, name='api_export_csv'),
    path('gestion/tournee/', file.tournee, name='api_tournee'),
    path('gestion/tournee/pdf/', file.tournee_pdf, name='api_tournee_pdf'),
    path('gestion/signalements/<int:pk>/transfert/', gestion.transfert, name='api_transfert'),
    path('gestion/signalements/<int:pk>/doublon/', gestion.doublon, name='api_doublon'),
    path('gestion/signalements/<int:pk>/moderation/', gestion.moderation, name='api_moderation'),
    path('gestion/delais/', gestion.delais, name='api_delais'),
    path('gestion/delais/<int:pk>/', gestion.delai, name='api_delai'),
    path('gestion/commentaires/<int:pk>/masquer/', gestion.masquer_commentaire, name='api_masquer_commentaire'),
    path('gestion/statistiques/', gestion.statistiques, name='api_statistiques'),
    path('gestion/rapports/', gestion.rapports, name='api_rapports'),
    path('gestion/rapports/<int:pk>/pdf/', gestion.telecharger_rapport, name='api_rapport_pdf'),
    path('gestion/utilisateurs/', gestion.utilisateurs, name='api_utilisateurs'),
    path('gestion/utilisateurs/<int:pk>/', gestion.utilisateur, name='api_utilisateur'),
    path('gestion/utilisateurs/<int:pk>/activation/', gestion.activation_compte, name='api_activation_compte'),
    path('gestion/equipe/', gestion.equipe, name='api_equipe'),
    path('gestion/equipe/<int:pk>/', gestion.membre, name='api_membre'),
    path('gestion/equipe/<int:pk>/activation/', gestion.membre_activation, name='api_membre_activation'),
    path('gestion/equipe/<int:pk>/mot-de-passe/', gestion.membre_mot_de_passe, name='api_membre_mot_de_passe'),
    path('gestion/paiements/', remuneration.paiements, name='api_paiements'),
    path('gestion/paiements/reglages/', remuneration.reglages_paiements, name='api_reglages_paiements'),
    path('gestion/paiements/<int:pk>/', remuneration.paiement, name='api_paiement'),
    path('gestion/missions/', missions.gestion_missions, name='api_gestion_missions'),
    path('gestion/missions/<int:pk>/', missions.gestion_mission, name='api_gestion_mission'),
    path('gestion/missions/<int:pk>/cloture/', missions.gestion_mission_cloture, name='api_cloture_mission'),
    path('gestion/contributions/<int:pk>/', missions.gestion_contribution, name='api_contribution'),
    path('gestion/certifications/', missions.gestion_certifications, name='api_certifications'),
    path('gestion/certifications/<int:pk>/', missions.gestion_certification, name='api_decision_certification'),
    # Lot 8 : administration
    path('gestion/points/bareme/', administration.bareme, name='api_bareme'),
    path('gestion/services/', administration.services, name='api_services'),
    path('gestion/services/<int:pk>/', administration.service, name='api_service'),
    path('gestion/services/<int:pk>/suppression/', administration.service_suppression, name='api_service_suppression'),
    path('gestion/services/<int:pk>/types/', administration.types_du_service, name='api_types_du_service'),
    path('gestion/types/<int:pk>/', administration.type_de_probleme, name='api_type_de_probleme'),
    path('gestion/travaux/', administration.gestion_travaux, name='api_gestion_travaux'),
    path('gestion/travaux/<int:pk>/', administration.gestion_annonce, name='api_gestion_annonce'),
    path('gestion/travaux/<int:pk>/annulation/', administration.gestion_annonce_annulation, name='api_annulation_annonce'),
    path('gestion/journal/', journal.journal, name='api_journal'),
    path('gestion/journal/export/', journal.journal_export, name='api_journal_export'),
    path('gestion/journal/resume/', journal.resume_du_jour, name='api_resume_du_jour'),
    path('gestion/carte/chaleur/', chaleur.chaleur_gestion, name='api_chaleur_gestion'),

    # Toute autre adresse /api/... : 404 en JSON (jamais la page Angular)
    re_path(r'^(?P<chemin>.*)$', route_inconnue),
]
