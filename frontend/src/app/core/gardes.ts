// ==========================================
// GARDES DE NAVIGATION : pages réservées
// Tous les inject() se font AVANT le premier await : après, on n'est
// plus dans le contexte d'injection (erreur NG0203, page blanche).
// ==========================================

import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { Notifications } from './notifications';
import { Session } from './session';

/** Visiteur non connecté : redirigé vers /connexion?suite=... */
export const connecte: CanActivateFn = async (_route, etat) => {
  const session = inject(Session);
  const router = inject(Router);
  const utilisateur = await session.charger();
  return utilisateur ? true : router.createUrlTree(['/connexion'], { queryParams: { suite: etat.url } });
};

/**
 * Lot 6 : un compte au mot de passe provisoire (donné par un administrateur)
 * le remplace avant d'aller ailleurs. Posée sur les deux coques.
 */
export const motDePasseChoisi: CanActivateFn = async (_route, etat) => {
  const session = inject(Session);
  const router = inject(Router);
  const utilisateur = await session.charger();
  if (!utilisateur?.mot_de_passe_provisoire || etat.url.startsWith('/compte/premier-mot-de-passe')) return true;
  return router.createUrlTree(['/compte/premier-mot-de-passe']);
};

/** Espace de gestion : membres des services et administrateur général. */
export const gestionnaire: CanActivateFn = async (_route, etat) => {
  const session = inject(Session);
  const router = inject(Router);
  const notifications = inject(Notifications);
  const utilisateur = await session.charger();
  if (!utilisateur) return router.createUrlTree(['/connexion'], { queryParams: { suite: etat.url } });
  if (utilisateur.mot_de_passe_provisoire) return router.createUrlTree(['/compte/premier-mot-de-passe']);
  if (utilisateur.est_gestionnaire) return true;
  notifications.erreur('Cet espace est réservé aux agents des services et à l’administration.');
  return router.createUrlTree(['/']);
};

/**
 * Lot 6 : statistiques, délais, rapports, missions, équipe — administrateur
 * d'un service ou administrateur général (question Q18).
 */
export const responsable: CanActivateFn = async () => {
  const session = inject(Session);
  const router = inject(Router);
  const notifications = inject(Notifications);
  const utilisateur = await session.charger();
  if (utilisateur?.est_responsable) return true;
  notifications.erreur('Cette page est réservée à l’administrateur du service.');
  return router.createUrlTree(['/gestion']);
};

export const administrateur: CanActivateFn = async () => {
  const session = inject(Session);
  const router = inject(Router);
  const notifications = inject(Notifications);
  const utilisateur = await session.charger();
  if (utilisateur?.est_administrateur) return true;
  notifications.erreur('La gestion des comptes est réservée aux administrateurs.');
  return router.createUrlTree(['/gestion']);
};

/**
 * Signaler, « Mes signalements », portefeuille, certification : réservés aux
 * citoyens (et visiteurs pour signaler). Les services et l'administration
 * suivent les signalements depuis la gestion (lot 7 : l'administrateur
 * général aussi).
 */
export const pasAgent: CanActivateFn = async () => {
  const session = inject(Session);
  const router = inject(Router);
  const notifications = inject(Notifications);
  const utilisateur = await session.charger();
  if (!utilisateur?.est_gestionnaire) return true;
  notifications.erreur('Les services et l’administration suivent les signalements depuis l’espace de gestion : ils n’en créent pas.');
  return router.createUrlTree(['/gestion']);
};

/** Pages connexion / inscription : inutile si déjà connecté. */
export const invite: CanActivateFn = async () => {
  const session = inject(Session);
  const router = inject(Router);
  const utilisateur = await session.charger();
  return utilisateur ? router.createUrlTree([utilisateur.est_gestionnaire ? '/gestion' : '/']) : true;
};
