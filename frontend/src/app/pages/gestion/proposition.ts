// ==========================================
// PROPOSITION D'UN DOSSIER À UN AGENT (lot 6 bis)
// L'administrateur du service ne prend pas de dossier lui-même : il le
// propose à un agent.
// - L'agent concerné voit « Accepter » / « Refuser » (motif facultatif).
// - Les autres voient « Proposé à X, qui doit encore répondre ».
// - Après un refus sur un dossier libre, l'encart « Refusé par X » reste
//   jusqu'à ce que l'administrateur le propose à un autre agent ou le
//   remette dans la file.
// ==========================================

import { ChangeDetectionStrategy, Component, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { DetailGestion, ErreurApi } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Icone } from '../../partage/icone';
import { TempsRelatifPipe } from '../../partage/outils';

@Component({
  selector: 'ua-proposition-dossier',
  imports: [FormsModule, Icone, TempsRelatifPipe],
  template: `
    @let s = dossier();
    @if (s.proposition; as prop) {
      <div class="encart" [class.pour-moi]="s.peut_repondre">
        <p>
          <ua-icone nom="envoyer" [taille]="16" />
          <span>
            @if (s.peut_repondre) {
              <strong>{{ prop.par ?? 'L’administrateur du service' }} vous propose ce dossier</strong>
            } @else {
              <strong>Proposé à {{ prop.nom }}</strong>, qui doit encore répondre
            }
            @if (prop.le) { <span class="texte-3 petit"> · {{ prop.le | relatif }}</span> }
          </span>
        </p>
        @if (s.peut_repondre) {
          @if (refusEnCours()) {
            <form class="refus-form" (ngSubmit)="repondre('refuser')" novalidate>
              <label class="etiquette" [for]="'motif-refus-' + s.id">Pourquoi ? <span class="facultatif">(facultatif)</span></label>
              <textarea [id]="'motif-refus-' + s.id" class="controle" rows="2" maxlength="300" name="motif" [(ngModel)]="motif"
                placeholder="Ex. : je suis sur un autre chantier toute la semaine."></textarea>
              <div class="boutons">
                <button type="button" class="btn btn-fantome btn-sm" (click)="refusEnCours.set(false)">Annuler</button>
                <button type="submit" class="btn btn-contour btn-sm danger" [disabled]="envoi()">Refuser le dossier</button>
              </div>
            </form>
          } @else {
            <div class="boutons">
              <button type="button" class="btn btn-encre btn-sm" [disabled]="envoi()" (click)="repondre('accepter')">
                @if (envoi()) { <span class="rouage"></span> } @else { <ua-icone nom="coche" [taille]="16" /> }Accepter
              </button>
              <button type="button" class="btn btn-contour btn-sm" [disabled]="envoi()" (click)="refusEnCours.set(true)">
                <ua-icone nom="refuser" [taille]="16" />Refuser
              </button>
            </div>
          }
        }
      </div>
    }
    @if (s.refus; as r) {
      <div class="encart refus">
        <p>
          <ua-icone nom="refuser" [taille]="16" />
          <span><strong>Refusé par {{ r.nom }}</strong>@if (r.le) { <span class="texte-3 petit"> · {{ r.le | relatif }}</span> }</span>
        </p>
        @if (r.motif) { <p class="motif">« {{ r.motif }} »</p> }
        @if (s.peut_proposer) {
          <p class="texte-3 petit">Proposez-le à un autre agent, ou remettez-le dans la file pour que les agents puissent le prendre.</p>
        }
      </div>
    }
  `,
  styles: `
    :host { display: flex; flex-direction: column; gap: 0.6rem; }
    .encart { display: flex; flex-direction: column; gap: 0.55rem; padding: 0.7rem 0.8rem; border: 1px solid var(--trait);
      border-radius: var(--r-m); background: var(--surface-2); font-size: var(--t-sm); }
    .encart > p { display: flex; align-items: flex-start; gap: 0.45rem; margin: 0; }
    .encart > p ua-icone { flex: none; margin-top: 0.15rem; }
    .pour-moi { border-color: var(--encre); background: var(--signal-pale); }
    .refus { border-color: var(--laterite); border-style: dashed; background: var(--surface); }
    .refus > p:first-child ua-icone { color: var(--laterite-texte); }
    .motif { padding-left: 1.6rem; color: var(--texte-2); font-style: italic; overflow-wrap: anywhere; }
    .boutons { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .refus-form { display: flex; flex-direction: column; gap: 0.4rem; }
    .refus-form .etiquette { margin: 0; }
    .refus-form .boutons { justify-content: flex-end; }
    .danger { color: var(--laterite-texte); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PropositionDossier {
  readonly dossier = input.required<DetailGestion>();
  readonly modifie = output<DetailGestion>();

  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);

  protected readonly refusEnCours = signal(false);
  protected readonly motif = signal('');
  protected readonly envoi = signal(false);

  protected async repondre(decision: 'accepter' | 'refuser') {
    if (this.envoi()) return;
    this.envoi.set(true);
    try {
      const motif = decision === 'refuser' ? this.motif().trim() : '';
      const r = await firstValueFrom(this.api.repondreProposition(this.dossier().id, decision, motif));
      this.refusEnCours.set(false);
      this.motif.set('');
      this.notifications.succes(r.message ?? (decision === 'accepter' ? 'Dossier accepté.' : 'Dossier refusé.'));
      this.modifie.emit(r);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
