// ==========================================
// RÉFÉRENTIEL : régions, communes, catégories, statuts...
// Chargé une seule fois, puis disponible partout en signal.
// ==========================================

import { Injectable, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Api } from './api';
import { Position, Referentiel } from './modeles';

const KM_PAR_DEGRE = 111.2;

/** Distance approchée en km (suffit pour comparer des villes) */
function km(a: Position, b: Position): number {
  const dx = (a.lng - b.lng) * KM_PAR_DEGRE * Math.cos((a.lat * Math.PI) / 180);
  return Math.hypot(dx, (a.lat - b.lat) * KM_PAR_DEGRE);
}

@Injectable({ providedIn: 'root' })
export class ReferentielStore {
  private readonly api = inject(Api);
  private readonly _donnees = signal<Referentiel | null>(null);
  private chargement: Promise<Referentiel> | null = null;

  readonly donnees = this._donnees.asReadonly();
  readonly regions = computed(() => this._donnees()?.regions ?? []);
  readonly communes = computed(() => this._donnees()?.communes ?? []);
  /** Lot 11 : les communes rangées par région, pour les listes de choix */
  readonly communesParRegion = computed(() =>
    this.regions().map((r) => ({ ...r, communes: this.communes().filter((c) => c.region === r.id) })),
  );
  readonly categories = computed(() => this._donnees()?.categories ?? []);
  readonly statuts = computed(() => this._donnees()?.statuts ?? []);
  readonly statutsPublics = computed(() => this.statuts().filter((s) => s.code !== 'rejete'));
  readonly priorites = computed(() => this._donnees()?.priorites ?? []);
  readonly roles = computed(() => this._donnees()?.roles ?? []);

  charger(): Promise<Referentiel> {
    this.chargement ??= firstValueFrom(this.api.referentiel()).then((r) => {
      this._donnees.set(r);
      return r;
    });
    this.chargement.catch(() => (this.chargement = null));
    return this.chargement;
  }

  /** Lot 8 : après un changement de services ou de types (page Services). */
  recharger(): Promise<Referentiel> {
    this.chargement = null;
    return this.charger();
  }

  categorie(id: number | null | undefined) {
    return this.categories().find((c) => c.id === id);
  }

  quartiers(communeId: number | null | undefined) {
    return this.commune(communeId)?.quartiers ?? [];
  }

  commune(id: number | null | undefined) {
    return this.communes().find((c) => c.id === id);
  }

  region(id: number | null | undefined) {
    return this.regions().find((r) => r.id === id);
  }

  /** Commune dont le centre est le plus près d'un point (repère posé sur la carte) */
  communeLaPlusProche(point: Position) {
    return this.communes().reduce<{ id: number; nom: string; km: number } | null>((proche, c) => {
      const distance = km(point, c);
      return !proche || distance < proche.km ? { id: c.id, nom: c.nom, km: distance } : proche;
    }, null);
  }

  /** Zone qui contient toutes les communes d'une région, pour cadrer une carte */
  zoneRegion(id: number | null | undefined): { lat: number; lng: number; rayon_m: number; limites: [[number, number], [number, number]] } | null {
    const communes = this.communes().filter((c) => c.region === id);
    if (!communes.length) return null;
    const lats = communes.map((c) => c.lat);
    const lngs = communes.map((c) => c.lng);
    const [sud, nord, ouest, est] = [Math.min(...lats), Math.max(...lats), Math.min(...lngs), Math.max(...lngs)];
    const centre = { lat: (sud + nord) / 2, lng: (ouest + est) / 2 };
    const rayon = Math.max(...communes.map((c) => km(centre, c)));
    // 0,05° : environ 5 km autour des communes
    return { ...centre, rayon_m: Math.round((rayon + 6) * 1000), limites: [[sud - 0.05, ouest - 0.05], [nord + 0.05, est + 0.05]] };
  }

  /** Une commune et ses quartiers */
  zoneCommune(id: number | null | undefined): { lat: number; lng: number; rayon_m: number } | null {
    const c = this.commune(id);
    return c ? { lat: c.lat, lng: c.lng, rayon_m: 2500 } : null;
  }
}
