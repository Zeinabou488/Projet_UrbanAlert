// Tests du bloc « Est-ce vraiment réparé ? » (lot 3).
// Règles visées : « non » exige une photo (rien n'est envoyé sans), seul
// l'auteur voit les étoiles, et la réponse envoyée met le bloc à jour.

import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { Api } from '../../core/api';
import { VerificationPublique } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { BlocVerification } from './verification';

const BASE: VerificationPublique = {
  etat: 'en_cours',
  fin: '2026-12-27T10:00:00+00:00',
  confirmee_le: null,
  oui: 1,
  non: 0,
  ma_reponse: null,
  peut_repondre: true,
  invite: true,
  est_auteur: false,
  points_photo: 3,
};

function monter(verification: Partial<VerificationPublique> = {}) {
  const verifierReparation = vi.fn(() =>
    of({ verification: { ...BASE, ...verification, oui: 2, peut_repondre: false,
      ma_reponse: { reponse: 'oui' as const, date: '2026-12-21T09:00:00+00:00', etat: 'en_attente' as const, avec_photo: false, note: 4 } } }),
  );
  TestBed.configureTestingModule({
    imports: [BlocVerification],
    providers: [
      provideRouter([]),
      { provide: Api, useValue: { verifierReparation } },
      { provide: Notifications, useValue: { succes: vi.fn(), erreur: vi.fn(), info: vi.fn() } },
      { provide: Session, useValue: { connecte: signal(true) } },
    ],
  });
  const fixture = TestBed.createComponent(BlocVerification);
  fixture.componentRef.setInput('signalementId', 42);
  fixture.componentRef.setInput('verification', { ...BASE, ...verification });
  fixture.detectChanges();
  const element = fixture.nativeElement as HTMLElement;
  return { fixture, element, verifierReparation };
}

describe('bloc « Est-ce vraiment réparé ? »', () => {
  it('« non » sans photo : message d’erreur, rien n’est envoyé', async () => {
    const { fixture, element, verifierReparation } = monter();
    element.querySelector<HTMLButtonElement>('.choix-non')!.click();
    fixture.detectChanges();
    element.querySelector<HTMLFormElement>('form')!.dispatchEvent(new Event('submit'));
    await fixture.whenStable();
    fixture.detectChanges();
    expect(verifierReparation).not.toHaveBeenCalled();
    expect(element.querySelector('[role="alert"]')?.textContent).toContain('photo');
  });

  it('les étoiles ne sont proposées qu’à l’auteur', () => {
    const { fixture, element } = monter({ est_auteur: false });
    element.querySelector<HTMLButtonElement>('.choix-oui')!.click();
    fixture.detectChanges();
    expect(element.querySelector('.etoiles')).toBeNull();
  });

  it('l’auteur confirme avec une note : réponse envoyée, bloc mis à jour', async () => {
    const { fixture, element, verifierReparation } = monter({ est_auteur: true });
    const recu = vi.fn();
    fixture.componentInstance.repondu.subscribe(recu);
    element.querySelector<HTMLButtonElement>('.choix-oui')!.click();
    fixture.detectChanges();
    element.querySelectorAll<HTMLInputElement>('.etoiles input')[3].dispatchEvent(new Event('change'));
    element.querySelector<HTMLFormElement>('form')!.dispatchEvent(new Event('submit'));
    await fixture.whenStable();

    expect(verifierReparation).toHaveBeenCalledOnce();
    const [id, corps] = verifierReparation.mock.calls[0] as unknown as [number, FormData];
    expect(id).toBe(42);
    expect(corps.get('reponse')).toBe('oui');
    expect(corps.get('note')).toBe('4');
    expect(corps.get('photo')).toBeNull();
    expect(recu).toHaveBeenCalledWith(expect.objectContaining({ oui: 2 }));
  });

  it('après une réponse : le rappel remplace les boutons', () => {
    const { element } = monter({
      peut_repondre: false,
      ma_reponse: { reponse: 'non', date: '2026-12-21T09:00:00+00:00', etat: 'en_attente', avec_photo: true, note: null },
    });
    expect(element.querySelector('.choix')).toBeNull();
    expect(element.querySelector('.ma-reponse')?.textContent).toContain('Le service examine votre photo');
  });
});
