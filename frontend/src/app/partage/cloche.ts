// ==========================================
// CLOCHE DES NOTIFICATIONS (en-tête du site et de l'espace de gestion)
// Le compteur est relu toutes les minutes quand l'onglet est visible.
// Une notification devient lue quand on l'ouvre, jamais en bloc.
// ==========================================

import { CdkMenu, CdkMenuItem, CdkMenuTrigger } from '@angular/cdk/menu';
import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../core/api';
import { NotificationSite } from '../core/modeles';
import { Session } from '../core/session';
import { Icone } from './icone';
import { TempsRelatifPipe } from './outils';

const INTERVALLE_MS = 60_000;

/** Icône de chaque type de notification. */
export const ICONES_NOTIFICATION: Record<NotificationSite['type'], string> = {
  nouveau: 'boite',
  statut: 'cercle-coche',
  rejet: 'cercle-croix',
  suppression: 'poubelle',
  transfert: 'transfert',
  doublon: 'doublon',
  commentaire: 'bulle',
  retard: 'echeance',
  points: 'medaille',
  verification: 'double-coche',
  contestation: 'alerte',
  paiement: 'billet',
  reponse: 'reponse',
  remerciement: 'merci',
  mission: 'cible',
  certification: 'verifie',
  attribution: 'prendre',
  sur_place: 'sur-place',
  note: 'note',
  alerte: 'repere',
};

@Component({
  selector: 'ua-cloche',
  imports: [CdkMenu, CdkMenuItem, CdkMenuTrigger, RouterLink, Icone, TempsRelatifPipe],
  template: `
    <button type="button" class="cloche" [class.sombre]="sombre()" [cdkMenuTriggerFor]="panneau"
      (cdkMenuOpened)="ouvrir()" [attr.aria-label]="libelle()">
      <ua-icone nom="cloche" [taille]="20" />
      @if (session.nonLues() > 0) {
        <span class="nombre" aria-hidden="true">{{ session.nonLues() > 9 ? '9+' : session.nonLues() }}</span>
      }
    </button>

    <ng-template #panneau>
      <div class="panneau" cdkMenu>
        <div class="tete">
          <strong>Notifications</strong>
          @if (session.nonLues() > 0) {
            <span class="a-lire">{{ session.nonLues() }} à lire</span>
          }
        </div>
        @if (chargement()) {
          <p class="vide">Chargement…</p>
        } @else {
          @for (n of liste(); track n.id) {
            <a cdkMenuItem class="ligne" [class.non-lue]="!n.lue" [routerLink]="n.lien || lienPage()" (cdkMenuItemTriggered)="lire(n)">
              <span class="pictogramme" [attr.data-type]="n.type"><ua-icone [nom]="icones[n.type]" [taille]="17" /></span>
              <span class="texte">
                <span class="titre">{{ n.titre }}</span>
                @if (n.message) { <span class="message">{{ n.message }}</span> }
                <span class="date">{{ n.date | relatif }}</span>
              </span>
            </a>
          } @empty {
            <p class="vide">Rien de nouveau. Vous serez prévenu ici à chaque étape de vos signalements.</p>
          }
        }
        <a cdkMenuItem class="voir-tout" [routerLink]="lienPage()">Voir toutes les notifications</a>
      </div>
    </ng-template>
  `,
  styles: `
    :host { display: inline-flex; }
    .cloche {
      position: relative; display: inline-grid; place-items: center; width: 44px; height: 44px;
      border: 1px solid var(--trait-fort); border-radius: var(--r-rond); background: var(--surface); color: var(--encre);
      transition: border-color var(--d-court) var(--ease), box-shadow var(--d-court) var(--ease);
      &:hover { border-color: var(--encre-3); }
      &[aria-expanded='true'] { border-color: var(--encre); box-shadow: 0 0 0 3px rgb(15 42 61 / 0.1); }
      &.sombre { background: transparent; color: #fff; border-color: rgb(255 255 255 / 0.22);
        &:hover, &[aria-expanded='true'] { border-color: #fff; box-shadow: none; } }
    }
    .nombre {
      position: absolute; top: -4px; right: -4px; min-width: 20px; height: 20px; padding: 0 5px;
      display: grid; place-items: center; border-radius: var(--r-rond); border: 2px solid var(--papier);
      background: var(--laterite); color: #fff; font-size: 0.7rem; font-weight: 800; line-height: 1;
    }
    .panneau {
      width: min(380px, calc(100vw - 24px)); max-height: min(520px, 75vh); overflow-y: auto; margin-top: 8px;
      padding: 0.4rem; border: 1px solid var(--trait); border-radius: var(--r-m); background: var(--surface);
      box-shadow: var(--ombre-3); color: var(--texte);
    }
    .tete { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem;
      padding: 0.55rem 0.6rem 0.6rem; border-bottom: 1px solid var(--trait); margin-bottom: 0.25rem; }
    .a-lire { color: var(--texte-2); font-size: var(--t-sm); font-weight: 600; }
    .ligne {
      display: flex; gap: 0.7rem; padding: 0.6rem; border-radius: var(--r-s); color: var(--texte); text-decoration: none;
      &:hover, &:focus { outline: none; background: var(--surface-2); }
      &.non-lue { background: var(--signal-pale); .titre { font-weight: 800; } }
      &.non-lue:hover, &.non-lue:focus { background: #ffecb0; }
    }
    .pictogramme { flex-shrink: 0; display: grid; place-items: center; width: 32px; height: 32px; border-radius: 50%;
      background: var(--gris-pale); color: var(--encre);
      &[data-type='statut'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
      &[data-type='rejet'], &[data-type='suppression'], &[data-type='retard'] { background: var(--laterite-pale); color: var(--laterite-texte); }
      &[data-type='nouveau'], &[data-type='transfert'] { background: var(--lagune-pale); color: var(--lagune-texte); }
      &[data-type='points'] { background: var(--signal-pale); color: var(--ambre-texte); }
      &[data-type='paiement'], &[data-type='remerciement'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
      &[data-type='reponse'], &[data-type='mission'] { background: var(--lagune-pale); color: var(--lagune-texte); }
      &[data-type='certification'] { background: var(--mangrove-pale); color: var(--mangrove-texte); } }
    .texte { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; }
    .titre { font-weight: 650; line-height: 1.3; }
    .message { color: var(--texte-2); font-size: var(--t-sm); line-height: 1.35;
      display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; white-space: pre-line; }
    .date { color: var(--texte-3); font-size: var(--t-xs); }
    .vide { padding: 1rem 0.75rem; color: var(--texte-2); font-size: var(--t-sm); }
    .voir-tout { display: block; margin-top: 0.25rem; padding: 0.7rem; border-top: 1px solid var(--trait);
      text-align: center; font-weight: 700; color: var(--encre); text-decoration: none; border-radius: 0 0 var(--r-s) var(--r-s);
      &:hover, &:focus { outline: none; background: var(--surface-2); } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Cloche {
  /** Version claire sur fond sombre (barre latérale de gestion) */
  readonly sombre = input(false);
  /** Page de la liste complète : /notifications ou /gestion/notifications */
  readonly lienPage = input('/notifications');

  protected readonly session = inject(Session);
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  protected readonly icones = ICONES_NOTIFICATION;
  protected readonly liste = signal<NotificationSite[]>([]);
  protected readonly chargement = signal(false);
  protected readonly libelle = computed(() => {
    const n = this.session.nonLues();
    return n ? `Notifications, ${n} non lue${n > 1 ? 's' : ''}` : 'Notifications';
  });

  constructor() {
    const minuteur = setInterval(() => {
      if (document.visibilityState === 'visible' && this.session.connecte()) this.actualiserCompteur();
    }, INTERVALLE_MS);
    inject(DestroyRef).onDestroy(() => clearInterval(minuteur));
  }

  private async actualiserCompteur() {
    try {
      const r = await firstValueFrom(this.api.notifications(1, true));
      this.session.definirNonLues(r.non_lues);
    } catch {
      // réseau coupé : on réessaiera à la prochaine minute
    }
  }

  protected async ouvrir() {
    this.chargement.set(this.liste().length === 0);
    try {
      const r = await firstValueFrom(this.api.notifications(1));
      this.liste.set(r.resultats.slice(0, 6));
      this.session.definirNonLues(r.non_lues);
    } catch {
      this.liste.set([]);
    } finally {
      this.chargement.set(false);
    }
  }

  protected async lire(n: NotificationSite) {
    if (n.lue) return;
    this.liste.update((l) => l.map((x) => (x.id === n.id ? { ...x, lue: true } : x)));
    try {
      const r = await firstValueFrom(this.api.notificationOuverte(n.id));
      this.session.definirNonLues(r.non_lues);
    } catch {
      // sans gravité : elle restera non lue
    }
  }
}
