// ==========================================
// BADGES : statut, priorité (jauge à 3 barres), urgence, catégorie
// ==========================================

import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

import { Categorie, Priorite, Statut } from '../core/modeles';
import { Icone, iconeCategorie } from './icone';

@Component({
  selector: 'ua-statut',
  template: `<span class="badge statut-{{ statut().code }}">{{ statut().libelle }}</span>`,
  styles: `:host { display: inline-flex; flex-shrink: 0; }`,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BadgeStatut {
  readonly statut = input.required<Statut>();
}

@Component({
  selector: 'ua-priorite',
  template: `
    <span class="jauge" [attr.data-niveau]="niveau()" [title]="'Priorité ' + priorite().libelle.toLowerCase()">
      <span class="barres" aria-hidden="true"><i></i><i></i><i></i></span>
      @if (!compact()) { <span class="texte">{{ priorite().libelle }}</span> }
    </span>
  `,
  styles: `
    .jauge { display: inline-flex; align-items: center; gap: 0.4rem; font-size: var(--t-xs); font-weight: 700; color: var(--texte-2); white-space: nowrap; }
    .barres { display: inline-flex; align-items: flex-end; gap: 2px; height: 12px; }
    .barres i { width: 4px; border-radius: 1px; background: var(--trait-fort); }
    .barres i:nth-child(1) { height: 5px; }
    .barres i:nth-child(2) { height: 8px; }
    .barres i:nth-child(3) { height: 12px; }
    [data-niveau='1'] i:nth-child(-n + 1) { background: var(--texte-3); }
    [data-niveau='2'] i:nth-child(-n + 2) { background: var(--ambre); }
    [data-niveau='3'] i:nth-child(-n + 3) { background: var(--laterite); }
    [data-niveau='3'] .texte { color: var(--laterite-texte); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class JaugePriorite {
  readonly priorite = input.required<Priorite>();
  /** Lot 9 : les barres seules (le mot reste dans l'infobulle) */
  readonly compact = input(false);
  protected readonly niveau = computed(() => ({ faible: 1, moyen: 2, eleve: 3 })[this.priorite().code] ?? 1);
}

@Component({
  selector: 'ua-urgence',
  template: `<span class="badge badge-urgence">Urgence</span>`,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BadgeUrgence {}

@Component({
  selector: 'ua-categorie',
  imports: [Icone],
  template: `
    <span class="categorie" [style.--c]="categorie().couleur">
      <span class="pastille"><ua-icone [nom]="icone()" [taille]="compact() ? 13 : 15" /></span>
      @if (!compact()) { <span class="nom">{{ categorie().nom }}</span> }
    </span>
  `,
  styles: `
    :host { display: inline-flex; min-width: 0; max-width: 100%; }
    .categorie { display: inline-flex; align-items: center; gap: 0.45rem; font-size: var(--t-sm); font-weight: 600; color: var(--texte-2); min-width: 0; }
    .pastille { display: grid; place-items: center; width: 26px; height: 26px; border-radius: 8px; flex-shrink: 0;
      color: var(--c); background: color-mix(in srgb, var(--c) 14%, white); }
    .nom { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PuceCategorie {
  readonly categorie = input.required<Categorie>();
  readonly compact = input(false);
  protected readonly icone = computed(() => iconeCategorie(this.categorie().icone));
}
