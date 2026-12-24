// ==========================================
// COQUE DU SITE PUBLIC : en-tête, menu mobile, pied de page
// Lot 10 : en-tête flottant de la maquette nationale. Il reste sombre et
// vitré tant qu'un bandeau nuit (classe « bandeau-nuit ») est sous lui,
// puis devient clair ; il se resserre dès qu'on fait défiler la page.
// ==========================================

import { CdkMenu, CdkMenuItem, CdkMenuTrigger } from '@angular/cdk/menu';
import { afterNextRender, ChangeDetectionStrategy, Component, DestroyRef, ElementRef, inject, signal, viewChild } from '@angular/core';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

import { Notifications } from '../core/notifications';
import { Session } from '../core/session';
import { Pastille, quandVisible } from '../partage/animations';
import { Cloche } from '../partage/cloche';
import { Icone } from '../partage/icone';
import { Logo } from '../partage/logo';
import { Avatar } from '../partage/outils';
import { RechercheRapide } from '../partage/recherche-rapide';

/** Hauteur sous laquelle l'en-tête passe au clair (bas de la pastille, à 20 px du haut). */
const BAS_ENTETE = 80;

@Component({
  selector: 'ua-coque-publique',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, CdkMenu, CdkMenuItem, CdkMenuTrigger, Icone, Logo, Avatar, Pastille, Cloche, RechercheRapide],
  templateUrl: './coque-publique.html',
  styleUrl: './coque-publique.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(window:scroll)': 'surDefilement()', '(window:resize)': 'surDefilement()' },
})
export class CoquePublique {
  protected readonly session = inject(Session);
  private readonly notifications = inject(Notifications);
  private readonly router = inject(Router);
  protected readonly menuOuvert = signal(false);
  protected readonly defile = signal(false);
  /** En-tête clair (rien de sombre dessous) */
  protected readonly clair = signal(true);
  /** Accueil : le héros passe sous l'en-tête, sans marge en haut */
  protected readonly sansMarge = signal(false);
  protected readonly annee = new Date().getFullYear();

  /** Bandeau nuit de la page affichée (null : aucun) */
  private bandeau: HTMLElement | null = null;
  private readonly drapeauFin = viewChild.required<ElementRef<HTMLElement>>('drapeauFin');

  constructor() {
    const abonnement = this.router.events.pipe(filter((e) => e instanceof NavigationEnd)).subscribe(() => {
      this.menuOuvert.set(false);
      this.sansMarge.set(this.estAccueil());
    });
    this.sansMarge.set(this.estAccueil());

    // Le bandeau peut apparaître après le chargement des données de la page
    let image = 0;
    let arretDrapeau: (() => void) | undefined;
    const observateur = new MutationObserver(() => {
      cancelAnimationFrame(image);
      image = requestAnimationFrame(() => this.reperer());
    });
    afterNextRender(() => {
      const main = document.getElementById('contenu');
      if (main) observateur.observe(main, { childList: true, subtree: true });
      this.reperer();
      // La bande du drapeau se trace quand on arrive tout en bas
      const drapeau = this.drapeauFin().nativeElement;
      arretDrapeau = quandVisible(drapeau, () => drapeau.classList.add('visible'), '0px');
    });
    inject(DestroyRef).onDestroy(() => {
      abonnement.unsubscribe();
      observateur.disconnect();
      cancelAnimationFrame(image);
      arretDrapeau?.();
    });
  }

  private estAccueil(): boolean {
    return this.router.url.split(/[?#]/)[0] === '/';
  }

  private reperer() {
    if (!this.bandeau?.isConnected) {
      this.bandeau = document.querySelector<HTMLElement>('#contenu .bandeau-nuit');
    }
    this.surDefilement();
  }

  protected surDefilement() {
    this.defile.set(window.scrollY > 20);
    const b = this.bandeau;
    this.clair.set(!b || !b.isConnected || b.getBoundingClientRect().bottom < BAS_ENTETE);
  }

  protected async deconnexion() {
    this.menuOuvert.set(false);
    await this.session.deconnexion();
    this.notifications.info('Vous êtes déconnecté. À bientôt !');
  }
}
