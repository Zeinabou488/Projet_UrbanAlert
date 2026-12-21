// Tests de la page « Paiements des citoyens » (lot 4, administrateur général).
// Règles visées : l'alerte « toujours le même agent » ne bloque rien, un
// blocage (budget, fiabilité…) empêche de payer, un refus exige un motif.

import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { Api } from '../../core/api';
import { DemandeGestion, ListePaiements } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { PagePaiements } from './paiements';

const NIVEAU = {
  code: 'vigilant' as const, nom: 'Vigilant', rang: 2, resolus: 12, progression: 40,
  suivant: null,
};

function demande(id: number, autres: Partial<DemandeGestion> = {}): DemandeGestion {
  return {
    id, date: '2026-12-19T10:00:00+00:00', points: 600, valeur_point: 10, montant: 6000,
    moyen: 'orange_money', moyen_libelle: 'Orange Money', telephone: '620000001', quartier: null,
    etat: 'en_attente', etat_libelle: 'En attente de validation', date_traitement: null, motif_refus: '', reference: '',
    citoyen: {
      id: id + 100, username: `citoyen${id}`, initiales: 'CI', photo: null, niveau: NIVEAU as never,
      email_verifie: true, telephone_verifie: true, fiabilite: { pourcentage: 92, resolus: 11, juges: 12 }, est_actif: true,
    },
    traitee_par: null, alertes: [], blocages: [],
    ...autres,
  };
}

const LISTE: ListePaiements = {
  simulation: "Paiement simulé : aucun argent réel n'est versé.",
  etat: 'en_attente',
  reglages: { valeur_point: 10, seuil_points: 500, fiabilite_minimum: 80, budget_mensuel: 1000000, modifie_par: null, date_modification: null },
  budget: { mois: 'décembre 2026', budget: 1000000, verse: 47200, reste: 952800, en_attente: 12000, demandes_en_attente: 2 },
  compteurs: { en_attente: 2, payee: 3, refusee: 1, annulee: 0 },
  demandes: [
    demande(1, { alertes: [{ code: 'meme_agent', texte: '5 de ses 5 problèmes résolus l’ont été par le même agent (ibravoir).', part: 100 }] }),
    demande(2, { blocages: ['Budget de décembre 2026 épuisé (reste 0 GNF) : la demande attendra le mois prochain.'] }),
  ],
  pagination: { page: 1, pages: 1, total: 2, par_page: 20 },
};

function monter() {
  // jsdom ne connaît pas encore <dialog>.showModal()
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) { this.open = true; };
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) { this.open = false; };
  const deciderPaiement = vi.fn(() => of({ ...LISTE, message: 'ok' }));
  TestBed.configureTestingModule({
    imports: [PagePaiements],
    providers: [
      provideRouter([]),
      { provide: Api, useValue: { paiements: () => of(LISTE), deciderPaiement, reglerPaiements: vi.fn() } },
      { provide: Notifications, useValue: { succes: vi.fn(), erreur: vi.fn(), info: vi.fn() } },
    ],
  });
  const fixture = TestBed.createComponent(PagePaiements);
  fixture.detectChanges();
  return { fixture, element: fixture.nativeElement as HTMLElement, deciderPaiement };
}

const boutons = (element: HTMLElement, texte: string) =>
  [...element.querySelectorAll<HTMLButtonElement>('button')].filter((b) => b.textContent?.includes(texte));

describe('page « Paiements des citoyens »', () => {
  it('l’alerte « même agent » se lit mais ne bloque pas ; un blocage empêche de payer', async () => {
    const { fixture, element } = monter();
    await fixture.whenStable();
    fixture.detectChanges();
    const [premiere, seconde] = element.querySelectorAll('li.demande');
    expect(premiere.querySelector('.alerte')?.textContent).toContain('rien n\'est bloqué');
    expect(boutons(premiere as HTMLElement, 'Payer')[0].disabled).toBe(false);
    expect(seconde.querySelector('.blocage')?.textContent).toContain('attendra le mois prochain');
    expect(boutons(seconde as HTMLElement, 'Payer')[0].disabled).toBe(true);
    expect(element.textContent).toContain('Paiements simulés');
  });

  it('payer envoie la décision avec le filtre et la page affichés', async () => {
    const { fixture, element, deciderPaiement } = monter();
    await fixture.whenStable();
    fixture.detectChanges();
    boutons(element.querySelector('li.demande') as HTMLElement, 'Payer')[0].click();
    await fixture.whenStable();
    expect(deciderPaiement).toHaveBeenCalledWith(1, 'valider', '', 'en_attente', 1);
  });

  it('un refus exige un motif d’au moins quelques mots', async () => {
    const { fixture, element, deciderPaiement } = monter();
    await fixture.whenStable();
    fixture.detectChanges();
    boutons(element.querySelector('li.demande') as HTMLElement, 'Refuser')[0].click();
    fixture.detectChanges();
    const dialogue = [...element.querySelectorAll('dialog')].find((d) => d.textContent?.includes('Refuser la demande'))!;
    const confirmer = boutons(dialogue as unknown as HTMLElement, 'Refuser').at(-1)!;
    expect(confirmer.disabled).toBe(true);

    const motif = dialogue.querySelector('textarea')!;
    motif.value = 'Signalements retirés ce mois-ci';
    motif.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    expect(confirmer.disabled).toBe(false);
    confirmer.click();
    await fixture.whenStable();
    expect(deciderPaiement).toHaveBeenCalledWith(1, 'refuser', 'Signalements retirés ce mois-ci', 'en_attente', 1);
  });
});
