// Tests de la page « Mon portefeuille » (lot 4, rémunération simulée).
// Règles visées : pas de formulaire tant qu'une condition manque, le code du
// « SMS simulé » s'affiche, et une demande sous le seuil n'est pas envoyable.

import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';

import { Api } from '../../core/api';
import { Portefeuille } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { PagePortefeuille } from './portefeuille';

const CONDITIONS = (telephone: boolean): Portefeuille['conditions'] => [
  { code: 'email', rempli: true, libelle: 'Adresse email confirmée', detail: '' },
  { code: 'telephone', rempli: telephone, libelle: 'Numéro de téléphone vérifié', detail: '' },
  { code: 'fiabilite', rempli: true, libelle: 'Fiabilité d’au moins 80 %', detail: '' },
  { code: 'seuil', rempli: true, libelle: 'Au moins 500 points disponibles', detail: '' },
  { code: 'une_demande', rempli: true, libelle: 'Aucune demande déjà en attente', detail: '' },
];

function portefeuille(telephone: boolean): Portefeuille {
  return {
    simulation: "Paiement simulé : aucun argent réel n'est versé.",
    citoyen: true,
    reglages: { valeur_point: 10, seuil_points: 500, fiabilite_minimum: 80 },
    soldes: { gagnes: 640, en_attente: 40, disponibles: 600, disponibles_gnf: 6000, reserves: 0, payes: 0, verse_gnf: 0 },
    conditions: CONDITIONS(telephone),
    peut_demander: telephone,
    telephone: { numero: '620000001', verifie: telephone, masque: telephone ? '620 •• •• 01' : '' },
    moyens: [
      { code: 'credit', libelle: 'Crédit téléphonique' },
      { code: 'orange_money', libelle: 'Orange Money' },
      { code: 'mtn_momo', libelle: 'MTN MoMo' },
      { code: 'cagnotte', libelle: 'Don à la cagnotte du quartier' },
    ],
    en_cours: null,
    budget_epuise: false,
    demandes: [],
    releves: [{ mois: '2026-12', libelle: 'décembre 2026' }],
  };
}

/** ngModel écrit la valeur des champs au tour suivant */
async function stabiliser(fixture: { whenStable(): Promise<unknown>; detectChanges(): void }) {
  for (let i = 0; i < 3; i++) {
    fixture.detectChanges();
    await fixture.whenStable();
  }
  fixture.detectChanges();
}

function monter(telephone: boolean) {
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) { this.open = true; };
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) { this.open = false; };
  const envoyerCodeTelephone = vi.fn(() =>
    of({ telephone: '620000001', code_simule: '482913', expire_dans: 600, message: 'SMS simulé' }),
  );
  const demanderPaiement = vi.fn(() => of(portefeuille(true)));
  TestBed.configureTestingModule({
    imports: [PagePortefeuille],
    providers: [
      provideRouter([]),
      {
        provide: Api,
        useValue: {
          portefeuille: () => of(portefeuille(telephone)), envoyerCodeTelephone, demanderPaiement,
          urlReleve: (m: string) => `/api/portefeuille/releve/?mois=${m}`,
        },
      },
      { provide: Notifications, useValue: { succes: vi.fn(), erreur: vi.fn(), info: vi.fn() } },
      { provide: ReferentielStore, useValue: { charger: vi.fn(), communes: () => [], communesParRegion: () => [], quartiers: () => [] } },
    ],
  });
  const fixture = TestBed.createComponent(PagePortefeuille);
  fixture.detectChanges();
  return { fixture, element: fixture.nativeElement as HTMLElement, envoyerCodeTelephone, demanderPaiement };
}

describe('page « Mon portefeuille »', () => {
  it('téléphone non vérifié : pas de formulaire, le code du SMS simulé s’affiche', async () => {
    const { fixture, element, envoyerCodeTelephone } = monter(false);
    await stabiliser(fixture);
    expect(element.textContent).toContain('Paiement simulé');
    expect(element.querySelector('form.demande')).toBeNull();
    // Le numéro du profil est proposé d'office
    expect(element.querySelector<HTMLInputElement>('input[name="numero"]')!.value).toBe('620000001');

    element.querySelector<HTMLFormElement>('.telephone form')!.dispatchEvent(new Event('submit'));
    await fixture.whenStable();
    fixture.detectChanges();
    expect(envoyerCodeTelephone).toHaveBeenCalledWith('620000001');
    expect(element.querySelector('.sms')?.textContent).toContain('482913');
  });

  it('une demande sous le seuil ne peut pas partir', async () => {
    const { fixture, element } = monter(true);
    await stabiliser(fixture);
    const envoyer = element.querySelector<HTMLButtonElement>('form.demande button[type="submit"]')!;
    // Montant proposé : tout le disponible, mais aucun moyen choisi
    expect(element.querySelector<HTMLInputElement>('input[name="points"]')!.value).toBe('600');
    expect(envoyer.disabled).toBe(true);

    element.querySelector<HTMLInputElement>('[data-moyen="orange_money"] input')!.click();
    await stabiliser(fixture);
    expect(envoyer.disabled).toBe(false);

    const points = element.querySelector<HTMLInputElement>('input[name="points"]')!;
    points.value = '400';
    points.dispatchEvent(new Event('input'));
    await stabiliser(fixture);
    expect(envoyer.disabled).toBe(true);
    expect(envoyer.textContent).toContain('4');
  });
});
