// ==========================================
// GRAPHIQUE (Chart.js) aux couleurs d'UrbanAlert
// Le graphique n'est dessiné qu'en entrant dans l'écran : barres et points
// arrivent alors un à un, série après série.
// ==========================================

import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  effect,
  inject,
  input,
  untracked,
  viewChild,
} from '@angular/core';
import { quandVisible } from './animations';
import {
  ArcElement,
  BarController,
  BarElement,
  CategoryScale,
  Chart,
  ChartConfiguration,
  DoughnutController,
  Filler,
  Legend,
  LineController,
  LineElement,
  LinearScale,
  PointElement,
  Tooltip,
} from 'chart.js';

Chart.register(
  ArcElement, BarController, BarElement, CategoryScale, DoughnutController, Filler, Legend,
  LineController, LineElement, LinearScale, PointElement, Tooltip,
);

Chart.defaults.font.family = "'Ponctuation UA', 'Overpass Variable', system-ui, sans-serif";
Chart.defaults.font.size = 12;
Chart.defaults.color = '#44586a';
Chart.defaults.borderColor = '#e6e9e2';
Chart.defaults.plugins.tooltip.backgroundColor = '#0f2a3d';
Chart.defaults.plugins.tooltip.padding = 10;
Chart.defaults.plugins.tooltip.cornerRadius = 8;
Chart.defaults.plugins.tooltip.titleFont = { weight: 'bold' };
Chart.defaults.plugins.legend.labels.usePointStyle = true;
Chart.defaults.plugins.legend.labels.boxWidth = 8;
type ContexteAnimation = { type?: string; mode?: string; dataIndex?: number; datasetIndex?: number };

Chart.defaults.animation = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  ? false
  : {
      duration: 900,
      easing: 'easeOutQuart',
      // Décalage seulement au premier dessin, pas lors des mises à jour
      delay: (contexte: unknown) => {
        const c = contexte as ContexteAnimation;
        return c.type === 'data' && c.mode === 'default' ? (c.dataIndex ?? 0) * 45 + (c.datasetIndex ?? 0) * 160 : 0;
      },
    };

@Component({
  selector: 'ua-graphique',
  template: `<canvas #toile [attr.aria-label]="description()" role="img"></canvas>`,
  styles: `:host { display: block; position: relative; height: var(--hauteur, 280px); } canvas { position: absolute; inset: 0; }`,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Graphique {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  readonly config = input.required<ChartConfiguration<any, any, any>>();
  /** Résumé lu par les lecteurs d'écran. */
  readonly description = input('Graphique');

  private readonly toile = viewChild.required<ElementRef<HTMLCanvasElement>>('toile');
  private graphique?: Chart;
  private arret?: () => void;
  private readonly hote = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;

  constructor() {
    afterNextRender(() => {
      this.arret = quandVisible(this.hote, () => {
        this.graphique = new Chart(this.toile().nativeElement, {
          ...this.config(),
          options: { responsive: true, maintainAspectRatio: false, ...this.config().options },
        });
      }, '0px 0px -10% 0px');
    });

    effect(() => {
      const config = this.config();
      untracked(() => {
        if (!this.graphique) return;
        this.graphique.data = config.data;
        this.graphique.update();
      });
    });

    inject(DestroyRef).onDestroy(() => {
      this.arret?.();
      this.graphique?.destroy();
    });
  }
}
