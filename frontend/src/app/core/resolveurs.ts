// ==========================================
// RÉSOLVEURS DE ROUTES
// Le détail d'un signalement est chargé AVANT de changer de page : la
// nouvelle page s'affiche complète, ce qui permet à la photo de la fiche
// cliquée de « voyager » jusqu'à sa place dans le détail (View Transitions).
// En cas d'erreur, on laisse la page la recharger et afficher le message.
// ==========================================

import { inject } from '@angular/core';
import { ResolveFn } from '@angular/router';
import { catchError, of } from 'rxjs';

import { Api } from './api';
import { DetailPublic } from './modeles';

export const prechargerSignalement: ResolveFn<DetailPublic | null> = (route) => {
  const id = Number(route.paramMap.get('id'));
  if (!Number.isInteger(id) || id <= 0) return null;
  return inject(Api)
    .signalement(id)
    .pipe(catchError(() => of(null)));
};
