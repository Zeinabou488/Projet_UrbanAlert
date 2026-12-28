// Tests du lot 11 : les régions.
// Règles visées : un repère n'est accepté qu'en Guinée, îles et rivages
// compris ; le menu « Région ou commune » ne garde qu'un lieu à la fois ;
// la commune proposée d'après un repère est la plus proche ; une région
// se cadre avec toutes ses communes.

import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';

import { Api } from '../core/api';
import { ReferentielStore } from '../core/referentiel';
import { lireLieu, valeurLieu } from './filtres';
import { enGuinee } from './guinee';

const KANKAN = { lat: 10.3854, lng: -9.3057 };
const SIGUIRI = { lat: 11.4228, lng: -9.1685 };
const LABE = { lat: 11.3182, lng: -12.2833 };

describe('Dans le pays', () => {
  it('accepte les 8 régions, le port de Conakry et les îles de Loos', () => {
    for (const point of [KANKAN, LABE, { lat: 7.756, lng: -8.818 }, { lat: 9.509, lng: -13.712 }, { lat: 9.4833, lng: -13.8333 }]) {
      expect(enGuinee(point), JSON.stringify(point)).toBe(true);
    }
  });

  it('refuse Dakar, Freetown, Bamako et le large', () => {
    for (const point of [{ lat: 14.69, lng: -17.45 }, { lat: 8.48, lng: -13.23 }, { lat: 12.64, lng: -8 }, { lat: 9, lng: -15 }]) {
      expect(enGuinee(point), JSON.stringify(point)).toBe(false);
    }
  });
});

describe('Menu « Région ou commune »', () => {
  it('ne garde qu\'un lieu : la région, la commune ou tout le pays', () => {
    expect(lireLieu('r7')).toEqual({ region: 7, commune: null });
    expect(lireLieu('c12')).toEqual({ region: null, commune: 12 });
    expect(lireLieu('')).toEqual({ region: null, commune: null });
  });

  it('se relit depuis l\'adresse, la commune passant avant la région', () => {
    expect(valeurLieu({ region: '7' })).toBe('r7');
    expect(valeurLieu({ region: '7', commune: '12' })).toBe('c12');
    expect(valeurLieu({})).toBe('');
  });
});

describe('Communes et régions', () => {
  let store: ReferentielStore;

  beforeEach(async () => {
    const referentiel = {
      regions: [{ id: 5, nom: 'Labé' }, { id: 7, nom: 'Kankan' }],
      communes: [
        { id: 1, nom: 'Kankan', region: 7, ...KANKAN, quartiers: [] },
        { id: 2, nom: 'Siguiri', region: 7, ...SIGUIRI, quartiers: [] },
        { id: 3, nom: 'Labé', region: 5, ...LABE, quartiers: [] },
      ],
    };
    TestBed.configureTestingModule({ providers: [{ provide: Api, useValue: { referentiel: () => of(referentiel) } }] });
    store = TestBed.inject(ReferentielStore);
    await store.charger();
  });

  it('range les communes sous leur région', () => {
    expect(store.communesParRegion().map((r) => [r.nom, r.communes.map((c) => c.nom)])).toEqual([
      ['Labé', ['Labé']], ['Kankan', ['Kankan', 'Siguiri']],
    ]);
  });

  it('propose la commune la plus proche du repère', () => {
    expect(store.communeLaPlusProche({ lat: 11.3, lng: -9.2 })?.nom).toBe('Siguiri');
    expect(store.communeLaPlusProche({ lat: 11.3, lng: -12 })?.nom).toBe('Labé');
  });

  it('cadre une région avec toutes ses communes', () => {
    const zone = store.zoneRegion(7)!;
    expect(zone.lat).toBeCloseTo((KANKAN.lat + SIGUIRI.lat) / 2, 3);
    // Kankan et Siguiri sont à environ 116 km : le rayon en couvre la moitié, et une marge
    expect(zone.rayon_m).toBeGreaterThan(58_000);
    expect(zone.rayon_m).toBeLessThan(75_000);
    expect(store.zoneRegion(99)).toBeNull();
  });
});
