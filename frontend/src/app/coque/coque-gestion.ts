// ==========================================
// COQUE DE L'ESPACE DE GESTION (agents des services, administrateur général)
// Barre latérale nuit (lot 10), repliée en tiroir sur mobile.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, inject, signal } from '@angular/core';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

import { Notifications } from '../core/notifications';
import { Session } from '../core/session';
import { Pastille } from '../partage/animations';
import { Cloche } from '../partage/cloche';
import { Icone, iconeCategorie } from '../partage/icone';
import { Logo } from '../partage/logo';
import { Avatar } from '../partage/outils';

@Component({
  selector: 'ua-coque-gestion',
  imports: [RouterOutlet, RouterLink, RouterLinkActive, Icone, Logo, Avatar, Pastille, Cloche],
  template: `
    <div class="cadre" [class.tiroir-ouvert]="tiroir()">
      <aside class="laterale" id="navigation-gestion" aria-label="Espace de gestion">
        <a routerLink="/gestion" class="marque"><ua-logo class="inverse" /></a>
        @if (session.service(); as service) {
          <div class="service" [style.--c]="service.couleur">
            <span class="pictogramme"><ua-icone [nom]="iconeCat(service.icone)" [taille]="18" /></span>
            <span><small>Service</small>{{ service.service || service.nom }}</span>
          </div>
        } @else {
          <span class="espace">Administration générale</span>
        }

        <nav class="liens pastille-sombre" uaPastille="repos">
          <a routerLink="/gestion" [routerLinkActiveOptions]="{ exact: true }" routerLinkActive="actif"><ua-icone nom="tableau" />Tableau de bord</a>
          <a routerLink="/gestion/signalements" routerLinkActive="actif"><ua-icone nom="liste" />Signalements</a>
          <a routerLink="/gestion/carte" routerLinkActive="actif"><ua-icone nom="carte" />Carte</a>
          @if (session.responsable()) {
            <a routerLink="/gestion/missions" routerLinkActive="actif"><ua-icone nom="cible" />Missions</a>
            <a routerLink="/gestion/travaux" routerLinkActive="actif"><ua-icone nom="chantier" />Travaux annoncés</a>
          }
          <a routerLink="/gestion/notifications" routerLinkActive="actif"><ua-icone nom="cloche" />Notifications
            @if (session.nonLues()) { <span class="nb">{{ session.nonLues() }}</span> }</a>
          <!-- Lot 6, Q18 : réservé à l'administrateur du service (et à l'administration) -->
          @if (session.responsable()) {
            <a routerLink="/gestion/equipe" routerLinkActive="actif"><ua-icone nom="utilisateurs" />{{ session.adminService() ? 'Mon équipe' : 'Équipes' }}</a>
            <a routerLink="/gestion/reponses-types" routerLinkActive="actif"><ua-icone nom="texte-type" />Réponses types</a>
            <a routerLink="/gestion/statistiques" routerLinkActive="actif"><ua-icone nom="graphique" />Statistiques</a>
            <a routerLink="/gestion/delais" routerLinkActive="actif"><ua-icone nom="echeance" />Délais</a>
            <a routerLink="/gestion/rapports" routerLinkActive="actif"><ua-icone nom="document" />Rapports PDF</a>
            <a routerLink="/gestion/journal" routerLinkActive="actif"><ua-icone nom="activite" />Journal</a>
          }
          @if (session.administrateur()) {
            <a routerLink="/gestion/services" routerLinkActive="actif"><ua-icone nom="institution" />Services</a>
            <a routerLink="/gestion/reglages" routerLinkActive="actif"><ua-icone nom="medaille" />Réglages des points</a>
            <a routerLink="/gestion/utilisateurs" routerLinkActive="actif"><ua-icone nom="utilisateurs" />Comptes</a>
            <a routerLink="/gestion/paiements" routerLinkActive="actif"><ua-icone nom="billet" />Paiements</a>
            <a routerLink="/gestion/certifications" routerLinkActive="actif"><ua-icone nom="bouclier-ok" />Certifications</a>
          }
        </nav>

        <div class="bas">
          <a routerLink="/" class="retour"><ua-icone nom="fleche-gauche" [taille]="18" />Retour au site</a>
          @if (session.utilisateur(); as u) {
            <div class="moi">
              <ua-avatar [photo]="u.photo" [initiales]="u.initiales" [taille]="36" />
              <div class="identite">
                <strong>{{ u.prenom ? u.prenom + ' ' + u.nom : u.username }}</strong>
                <span>{{ u.est_administrateur ? 'Administrateur général' : u.role }}</span>
              </div>
              <button type="button" class="sortir" (click)="deconnexion()" aria-label="Se déconnecter" title="Se déconnecter">
                <ua-icone nom="deconnexion" [taille]="18" />
              </button>
            </div>
          }
        </div>
        <div class="drapeau" aria-hidden="true"><i></i><i></i><i></i></div>
      </aside>

      @if (tiroir()) {
        <div class="voile" (click)="tiroir.set(false)" animate.enter="entree-fondu" animate.leave="sortie-fondu"></div>
      }

      <div class="principal">
        <header class="barre-mobile">
          <button type="button" class="btn btn-fantome btn-icone" (click)="tiroir.set(true)" aria-controls="navigation-gestion"
            [attr.aria-expanded]="tiroir()" aria-label="Ouvrir la navigation">
            <ua-icone nom="menu" [taille]="24" />
          </button>
          <a routerLink="/gestion" class="marque-mobile"><ua-logo /></a>
          <ua-cloche lienPage="/gestion/notifications" class="cloche-mobile" />
        </header>
        <main id="contenu" tabindex="-1">
          <router-outlet />
        </main>
      </div>
    </div>
  `,
  styleUrl: './coque-gestion.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(document:keydown.escape)': 'tiroir.set(false)' },
})
export class CoqueGestion {
  protected readonly session = inject(Session);
  private readonly notifications = inject(Notifications);
  protected readonly tiroir = signal(false);
  protected readonly iconeCat = iconeCategorie;

  constructor() {
    const abonnement = inject(Router)
      .events.pipe(filter((e) => e instanceof NavigationEnd))
      .subscribe(() => this.tiroir.set(false));
    inject(DestroyRef).onDestroy(() => abonnement.unsubscribe());
  }

  protected async deconnexion() {
    await this.session.deconnexion();
    this.notifications.info('Vous êtes déconnecté. À bientôt !');
  }
}
