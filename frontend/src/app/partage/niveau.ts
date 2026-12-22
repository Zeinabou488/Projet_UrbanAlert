// ==========================================
// NIVEAU D'UN CITOYEN (Habitant → Pilier de la ville)
// Gagné avec le nombre de signalements résolus (et la fiabilité pour les
// deux derniers) : voir UrbanAlert/points/services.py. Les couleurs
// montent avec le niveau ; à partir de Gardien, coche « signaleur vérifié »,
// et ruban « certifié » pour un signaleur certifié (lot 5).
// ==========================================

import { ChangeDetectionStrategy, Component, input } from '@angular/core';

import { NiveauPublic } from '../core/modeles';
import { Icone } from './icone';

@Component({
  selector: 'ua-niveau',
  imports: [Icone],
  template: `
    <span class="niveau" [attr.data-niveau]="niveau().code" [class.compact]="compact()"
      [title]="'Niveau ' + niveau().nom + (niveau().verifie ? ', signaleur vérifié' : '')">
      <ua-icone nom="medaille" [taille]="compact() ? 12 : 14" [epaisseur]="2.2" />{{ niveau().nom }}
    </span>
    @if (niveau().certifie) {
      <span class="certifie" title="Signaleur certifié : charte signée, validé par l'administration de la ville">
        <ua-icone nom="bouclier-ok" [taille]="compact() ? 12 : 14" [epaisseur]="2.2" />@if (!compact()) { Certifié } @else { <span class="lecteur">Signaleur certifié</span> }
      </span>
    } @else if (niveau().verifie) {
      <span class="verifie" title="Signaleur vérifié : ses signalements sont presque toujours fondés">
        <ua-icone nom="verifie" [taille]="compact() ? 14 : 16" [epaisseur]="2.2" /><span class="lecteur">Signaleur vérifié</span>
      </span>
    }
  `,
  styles: `
    :host { display: inline-flex; align-items: center; gap: 0.25rem; flex-shrink: 0; }
    .verifie { display: inline-flex; color: var(--lagune-texte); }
    .certifie { display: inline-flex; align-items: center; gap: 0.2rem; padding: 0.12rem 0.5rem 0.1rem 0.4rem; border-radius: var(--r-rond);
      font-size: var(--t-xs); font-weight: 750; white-space: nowrap; background: var(--mangrove); color: #fff; }
    .lecteur { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
    .niveau { display: inline-flex; align-items: center; gap: 0.3rem; padding: 0.15rem 0.55rem 0.12rem 0.45rem;
      border-radius: var(--r-rond); font-size: var(--t-xs); font-weight: 750; white-space: nowrap;
      background: var(--gris-pale); color: var(--gris-texte); }
    .compact { padding: 0.05rem 0.45rem 0.03rem 0.35rem; gap: 0.25rem; font-weight: 700; }
    [data-niveau='vigilant'] { background: var(--lagune-pale); color: var(--lagune-texte); }
    [data-niveau='sentinelle'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    [data-niveau='gardien'] { background: var(--signal-pale); color: var(--ambre-texte); }
    [data-niveau='pilier'] { background: var(--encre); color: var(--signal); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BadgeNiveau {
  readonly niveau = input.required<NiveauPublic>();
  readonly compact = input(false);
}
