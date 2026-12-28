// ==========================================
// ACCUEIL (lot 10) : état affiché dans le flux des derniers signalements
// ==========================================

import { ResumeSignalement } from '../../core/modeles';
import { versFlux } from './accueil';

function signalement(code: string, options: { urgence?: boolean; sansReparation?: boolean } = {}): ResumeSignalement {
  return {
    statut: { code, libelle: code },
    urgence: options.urgence ?? false,
    sous_categorie: { id: 1, nom: 'Caniveau bouché', sensible: false, sans_reparation: options.sansReparation ?? false },
    quartier: { id: 2, nom: 'Gbessia' },
    commune: { id: 3, nom: 'Matoto' },
  } as unknown as ResumeSignalement;
}

describe('Flux de l’accueil', () => {
  it('donne le type, le quartier et la commune', () => {
    const e = versFlux(signalement('en_attente'));
    expect(e.titre).toBe('Caniveau bouché');
    expect(e.lieu).toBe('Gbessia, Matoto');
    expect([e.etat, e.libelle]).toEqual(['attente', 'Signalé']);
  });

  it('montre « En cours » pour un dossier pris en charge', () => {
    expect(versFlux(signalement('en_cours')).libelle).toBe('En cours');
  });

  it('montre « Urgent » pour une urgence qui n’est pas résolue', () => {
    expect(versFlux(signalement('en_attente', { urgence: true })).etat).toBe('urgent');
    expect(versFlux(signalement('en_cours', { urgence: true })).libelle).toBe('Urgent');
    expect(versFlux(signalement('resolu', { urgence: true })).etat).toBe('resolu');
  });

  it('dit « Réparé », ou « Résolu » quand le type ne demande pas de travaux', () => {
    expect(versFlux(signalement('resolu')).libelle).toBe('Réparé');
    expect(versFlux(signalement('resolu', { sansReparation: true })).libelle).toBe('Résolu');
  });
});
