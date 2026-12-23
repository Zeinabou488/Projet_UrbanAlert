// ==========================================
// ROUTES DE L'APPLICATION
// Chaque page est chargée à la demande (code découpé).
// ==========================================

import { Routes } from '@angular/router';

import { administrateur, connecte, gestionnaire, invite, motDePasseChoisi, pasAgent, responsable } from './core/gardes';
import { prechargerSignalement } from './core/resolveurs';

export const routes: Routes = [
  {
    path: '',
    loadComponent: () => import('./coque/coque-publique').then((m) => m.CoquePublique),
    // Lot 6 : mot de passe provisoire à remplacer avant tout
    canActivateChild: [motDePasseChoisi],
    children: [
      { path: '', title: '', loadComponent: () => import('./pages/accueil/accueil').then((m) => m.PageAccueil) },
      {
        path: 'signalements',
        title: 'Signalements',
        loadComponent: () => import('./pages/signalements/explorateur').then((m) => m.PageExplorateur),
      },
      {
        path: 'signalements/:id',
        title: 'Signalement',
        resolve: { precharge: prechargerSignalement },
        loadComponent: () => import('./pages/signalements/detail').then((m) => m.PageDetail),
      },
      {
        path: 'signaler',
        title: 'Signaler un problème',
        canActivate: [pasAgent],
        loadComponent: () => import('./pages/signalements/signaler').then((m) => m.PageSignaler),
      },
      { path: 'carte', title: 'Carte', loadComponent: () => import('./pages/carte/carte').then((m) => m.PageCarte) },
      {
        path: 'transparence',
        title: 'Transparence',
        loadComponent: () => import('./pages/transparence/transparence').then((m) => m.PageTransparence),
      },
      {
        // Lot 8 : travaux, coupures et routes fermées annoncés par les services
        path: 'travaux',
        title: 'Travaux annoncés',
        loadComponent: () => import('./pages/travaux/travaux').then((m) => m.PageTravaux),
      },
      {
        path: 'missions',
        title: 'Missions de la ville',
        loadComponent: () => import('./pages/missions/missions').then((m) => m.PageMissions),
      },
      {
        path: 'missions/:code',
        title: 'Mission',
        loadComponent: () => import('./pages/missions/missions').then((m) => m.PageMission),
      },
      {
        path: 'certification',
        title: 'Signaleur certifié',
        canActivate: [connecte, pasAgent],
        loadComponent: () => import('./pages/missions/certification').then((m) => m.PageCertification),
      },
      {
        // Lot 7 : profil public d'un habitant
        path: 'citoyens/:username',
        title: 'Profil d’un habitant',
        loadComponent: () => import('./pages/compte/profil-public').then((m) => m.PageProfilPublic),
      },
      {
        path: 'classement',
        title: 'Classement des citoyens',
        loadComponent: () => import('./pages/classement/classement').then((m) => m.PageClassement),
      },
      {
        path: 'notifications',
        title: 'Notifications',
        canActivate: [connecte],
        loadComponent: () => import('./pages/compte/notifications').then((m) => m.PageNotifications),
      },
      {
        path: 'mes-signalements',
        title: 'Mes signalements',
        canActivate: [connecte, pasAgent],
        loadComponent: () => import('./pages/compte/mes-signalements').then((m) => m.PageMesSignalements),
      },
      {
        path: 'portefeuille',
        title: 'Mon portefeuille',
        canActivate: [connecte, pasAgent],
        loadComponent: () => import('./pages/compte/portefeuille').then((m) => m.PagePortefeuille),
      },
      {
        path: 'profil',
        title: 'Mon profil',
        canActivate: [connecte],
        loadComponent: () => import('./pages/compte/profil').then((m) => m.PageProfil),
      },
      {
        path: 'compte/premier-mot-de-passe',
        title: 'Choisir votre mot de passe',
        canActivate: [connecte],
        loadComponent: () => import('./pages/compte/premier-mot-de-passe').then((m) => m.PagePremierMotDePasse),
      },
      {
        path: 'connexion',
        title: 'Connexion',
        canActivate: [invite],
        loadComponent: () => import('./pages/compte/connexion').then((m) => m.PageConnexion),
      },
      {
        path: 'inscription',
        title: 'Créer un compte',
        canActivate: [invite],
        loadComponent: () => import('./pages/compte/inscription').then((m) => m.PageInscription),
      },
      {
        path: 'compte/activation/:uid/:jeton',
        title: 'Confirmation du compte',
        loadComponent: () => import('./pages/compte/liens-email').then((m) => m.PageActivation),
      },
      {
        path: 'compte/renvoyer-confirmation',
        title: 'Nouveau lien de confirmation',
        loadComponent: () => import('./pages/compte/liens-email').then((m) => m.PageRenvoiActivation),
      },
      {
        path: 'compte/email/:jeton',
        title: 'Confirmation de l’adresse email',
        loadComponent: () => import('./pages/compte/liens-email').then((m) => m.PageConfirmationEmail),
      },
      {
        path: 'mot-de-passe-oublie',
        title: 'Mot de passe oublié',
        loadComponent: () => import('./pages/compte/liens-email').then((m) => m.PageMotDePasseOublie),
      },
      {
        path: 'compte/mot-de-passe/nouveau/:uid/:jeton',
        title: 'Nouveau mot de passe',
        loadComponent: () => import('./pages/compte/liens-email').then((m) => m.PageNouveauMotDePasse),
      },
    ],
  },
  {
    path: 'gestion',
    canActivate: [gestionnaire],
    loadComponent: () => import('./coque/coque-gestion').then((m) => m.CoqueGestion),
    children: [
      {
        path: '',
        title: 'Tableau de bord',
        loadComponent: () => import('./pages/gestion/tableau-de-bord').then((m) => m.PageTableauDeBord),
      },
      {
        path: 'signalements',
        title: 'Traitement des signalements',
        loadComponent: () => import('./pages/gestion/signalements').then((m) => m.PageGestionSignalements),
      },
      {
        path: 'signalements/:id',
        title: 'Traiter un signalement',
        loadComponent: () => import('./pages/gestion/signalement').then((m) => m.PageGestionSignalement),
      },
      {
        path: 'carte',
        title: 'Carte de gestion',
        loadComponent: () => import('./pages/gestion/carte').then((m) => m.PageCarteGestion),
      },
      {
        path: 'missions',
        title: 'Missions',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/missions').then((m) => m.PageMissionsGestion),
      },
      {
        path: 'missions/nouvelle',
        title: 'Publier une mission',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/missions').then((m) => m.PageNouvelleMission),
      },
      {
        path: 'missions/:id',
        title: 'Suivi de la mission',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/mission').then((m) => m.PageMissionGestion),
      },
      {
        path: 'statistiques',
        title: 'Statistiques',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/statistiques').then((m) => m.PageStatistiques),
      },
      {
        path: 'delais',
        title: 'Délais de traitement',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/delais').then((m) => m.PageDelais),
      },
      {
        path: 'notifications',
        title: 'Notifications',
        loadComponent: () => import('./pages/compte/notifications').then((m) => m.PageNotifications),
      },
      {
        path: 'rapports',
        title: 'Rapports PDF',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/rapports').then((m) => m.PageRapports),
      },
      {
        // Lot 6 bis : dossiers cochés dans la file, ordre de passage, carte, PDF
        path: 'tournee',
        title: 'Feuille de tournée',
        loadComponent: () => import('./pages/gestion/tournee').then((m) => m.PageTournee),
      },
      {
        path: 'reponses-types',
        title: 'Réponses types',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/reponses-types').then((m) => m.PageReponsesTypes),
      },
      {
        path: 'equipe',
        title: 'Mon équipe',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/equipe').then((m) => m.PageEquipe),
      },
      {
        path: 'utilisateurs',
        title: 'Comptes',
        canActivate: [administrateur],
        loadComponent: () => import('./pages/gestion/utilisateurs').then((m) => m.PageUtilisateurs),
      },
      {
        path: 'paiements',
        title: 'Paiements des citoyens',
        canActivate: [administrateur],
        loadComponent: () => import('./pages/gestion/paiements').then((m) => m.PagePaiements),
      },
      {
        path: 'certifications',
        title: 'Signaleurs certifiés',
        canActivate: [administrateur],
        loadComponent: () => import('./pages/gestion/certifications').then((m) => m.PageCertifications),
      },
      // Lot 8 : administration
      {
        path: 'journal',
        title: 'Journal',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/journal').then((m) => m.PageJournal),
      },
      {
        path: 'travaux',
        title: 'Annonces de travaux',
        canActivate: [responsable],
        loadComponent: () => import('./pages/gestion/travaux').then((m) => m.PageTravauxGestion),
      },
      {
        path: 'services',
        title: 'Services',
        canActivate: [administrateur],
        loadComponent: () => import('./pages/gestion/services').then((m) => m.PageServices),
      },
      {
        path: 'reglages',
        title: 'Réglages des points',
        canActivate: [administrateur],
        loadComponent: () => import('./pages/gestion/reglages').then((m) => m.PageReglages),
      },
    ],
  },
  // Anciennes adresses du site Django
  { path: 'dashboard-admin', redirectTo: 'gestion' },
  { path: 'mot-de-passe-oublie/envoye', redirectTo: 'mot-de-passe-oublie' },
  // Ancien lien des notifications de retrait
  { path: 'compte/mes-signalements', redirectTo: 'mes-signalements' },
  {
    path: '**',
    title: 'Page introuvable',
    loadComponent: () => import('./coque/coque-publique').then((m) => m.CoquePublique),
    children: [{ path: '', loadComponent: () => import('./pages/introuvable/introuvable').then((m) => m.PageIntrouvable) }],
  },
];
