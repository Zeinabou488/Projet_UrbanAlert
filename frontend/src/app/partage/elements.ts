// ==========================================
// ÉLÉMENTS D'INTERFACE : état vide, erreur, pagination,
// boîte de dialogue, hôte des notifications, squelette de liste
// ==========================================

import {
  ChangeDetectionStrategy,
  Component,
  ElementRef,
  computed,
  effect,
  inject,
  input,
  model,
  output,
  viewChild,
} from '@angular/core';

import { Notifications } from '../core/notifications';
import { Icone } from './icone';

@Component({
  selector: 'ua-etat-vide',
  imports: [Icone],
  template: `
    <div class="vide">
      <span class="pictogramme"><ua-icone [nom]="icone()" [taille]="28" [epaisseur]="1.8" /></span>
      <h3>{{ titre() }}</h3>
      @if (texte()) { <p>{{ texte() }}</p> }
      <div class="actions"><ng-content /></div>
    </div>
  `,
  styles: `
    .vide { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 0.6rem; padding: clamp(2rem, 6vw, 3.5rem) 1rem; }
    .pictogramme { display: grid; place-items: center; width: 64px; height: 64px; border-radius: 20px; background: var(--surface-2); color: var(--texte-2); margin-bottom: 0.4rem; }
    h3 { font-size: var(--t-lg); }
    p { color: var(--texte-2); max-width: 46ch; }
    .actions { display: flex; gap: 0.6rem; flex-wrap: wrap; justify-content: center; margin-top: 0.6rem; }
    .actions:empty { display: none; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EtatVide {
  readonly icone = input('boite');
  readonly titre = input.required<string>();
  readonly texte = input('');
}

@Component({
  selector: 'ua-erreur',
  imports: [Icone],
  template: `
    <div class="erreur" role="alert">
      <ua-icone nom="alerte" [taille]="20" />
      <p>{{ message() }}</p>
      @if (reessayable()) {
        <button type="button" class="btn btn-sm btn-contour" (click)="reessayer.emit()">
          <ua-icone nom="actualiser" [taille]="16" /> Réessayer
        </button>
      }
    </div>
  `,
  styles: `
    .erreur { display: flex; align-items: center; gap: 0.75rem; flex-wrap: wrap; padding: 0.9rem 1rem; border-radius: var(--r-m);
      background: var(--laterite-pale); color: var(--laterite-texte); font-weight: 600; }
    p { flex: 1; min-width: 12rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MessageErreur {
  readonly message = input.required<string>();
  readonly reessayable = input(true);
  readonly reessayer = output<void>();
}

@Component({
  selector: 'ua-pagination',
  imports: [Icone],
  template: `
    @if (pages() > 1) {
      <nav class="pagination" aria-label="Pagination">
        <button type="button" class="btn btn-sm btn-contour btn-icone" [disabled]="page() <= 1" (click)="aller(page() - 1)" aria-label="Page précédente">
          <ua-icone nom="chevron-gauche" [taille]="18" />
        </button>
        @for (n of numeros(); track $index) {
          @if (n === 0) {
            <span class="ellipse" aria-hidden="true">…</span>
          } @else {
            <button type="button" class="btn btn-sm" [class.btn-encre]="n === page()" [class.btn-fantome]="n !== page()"
              [attr.aria-current]="n === page() ? 'page' : null" (click)="aller(n)">{{ n }}</button>
          }
        }
        <button type="button" class="btn btn-sm btn-contour btn-icone" [disabled]="page() >= pages()" (click)="aller(page() + 1)" aria-label="Page suivante">
          <ua-icone nom="chevron-droite" [taille]="18" />
        </button>
      </nav>
    }
  `,
  styles: `
    .pagination { display: flex; align-items: center; justify-content: center; gap: 0.3rem; flex-wrap: wrap; padding-top: 1rem; }
    .btn { min-width: 36px; font-variant-numeric: tabular-nums; }
    .ellipse { padding-inline: 0.3rem; color: var(--texte-3); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PaginationComposant {
  readonly page = input(1);
  readonly pages = input(1);
  readonly changer = output<number>();

  protected readonly numeros = computed(() => {
    const total = this.pages();
    const actuelle = this.page();
    const garder = new Set([1, total, actuelle - 1, actuelle, actuelle + 1]);
    const liste: number[] = [];
    for (let n = 1; n <= total; n++) {
      if (garder.has(n)) liste.push(n);
      else if (liste[liste.length - 1] !== 0) liste.push(0);
    }
    return liste;
  });

  protected aller(n: number) {
    if (n >= 1 && n <= this.pages() && n !== this.page()) this.changer.emit(n);
  }
}

/**
 * Boîte de dialogue modale (élément <dialog> natif : piège du focus,
 * touche Échap et fond assombri fournis par le navigateur).
 */
@Component({
  selector: 'ua-dialogue',
  imports: [Icone],
  template: `
    <dialog #boite class="dialogue" [class.large]="large()" (close)="ouvert.set(false)" (click)="clicFond($event)" [attr.aria-labelledby]="'titre-' + id">
      <div class="contenu">
        <header>
          <h2 [id]="'titre-' + id">{{ titre() }}</h2>
          <button type="button" class="btn btn-fantome btn-icone btn-sm" (click)="ouvert.set(false)" aria-label="Fermer">
            <ua-icone nom="croix" [taille]="20" />
          </button>
        </header>
        <ng-content />
      </div>
    </dialog>
  `,
  styles: `
    .dialogue { text-align: start; white-space: normal; font-weight: 400; width: min(560px, calc(100vw - 2rem)); max-height: calc(100dvh - 2rem); padding: 0; border: 0; border-radius: var(--r-l);
      background: var(--surface); color: var(--texte); box-shadow: var(--ombre-3); }
    .dialogue.large { width: min(820px, calc(100vw - 2rem)); }
    .dialogue[open] { animation: entree-pop var(--d-moyen) var(--ease-ressort); }
    .dialogue::backdrop { background: rgb(15 42 61 / 0.5); backdrop-filter: blur(2px); animation: entree-fondu var(--d-moyen) var(--ease); }
    .contenu { display: flex; flex-direction: column; gap: 1rem; padding: 1.4rem 1.5rem 1.5rem; }
    header { display: flex; align-items: flex-start; justify-content: space-between; gap: 1rem; }
    h2 { font-size: var(--t-xl); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Dialogue {
  private static suivant = 0;
  protected readonly id = ++Dialogue.suivant;
  readonly titre = input.required<string>();
  /** Formulaire sur deux colonnes (carte comprise) : 820 px au lieu de 560 px. */
  readonly large = input(false);
  readonly ouvert = model(false);
  private readonly boite = viewChild.required<ElementRef<HTMLDialogElement>>('boite');

  constructor() {
    effect(() => {
      const el = this.boite().nativeElement;
      if (this.ouvert() && !el.open) el.showModal();
      if (!this.ouvert() && el.open) el.close();
    });
  }

  protected clicFond(e: MouseEvent) {
    if (e.target === this.boite().nativeElement) this.ouvert.set(false);
  }
}

@Component({
  selector: 'ua-notifications',
  imports: [Icone],
  template: `
    <div class="pile-notifications" aria-live="polite" aria-atomic="false">
      @for (n of notifications.liste(); track n.id) {
        <div class="notification {{ n.genre }}" role="status" animate.enter="entree-notif" animate.leave="sortie-notif">
          <ua-icone [nom]="n.genre === 'succes' ? 'cercle-coche' : n.genre === 'erreur' ? 'alerte' : 'info'" [taille]="20" />
          <p>{{ n.message }}</p>
          <button type="button" (click)="notifications.fermer(n.id)" aria-label="Fermer la notification">
            <ua-icone nom="croix" [taille]="16" />
          </button>
        </div>
      }
    </div>
  `,
  styles: `
    .pile-notifications { position: fixed; z-index: 2000; bottom: max(1rem, env(safe-area-inset-bottom)); left: 50%; transform: translateX(-50%);
      display: flex; flex-direction: column; gap: 0.5rem; width: min(440px, calc(100vw - 2rem)); pointer-events: none; }
    .notification { pointer-events: auto; display: flex; align-items: flex-start; gap: 0.7rem; padding: 0.85rem 0.9rem 0.8rem 1rem;
      border-radius: var(--r-m); background: var(--encre); color: #fff; box-shadow: var(--ombre-3); font-weight: 600; }
    .notification ua-icone { margin-top: 1px; }
    .succes ua-icone:first-child { color: #6fe0b4; }
    .erreur { background: var(--laterite-texte); }
    .info ua-icone:first-child { color: var(--signal); }
    p { flex: 1; }
    button { display: grid; place-items: center; width: 28px; height: 28px; margin: -3px -3px 0 0; border: 0; border-radius: 50%;
      background: transparent; color: inherit; opacity: 0.7; }
    button:hover { opacity: 1; background: rgb(255 255 255 / 0.12); }
    .entree-notif { animation: notif-entree var(--d-long) var(--ease-ressort) both; }
    .sortie-notif { animation: notif-sortie var(--d-moyen) var(--ease-sortie) both; }
    @keyframes notif-entree { from { opacity: 0; transform: translateY(16px) scale(0.96); } }
    @keyframes notif-sortie { to { opacity: 0; transform: translateY(8px) scale(0.97); } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class HoteNotifications {
  protected readonly notifications = inject(Notifications);
}

@Component({
  selector: 'ua-squelette-liste',
  template: `
    @for (i of lignes(); track i) {
      <div class="ligne">
        <div class="squelette vignette"></div>
        <div class="textes">
          <div class="squelette l1"></div>
          <div class="squelette l2"></div>
          <div class="squelette l3"></div>
        </div>
      </div>
    }
  `,
  styles: `
    :host { display: flex; flex-direction: column; gap: 0.75rem; }
    .ligne { display: grid; grid-template-columns: 112px 1fr; gap: 1rem; padding: 0.75rem; border: 1px solid var(--trait); border-radius: var(--r-m); background: var(--surface); }
    .vignette { aspect-ratio: 1; }
    .textes { display: flex; flex-direction: column; gap: 0.6rem; padding-top: 0.2rem; }
    .l1 { height: 14px; width: 45%; } .l2 { height: 20px; width: 85%; } .l3 { height: 14px; width: 60%; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SqueletteListe {
  readonly nombre = input(4);
  protected readonly lignes = computed(() => Array.from({ length: this.nombre() }, (_, i) => i));
}
