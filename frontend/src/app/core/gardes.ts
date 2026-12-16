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

/** Espace de gestion : agents des services et administrateur général. */
export const gestionnaire: CanActivateFn = async (_route, etat) => {
  const session = inject(Session);
  const router = inject(Router);
  const notifications = inject(Notifications);
  const utilisateur = await session.charger();
  if (!utilisateur) return router.createUrlTree(['/connexion'], { queryParams: { suite: etat.url } });
  if (utilisateur.est_gestionnaire) return true;
  notifications.erreur('Cet espace est réservé aux agents des services et à l’administration.');
  return router.createUrlTree(['/']);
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
 * Signaler, « Mes signalements » : réservés aux citoyens (et visiteurs pour
 * signaler). Un agent de service suit les signalements depuis la gestion.
 */
export const pasAgent: CanActivateFn = async () => {
  const session = inject(Session);
  const router = inject(Router);
  const notifications = inject(Notifications);
  const utilisateur = await session.charger();
  if (!utilisateur?.est_agent) return true;
  notifications.erreur('Les comptes des services suivent les signalements depuis l’espace de gestion : ils n’en créent pas.');
  return router.createUrlTree(['/gestion']);
};

/** Pages connexion / inscription : inutile si déjà connecté. */
export const invite: CanActivateFn = async () => {
  const session = inject(Session);
  const router = inject(Router);
  const utilisateur = await session.charger();
  return utilisateur ? router.createUrlTree([utilisateur.est_gestionnaire ? '/gestion' : '/']) : true;
};
