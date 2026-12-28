// ==========================================
// NOTIFICATIONS : tout ce qui est arrivé à vos signalements
// (ou, pour un agent, à ceux de son service). Une notification devient
// lue quand on l'ouvre : pas de « tout marquer comme lu ».
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { NotificationSite, Pagination } from '../../core/modeles';
import { Session } from '../../core/session';
import { ICONES_NOTIFICATION } from '../../partage/cloche';
import { EtatVide, MessageErreur, PaginationComposant, SqueletteListe } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { DateLonguePipe, TempsRelatifPipe, NomServicePipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-notifications',
  imports: [NgTemplateOutlet, NomServicePipe, RouterLink, EtatVide, MessageErreur, PaginationComposant, SqueletteListe, Icone, TempsRelatifPipe, DateLonguePipe],
  template: `
    <ng-template #enTete>
        <div>
          <h1>Notifications</h1>
          <p class="texte-2">
            @if (session.membreService()) {
              Nouveaux signalements, retards et transferts pour le {{ session.service() | service }}.
            } @else {
              Chaque étape de vos signalements : prise en charge, résolution, rejet, commentaires.
            }
            Une notification est marquée comme lue quand vous l'ouvrez.
          </p>
        </div>
        @if (session.nonLues() > 0) {
          <span class="a-lire">{{ session.nonLues() }} à lire</span>
        }
    </ng-template>
    <!-- Lot 10 : bandeau nuit sur le site public, en-tête simple dans l'espace de gestion -->
    @if (!dansGestion) {
      <header class="entete-page bandeau-nuit">
        <div class="conteneur etroit tete"><ng-container [ngTemplateOutlet]="enTete" /></div>
      </header>
    }
    <div class="page" [class.conteneur]="!dansGestion">
      @if (dansGestion) {
        <header class="tete"><ng-container [ngTemplateOutlet]="enTete" /></header>
      }

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger(page())" />
      } @else if (liste(); as l) {
        @if (!l.length) {
          <ua-etat-vide icone="cloche" titre="Aucune notification" texte="Vous serez prévenu ici, et par email si vous l'acceptez, à chaque étape." />
        } @else {
          <ol class="liste">
            @for (n of l; track n.id) {
              <li [class.non-lue]="!n.lue">
                <span class="pictogramme" [attr.data-type]="n.type"><ua-icone [nom]="icones[n.type]" [taille]="18" /></span>
                <div class="texte">
                  @if (n.lien) {
                    <a [routerLink]="n.lien" (click)="lire(n)">{{ n.titre }}</a>
                  } @else {
                    <!-- Sans page liée : l'ouvrir ici suffit à la marquer lue -->
                    <button type="button" class="ouvrir" (click)="lire(n)">{{ n.titre }}</button>
                  }
                  @if (n.message) { <p>{{ n.message }}</p> }
                  <time [attr.datetime]="n.date" [title]="n.date | dateLongue: true">{{ n.date | relatif }}</time>
                </div>
              </li>
            }
          </ol>
          @if (pagination(); as p) {
            <ua-pagination [page]="p.page" [pages]="p.pages" (changer)="charger($event)" />
          }
        }
      } @else {
        <ua-squelette-liste [nombre]="5" />
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 1rem; max-width: 820px; }
    .page:not(.conteneur) { padding-top: 0; }
    .tete { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
    header.tete { margin-bottom: 1.5rem; }
    header.tete h1 { font-size: var(--t-2xl); }
    .etroit { max-width: 820px; }
    .a-lire { color: var(--encre); }
    .tete p { margin-top: 0.35rem; max-width: 60ch; }
    .a-lire { padding: 0.35rem 0.75rem; border-radius: var(--r-rond); background: var(--signal-pale); font-weight: 700; font-size: var(--t-sm); }
    .liste { list-style: none; margin: 0 0 1.5rem; padding: 0; border: 1px solid var(--trait); border-radius: var(--r-m); background: var(--surface); overflow: hidden; }
    li { display: flex; align-items: flex-start; gap: 0.85rem; padding: 0.95rem 1rem; border-top: 1px solid var(--trait); }
    li:first-child { border-top: 0; }
    li.non-lue { background: var(--signal-pale); }
    li.non-lue a, li.non-lue .ouvrir { font-weight: 800; }
    .pictogramme { flex-shrink: 0; display: grid; place-items: center; width: 36px; height: 36px; border-radius: 50%; background: var(--gris-pale); color: var(--encre); }
    .pictogramme[data-type='statut'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .pictogramme[data-type='rejet'], .pictogramme[data-type='suppression'], .pictogramme[data-type='retard'] { background: var(--laterite-pale); color: var(--laterite-texte); }
    .pictogramme[data-type='nouveau'], .pictogramme[data-type='transfert'] { background: var(--lagune-pale); color: var(--lagune-texte); }
    .pictogramme[data-type='points'] { background: var(--signal-pale); color: var(--ambre-texte); }
    .pictogramme[data-type='remerciement'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .pictogramme[data-type='reponse'], .pictogramme[data-type='mission'] { background: var(--lagune-pale); color: var(--lagune-texte); }
    .pictogramme[data-type='certification'], .pictogramme[data-type='paiement'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .texte { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 0.2rem; }
    .texte a { color: var(--encre); font-weight: 650; text-decoration: none; }
    .texte a:hover { text-decoration: underline; }
    .ouvrir { padding: 0; border: 0; background: none; text-align: left; font: inherit; color: var(--encre); font-weight: 650; cursor: pointer; }
    .ouvrir:hover { text-decoration: underline; }
    .texte p { color: var(--texte-2); white-space: pre-line; }
    time { color: var(--texte-3); font-size: var(--t-xs); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageNotifications {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  protected readonly icones = ICONES_NOTIFICATION;
  protected readonly dansGestion = inject(Router).url.startsWith('/gestion');
  protected readonly liste = signal<NotificationSite[] | null>(null);
  protected readonly pagination = signal<Pagination | null>(null);
  protected readonly page = signal(1);
  protected readonly erreur = signal('');

  constructor() {
    this.charger(1);
  }

  protected async charger(page: number) {
    this.erreur.set('');
    this.page.set(page);
    try {
      const r = await firstValueFrom(this.api.notifications(page));
      this.liste.set(r.resultats);
      this.pagination.set(r.pagination.pages > 1 ? r.pagination : null);
      this.session.definirNonLues(r.non_lues);
    } catch (e) {
      this.erreur.set((e as { erreur: string }).erreur);
    }
  }

  protected async lire(n: NotificationSite) {
    if (n.lue) return;
    this.liste.update((l) => l?.map((x) => (x.id === n.id ? { ...x, lue: true } : x)) ?? l);
    const r = await firstValueFrom(this.api.notificationOuverte(n.id));
    this.session.definirNonLues(r.non_lues);
  }
}
