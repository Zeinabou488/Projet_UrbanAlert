// ==========================================
// ACTIONS GROUPÉES SUR LES DOSSIERS COCHÉS (lot 6 bis)
// Barre collée en bas de l'écran dès qu'un dossier est coché.
// - Agent : Je m'en occupe, accepter / refuser ce qu'on lui propose,
//   rendre ses dossiers.
// - Administrateur du service : confier à un agent (l'agent accepte ou
//   refuse), remettre dans la file.
// - Tout le monde : feuille de tournée, export CSV.
// Le serveur vérifie chaque dossier : ceux qui échouent restent cochés.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ActionGroupee, AgentCharge, ErreurApi, Filtres, SignalementGestion } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { Dialogue } from '../../partage/elements';
import { Icone } from '../../partage/icone';

/** Lot 7 : « Aminata Bah · 3 dossiers dont 1 en retard, 1 proposé · le moins chargé » */
export function libelleAgent(a: AgentCharge): string {
  const parties = [`${a.dossiers_ouverts} dossier${a.dossiers_ouverts > 1 ? 's' : ''}`];
  if (a.en_retard) parties[0] += ` dont ${a.en_retard} en retard`;
  if (a.proposes) parties.push(`${a.proposes} proposé${a.proposes > 1 ? 's' : ''}`);
  const lieu = a.region ? ` (${a.region})` : '';
  return `${a.nom}${lieu} · ${parties.join(', ')}${a.moins_charge ? (a.meme_region ? ' · sur place, le moins chargé' : ' · le moins chargé') : ''}`;
}

const OUVERTS = ['en_attente', 'en_cours'];

@Component({
  selector: 'ua-barre-selection',
  imports: [FormsModule, Dialogue, Icone],
  template: `
    <div class="barre" role="region" aria-label="Actions sur les dossiers cochés">
      <p class="compte">
        <span><strong>{{ dossiers().length }}</strong> coché{{ dossiers().length > 1 ? 's' : '' }}</span>
        <button type="button" class="effacer" (click)="effacer.emit()" aria-label="Tout décocher"><ua-icone nom="croix" [taille]="16" /></button>
      </p>
      <div class="actions">
        @if (aPrendre()) {
          <button type="button" class="btn btn-encre btn-sm" [disabled]="envoi()" (click)="lancer('prendre')"><ua-icone nom="prendre" [taille]="16" />Je m’en occupe</button>
        }
        @if (aRepondre()) {
          <button type="button" class="btn btn-encre btn-sm" [disabled]="envoi()" (click)="lancer('accepter')"><ua-icone nom="coche" [taille]="16" />Accepter</button>
          <button type="button" class="btn btn-contour btn-sm" [disabled]="envoi()" (click)="refus.set(true)"><ua-icone nom="refuser" [taille]="16" />Refuser</button>
        }
        @if (aRendre()) {
          <button type="button" class="btn btn-contour btn-sm" [disabled]="envoi()" (click)="lancer('rendre')"><ua-icone nom="liberer" [taille]="16" />Rendre</button>
        }
        @if (agents().length && ouverts().length) {
          <label class="lecteur-seul" for="confier-groupe">Confier les dossiers cochés à un agent</label>
          <select id="confier-groupe" class="controle controle-sm" [disabled]="envoi()" (change)="confier($event)">
            <option value="">Confier à…</option>
            @for (a of agents(); track a.id) { <option [value]="a.id">{{ libelleAgent(a) }}</option> }
          </select>
        }
        @if (aRemettre()) {
          <button type="button" class="btn btn-contour btn-sm" [disabled]="envoi()" (click)="lancer('remettre')"><ua-icone nom="liberer" [taille]="16" />Remettre dans la file</button>
        }
        <span class="separateur" aria-hidden="true"></span>
        <button type="button" class="btn btn-fantome btn-sm" (click)="tournee()" [disabled]="dossiers().length > 40"
          [title]="dossiers().length > 40 ? '40 arrêts au maximum' : 'Ordre de passage, carte et feuille à imprimer'">
          <ua-icone nom="tournee" [taille]="16" />Feuille de tournée
        </button>
        <a class="btn btn-fantome btn-sm" [href]="lienExport()" download><ua-icone nom="tableur" [taille]="16" />Export CSV</a>
      </div>
      @if (envoi()) { <span class="rouage" aria-label="Envoi en cours"></span> }
    </div>

    <ua-dialogue titre="Refuser ces dossiers ?" [ouvert]="refus()" (ouvertChange)="!$event && refus.set(false)">
      <form class="formulaire" (ngSubmit)="lancer('refuser')" novalidate>
        <p class="texte-2">L'administrateur du service reçoit une notification et décide à qui confier ces dossiers.</p>
        <div class="champ">
          <label class="etiquette" for="motif-groupe">Pourquoi ? <span class="facultatif">(facultatif)</span></label>
          <textarea id="motif-groupe" class="controle" rows="2" maxlength="300" name="motif" [(ngModel)]="motif"
            placeholder="Ex. : je suis en congé à partir de demain."></textarea>
        </div>
        <div class="boutons">
          <button type="button" class="btn btn-fantome" (click)="refus.set(false)">Annuler</button>
          <button type="submit" class="btn btn-danger" [disabled]="envoi()">Refuser</button>
        </div>
      </form>
    </ua-dialogue>
  `,
  styles: `
    :host { position: sticky; bottom: 1rem; z-index: 20; display: block; margin-top: 1rem; }
    .barre { display: flex; align-items: center; flex-wrap: wrap; gap: 0.6rem 1rem; padding: 0.65rem 0.9rem; border-radius: var(--r-l);
      background: var(--encre); color: #fff; box-shadow: var(--ombre-3); animation: entree-fondu var(--d-court) var(--ease); }
    .compte { display: flex; align-items: center; gap: 0.35rem; margin: 0; white-space: nowrap; }
    .effacer { display: grid; place-items: center; width: 28px; height: 28px; border: 0; border-radius: 50%; background: rgb(255 255 255 / 0.12); color: #fff; }
    .effacer:hover { background: rgb(255 255 255 / 0.25); }
    .actions { display: flex; align-items: center; flex-wrap: wrap; gap: 0.4rem; flex: 1; }
    .actions .btn-contour, .actions .btn-fantome { --btn-texte: #fff; color: #fff; border-color: rgb(255 255 255 / 0.4); }
    .actions .btn-fantome:hover, .actions .btn-contour:hover { background: rgb(255 255 255 / 0.12); }
    .actions .btn-encre { background: var(--signal); color: var(--encre); }
    .actions select { width: auto; min-width: 10rem; }
    .separateur { flex: 1; }
    @media (max-width: 560px) {
      :host { bottom: 0.5rem; }
      .barre { flex-direction: column; align-items: stretch; gap: 0.5rem; padding: 0.6rem; }
      .compte { justify-content: space-between; }
      .separateur { display: none; }
      .actions .btn { flex: 1 1 auto; justify-content: center; }
      .actions select { flex: 1 1 100%; }
    }
    .formulaire { display: flex; flex-direction: column; gap: 1rem; }
    .boutons { display: flex; justify-content: flex-end; gap: 0.5rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BarreSelection {
  readonly dossiers = input.required<SignalementGestion[]>();
  /** Agents à qui confier (administrateur du service) */
  readonly agents = input<AgentCharge[]>([]);
  protected readonly libelleAgent = libelleAgent;
  readonly filtres = input<Filtres>({});
  readonly effacer = output<void>();
  /** Les dossiers réussis, à décocher ; la file se recharge */
  readonly fait = output<number[]>();

  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);
  private readonly session = inject(Session);

  protected readonly envoi = signal(false);
  protected readonly refus = signal(false);
  protected readonly motif = signal('');

  private readonly moi = computed(() => this.session.utilisateur()?.id);
  protected readonly ouverts = computed(() => this.dossiers().filter((s) => OUVERTS.includes(s.statut.code)));
  protected readonly aPrendre = computed(() => this.dossiers().some((s) => s.peut_prendre));
  protected readonly aRepondre = computed(() => this.dossiers().some((s) => s.pour_moi));
  protected readonly aRendre = computed(() =>
    this.session.agent() && this.ouverts().some((s) => s.prise_en_charge?.id === this.moi()),
  );
  protected readonly aRemettre = computed(() =>
    this.session.responsable() && this.ouverts().some((s) => s.prise_en_charge || s.proposition || s.refus),
  );
  protected readonly lienExport = computed(() => this.api.urlExport(this.filtres(), this.dossiers().map((s) => s.id)));

  protected confier(evenement: Event) {
    const select = evenement.target as HTMLSelectElement;
    const membre = Number(select.value);
    select.value = '';
    if (membre) void this.lancer('proposer', membre);
  }

  protected tournee() {
    void this.router.navigate(['/gestion/tournee'], { queryParams: { ids: this.dossiers().map((s) => s.id).join(',') } });
  }

  protected async lancer(action: ActionGroupee, membre?: number) {
    if (this.envoi()) return;
    this.envoi.set(true);
    try {
      const extra = action === 'proposer' ? { membre } : action === 'refuser' ? { motif: this.motif().trim() } : {};
      const r = await firstValueFrom(this.api.actionGroupee(action, this.dossiers().map((s) => s.id), extra));
      if (r.reussis.length) this.notifications.succes(r.message);
      if (r.echecs.length) {
        const n = r.echecs.length;
        this.notifications.erreur(`${n} dossier${n > 1 ? 's' : ''} non traité${n > 1 ? 's' : ''} (restent cochés) : ${r.echecs[0].erreur}`);
      }
      this.refus.set(false);
      this.motif.set('');
      this.fait.emit(r.reussis);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
