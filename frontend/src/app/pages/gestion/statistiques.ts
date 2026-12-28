// ==========================================
// STATISTIQUES
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ChartConfiguration } from 'chart.js';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Statistiques } from '../../core/modeles';
import { Apparition, Compteur } from '../../partage/animations';
import { BadgeStatut } from '../../partage/badges';
import { MessageErreur } from '../../partage/elements';
import { Graphique } from '../../partage/graphique';
import { Icone, iconeCategorie } from '../../partage/icone';
import { PlurielPipe, NomServicePipe } from '../../partage/outils';
import { ChoixPeriode, Periode } from '../../partage/periode';

/** 7 couleurs distinctes, vérifiées pour les daltoniens (outil de validation de palette). */
const COULEURS_TYPES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2'];
const COULEUR_AUTRES = '#aab4bc';

@Component({
  selector: 'ua-page-statistiques',
  imports: [NomServicePipe, RouterLink, BadgeStatut, MessageErreur, Graphique, Icone, PlurielPipe, DecimalPipe, Apparition, Compteur, ChoixPeriode],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Statistiques</h1>
        <p class="texte-2">
          @if (d()?.service; as service) {
            Volume, rapidité et respect des délais du {{ service | service }}.
          } @else {
            Volume, rapidité de traitement et répartition des signalements de tout le pays.
          }
        </p>
      </div>
      <!-- Lot 9 : une période, d'un clic ou au calendrier -->
      <ua-periode etiquette="Période des statistiques" vide="Depuis le début" aligner="fin"
        [debut]="periode().debut" [fin]="periode().fin" (changer)="changerPeriode($event)" />
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      <section class="indicateurs quatre" aria-label="Indicateurs" uaApparition="groupe">
        <div class="indicateur" style="--i: 0">
          <span class="libelle"><ua-icone nom="liste" [taille]="17" />Signalements</span>
          <strong><ua-compteur [valeur]="d.compteurs.total" /></strong>
          <span class="detail">{{ d.compteurs.en_attente }} en attente, {{ d.compteurs.en_cours }} en cours</span>
        </div>
        <div class="indicateur vert" style="--i: 1">
          <span class="libelle"><ua-icone nom="cercle-coche" [taille]="17" />Taux de résolution</span>
          <strong><ua-compteur [valeur]="d.compteurs.taux_resolution" [decimales]="d.compteurs.taux_resolution % 1 ? 1 : 0" suffixe=" %" /></strong>
          <span class="detail">{{ d.compteurs.resolus | pluriel: 'résolu' }}, {{ d.compteurs.rejetes | pluriel: 'rejeté' }}</span>
        </div>
        <div class="indicateur bleu" style="--i: 2">
          <span class="libelle"><ua-icone nom="chrono" [taille]="17" />Délai moyen</span>
          <strong>@if (d.compteurs.delai_moyen_jours !== null) { <ua-compteur [valeur]="d.compteurs.delai_moyen_jours" [decimales]="d.compteurs.delai_moyen_jours % 1 ? 1 : 0" /><small> j</small> } @else { – }</strong>
          <span class="detail">entre signalement et résolution</span>
        </div>
        <div class="indicateur rouge" style="--i: 3">
          <span class="libelle"><ua-icone nom="echeance" [taille]="17" />Dans les délais</span>
          <strong>@if (d.compteurs.respect_des_delais !== null) { <ua-compteur [valeur]="d.compteurs.respect_des_delais" suffixe=" %" /> } @else { – }</strong>
          <span class="detail">{{ d.compteurs.en_retard }} en retard, {{ d.compteurs.urgences | pluriel: 'urgence' }}</span>
        </div>
      </section>

      <div class="grille-stats">
        <section class="panneau large">
          <div class="panneau-titre"><h2>Évolution mensuelle</h2></div>
          <div class="panneau-pad">
            @if (mensuel(); as c) { <ua-graphique [config]="c" description="Signalements créés et résolus par mois" style="--hauteur: 300px" /> }
          </div>
        </section>

        <section class="panneau">
          <div class="panneau-titre"><h2>{{ d.repartition_par === 'sous_categorie' ? 'Par type de problème' : 'Par catégorie' }}</h2></div>
          <div class="panneau-pad">
            @if (categories(); as c) {
              <ua-graphique [config]="c" style="--hauteur: 300px"
                [description]="d.repartition_par === 'sous_categorie' ? 'Répartition des signalements par type de problème' : 'Répartition des signalements par catégorie'" />
            }
          </div>
        </section>

        <section class="panneau">
          <div class="panneau-titre"><h2>Par priorité</h2></div>
          <ul class="barres panneau-pad">
            @for (p of d.par_priorite; track p.code) {
              <li [style.--c]="couleursPriorite[p.code]">
                <span class="nom">{{ p.libelle }}</span>
                <span class="piste"><span [style.width.%]="(p.nb / maxPriorite()) * 100"></span></span>
                <strong class="chiffres">{{ p.nb }}</strong>
              </li>
            }
          </ul>
        </section>

        <section class="panneau large">
          <div class="panneau-titre">
            <h2>{{ region() ? 'Communes de la région de ' + nomRegion() : 'Par région' }}</h2>
            <select class="controle controle-sm choix-region" aria-label="Région à détailler" (change)="region.set(+$any($event.target).value || null)">
              <option value="">Les 8 régions</option>
              @for (r of d.par_region; track r.id) { <option [value]="r.id" [selected]="r.id === region()">{{ r.nom }}</option> }
            </select>
          </div>
          <div class="defilement">
            <table class="tableau-stats">
              <thead>
                <tr><th scope="col">{{ region() ? 'Commune' : 'Région' }}</th><th scope="col" class="num">Signalements</th><th scope="col" class="num">Résolus</th><th scope="col" class="num">En retard</th><th scope="col">Taux de résolution</th></tr>
              </thead>
              <tbody>
                @for (c of lieux(); track c.id) {
                  <tr>
                    <th scope="row">{{ c.nom }}</th>
                    <td class="num chiffres">{{ c.nb }}</td>
                    <td class="num chiffres">{{ c.resolus }}</td>
                    <td class="num chiffres">{{ c.en_retard }}</td>
                    <td>
                      <span class="taux">
                        <span class="piste"><span [style.width.%]="c.taux_resolution"></span></span>
                        <span class="chiffres">{{ c.taux_resolution | number: '1.0-1' }} %</span>
                      </span>
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>

        <section class="panneau">
          <div class="panneau-titre"><h2>Les plus confirmés</h2></div>
          <ol class="lignes">
            @for (s of d.plus_confirmes; track s.id) {
              <li>
                <a [routerLink]="['/gestion/signalements', s.id]" class="ligne">
                  <span class="rang chiffres">{{ s.nb_votes }}</span>
                  <span class="ligne-corps"><strong>{{ s.titre }}</strong><span class="texte-3 petit">{{ s.quartier.nom }}</span></span>
                  <ua-statut [statut]="s.statut" />
                </a>
              </li>
            } @empty {
              <li class="panneau-pad texte-2">Aucun signalement confirmé pour l'instant.</li>
            }
          </ol>
        </section>
      </div>
    } @else {
      <div class="indicateurs quatre">
        @for (i of [1, 2, 3, 4]; track i) { <div class="squelette" style="height: 112px; border-radius: var(--r-l)"></div> }
      </div>
      <div class="squelette" style="height: 360px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .quatre { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .indicateur small { font-size: 1rem; font-weight: 700; color: var(--texte-3); }
    .grille-stats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1.25rem; }
    .large { grid-column: 1 / -1; }
    .choix-region { width: auto; min-width: 12rem; flex: none; }
    .defilement { overflow-x: auto; }
    .tableau-stats { width: 100%; border-collapse: collapse; font-size: var(--t-sm); }
    .tableau-stats th, .tableau-stats td { padding: 0.65rem 1.1rem; text-align: left; border-top: 1px solid var(--trait); }
    .tableau-stats thead th { border-top: 0; background: var(--surface-2); font-size: var(--t-xs); color: var(--texte-2); }
    .tableau-stats .num { text-align: right; width: 1%; white-space: nowrap; }
    .taux { display: flex; align-items: center; gap: 0.7rem; min-width: 12rem; }
    .taux .piste { flex: 1; height: 8px; border-radius: 4px; background: var(--surface-2); overflow: hidden; }
    .taux .piste span { display: block; height: 100%; border-radius: 4px; background: var(--mangrove); }
    .taux .chiffres { width: 3.2rem; text-align: right; font-weight: 700; }
    .rang { display: grid; place-items: center; min-width: 34px; height: 34px; border-radius: 10px; background: var(--signal-pale); font-weight: 800; }
    @media (max-width: 1100px) { .quatre { grid-template-columns: repeat(2, minmax(0, 1fr)); } .grille-stats { grid-template-columns: minmax(0, 1fr); } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageStatistiques {
  private readonly api = inject(Api);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  protected readonly d = signal<Statistiques | null>(null);
  /** Lot 9 : période dans l'adresse (?date_debut=&date_fin=), comme la file */
  protected readonly periode = signal<Periode>({ debut: null, fin: null });
  protected readonly erreur = signal('');
  protected readonly iconeCat = iconeCategorie;
  protected readonly couleursPriorite: Record<string, string> = { faible: '#6a7a86', moyen: '#e0a800', eleve: '#ce1126' };

  /** Lot 11 : les 8 régions, ou les communes de celle choisie */
  protected readonly region = signal<number | null>(null);
  protected readonly nomRegion = computed(() => this.d()?.par_region.find((r) => r.id === this.region())?.nom ?? '');
  protected readonly lieux = computed(() => {
    const d = this.d();
    const region = this.region();
    if (!d) return [];
    return region ? d.par_commune.filter((c) => c.region === region) : d.par_region;
  });

  protected readonly maxPriorite = computed(() => Math.max(1, ...(this.d()?.par_priorite ?? []).map((p) => p.nb)));

  protected readonly mensuel = computed<ChartConfiguration<'bar'> | null>(() => {
    const d = this.d();
    if (!d) return null;
    return {
      type: 'bar',
      data: {
        labels: d.mensuel.map((m) => m.libelle),
        datasets: [
          { label: 'Signalés', data: d.mensuel.map((m) => m.nb), backgroundColor: '#0f2a3d', borderRadius: 5, maxBarThickness: 34 },
          { label: 'Résolus', data: d.mensuel.map((m) => m.resolus), backgroundColor: '#009460', borderRadius: 5, maxBarThickness: 34 },
        ],
      },
      options: {
        plugins: { legend: { position: 'top', align: 'end' } },
        scales: { x: { grid: { display: false } }, y: { beginAtZero: true, ticks: { precision: 0 }, border: { display: false } } },
      },
    };
  });

  /**
   * Par catégorie : chaque catégorie garde sa couleur. Par type de problème
   * (vue d'un service, toutes ses sous-catégories ont la même couleur) : les
   * 7 types les plus fréquents en 7 couleurs distinctes, le reste regroupé
   * en gris (le survol de la part grise détaille les types regroupés).
   * Au-delà de 7, les couleurs ne se distinguent plus.
   * Chaque libellé porte son nombre : la couleur seule ne suffit pas.
   */
  protected readonly categories = computed<ChartConfiguration<'doughnut'> | null>(() => {
    const d = this.d();
    if (!d) return null;
    let parts = d.par_categorie.filter((c) => c.nb > 0).map((c) => ({ nom: `${c.nom} : ${c.nb}`, nb: c.nb, couleur: c.couleur }));
    let regroupes: string[] = [];
    if (d.repartition_par === 'sous_categorie') {
      const tries = [...parts].sort((a, b) => b.nb - a.nb);
      const tete = tries.slice(0, COULEURS_TYPES.length).map((p, i) => ({ ...p, couleur: COULEURS_TYPES[i] }));
      const reste = tries.slice(COULEURS_TYPES.length);
      const nbReste = reste.reduce((total, p) => total + p.nb, 0);
      regroupes = reste.map((p) => p.nom);
      parts = reste.length
        ? [...tete, { nom: `${reste.length} autre${reste.length > 1 ? 's' : ''} type${reste.length > 1 ? 's' : ''} : ${nbReste}`, nb: nbReste, couleur: COULEUR_AUTRES }]
        : tete;
    }
    return {
      type: 'doughnut',
      data: {
        labels: parts.map((p) => p.nom),
        datasets: [{ data: parts.map((p) => p.nb), backgroundColor: parts.map((p) => p.couleur), borderColor: '#fff', borderWidth: 2 }],
      },
      options: {
        cutout: '62%',
        plugins: {
          legend: { position: 'right' },
          tooltip: {
            callbacks: {
              // La part grise liste les types qu'elle regroupe
              afterLabel: (ctx) => (regroupes.length && ctx.dataIndex === parts.length - 1 ? regroupes : ''),
            },
          },
        },
      },
    };
  });

  constructor() {
    this.route.queryParamMap.pipe(takeUntilDestroyed()).subscribe((q) => {
      this.periode.set({ debut: q.get('date_debut'), fin: q.get('date_fin') });
      this.charger();
    });
  }

  protected changerPeriode(p: Periode) {
    this.router.navigate([], { relativeTo: this.route, queryParams: { date_debut: p.debut, date_fin: p.fin }, queryParamsHandling: 'merge' });
  }

  protected async charger() {
    this.erreur.set('');
    try {
      const p = this.periode();
      this.d.set(await firstValueFrom(this.api.statistiques({ date_debut: p.debut, date_fin: p.fin })));
    } catch (e) {
      this.erreur.set((e as { erreur: string }).erreur);
    }
  }
}
