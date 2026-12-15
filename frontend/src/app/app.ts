import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { NavigationCancel, NavigationEnd, NavigationError, NavigationStart, Router, RouterOutlet } from '@angular/router';

import { HoteNotifications } from './partage/elements';

@Component({
  selector: 'ua-root',
  imports: [RouterOutlet, HoteNotifications],
  template: `
    <a class="lien-evitement" href="#contenu">Aller au contenu</a>
    @if (navigation()) { <div class="progression" role="progressbar" aria-label="Chargement de la page"></div> }
    <router-outlet />
    <ua-notifications />
  `,
  styles: `
    .progression { position: fixed; z-index: 3000; top: 0; left: 0; height: 3px; width: 100%; transform-origin: left;
      background: var(--signal); animation: progression 1.6s var(--ease) forwards; }
    @keyframes progression { from { transform: scaleX(0); } 60% { transform: scaleX(0.7); } to { transform: scaleX(0.92); } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class App {
  protected readonly navigation = signal(false);

  constructor() {
    let minuteur: ReturnType<typeof setTimeout> | undefined;
    inject(Router).events.subscribe((e) => {
      if (e instanceof NavigationStart) {
        // Barre affichée seulement si la page met du temps à arriver
        minuteur = setTimeout(() => this.navigation.set(true), 120);
      } else if (e instanceof NavigationEnd || e instanceof NavigationCancel || e instanceof NavigationError) {
        clearTimeout(minuteur);
        this.navigation.set(false);
      }
    });
  }
}
