// ==========================================
// DÉLAIS DE TRAITEMENT
// Chaque service règle, pour sa catégorie, le délai cible et la priorité
// de départ de chaque type de problème. L'administrateur général règle
// toutes les catégories et décide des sujets sensibles (jamais publiés).
// Un changement vaut pour les signalements reçus ensuite.
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CodePriorite, Delais, ErreurApi, SousCategorieDelai } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';

interface Reglage {
  delai_jours: number;
  priorite_defaut: CodePriorite;
  sensible: boolean;
}

@Component({
  selector: 'ua-page-delais',
  imports: [FormsModule, MessageErreur, Icone],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Délais de traitement</h1>
        <p class="texte-2">
          Délai promis aux habitants et priorité de départ pour chaque type de problème.
          Un changement s'applique aux signalements reçus ensuite.
        </p>
      </div>
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      @for (c of d.categories; track c.id) {
        <section class="panneau categorie" [style.--c]="c.couleur" [attr.aria-labelledby]="'cat-' + c.id">
          <div class="panneau-titre">
            <span class="pastille"><ua-icone [nom]="iconeCat(c.icone)" [taille]="18" /></span>
            <div>
              <h2 [id]="'cat-' + c.id">{{ c.nom }}</h2>
              @if (c.service) { <span class="texte-3 petit">{{ c.service }}</span> }
            </div>
          </div>
          <div class="defilement">
            <table>
              <thead>
                <tr>
                  <th scope="col">Type de problème</th>
                  <th scope="col">Délai cible</th>
                  <th scope="col">Priorité de départ</th>
                  <th scope="col">Publication</th>
                  <th scope="col" class="num">Ouverts</th>
                  <th scope="col"><span class="lecteur-seul">Enregistrer</span></th>
                </tr>
              </thead>
              <tbody>
                @for (s of c.sous_categories; track s.id) {
                  @let r = reglages()[s.id];
                  <tr [class.modifiee]="modifiee(s)">
                    <th scope="row">
                      <strong>{{ s.nom }}</strong>
                      @if (s.description) { <span class="description">{{ s.description }}</span> }
                    </th>
                    <td>
                      <label class="lecteur-seul" [for]="'delai-' + s.id">Délai cible en jours pour {{ s.nom }}</label>
                      <span class="jours">
                        <input [id]="'delai-' + s.id" type="number" class="controle" min="1" max="365" [ngModel]="r.delai_jours"
                          (ngModelChange)="regler(s.id, { delai_jours: +$event })" />
                        <span>j</span>
                      </span>
                    </td>
                    <td>
                      <label class="lecteur-seul" [for]="'priorite-' + s.id">Priorité de départ pour {{ s.nom }}</label>
                      <select [id]="'priorite-' + s.id" class="controle" [ngModel]="r.priorite_defaut"
                        (ngModelChange)="regler(s.id, { priorite_defaut: $event })">
                        @for (p of referentiel.priorites(); track p.code) { <option [value]="p.code">{{ p.libelle }}</option> }
                      </select>
                    </td>
                    <td>
                      @if (d.peut_changer_sensible) {
                        <label class="case">
                          <input type="checkbox" [checked]="r.sensible" (change)="regler(s.id, { sensible: $any($event.target).checked })" />
                          <span>Sensible</span>
                        </label>
                      } @else if (s.sensible) {
                        <span class="sensible"><ua-icone nom="cadenas" [taille]="14" />Non publié</span>
                      } @else {
                        <span class="texte-3">Publié</span>
                      }
                    </td>
                    <td class="num chiffres">
                      {{ s.ouverts }}
                      @if (s.en_retard) { <span class="retard">dont {{ s.en_retard }} en retard</span> }
                    </td>
                    <td class="num">
                      <button type="button" class="btn btn-sm btn-encre" [disabled]="!modifiee(s) || envoi() === s.id" (click)="enregistrer(s)">
                        @if (envoi() === s.id) { <span class="rouage"></span> } Enregistrer
                      </button>
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>
      }
    } @else {
      <div class="squelette" style="height: 420px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .categorie { margin-bottom: 1.25rem; }
    .categorie .panneau-titre { display: flex; align-items: center; gap: 0.75rem; }
    .pastille { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 10px; flex-shrink: 0;
      color: var(--c); background: color-mix(in srgb, var(--c) 14%, white); }
    .defilement { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: var(--t-sm); }
    th, td { padding: 0.6rem 1rem; text-align: left; border-top: 1px solid var(--trait); vertical-align: middle; }
    thead th { background: var(--surface-2); font-size: var(--t-xs); color: var(--texte-2); white-space: nowrap; }
    tbody th { font-weight: 500; min-width: 16rem; }
    .description { display: block; color: var(--texte-3); font-size: var(--t-xs); margin-top: 0.1rem; max-width: 52ch; }
    tr.modifiee { background: var(--signal-pale); }
    .jours { display: inline-flex; align-items: center; gap: 0.35rem; }
    .jours input { width: 5rem; }
    select { min-width: 8rem; }
    .num { text-align: right; white-space: nowrap; }
    .retard { display: block; color: var(--laterite-texte); font-size: var(--t-xs); font-weight: 700; }
    .sensible { display: inline-flex; align-items: center; gap: 0.3rem; color: var(--ambre-texte); font-weight: 700; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageDelais {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly session = inject(Session);
  protected readonly iconeCat = iconeCategorie;
  protected readonly d = signal<Delais | null>(null);
  protected readonly erreur = signal('');
  /** Valeurs en cours de modification, par sous-catégorie */
  protected readonly reglages = signal<Record<number, Reglage>>({});
  protected readonly envoi = signal<number | null>(null);

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      const d = await firstValueFrom(this.api.delais());
      const reglages: Record<number, Reglage> = {};
      for (const c of d.categories) {
        for (const s of c.sous_categories) {
          reglages[s.id] = { delai_jours: s.delai_jours, priorite_defaut: s.priorite_defaut, sensible: s.sensible };
        }
      }
      this.reglages.set(reglages);
      this.d.set(d);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  protected regler(id: number, modif: Partial<Reglage>) {
    this.reglages.update((r) => ({ ...r, [id]: { ...r[id], ...modif } }));
  }

  protected modifiee(s: SousCategorieDelai): boolean {
    const r = this.reglages()[s.id];
    return !!r && (r.delai_jours !== s.delai_jours || r.priorite_defaut !== s.priorite_defaut || r.sensible !== s.sensible);
  }

  protected async enregistrer(s: SousCategorieDelai) {
    const r = this.reglages()[s.id];
    if (!Number.isInteger(r.delai_jours) || r.delai_jours < 1 || r.delai_jours > 365) {
      this.notifications.erreur('Le délai doit être compris entre 1 et 365 jours.');
      return;
    }
    this.envoi.set(s.id);
    try {
      const corps = this.d()?.peut_changer_sensible ? r : { delai_jours: r.delai_jours, priorite_defaut: r.priorite_defaut };
      const maj = await firstValueFrom(this.api.changerDelai(s.id, corps));
      this.d.update((d) =>
        d && {
          ...d,
          categories: d.categories.map((c) => ({
            ...c,
            sous_categories: c.sous_categories.map((x) => (x.id === s.id ? { ...x, ...maj } : x)),
          })),
        },
      );
      this.notifications.succes(`« ${s.nom} » : délai de ${maj.delai_jours} jours enregistré.`);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(null);
    }
  }
}
