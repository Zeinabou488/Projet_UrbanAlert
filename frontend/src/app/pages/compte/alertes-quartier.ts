// ==========================================
// ALERTES DE QUARTIER (lot 7), rubrique de « Mon profil ».
// Jusqu'à 5 quartiers : chaque nouveau signalement public dans l'un d'eux
// arrive dans les notifications (dans le site, pas par email).
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { AlertesQuartier, ErreurApi } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';

@Component({
  selector: 'ua-alertes-quartier',
  imports: [RouterLink, Icone, MessageErreur],
  template: `
    <p class="texte-2 intro">
      Choisissez les quartiers où vous vivez, travaillez ou passez souvent. Chaque nouveau signalement dans l'un d'eux
      arrive dans vos notifications : si vous voyez le même problème, confirmez-le avec « Moi aussi ».
    </p>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      @if (d.alertes.length) {
        <ul class="alertes">
          @for (a of d.alertes; track a.quartier.id) {
            <li>
              <ua-icone nom="cloche-active" [taille]="18" />
              <span class="qui">
                <strong>{{ a.quartier.nom }}</strong>
                <small class="texte-3">{{ a.commune.nom }}</small>
              </span>
              <a class="btn btn-fantome btn-sm" routerLink="/signalements" [queryParams]="{ commune: a.commune.id, quartier: a.quartier.id, statut: 'ouverts' }">
                {{ a.ouverts }} {{ a.ouverts > 1 ? 'ouverts' : 'ouvert' }}
              </a>
              <button type="button" class="btn btn-fantome btn-icone btn-sm" (click)="retirer(a.quartier.id)" [disabled]="envoi()"
                [attr.aria-label]="'Retirer l’alerte pour ' + a.quartier.nom" title="Retirer">
                <ua-icone nom="croix" [taille]="16" />
              </button>
            </li>
          }
        </ul>
      } @else {
        <p class="vide">Aucune alerte pour l'instant.</p>
      }

      @if (d.alertes.length < d.maximum) {
        <form class="ajout" (submit)="$event.preventDefault(); ajouter()">
          <label class="champ">
            <span class="etiquette">Commune</span>
            <select class="controle" [value]="commune() ?? ''" (change)="choisirCommune($any($event.target).value)">
              <option value="">Choisir…</option>
              @for (r of referentiel.communesParRegion(); track r.id) {
                <optgroup [label]="r.nom">
                  @for (c of r.communes; track c.id) { <option [value]="c.id">{{ c.nom }}</option> }
                </optgroup>
              }
            </select>
          </label>
          <label class="champ">
            <span class="etiquette">Quartier</span>
            <select class="controle" [disabled]="!commune()" [value]="quartier() ?? ''" (change)="quartier.set(+$any($event.target).value || null)">
              <option value="">Choisir…</option>
              @for (q of quartiers(); track q.id) {
                <option [value]="q.id" [disabled]="deja(q.id)">{{ q.nom }}{{ deja(q.id) ? ' (déjà suivi)' : '' }}</option>
              }
            </select>
          </label>
          <button type="submit" class="btn btn-encre" [disabled]="!quartier() || envoi()">
            @if (envoi()) { <span class="rouage"></span> } @else { <ua-icone nom="plus" [taille]="17" /> } Ajouter
          </button>
        </form>
        <p class="aide">{{ d.maximum - d.alertes.length }} {{ d.maximum - d.alertes.length > 1 ? 'quartiers' : 'quartier' }} encore possible{{ d.maximum - d.alertes.length > 1 ? 's' : '' }}, sur {{ d.maximum }}.</p>
      } @else {
        <p class="aide">{{ d.maximum }} quartiers au maximum : retirez-en un pour en ajouter un autre.</p>
      }
    } @else {
      <div class="squelette" style="height: 120px; border-radius: var(--r-m)"></div>
    }
  `,
  styles: `
    .intro { max-width: 62ch; margin-bottom: 1.1rem; }
    .alertes { display: flex; flex-direction: column; gap: 0.4rem; margin: 0 0 1.25rem; padding: 0; list-style: none; }
    .alertes li {
      display: flex; align-items: center; gap: 0.7rem; padding: 0.55rem 0.5rem 0.55rem 0.9rem;
      border: 1px solid var(--trait); border-radius: var(--r-m); background: var(--surface);
      > ua-icone { color: var(--signal-fonce); flex-shrink: 0; }
    }
    .qui { display: flex; flex-direction: column; flex: 1; min-width: 0; line-height: 1.25; }
    .vide { margin-bottom: 1rem; color: var(--texte-2); }
    .ajout { display: flex; align-items: flex-end; flex-wrap: wrap; gap: 0.6rem; }
    .ajout .champ { display: flex; flex-direction: column; gap: 0.3rem; flex: 1; min-width: 11rem; }
    .aide { margin-top: 0.6rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AlertesQuartierComposant {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);

  protected readonly d = signal<AlertesQuartier | null>(null);
  protected readonly erreur = signal('');
  protected readonly envoi = signal(false);
  protected readonly commune = signal<number | null>(null);
  protected readonly quartier = signal<number | null>(null);
  protected readonly quartiers = computed(() => this.referentiel.quartiers(this.commune()));
  private readonly suivis = computed(() => new Set(this.d()?.alertes.map((a) => a.quartier.id) ?? []));

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.alertes()));
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  protected deja(id: number): boolean {
    return this.suivis().has(id);
  }

  protected choisirCommune(valeur: string) {
    this.commune.set(+valeur || null);
    this.quartier.set(null);
  }

  protected async ajouter() {
    const id = this.quartier();
    if (!id || this.envoi()) return;
    this.envoi.set(true);
    try {
      this.d.set(await firstValueFrom(this.api.ajouterAlerte(id)));
      const nom = this.quartiers().find((q) => q.id === id)?.nom ?? 'ce quartier';
      this.notifications.succes(`Alerte ajoutée : les nouveaux signalements de ${nom} arriveront dans vos notifications.`);
      this.quartier.set(null);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  protected async retirer(id: number) {
    this.envoi.set(true);
    try {
      this.d.set(await firstValueFrom(this.api.retirerAlerte(id)));
      this.notifications.info('Alerte retirée.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
