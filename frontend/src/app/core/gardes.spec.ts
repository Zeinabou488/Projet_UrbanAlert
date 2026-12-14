// Tests des gardes de navigation.
// Régression visée : un inject() placé après un await sortait du contexte
// d'injection (erreur NG0203) et laissait une page blanche au lieu de rediriger.

import { EnvironmentInjector, runInInjectionContext } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, CanActivateFn, provideRouter, Router, RouterStateSnapshot, UrlTree } from '@angular/router';

import { administrateur, connecte, invite, moderateur } from './gardes';
import { Utilisateur } from './modeles';
import { Notifications } from './notifications';
import { Session } from './session';

/** Session simulée : charger() répond après un vrai tour de boucle, comme l'API. */
function sessionAvec(utilisateur: Partial<Utilisateur> | null) {
  return {
    charger: () => new Promise((resoudre) => setTimeout(() => resoudre(utilisateur), 0)),
  };
}

function lancer(garde: CanActivateFn, url = '/gestion') {
  const injecteur = TestBed.inject(EnvironmentInjector);
  const etat = { url } as RouterStateSnapshot;
  return runInInjectionContext(injecteur, () => garde({} as ActivatedRouteSnapshot, etat)) as Promise<boolean | UrlTree>;
}

function configurer(utilisateur: Partial<Utilisateur> | null) {
  const erreur = vi.fn();
  TestBed.configureTestingModule({
    providers: [
      provideRouter([]),
      { provide: Session, useValue: sessionAvec(utilisateur) },
      { provide: Notifications, useValue: { erreur, succes: vi.fn(), info: vi.fn() } },
    ],
  });
  return { erreur, router: TestBed.inject(Router) };
}

const url = (r: boolean | UrlTree) => (r instanceof UrlTree ? TestBed.inject(Router).serializeUrl(r) : r);

describe('gardes de navigation', () => {
  it('connecte : un visiteur part vers /connexion en gardant la page demandée', async () => {
    configurer(null);
    expect(url(await lancer(connecte, '/mes-signalements'))).toBe('/connexion?suite=%2Fmes-signalements');
  });

  it('connecte : un utilisateur connecté passe', async () => {
    configurer({ username: 'awa' });
    expect(await lancer(connecte)).toBe(true);
  });

  it('moderateur : un citoyen est renvoyé à l’accueil avec un message, sans planter', async () => {
    const { erreur } = configurer({ username: 'awa', est_moderateur: false });
    expect(url(await lancer(moderateur))).toBe('/');
    expect(erreur).toHaveBeenCalledOnce();
  });

  it('moderateur : un modérateur passe', async () => {
    configurer({ username: 'mamadou', est_moderateur: true });
    expect(await lancer(moderateur)).toBe(true);
  });

  it('administrateur : un modérateur est renvoyé au tableau de bord avec un message', async () => {
    const { erreur } = configurer({ username: 'mamadou', est_moderateur: true, est_administrateur: false });
    expect(url(await lancer(administrateur, '/gestion/utilisateurs'))).toBe('/gestion');
    expect(erreur).toHaveBeenCalledOnce();
  });

  it('invite : un modérateur déjà connecté est envoyé vers /gestion', async () => {
    configurer({ username: 'mamadou', est_moderateur: true });
    expect(url(await lancer(invite, '/connexion'))).toBe('/gestion');
  });
});
