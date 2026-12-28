// ==========================================
// CARTE VIVANTE DE LA GUINÉE (accueil, lot 10)
// Le pays est dessiné en points sur un canevas. Les points s'allument
// en vague depuis Conakry, une lueur balaie le pays toutes les 7 secondes,
// Conakry pulse en jaune et chaque nouveau signalement y fait un cercle
// de sa couleur (ping). Reprise fidèle de la maquette nationale.
// Le dessin s'arrête quand la carte sort de l'écran.
// ==========================================

import { afterNextRender, ChangeDetectionStrategy, Component, DestroyRef, ElementRef, inject, input, viewChild } from '@angular/core';

import { Contour, GUINEE } from './guinee';

/** Cadre du dessin, en degrés */
const BB = { o: -15.2, e: -7.5, n: 12.8, s: 7.1 };
const CKY: [number, number] = [-13.712, 9.509];
const VILLES: [string, number, number][] = [
  ['Conakry', -13.712, 9.509], ['Boké', -14.297, 10.941], ['Kindia', -12.866, 10.057], ['Labé', -12.283, 11.318],
  ['Mamou', -12.091, 10.375], ['Faranah', -10.743, 10.04], ['Kankan', -9.306, 10.385], ['Nzérékoré', -8.818, 7.756],
];
const POLICE = '"Overpass Variable", Overpass, system-ui, sans-serif';

interface Point { lon: number; lat: number; d: number; jaune: boolean }
interface Ping { t: number; c: string; dx: number; dy: number }

const dist = (lon: number, lat: number) => Math.hypot(lon - CKY[0], lat - CKY[1]);

function dansAnneau(x: number, y: number, a: number[][]): boolean {
  let c = false;
  for (let i = 0, j = a.length - 1; i < a.length; j = i++) {
    const [xi, yi] = a[i], [xj, yj] = a[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}

function dansPays(x: number, y: number, g: Contour): boolean {
  const polygones = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates) as number[][][][];
  return polygones.some((p) => p.reduce((c, anneau) => (dansAnneau(x, y, anneau) ? !c : c), false));
}

@Component({
  selector: 'ua-carte-guinee',
  template: `<canvas #toile role="img" [attr.aria-label]="libelle()"></canvas>`,
  styles: `
    :host { display: block; }
    canvas { display: block; width: 100%; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CarteGuinee {
  readonly libelle = input('Carte de la Guinée : le service est ouvert à Conakry');

  private readonly toile = viewChild.required<ElementRef<HTMLCanvasElement>>('toile');
  private readonly hote = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;

  private ctx!: CanvasRenderingContext2D;
  private W = 0;
  private H = 0;
  private k = 1;
  private dpr = 1;
  private readonly points: Point[] = [];
  private pings: Ping[] = [];
  private debut = 0;
  private image = 0;
  private visible = true;
  private demarre = false;
  private readonly reduit = matchMedia('(prefers-reduced-motion: reduce)').matches;

  constructor() {
    afterNextRender(() => {
      const cv = this.toile().nativeElement;
      this.ctx = cv.getContext('2d')!;
      this.taille();
      this.construire(GUINEE);
      document.fonts.ready.then(() => {
        this.debut = performance.now();
        this.demarre = true;
        this.relancer();
      });
    });

    const redim = new ResizeObserver(() => {
      if (!this.ctx) return;
      this.taille();
      if (this.reduit) this.dessiner(0);
    });
    const vue = new IntersectionObserver(([e]) => {
      this.visible = e.isIntersecting;
      if (this.visible) this.relancer();
    });
    afterNextRender(() => {
      redim.observe(this.hote);
      vue.observe(this.hote);
    });
    inject(DestroyRef).onDestroy(() => {
      cancelAnimationFrame(this.image);
      redim.disconnect();
      vue.disconnect();
    });
  }

  /** Hauteur dessinée, en pixels (la page place la légende et le flux d'après elle) */
  hauteur(): number {
    return this.H;
  }

  /** Un cercle de couleur part de Conakry, décalé selon la position du signalement. */
  ping(couleur: string, lat?: number | null, lng?: number | null) {
    let dx = (Math.random() - 0.5) * 14;
    let dy = (Math.random() - 0.5) * 10;
    if (lat != null && lng != null) {
      const borne = (v: number) => Math.max(-12, Math.min(12, v));
      dx = borne((lng - CKY[0]) * this.k);
      dy = borne((CKY[1] - lat) * this.k);
    }
    this.pings.push({ t: performance.now() - this.debut, c: couleur, dx, dy });
  }

  private relancer() {
    if (!this.demarre || !this.visible) return;
    cancelAnimationFrame(this.image);
    this.image = requestAnimationFrame((t) => this.dessiner(t));
  }

  private proj(lon: number, lat: number): [number, number] {
    return [(lon - BB.o) * this.k, (BB.n - lat) * this.k];
  }

  private taille() {
    const cv = this.toile().nativeElement;
    this.dpr = Math.min(devicePixelRatio || 1, 2);
    this.W = cv.clientWidth;
    this.k = this.W / (BB.e - BB.o);
    this.H = (BB.n - BB.s) * this.k;
    cv.style.height = this.H + 'px';
    cv.width = this.W * this.dpr;
    cv.height = this.H * this.dpr;
    this.hote.style.setProperty('--h-carte', this.H + 'px');
    this.hote.parentElement?.style.setProperty('--h-carte', this.H + 'px');
  }

  private construire(g: Contour) {
    const pas = 0.105;
    let rang = 0;
    for (let lat = BB.n; lat > BB.s; lat -= pas * 0.866, rang++) {
      for (let lon = BB.o + (rang % 2 ? pas / 2 : 0); lon < BB.e; lon += pas) {
        if (!dansPays(lon, lat, g)) continue;
        const d = dist(lon, lat);
        this.points.push({ lon, lat, d: 700 + d * 190 + Math.random() * 140, jaune: d < 0.42 });
      }
    }
  }

  private dessiner(t: number) {
    const { ctx, W, H, k } = this;
    const e = this.reduit ? 1e9 : Math.max(0, t - this.debut);
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);

    // Le pays en points : vague depuis Conakry, puis balayage lumineux
    const r0 = Math.max(1.3, k * 0.03);
    for (const p of this.points) {
      const q = Math.min(1, Math.max(0, (e - p.d) / 650));
      if (q <= 0) continue;
      const vague = q < 1 ? Math.sin(q * Math.PI) : 0;
      const s = (e - 3200 - (p.d - 700)) % 7000;
      const balayage = e > 3200 && s > 0 && s < 1100 ? Math.sin((s / 1100) * Math.PI) * 0.3 : 0;
      const [x, y] = this.proj(p.lon, p.lat);
      ctx.globalAlpha = (p.jaune ? 0.75 : 0.3) * q + vague * 0.7 + balayage;
      ctx.fillStyle = p.jaune ? '#fcd116' : '#ffffff';
      ctx.beginPath();
      ctx.arc(x, y, r0 * (0.7 + 0.3 * q + vague * 0.7), 0, 7);
      ctx.fill();
    }

    // Les villes ; Conakry pulse en jaune
    ctx.lineJoin = 'round';
    for (const [nom, lon, lat] of VILLES) {
      const ap = Math.min(1, Math.max(0, (e - 900 - dist(lon, lat) * 190) / 500));
      if (ap <= 0) continue;
      const [x, y] = this.proj(lon, lat);
      const c = nom === 'Conakry';
      ctx.globalAlpha = ap;
      if (c) {
        for (let i = 0; i < 2; i++) {
          const f = (e / 2400 + i / 2) % 1;
          ctx.globalAlpha = ap * (1 - f) * 0.8;
          ctx.strokeStyle = '#fcd116';
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.arc(x, y, 6 + f * 26, 0, 7);
          ctx.stroke();
        }
        ctx.globalAlpha = ap;
        ctx.fillStyle = '#fcd116';
        ctx.beginPath();
        ctx.arc(x, y, 6, 0, 7);
        ctx.fill();
      } else {
        ctx.strokeStyle = 'rgba(255,255,255,.75)';
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.arc(x, y, 3.6, 0, 7);
        ctx.stroke();
      }
      ctx.font = c ? `800 15px ${POLICE}` : `600 12px ${POLICE}`;
      const lw = ctx.measureText(nom).width;
      const ecart = c ? 14 : 8;
      let gauche = c;
      if (gauche && x - ecart - lw < 2) gauche = false;
      if (!gauche && x + ecart + lw > W - 2) gauche = true;
      const tx = gauche ? x - ecart : x + ecart;
      const ty = c ? (gauche ? y - 14 : y + 28) : y + 4;
      ctx.textAlign = gauche ? 'right' : 'left';
      ctx.strokeStyle = '#0b2132';
      ctx.lineWidth = 4;
      ctx.strokeText(nom, tx, ty);
      ctx.fillStyle = c ? '#fcd116' : 'rgba(255,255,255,.62)';
      ctx.fillText(nom, tx, ty);
    }

    // Les cercles des nouveaux signalements
    const [cx, cy] = this.proj(...CKY);
    this.pings = this.pings.filter((p) => e - p.t < 1400);
    for (const p of this.pings) {
      const f = (e - p.t) / 1400;
      ctx.globalAlpha = (1 - f) * 0.9;
      ctx.strokeStyle = p.c;
      ctx.lineWidth = 3 * (1 - f) + 0.5;
      ctx.beginPath();
      ctx.arc(cx + p.dx, cy + p.dy, 4 + f * 40, 0, 7);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    if (!this.reduit && this.visible) this.image = requestAnimationFrame((t2) => this.dessiner(t2));
  }
}
