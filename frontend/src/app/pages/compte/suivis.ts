// ==========================================
// SIGNALEMENTS SUIVIS (lot 7), rubrique de « Mon profil ».
// Ceux suivis avec le bouton « Suivre » ; ses propres signalements et ceux
// confirmés (« Moi aussi ») sont suivis d'office et ne sont pas listés ici.
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, Pagination, ResumeSignalement } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { MessageErreur, PaginationComposant } from '../../partage/elements';
import { FicheSignalement } from '../../partage/fiche-signalement';
import { Icone } from '../../partage/icone';

@Component({
  selector: 'ua-signalements-suivis',
  imports: [RouterLink, Icone, MessageErreur, PaginationComposant, FicheSignalement],
  template: `
    <p class="texte-2 intro">
      Une notification vous arrive à chaque étape de ces signalements (prise en charge, résolution, réponse du service).
      Vos propres signalements et ceux que vous avez confirmés sont suivis d'office.
    </p>
    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger(page())" />
    } @else if (liste(); as l) {
      @if (l.length) {
        <ul class="suivis" [class.estompee]="chargement()">
          @for (s of l; track s.id) {
            <li>
              <ua-fiche-signalement [signalement]="s" />
              <button type="button" class="btn btn-fantome btn-sm" (click)="arreter(s)" [disabled]="envoi()">
                <ua-icone nom="cloche-barree" [taille]="16" />Ne plus suivre
              </button>
            </li>
          }
        </ul>
        <ua-pagination [page]="pagination()?.page ?? 1" [pages]="pagination()?.pages ?? 1" (changer)="charger($event)" />
      } @else {
        <p class="vide">Vous ne suivez aucun autre signalement.
          Sur la page d'un signalement, « Suivre ce signalement » vous tient au courant sans le confirmer.</p>
        <a routerLink="/signalements" class="btn btn-contour btn-sm"><ua-icone nom="liste" [taille]="16" />Parcourir les signalements</a>
      }
    } @else {
      <div class="squelette" style="height: 140px; border-radius: var(--r-m)"></div>
    }
  `,
  styles: `
    .intro { max-width: 62ch; margin-bottom: 1.1rem; }
    .suivis { display: flex; flex-direction: column; gap: 0.9rem; margin: 0 0 1rem; padding: 0; list-style: none; }
    .suivis li { display: flex; flex-direction: column; align-items: flex-end; gap: 0.3rem; }
    .suivis li ua-fiche-signalement { align-self: stretch; }
    .estompee { opacity: 0.6; }
    .vide { margin-bottom: 0.9rem; color: var(--texte-2); max-width: 62ch; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class SignalementsSuivis {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);

  protected readonly liste = signal<ResumeSignalement[] | null>(null);
  protected readonly pagination = signal<Pagination | null>(null);
  protected readonly page = signal(1);
  protected readonly erreur = signal('');
  protected readonly chargement = signal(false);
  protected readonly envoi = signal(false);

  constructor() {
    this.charger(1);
  }

  protected async charger(page: number) {
    this.page.set(page);
    this.erreur.set('');
    this.chargement.set(true);
    try {
      const r = await firstValueFrom(this.api.mesSuivis(page));
      this.liste.set(r.resultats);
      this.pagination.set(r.pagination);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    } finally {
      this.chargement.set(false);
    }
  }

  protected async arreter(s: ResumeSignalement) {
    this.envoi.set(true);
    try {
      await firstValueFrom(this.api.suivre(s.id, false));
      this.liste.update((l) => l?.filter((x) => x.id !== s.id) ?? l);
      this.notifications.info(`Vous ne suivez plus « ${s.titre} ».`);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
