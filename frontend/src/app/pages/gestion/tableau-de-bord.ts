// ==========================================
// TABLEAU DE BORD DE GESTION
// Ce qui attend une action en premier, la tendance ensuite.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ChartConfiguration } from 'chart.js';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { TableauDeBord } from '../../core/modeles';
import { Session } from '../../core/session';
import { Apparition, Compteur, Pointeur } from '../../partage/animations';
import { BadgeStatut, PuceCategorie } from '../../partage/badges';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Graphique } from '../../partage/graphique';
import { Icone } from '../../partage/icone';
import { PlurielPipe, TempsRelatifPipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-tableau-de-bord',
  imports: [
    RouterLink, BadgeStatut, PuceCategorie, EtatVide, MessageErreur, Graphique, Icone, TempsRelatifPipe, PlurielPipe,
    DecimalPipe, Apparition, Compteur, Pointeur,
  ],
  templateUrl: './tableau-de-bord.html',
  styleUrl: './gestion.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageTableauDeBord {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  protected readonly d = signal<TableauDeBord | null>(null);
  protected readonly erreur = signal('');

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

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.tableauDeBord()));
    } catch (e) {
      this.erreur.set((e as { erreur: string }).erreur);
    }
  }
}
