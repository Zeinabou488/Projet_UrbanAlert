// ==========================================
// FEUILLE DE TOURNÉE (lot 6 bis)
// Les dossiers cochés dans la file, rangés dans un ordre de passage
// (le plus proche d'abord, puis l'ordre est amélioré pour éviter les
// allers-retours). Carte avec les arrêts numérotés, liste imprimable et
// PDF avec un QR code par arrêt : scanné sur place, il ouvre la fiche du
// dossier (« Je suis sur place »). Distances à vol d'oiseau : pas
// d'itinéraire routier.
// ==========================================

import {
  ChangeDetectionStrategy, Component, DestroyRef, ElementRef, afterRenderEffect, computed, effect, inject, input, signal, untracked, viewChild,
} from '@angular/core';
import { RouterLink } from '@angular/router';
import * as L from 'leaflet';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, Tournee } from '../../core/modeles';
import { BadgeStatut, PuceCategorie } from '../../partage/badges';
import { CENTRE_GUINEE, GUINEE, ZOOM_LE_PLUS_LOIN, ZOOM_MIN_GUINEE, poserFond } from '../../partage/carte';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { DateLonguePipe } from '../../partage/outils';

/** 850 m, 4,2 km */
export function distanceLisible(metres: number | null): string {
  if (metres === null) return '';
  if (metres < 1000) return `${Math.round(metres / 10) * 10} m`;
  return `${(metres / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} km`;
}

@Component({
  selector: 'ua-page-tournee',
  imports: [RouterLink, BadgeStatut, PuceCategorie, EtatVide, MessageErreur, Icone, DateLonguePipe],
  template: `
    <nav class="fil" aria-label="Fil d'Ariane">
      <a routerLink="/gestion/signalements"><ua-icone nom="fleche-gauche" [taille]="17" />Signalements</a>
      <span aria-hidden="true">/</span>
      <span>Feuille de tournée</span>
    </nav>

    @if (erreur(); as e) {
      @if (!numeros().length) {
        <ua-etat-vide icone="tournee" titre="Aucun dossier choisi" texte="Cochez les dossiers à visiter dans la file, puis « Feuille de tournée ».">
          <a routerLink="/gestion/signalements" class="btn btn-encre">Aller à la file</a>
        </ua-etat-vide>
      } @else {
        <ua-erreur [message]="e" (reessayer)="charger()" />
      }
    } @else if (tournee(); as t) {
      <header class="tete-gestion tete">
        <div>
          <h1>Feuille de tournée</h1>
          <p class="texte-2">
            {{ t.service }} · {{ t.arrets.length }} arrêt{{ t.arrets.length > 1 ? 's' : '' }}
            @if (t.distance_totale) { · environ {{ distance(t.distance_totale) }} à vol d'oiseau }
            · établie le {{ maintenant | dateLongue }}
          </p>
        </div>
        <div class="boutons">
          <a class="btn btn-encre" [href]="lienPdf()" download><ua-icone nom="dossier" [taille]="17" />PDF avec QR codes</a>
          <button type="button" class="btn btn-contour" (click)="imprimer()"><ua-icone nom="imprimer" [taille]="17" />Imprimer</button>
        </div>
      </header>

      @if (t.ignores) {
        <p class="bandeau">
          <ua-icone nom="info" [taille]="18" />
          {{ t.ignores }} dossier{{ t.ignores > 1 ? 's' : '' }} choisi{{ t.ignores > 1 ? 's' : '' }} ne relève{{ t.ignores > 1 ? 'nt' : '' }} pas de votre service : hors de la tournée.
        </p>
      }
      @if (sansPosition()) {
        <p class="bandeau">
          <ua-icone nom="repere" [taille]="18" />
          {{ sansPosition() }} dossier{{ sansPosition() > 1 ? 's' : '' }} sans position GPS, placé{{ sansPosition() > 1 ? 's' : '' }} en fin de liste.
        </p>
      }

      <div class="grille">
        <div class="panneau carte-cadre">
          <div #zone class="zone" role="application" aria-label="Carte des arrêts de la tournée"></div>
        </div>

        <ol class="arrets">
          @for (a of t.arrets; track a.id) {
            <li class="panneau arret">
              <span class="rang" [class.sans-gps]="!a.position" aria-hidden="true">{{ a.rang }}</span>
              <div class="corps">
                <p class="ligne-titre">
                  <span class="lecteur-seul">Arrêt {{ a.rang }} :</span>
                  <a [routerLink]="['/gestion/signalements', a.id]" class="titre">N° {{ a.id }} · {{ a.titre }}</a>
                </p>
                <p class="texte-2 petit">
                  <ua-categorie [categorie]="a.categorie" [compact]="true" /> {{ a.sous_categorie.nom }}
                  · {{ a.quartier.nom }}, {{ a.commune.nom }}@if (a.adresse) { · {{ a.adresse }} }
                </p>
                <p class="meta">
                  <ua-statut [statut]="a.statut" />
                  @if (a.urgence) { <span class="urgent">Urgent</span> }
                  @if (a.distance !== null && a.rang > 1) { <span class="texte-3 petit">{{ distance(a.distance) }} depuis l'arrêt {{ a.rang - 1 }}</span> }
                  @if (!a.position) { <span class="texte-3 petit">Sans position GPS</span> }
                  @if (a.prise_en_charge; as p) { <span class="texte-3 petit">Suivi par {{ p.nom }}</span> }
                </p>
                <p class="cases" aria-hidden="true">☐ Fait &nbsp;&nbsp; ☐ Pas fait &nbsp;&nbsp; Remarque : ______________________</p>
              </div>
            </li>
          }
        </ol>
      </div>
    } @else {
      <p class="chargement texte-2"><span class="rouage"></span>Calcul de l'ordre de passage…</p>
    }
  `,
  styles: `
    :host { display: block; }
    .fil { display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem; font-size: var(--t-sm); }
    .fil a { display: inline-flex; align-items: center; gap: 0.3rem; color: var(--texte-2); font-weight: 700; text-decoration: none; }
    .tete { display: flex; align-items: flex-end; justify-content: space-between; flex-wrap: wrap; gap: 1rem; }
    .boutons { display: flex; flex-wrap: wrap; gap: 0.5rem; }
    .bandeau { display: flex; align-items: center; gap: 0.5rem; margin: 0 0 0.75rem; padding: 0.6rem 0.9rem; border-radius: var(--r-m);
      background: var(--surface-2); font-size: var(--t-sm); }
    .grille { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; align-items: start; }
    @media (min-width: 1100px) { .grille { grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr); } .carte-cadre { position: sticky; top: 1rem; } }
    .carte-cadre { position: relative; height: min(70vh, 560px); min-height: 320px; overflow: hidden; }
    .zone { position: absolute; inset: 0; }
    .arrets { display: flex; flex-direction: column; gap: 0.6rem; margin: 0; padding: 0; list-style: none; }
    .arret { display: grid; grid-template-columns: auto 1fr; gap: 0.8rem; padding: 0.85rem 1rem; break-inside: avoid; }
    .rang { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; background: var(--mangrove, #009460);
      color: #fff; font-weight: 800; font-variant-numeric: tabular-nums; }
    .rang.sans-gps { background: var(--texte-3); }
    .corps { min-width: 0; display: flex; flex-direction: column; gap: 0.3rem; }
    .corps p { margin: 0; }
    .titre { font-weight: 700; color: var(--texte); text-decoration: none; overflow-wrap: anywhere; }
    .titre:hover { text-decoration: underline; }
    .meta { display: flex; flex-wrap: wrap; align-items: center; gap: 0.3rem 0.7rem; }
    .urgent { color: var(--laterite-texte); font-size: var(--t-xs); font-weight: 800; }
    .cases { display: none; font-size: var(--t-sm); }
    .chargement { display: flex; align-items: center; gap: 0.6rem; }
    :host ::ng-deep .arret-carte { display: grid; place-items: center; width: 28px; height: 28px; border: 2px solid #fff; border-radius: 50%;
      background: #009460; color: #fff; font: 800 13px/1 system-ui, sans-serif; box-shadow: 0 2px 6px rgb(0 0 0 / 0.35); }
    @media print {
      .fil, .boutons, .bandeau, .carte-cadre { display: none !important; }
      .grille { display: block; }
      .arret { border: 1px solid #999; box-shadow: none; margin-bottom: 0.4rem; }
      .cases { display: block; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageTournee {
  /** ?ids=12,15,40 (liaison des paramètres de route) */
  readonly ids = input<string>('');

  private readonly api = inject(Api);
  private readonly zone = viewChild<ElementRef<HTMLDivElement>>('zone');

  protected readonly tournee = signal<Tournee | null>(null);
  protected readonly erreur = signal('');
  protected readonly maintenant = new Date().toISOString();
  protected readonly distance = distanceLisible;

  protected readonly numeros = computed(() =>
    (this.ids() ?? '').split(',').map((x) => Number(x.trim())).filter((n) => Number.isInteger(n) && n > 0),
  );
  protected readonly lienPdf = computed(() => this.api.urlTourneePdf(this.numeros()));
  protected readonly sansPosition = computed(() => this.tournee()?.arrets.filter((a) => !a.position).length ?? 0);

  private carte?: L.Map;

  constructor() {
    inject(DestroyRef).onDestroy(() => this.carte?.remove());
    // Les numéros arrivent avec la route (après le constructeur)
    effect(() => {
      this.numeros();
      untracked(() => void this.charger());
    });
    afterRenderEffect(() => {
      const t = this.tournee();
      const zone = this.zone()?.nativeElement;
      if (t && zone && !this.carte) this.dessiner(zone, t);
    });
  }

  protected async charger() {
    this.erreur.set('');
    this.tournee.set(null);
    this.carte?.remove();
    this.carte = undefined;
    if (!this.numeros().length) {
      this.erreur.set('Aucun dossier choisi.');
      return;
    }
    try {
      this.tournee.set(await firstValueFrom(this.api.tournee(this.numeros())));
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  protected imprimer() {
    window.print();
  }

  private dessiner(zone: HTMLDivElement, t: Tournee) {
    this.carte = L.map(zone, {
      center: CENTRE_GUINEE, zoom: ZOOM_MIN_GUINEE, minZoom: ZOOM_LE_PLUS_LOIN, maxBounds: GUINEE.pad(0.4), maxBoundsViscosity: 0.8,
    });
    poserFond(this.carte, true);
    this.carte.attributionControl.setPrefix(false);
    const points: L.LatLngTuple[] = [];
    for (const a of t.arrets) {
      if (!a.position) continue;
      const point: L.LatLngTuple = [a.position.lat, a.position.lng];
      points.push(point);
      L.marker(point, {
        icon: L.divIcon({ className: '', html: `<span class="arret-carte">${a.rang}</span>`, iconSize: [28, 28], iconAnchor: [14, 14] }),
        title: `Arrêt ${a.rang} : N° ${a.id}`,
        keyboard: false,
      }).addTo(this.carte);
    }
    if (points.length > 1) {
      L.polyline(points, { color: '#0f2a3d', weight: 3, opacity: 0.7, dashArray: '6 6' }).addTo(this.carte);
    }
    if (points.length) this.carte.fitBounds(L.latLngBounds(points).pad(0.15), { maxZoom: 16 });
  }
}
