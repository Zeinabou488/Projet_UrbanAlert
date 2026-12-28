// ==========================================
// CARTE VIVANTE DE LA GUINÉE (accueil, lot 10)
// Le pays est dessiné en points sur un canevas. Les points s'allument
// en vague depuis Conakry et une lueur balaie le pays toutes les 7 secondes.
// Lot 11 : les 8 chefs-lieux de région pulsent en jaune l'un après l'autre,
// et chaque nouveau signalement fait un cercle de sa couleur à l'endroit où
// il a été envoyé (ping). Avec les chiffres des régions, chaque chef-lieu
// est aussi un lien vers la carte de sa région.
// Le dessin s'arrête quand la carte sort de l'écran.
// ==========================================

import { afterNextRender, ChangeDetectionStrategy, Component, DestroyRef, ElementRef, inject, input, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';

import { RegionChiffres } from '../core/modeles';
import { dansPays } from './guinee';
import { PlurielPipe } from './outils';

/** Cadre du dessin, en degrés */
const BB = { o: -15.2, e: -7.5, n: 12.8, s: 7.1 };
const CKY: [number, number] = [-13.712, 9.509];
/** Les 8 chefs-lieux de région, dans l'ordre où ils se mettent à pulser */
const VILLES: [string, number, number][] = [
  ['Conakry', -13.712, 9.509], ['Kindia', -12.866, 10.057], ['Mamou', -12.091, 10.375], ['Boké', -14.297, 10.941],
  ['Labé', -12.283, 11.318], ['Faranah', -10.743, 10.04], ['Kankan', -9.306, 10.385], ['Nzérékoré', -8.818, 7.756],
];
/** Durée d'un battement et décalage entre deux villes */
const BATTEMENT = 2400;
const DECALAGE = 0.29;
const POLICE = '"Overpass Variable", Overpass, system-ui, sans-serif';

interface Point { lon: number; lat: number; d: number; jaune: boolean }
interface Ping { t: number; c: string; lon: number; lat: number }

const dist = (lon: number, lat: number) => Math.hypot(lon - CKY[0], lat - CKY[1]);
/** Points allumés en jaune autour de chaque chef-lieu (un peu plus à Conakry) */
const autourDUneVille = (lon: number, lat: number) =>
  VILLES.some(([nom, x, y]) => Math.hypot(lon - x, lat - y) < (nom === 'Conakry' ? 0.42 : 0.24));

@Component({
  selector: 'ua-carte-guinee',
  imports: [RouterLink, PlurielPipe],
  template: `
    <canvas #toile role="img" [attr.aria-label]="libelle()"></canvas>
    @for (r of regions(); track r.id) {
      <a class="region" routerLink="/carte" [queryParams]="{ region: r.id }" [style.left.%]="gauche(r)" [style.top.%]="haut(r)"
        [class.a-gauche]="gauche(r) > 70" [class.a-droite]="gauche(r) < 30">
        <span class="info"><strong>{{ r.nom }}</strong>{{ r.nb | pluriel: 'signalement' }}@if (r.ouverts) {, {{ r.ouverts }} à traiter}</span>
      </a>
    }
  `,
  styles: `
    :host { display: block; position: relative; }
    canvas { display: block; width: 100%; }
    .region { position: absolute; width: 44px; height: 44px; translate: -50% -50%; border-radius: 50%; }
    .region:focus-visible { outline: 3px solid #fcd116; outline-offset: -4px; }
    .info { position: absolute; bottom: calc(100% - 2px); left: 50%; translate: -50% 4px; padding: 0.45rem 0.75rem; border-radius: 10px;
      background: #fff; color: #0f2a3d; font-size: 13px; font-weight: 600; line-height: 1.35; white-space: nowrap; pointer-events: none;
      box-shadow: 0 10px 30px rgb(0 0 0 / 0.35); opacity: 0; transition: opacity 160ms, translate 220ms cubic-bezier(.16,1,.3,1); }
    .info strong { display: block; font-size: 15px; font-weight: 800; }
    .a-gauche .info { left: auto; right: 0; translate: 0 4px; }
    .a-droite .info { left: 0; translate: 0 4px; }
    .region:hover, .region:focus-visible { z-index: 2; }
    .region:hover .info, .region:focus-visible .info { opacity: 1; translate: -50% 0; }
    .a-gauche:hover .info, .a-gauche:focus-visible .info, .a-droite:hover .info, .a-droite:focus-visible .info { translate: 0 0; }
    @media (prefers-reduced-motion: reduce) { .info { transition: none; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CarteGuinee {
  readonly libelle = input('Carte de la Guinée : le service est ouvert dans les 8 régions du pays');
  /** Lot 11 : chiffres de chaque région (accueil) ; sans eux, la carte n'est qu'une image */
  readonly regions = input<RegionChiffres[]>([]);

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
      this.construire();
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

  /** Un cercle de couleur part de l'endroit du signalement (de Conakry si sa position manque). */
  ping(couleur: string, lat?: number | null, lng?: number | null) {
    this.pings.push({ t: performance.now() - this.debut, c: couleur, lon: lng ?? CKY[0], lat: lat ?? CKY[1] });
  }

  /** Place d'une région sur la carte, en % (le cadre du dessin est fixe) */
  protected gauche(r: { lng: number }): number {
    return ((r.lng - BB.o) / (BB.e - BB.o)) * 100;
  }

  protected haut(r: { lat: number }): number {
    return ((BB.n - r.lat) / (BB.n - BB.s)) * 100;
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

  private construire() {
    const pas = 0.105;
    let rang = 0;
    for (let lat = BB.n; lat > BB.s; lat -= pas * 0.866, rang++) {
      for (let lon = BB.o + (rang % 2 ? pas / 2 : 0); lon < BB.e; lon += pas) {
        if (!dansPays(lon, lat)) continue;
        const d = dist(lon, lat);
        this.points.push({ lon, lat, d: 700 + d * 190 + Math.random() * 140, jaune: autourDUneVille(lon, lat) });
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

    // Les 8 chefs-lieux pulsent l'un après l'autre ; Conakry, la capitale, un peu plus fort
    ctx.lineJoin = 'round';
    VILLES.forEach(([nom, lon, lat], rang) => {
      const ap = Math.min(1, Math.max(0, (e - 900 - dist(lon, lat) * 190) / 500));
      if (ap <= 0) return;
      const [x, y] = this.proj(lon, lat);
      const c = nom === 'Conakry';
      const rayon = c ? 6 : 4.5;
      const portee = Math.min(c ? 26 : 20, k * (c ? 0.4 : 0.34));
      ctx.strokeStyle = '#fcd116';
      ctx.lineWidth = c ? 2 : 1.7;
      for (let i = 0; i < 2; i++) {
        // Sans animation : un cercle fixe marque quand même chaque région
        const f = this.reduit ? 0.35 + i * 0.35 : (e / BATTEMENT + i / 2 + 8 - rang * DECALAGE) % 1;
        ctx.globalAlpha = ap * (1 - f) * 0.8;
        ctx.beginPath();
        ctx.arc(x, y, rayon + f * portee, 0, 7);
        ctx.stroke();
      }
      // Le point grossit un instant au départ de chaque cercle
      const battement = this.reduit ? 0 : Math.max(0, 1 - (((e / BATTEMENT + 8 - rang * DECALAGE) * 2) % 1) * 3);
      ctx.globalAlpha = ap;
      ctx.fillStyle = '#fcd116';
      ctx.beginPath();
      ctx.arc(x, y, rayon + battement * 1.6, 0, 7);
      ctx.fill();

      ctx.font = c ? `800 15px ${POLICE}` : `700 ${k < 55 ? 11 : 13}px ${POLICE}`;
      const lw = ctx.measureText(nom).width;
      const ecart = c ? 14 : 11;
      let gauche = c;
      if (gauche && x - ecart - lw < 2) gauche = false;
      if (!gauche && x + ecart + lw > W - 2) gauche = true;
      let tx = gauche ? x - ecart : x + ecart;
      let ty = c ? (gauche ? y - 14 : y + 28) : y + 4;
      ctx.textAlign = gauche ? 'right' : 'left';
      if (nom === 'Kindia') {
        // Mamou est juste à côté : le nom de Kindia passe dessous
        [tx, ty] = [x, y + 22];
        ctx.textAlign = 'center';
      }
      ctx.strokeStyle = '#0b2132';
      ctx.lineWidth = 4;
      ctx.strokeText(nom, tx, ty);
      ctx.fillStyle = c ? '#fcd116' : 'rgba(255,255,255,.88)';
      ctx.fillText(nom, tx, ty);
    });

    // Les cercles des nouveaux signalements, là où ils ont été envoyés
    this.pings = this.pings.filter((p) => e - p.t < 1400);
    for (const p of this.pings) {
      const f = (e - p.t) / 1400;
      const [x, y] = this.proj(p.lon, p.lat);
      ctx.globalAlpha = (1 - f) * 0.9;
      ctx.strokeStyle = p.c;
      ctx.lineWidth = 3 * (1 - f) + 0.5;
      ctx.beginPath();
      ctx.arc(x, y, 4 + f * 40, 0, 7);
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    if (!this.reduit && this.visible) this.image = requestAnimationFrame((t2) => this.dessiner(t2));
  }
}
