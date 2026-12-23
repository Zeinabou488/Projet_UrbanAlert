// ==========================================
// RÉGLAGES DES POINTS (lot 8, administrateur général)
// - barème : combien rapporte chaque geste ; chaque changement crée une
//   version datée. Seuls les points gagnés ensuite en profitent (choix
//   d'Ibrahima du 23/12/2026) : rien ne change pour ceux déjà gagnés ;
// - historique des versions, avec qui a changé quoi ;
// - rémunération : valeur du point, seuil, budget, fiabilité minimum.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Bareme, ChampBareme, ErreurApi, ListePaiements, VersionBareme } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { MessageErreur } from '../../partage/elements';
import { DateLonguePipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-reglages',
  imports: [FormsModule, RouterLink, MessageErreur, DateLonguePipe],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Réglages des points</h1>
        <p class="texte-2">
          Ce que rapporte chaque geste des habitants, et ce que vaut un point. Un nouveau barème vaut pour
          les points gagnés à partir de maintenant : ceux déjà gagnés ne changent pas.
        </p>
      </div>
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (b(); as b) {
      <div class="grille">
        <section class="panneau" aria-labelledby="titre-bareme">
          <div class="panneau-titre">
            <h2 id="titre-bareme">Barème</h2>
            @if (b.en_vigueur; as v) {
              <span class="texte-3 petit">En vigueur depuis le {{ v.en_vigueur_le | dateLongue }}</span>
            }
          </div>
          <form (ngSubmit)="enregistrer()">
            <table>
              <thead>
                <tr><th scope="col">Geste</th><th scope="col" class="num">Points</th><th scope="col" class="num">À l'origine</th></tr>
              </thead>
              <tbody>
                @for (c of b.champs; track c.nom) {
                  <tr [class.modifiee]="brouillon()[c.nom] !== b.valeurs[c.nom]">
                    <th scope="row"><label [for]="'bareme-' + c.nom">{{ c.libelle }}</label></th>
                    <td class="num">
                      <input [id]="'bareme-' + c.nom" class="controle controle-sm chiffres" type="number" [min]="b.minimum" [max]="b.maximum"
                        [name]="c.nom" [ngModel]="brouillon()[c.nom]" (ngModelChange)="regler(c.nom, $event)" />
                    </td>
                    <td class="num texte-3 chiffres">{{ c.origine }}</td>
                  </tr>
                }
              </tbody>
            </table>
            <p class="aide fixes">
              Fixe : les {{ b.fixes.confirmations }} premiers qui confirment sont récompensés ; une série compte
              {{ b.fixes.semaines_serie }} semaines ; un signaleur certifié ou un quartier peu couvert gagnent × 1,5.
            </p>
            <label class="champ">
              <span class="etiquette">Pourquoi ce changement ? <span class="texte-3">(facultatif, inscrit au journal)</span></span>
              <input class="controle" name="motif" maxlength="300" [(ngModel)]="motif" placeholder="Ex. : budget 2027 voté, encourager les vérifications" />
            </label>
            <div class="actions">
              <button type="button" class="btn btn-fantome" [disabled]="!modifie() || envoi()" (click)="annuler()">Annuler</button>
              <button type="submit" class="btn btn-encre" [disabled]="!modifie() || envoi()">
                @if (envoi()) { <span class="rouage"></span> } Mettre en vigueur
              </button>
            </div>
          </form>
        </section>

        <div class="colonne">
          @if (p(); as p) {
            <section class="panneau panneau-pad" aria-labelledby="titre-remuneration">
              <h2 id="titre-remuneration">Rémunération</h2>
              <form class="remuneration" (ngSubmit)="enregistrerRemuneration()">
                <label class="champ"><span class="etiquette">Valeur d'un point (GNF)</span>
                  <input class="controle chiffres" type="number" name="valeur_point" min="1" max="1000" [(ngModel)]="remuneration.valeur_point" /></label>
                <label class="champ"><span class="etiquette">Seuil d'une demande (points)</span>
                  <input class="controle chiffres" type="number" name="seuil_points" min="50" [(ngModel)]="remuneration.seuil_points" /></label>
                <label class="champ"><span class="etiquette">Budget mensuel (GNF)</span>
                  <input class="controle chiffres" type="number" name="budget_mensuel" min="0" step="1000" [(ngModel)]="remuneration.budget_mensuel" /></label>
                <label class="champ"><span class="etiquette">Fiabilité minimum (%)</span>
                  <input class="controle chiffres" type="number" name="fiabilite_minimum" min="0" max="100" [(ngModel)]="remuneration.fiabilite_minimum" /></label>
                <p class="aide">
                  Une nouvelle valeur vaut pour les demandes suivantes.
                  <a routerLink="/gestion/paiements">Voir les demandes de paiement</a>
                </p>
                <button type="submit" class="btn btn-contour" [disabled]="envoiRemuneration()">
                  @if (envoiRemuneration()) { <span class="rouage"></span> } Enregistrer
                </button>
              </form>
            </section>
          }

          <section class="panneau panneau-pad" aria-labelledby="titre-historique">
            <h2 id="titre-historique">Versions du barème</h2>
            <ol class="versions">
              @for (v of b.historique; track v.id; let i = $index) {
                <li [class.courante]="v.id === b.en_vigueur?.id">
                  <div class="quand">
                    <strong>{{ i === b.historique.length - 1 ? "Barème d'origine" : (v.en_vigueur_le | dateLongue: true) }}</strong>
                    @if (v.id === b.en_vigueur?.id) { <span class="badge">En vigueur</span> }
                  </div>
                  @let ecarts = differences(v, b.historique[i + 1]);
                  @if (ecarts.length) {
                    <ul class="ecarts">
                      @for (e of ecarts; track e.nom) { <li>{{ e.libelle }} : <s>{{ e.avant }}</s> {{ e.apres }}</li> }
                    </ul>
                  }
                  @if (v.motif) { <p class="motif-version">{{ v.motif }}</p> }
                  @if (v.modifie_par) { <span class="texte-3 tres-petit">par {{ v.modifie_par }}</span> }
                </li>
              }
            </ol>
          </section>
        </div>
      </div>
    } @else {
      <div class="squelette" style="height: 520px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .grille { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 1.25rem; align-items: start; }
    .colonne { display: grid; gap: 1.25rem; }
    .panneau-titre { display: flex; align-items: baseline; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
    form { display: grid; gap: 0.9rem; }
    table { width: 100%; border-collapse: collapse; font-size: var(--t-sm); }
    th, td { padding: 0.5rem 1rem; text-align: left; border-top: 1px solid var(--trait); vertical-align: middle; }
    thead th { background: var(--surface-2); font-size: var(--t-xs); color: var(--texte-2); }
    tbody th { font-weight: 500; }
    tbody th label { cursor: pointer; }
    tr.modifiee { background: var(--signal-pale); }
    .num { text-align: right; white-space: nowrap; }
    td input { width: 5.5rem; text-align: right; }
    .fixes, form > .champ, .actions { margin: 0 1rem; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; margin-bottom: 1rem; }
    .remuneration { grid-template-columns: repeat(2, minmax(0, 1fr)); margin-top: 0.75rem; }
    .remuneration .aide, .remuneration button { grid-column: 1 / -1; justify-self: start; }
    .versions { list-style: none; padding: 0; margin: 0.75rem 0 0; display: grid; gap: 0.75rem; }
    .versions > li { border-left: 3px solid var(--trait); padding: 0.1rem 0 0.1rem 0.8rem; }
    .versions > li.courante { border-left-color: var(--mangrove, #12805c); }
    .quand { display: flex; align-items: center; gap: 0.5rem; }
    .ecarts { margin: 0.3rem 0; padding-left: 1.1rem; font-size: var(--t-sm); }
    .ecarts s { color: var(--texte-3); margin-right: 0.2rem; }
    .motif-version { margin: 0.2rem 0; font-size: var(--t-sm); color: var(--texte-2); }
    @media (max-width: 1000px) { .grille { grid-template-columns: minmax(0, 1fr); } }
    @media (max-width: 560px) { .remuneration { grid-template-columns: 1fr; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageReglages {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly b = signal<Bareme | null>(null);
  protected readonly p = signal<ListePaiements | null>(null);
  protected readonly erreur = signal('');
  protected readonly brouillon = signal<Record<ChampBareme, number>>({} as Record<ChampBareme, number>);
  protected readonly envoi = signal(false);
  protected readonly envoiRemuneration = signal(false);
  protected motif = '';
  protected remuneration = { valeur_point: 0, seuil_points: 0, budget_mensuel: 0, fiabilite_minimum: 0 };

  protected readonly modifie = computed(() => {
    const b = this.b();
    const brouillon = this.brouillon();
    return !!b && b.champs.some((c) => brouillon[c.nom] !== b.valeurs[c.nom]);
  });

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      const [b, p] = await Promise.all([firstValueFrom(this.api.bareme()), firstValueFrom(this.api.paiements())]);
      this.appliquer(b);
      this.appliquerRemuneration(p);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  private appliquer(b: Bareme) {
    this.b.set(b);
    this.brouillon.set({ ...b.valeurs });
  }

  private appliquerRemuneration(p: ListePaiements) {
    this.p.set(p);
    const r = p.reglages;
    this.remuneration = {
      valeur_point: r.valeur_point, seuil_points: r.seuil_points,
      budget_mensuel: r.budget_mensuel, fiabilite_minimum: r.fiabilite_minimum,
    };
  }

  protected regler(nom: ChampBareme, valeur: number) {
    this.brouillon.update((b) => ({ ...b, [nom]: valeur === null ? NaN : +valeur }));
  }

  protected annuler() {
    const b = this.b();
    if (b) this.brouillon.set({ ...b.valeurs });
  }

  protected differences(v: VersionBareme, precedente?: VersionBareme) {
    const b = this.b();
    if (!b || !precedente) return [];
    return b.champs
      .filter((c) => v.valeurs[c.nom] !== precedente.valeurs[c.nom])
      .map((c) => ({ nom: c.nom, libelle: c.libelle, avant: precedente.valeurs[c.nom], apres: v.valeurs[c.nom] }));
  }

  protected async enregistrer() {
    const b = this.b();
    if (!b) return;
    const brouillon = this.brouillon();
    const invalide = b.champs.find(
      (c) => !Number.isInteger(brouillon[c.nom]) || brouillon[c.nom] < b.minimum || brouillon[c.nom] > b.maximum,
    );
    if (invalide) {
      this.notifications.erreur(`« ${invalide.libelle} » : un nombre entier entre ${b.minimum} et ${b.maximum}.`);
      return;
    }
    this.envoi.set(true);
    try {
      const maj = await firstValueFrom(this.api.changerBareme({ ...brouillon, motif: this.motif }));
      this.appliquer(maj);
      this.motif = '';
      this.notifications.succes(maj.message ?? 'Nouveau barème en vigueur.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  protected async enregistrerRemuneration() {
    this.envoiRemuneration.set(true);
    try {
      const p = await firstValueFrom(this.api.reglerPaiements({ ...this.remuneration }, 'en_attente', 1));
      this.appliquerRemuneration(p);
      this.notifications.succes(p.message ?? 'Réglages enregistrés.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoiRemuneration.set(false);
    }
  }
}
