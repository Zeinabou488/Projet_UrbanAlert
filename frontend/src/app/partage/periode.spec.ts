// Tests du choix de période (lot 9).
// Règles visées : les périodes rapides se calculent depuis aujourd'hui,
// le bouton dit la période en clair, et deux clics dans le calendrier
// donnent une période dans l'ordre, quel que soit le sens des clics.

import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, vi } from 'vitest';

import { ChoixPeriode, Periode, libellePeriode, periodesRapides } from './periode';

const MAINTENANT = new Date(2026, 11, 23, 12);

describe('Périodes rapides', () => {
  it('se calculent à partir du jour donné', () => {
    const p = Object.fromEntries(periodesRapides(MAINTENANT).map((r) => [r.code, [r.debut, r.fin]]));
    expect(p['aujourdhui']).toEqual(['2026-12-23', '2026-12-23']);
    expect(p['hier']).toEqual(['2026-12-22', '2026-12-22']);
    expect(p['7j']).toEqual(['2026-12-17', '2026-12-23']);
    expect(p['30j']).toEqual(['2026-11-24', '2026-12-23']);
    expect(p['mois']).toEqual(['2026-12-01', '2026-12-23']);
    expect(p['mois-dernier']).toEqual(['2026-11-01', '2026-11-30']);
    expect(p['annee']).toEqual(['2026-01-01', '2026-12-23']);
  });

  it('le mois dernier de janvier est décembre de l\'année d\'avant', () => {
    const mois = periodesRapides(new Date(2027, 0, 10)).find((r) => r.code === 'mois-dernier')!;
    expect([mois.debut, mois.fin]).toEqual(['2026-12-01', '2026-12-31']);
  });
});

describe('Texte du bouton', () => {
  it('dit la période en clair', () => {
    expect(libellePeriode(null, null, 'Toutes les dates', MAINTENANT)).toBe('Toutes les dates');
    expect(libellePeriode('2026-12-17', '2026-12-23', 'Toutes les dates', MAINTENANT)).toBe('7 derniers jours');
    expect(libellePeriode('2026-12-08', '2026-12-20', '', MAINTENANT)).toBe('Du 8 au 20 déc.');
    expect(libellePeriode('2026-11-05', '2026-11-05', '', MAINTENANT)).toBe('Le 5 nov.');
    expect(libellePeriode('2026-10-01', '2026-11-12', '', MAINTENANT)).toBe('Du 1er oct. au 12 nov.');
    expect(libellePeriode('2025-12-28', '2026-01-03', '', MAINTENANT)).toBe('Du 28 déc. 2025 au 3 janv. 2026');
    expect(libellePeriode('2026-09-01', null, '', MAINTENANT)).toBe('Depuis le 1er sept.');
    expect(libellePeriode(null, '2025-06-30', '', MAINTENANT)).toBe("Jusqu'au 30 juin 2025");
  });
});

describe('Calendrier', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(MAINTENANT);
    // jsdom ne connaît pas toujours l'API popover
    const proto = HTMLElement.prototype as unknown as Record<string, unknown>;
    proto['showPopover'] ??= () => undefined;
    proto['hidePopover'] ??= () => undefined;
  });

  afterEach(() => vi.useRealTimers());

  function ouvrir() {
    TestBed.configureTestingModule({ imports: [ChoixPeriode] });
    const fixture = TestBed.createComponent(ChoixPeriode);
    const emis: Periode[] = [];
    fixture.componentInstance.changer.subscribe((p) => emis.push(p));
    fixture.detectChanges();
    const racine = fixture.nativeElement as HTMLElement;
    racine.querySelector<HTMLButtonElement>('.declencheur')!.click();
    fixture.detectChanges();
    return { fixture, racine, emis };
  }

  it('une période rapide se choisit d\'un clic', () => {
    const { racine, emis } = ouvrir();
    const bouton = [...racine.querySelectorAll<HTMLButtonElement>('.rapide')].find((b) => b.textContent?.includes('7 derniers jours'))!;
    bouton.click();
    expect(emis).toEqual([{ debut: '2026-12-17', fin: '2026-12-23' }]);
  });

  it('deux clics donnent une période dans l\'ordre, et les jours futurs sont fermés', () => {
    const { fixture, racine, emis } = ouvrir();
    const jour = (iso: string) => racine.querySelector<HTMLButtonElement>(`.jour[data-iso="${iso}"]`)!;
    expect(jour('2026-12-24').disabled).toBe(true);
    jour('2026-12-20').click();
    fixture.detectChanges();
    expect(emis).toEqual([]);
    jour('2026-12-08').click();
    expect(emis).toEqual([{ debut: '2026-12-08', fin: '2026-12-20' }]);
  });
});
