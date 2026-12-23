// ==========================================
// TABLEAU DE BORD DE GESTION
// Ce qui attend une action en premier, la tendance ensuite.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { ChartConfiguration } from 'chart.js';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CarteGestion, CodeStatut, TableauDeBord } from '../../core/modeles';
import { Session } from '../../core/session';
import { Apparition, Compteur, Pointeur } from '../../partage/animations';
import { BadgeStatut, PuceCategorie } from '../../partage/badges';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Carte } from '../../partage/carte';
import { Graphique } from '../../partage/graphique';
import { Icone } from '../../partage/icone';
import { Avatar, PlurielPipe, TempsRelatifPipe, NomServicePipe } from '../../partage/outils';

/** Icône de chaque action du journal. */
export const ICONES_JOURNAL: Record<string, string> = {
  rejet: 'interdit', suppression: 'poubelle', priorite: 'alerte', transfert: 'transfert',
  doublon: 'doublon', masquage: 'oeil-barre', affichage: 'oeil', exemplaire: 'etoile', contestation: 'balance',
  suivi: 'camion', video: 'video', reponse: 'reponse', reponse_masquee: 'oeil-barre', mission: 'cible',
  prise_en_charge: 'prendre', sur_place: 'sur-place',
};

/** Couleurs des statuts ouverts : celles des badges et de la carte de gestion */
const COULEURS_OUVERTS: Partial<Record<CodeStatut, string>> = { en_attente: '#c58a00', en_cours: '#2563c9' };

@Component({
  selector: 'ua-page-tableau-de-bord',
  imports: [
    NomServicePipe,
    RouterLink, BadgeStatut, PuceCategorie, EtatVide, MessageErreur, Graphique, Icone, TempsRelatifPipe, PlurielPipe,
    DecimalPipe, Apparition, Compteur, Pointeur, Avatar, Carte,
  ],
  templateUrl: './tableau-de-bord.html',
  styleUrl: './gestion.scss',
  styles: `
    .contestations { border-color: color-mix(in srgb, var(--laterite) 40%, var(--trait)); }
    .contestations h2 { display: flex; align-items: center; gap: 0.4rem; color: var(--laterite-texte); }
    .explication-contestations { padding: 0 1.1rem; }
    .puce-contestee { flex-shrink: 0; padding: 0.15rem 0.55rem; border-radius: var(--r-rond); background: var(--laterite-pale);
      color: var(--laterite-texte); font-size: var(--t-xs); font-weight: 700; }
    .services { margin-bottom: 1.25rem; }
    .panneau-titre h2:has(ua-icone) { display: flex; align-items: center; gap: 0.45rem; }
    .chiffres-dossiers { display: flex; flex-wrap: wrap; gap: 0.5rem 1.5rem; padding: 0 1.1rem 0.9rem; color: var(--texte-2); }
    .chiffres-dossiers strong { color: var(--texte); font-size: var(--t-lg); margin-right: 0.2rem; }
    .chiffres-dossiers a { color: inherit; text-decoration: underline; text-underline-offset: 3px; }
    .chiffres-dossiers .alerte-retard strong, .charge.alerte-retard { color: var(--laterite-texte); }
    .charge { flex-shrink: 0; font-size: var(--t-sm); font-weight: 700; color: var(--texte-2); white-space: nowrap; }
    .defilement { overflow-x: auto; }
    .tableau-services { width: 100%; border-collapse: collapse; font-size: var(--t-sm); }
    .tableau-services th, .tableau-services td { padding: 0.55rem 1rem; text-align: left; border-top: 1px solid var(--trait); }
    .tableau-services thead th { background: var(--surface-2); font-size: var(--t-xs); color: var(--texte-2); white-space: nowrap; }
    .tableau-services .num { text-align: right; white-space: nowrap; }
    .nom-service { display: flex; align-items: center; gap: 0.6rem; color: var(--encre); text-decoration: none; min-width: 15rem; }
    .nom-service:hover strong { text-decoration: underline; }
    .nom-service small { display: block; color: var(--texte-3); font-weight: 500; font-size: var(--t-xs); }
    .alerte-retard { color: var(--laterite-texte); font-weight: 800; }
    .sans-agent { display: inline-flex; align-items: center; gap: 0.3rem; color: var(--laterite-texte); font-weight: 700; white-space: nowrap; }
    /* Lot 9 : mini-carte */
    .fond-mini-carte { height: 250px; margin: 0 1.1rem; border-radius: var(--r-m); overflow: hidden; background: var(--surface-2); }
    .fond-mini-carte ua-carte { display: block; height: 100%; }
    .legende-mini { display: flex; flex-wrap: wrap; align-items: center; gap: 0.3rem 0.9rem; margin: 0; padding: 0.7rem 1.1rem 0.9rem;
      color: var(--texte-2); font-size: var(--t-xs); font-weight: 600; }
    .legende-mini span { display: inline-flex; align-items: center; gap: 0.35rem; }
    .legende-mini i { width: 10px; height: 10px; border-radius: 50%; background: var(--c, var(--encre)); }
    .legende-mini i.retard { background: var(--surface); box-shadow: inset 0 0 0 2.5px var(--laterite); }
    .legende-mini i.urgence { background: none; box-shadow: 0 0 0 2px var(--laterite), inset 0 0 0 3px var(--surface), inset 0 0 0 10px var(--laterite); }
    .total-mini { margin-left: auto; color: var(--texte); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageTableauDeBord {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  protected readonly session = inject(Session);
  protected readonly d = signal<TableauDeBord | null>(null);
  protected readonly erreur = signal('');
  protected readonly iconesJournal = ICONES_JOURNAL;

  protected readonly salutation = computed(() => {
    const h = new Date().getHours();
    return h < 12 ? 'Bonjour' : h < 18 ? 'Bon après-midi' : 'Bonsoir';
  });

  protected readonly courbe = computed<ChartConfiguration<'bar'> | null>(() => {
    const d = this.d();
    if (!d) return null;
    const jour = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short' });
    return {
      type: 'bar',
      data: {
        labels: d.quatorze_jours.map((j) => jour.format(new Date(j.date))),
        datasets: [{
          label: 'Signalements',
          data: d.quatorze_jours.map((j) => j.nb),
          backgroundColor: d.quatorze_jours.map((_, i) => (i === d.quatorze_jours.length - 1 ? '#ffc21a' : '#0f2a3d')),
          borderRadius: 5,
          maxBarThickness: 28,
        }],
      },
      options: {
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, ticks: { precision: 0 }, border: { display: false } },
        },
      },
    };
  });

  protected readonly maxCommune = computed(() => Math.max(1, ...(this.d()?.par_commune ?? []).map((c) => c.nb)));

  /** Lot 9 : mini-carte des dossiers ouverts, en couleur de statut (comme la carte de gestion) */
  protected readonly carte = signal<CarteGestion | null>(null);
  protected readonly pointsCarte = computed(() =>
    (this.carte()?.points ?? []).map((p) => ({ ...p, couleur: COULEURS_OUVERTS[p.statut] ?? p.couleur })),
  );

  constructor() {
    this.charger();
  }

  /** Un repère de la mini-carte : le dossier */
  protected ouvrirDossier(id: number) {
    this.router.navigate(['/gestion/signalements', id]);
  }

  /** Une pastille de la mini-carte : la carte de gestion, au niveau du quartier */
  protected ouvrirCarte(vue: { lat: number; lng: number; zoom: number }) {
    this.router.navigate(['/gestion/carte'], {
      queryParams: { lat: vue.lat.toFixed(5), lng: vue.lng.toFixed(5), zoom: Math.max(vue.zoom, 14) },
    });
  }

  protected async charger() {
    this.erreur.set('');
    // La mini-carte se charge à part : le tableau de bord ne l'attend pas
    firstValueFrom(this.api.carteGestion({ etat: 'ouverts' })).then(
      (c) => this.carte.set(c),
      () => this.carte.set(null),
    );
    try {
      this.d.set(await firstValueFrom(this.api.tableauDeBord()));
    } catch (e) {
      this.erreur.set((e as { erreur: string }).erreur);
    }
  }
}
