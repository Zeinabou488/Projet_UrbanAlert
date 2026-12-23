// ==========================================
// COQUE DU SITE PUBLIC : en-tête, menu mobile, pied de page
// ==========================================

import { CdkMenu, CdkMenuItem, CdkMenuTrigger } from '@angular/cdk/menu';
import { ChangeDetectionStrategy, Component, DestroyRef, inject, signal } from '@angular/core';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

import { Notifications } from '../core/notifications';
import { Session } from '../core/session';
import { Pastille } from '../partage/animations';
import { Cloche } from '../partage/cloche';
import { Icone } from '../partage/icone';
import { Logo } from '../partage/logo';
import { Avatar } from '../partage/outils';
import { RechercheRapide } from '../partage/recherche-rapide';

@Component({
  selector: 'ua-coque-publique',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, CdkMenu, CdkMenuItem, CdkMenuTrigger, Icone, Logo, Avatar, Pastille, Cloche, RechercheRapide],
  templateUrl: './coque-publique.html',
  styleUrl: './coque-publique.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(window:scroll)': 'surDefilement()' },
})
export class CoquePublique {
  protected readonly session = inject(Session);
  private readonly notifications = inject(Notifications);
  protected readonly menuOuvert = signal(false);
  protected readonly defile = signal(false);
  protected readonly annee = new Date().getFullYear();

  constructor() {
    const abonnement = inject(Router)
      .events.pipe(filter((e) => e instanceof NavigationEnd))
      .subscribe(() => this.menuOuvert.set(false));
    inject(DestroyRef).onDestroy(() => abonnement.unsubscribe());
  }

  protected surDefilement() {
    this.defile.set(window.scrollY > 8);
  }

  protected async deconnexion() {
    this.menuOuvert.set(false);
    await this.session.deconnexion();
    this.notifications.info('Vous êtes déconnecté. À bientôt !');
  }
}
