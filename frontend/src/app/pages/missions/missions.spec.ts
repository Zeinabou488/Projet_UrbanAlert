// Tests des missions (lot 5).
// Règles visées : le code de mission se tape sans tiret ni espace et en
// minuscules, la zone se mesure en mètres (repère dans le cercle ou non),
// la date limite se lit en jours restants, la jauge plafonne à 100 %, et
// une mission terminée se dessine en pointillé sur la carte.

import { TestBed } from '@angular/core/testing';

import { ResumeMission } from '../../core/modeles';
import { distanceM, normaliserCode } from '../signalements/signaler';
import { JaugeMission, cerclesMissions, delaiRestant } from './missions';

describe('normaliserCode', () => {
  it('retire espaces et tirets et passe en majuscules', () => {
    expect(normaliserCode(' shza-6 ')).toBe('SHZA6');
    expect(normaliserCode('Sh Za6')).toBe('SHZA6');
  });
});

describe('distanceM', () => {
  const kaloum = { lat: 9.5092, lng: -13.7122 };

  it('vaut zéro pour le même point', () => {
    expect(distanceM(kaloum, kaloum)).toBe(0);
  });

  it('mesure environ 111 m pour un millième de degré de latitude', () => {
    const d = distanceM(kaloum, { lat: kaloum.lat + 0.001, lng: kaloum.lng });
    expect(d).toBeGreaterThan(110);
    expect(d).toBeLessThan(112);
  });
});

describe('delaiRestant', () => {
  const dans = (jours: number) => new Date(Date.now() + jours * 86_400_000).toISOString();

  it('compte les jours restants', () => {
    expect(delaiRestant(dans(9.5))).toBe('Encore 10 jours');
  });

  it('annonce le dernier jour et la date passée', () => {
    expect(delaiRestant(dans(0.5))).toBe('Dernier jour');
    expect(delaiRestant(dans(-1))).toBe('Date limite passée');
  });
});

describe('cerclesMissions', () => {
  const mission = {
    code: 'SHZA6',
    titre: 'Dépôts sauvages à Matam',
    etat: 'ouverte',
    zone: { lat: 9.53, lng: -13.66, rayon_m: 1500 },
    service: { couleur: '#12805c' },
  } as unknown as ResumeMission;

  it('reprend la zone, la couleur du service et le lien', () => {
    const [cercle] = cerclesMissions([mission], (m) => `/missions/${m.code}`);
    expect(cercle).toEqual({
      lat: 9.53, lng: -13.66, rayon_m: 1500, couleur: '#12805c',
      titre: 'Dépôts sauvages à Matam (SHZA6)', lien: '/missions/SHZA6', actif: true,
    });
  });

  it('marque inactive une mission terminée', () => {
    const [cercle] = cerclesMissions([{ ...mission, etat: 'terminee' } as ResumeMission], () => '');
    expect(cercle.actif).toBe(false);
  });
});

describe('JaugeMission', () => {
  function largeur(validees: number, objectif: number) {
    TestBed.configureTestingModule({ imports: [JaugeMission] });
    const fixture = TestBed.createComponent(JaugeMission);
    fixture.componentRef.setInput('validees', validees);
    fixture.componentRef.setInput('objectif', objectif);
    fixture.detectChanges();
    const barre = (fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('.jauge > *');
    return barre?.style.width;
  }

  it('remplit selon l’avancement', () => {
    expect(largeur(5, 20)).toBe('25%');
  });

  it('plafonne à 100 % quand l’objectif est dépassé', () => {
    expect(largeur(30, 20)).toBe('100%');
  });
});
