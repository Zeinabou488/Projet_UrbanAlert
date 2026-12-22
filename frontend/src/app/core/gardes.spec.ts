// Tests des gardes de navigation.
// Régression visée : un inject() placé après un await sortait du contexte
// d'injection (erreur NG0203) et laissait une page blanche au lieu de rediriger.

import { EnvironmentInjector, runInInjectionContext } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { ActivatedRouteSnapshot, CanActivateFn, provideRouter, Router, RouterStateSnapshot, UrlTree } from '@angular/router';

import { administrateur, connecte, gestionnaire, invite, motDePasseChoisi, pasAgent, responsable } from './gardes';
import { UtilisateurSession } from './modeles';
import { Notifications } from './notifications';
import { Session } from './session';

/** Session simulée : charger() répond après un vrai tour de boucle, comme l'API. */
function sessionAvec(utilisateur: Partial<UtilisateurSession> | null) {
  return {
    charger: () => new Promise((resoudre) => setTimeout(() => resoudre(utilisateur), 0)),
  };
}

function lancer(garde: CanActivateFn, url = '/gestion') {
  const injecteur = TestBed.inject(EnvironmentInjector);
  const etat = { url } as RouterStateSnapshot;
  return runInInjectionContext(injecteur, () => garde({} as ActivatedRouteSnapshot, etat)) as Promise<boolean | UrlTree>;
}

function configurer(utilisateur: Partial<UtilisateurSession> | null) {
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

  it('gestionnaire : un citoyen est renvoyé à l’accueil avec un message, sans planter', async () => {
    const { erreur } = configurer({ username: 'awa', est_gestionnaire: false });
    expect(url(await lancer(gestionnaire))).toBe('/');
    expect(erreur).toHaveBeenCalledOnce();
  });

  it('gestionnaire : l’agent d’un service passe', async () => {
    configurer({ username: 'mamadou', est_gestionnaire: true });
    expect(await lancer(gestionnaire)).toBe(true);
  });

  it('administrateur : un agent est renvoyé au tableau de bord avec un message', async () => {
    const { erreur } = configurer({ username: 'mamadou', est_gestionnaire: true, est_administrateur: false });
    expect(url(await lancer(administrateur, '/gestion/utilisateurs'))).toBe('/gestion');
    expect(erreur).toHaveBeenCalledOnce();
  });

  it('invite : un agent déjà connecté est envoyé vers /gestion', async () => {
    configurer({ username: 'mamadou', est_gestionnaire: true });
    expect(url(await lancer(invite, '/connexion'))).toBe('/gestion');
  });

  it('pasAgent : l’agent d’un service est renvoyé vers la gestion avec un message', async () => {
    const { erreur } = configurer({ username: 'ibravoir', est_membre_service: true, est_gestionnaire: true });
    expect(url(await lancer(pasAgent, '/signaler'))).toBe('/gestion');
    expect(erreur).toHaveBeenCalledOnce();
  });

  // --- Lot 6 ---

  it('motDePasseChoisi : un compte au mot de passe provisoire va choisir le sien', async () => {
    configurer({ username: 'aissatou.camara', mot_de_passe_provisoire: true });
    expect(url(await lancer(motDePasseChoisi, '/signalements'))).toBe('/compte/premier-mot-de-passe');
  });

  it('motDePasseChoisi : la page du premier mot de passe reste ouverte (pas de boucle)', async () => {
    configurer({ username: 'aissatou.camara', mot_de_passe_provisoire: true });
    expect(await lancer(motDePasseChoisi, '/compte/premier-mot-de-passe')).toBe(true);
  });

  it('motDePasseChoisi : visiteurs et comptes ordinaires passent', async () => {
    configurer({ username: 'awa', mot_de_passe_provisoire: false });
    expect(await lancer(motDePasseChoisi, '/carte')).toBe(true);
    TestBed.resetTestingModule();
    configurer(null);
    expect(await lancer(motDePasseChoisi, '/carte')).toBe(true);
  });

  it('gestionnaire : un agent au mot de passe provisoire va d’abord le changer', async () => {
    configurer({ username: 'aissatou.camara', est_gestionnaire: true, mot_de_passe_provisoire: true });
    expect(url(await lancer(gestionnaire))).toBe('/compte/premier-mot-de-passe');
  });

  it('responsable : un agent de terrain est renvoyé au tableau de bord avec un message', async () => {
    const { erreur } = configurer({ username: 'ibravoir1', est_gestionnaire: true, est_responsable: false });
    expect(url(await lancer(responsable, '/gestion/statistiques'))).toBe('/gestion');
    expect(erreur).toHaveBeenCalledOnce();
  });

  it('responsable : l’administrateur du service passe', async () => {
    configurer({ username: 'ibravoir', est_gestionnaire: true, est_responsable: true });
    expect(await lancer(responsable, '/gestion/equipe')).toBe(true);
  });

  it('pasAgent : un citoyen et un visiteur peuvent signaler', async () => {
    configurer({ username: 'awa', est_membre_service: false });
    expect(await lancer(pasAgent, '/signaler')).toBe(true);
    TestBed.resetTestingModule();
    configurer(null);
    expect(await lancer(pasAgent, '/signaler')).toBe(true);
  });
});
