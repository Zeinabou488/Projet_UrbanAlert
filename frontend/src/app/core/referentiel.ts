// ==========================================
// RÉFÉRENTIEL : communes, catégories, statuts...
// Chargé une seule fois, puis disponible partout en signal.
// ==========================================

import { Injectable, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Api } from './api';
import { Referentiel } from './modeles';

@Injectable({ providedIn: 'root' })
export class ReferentielStore {
  private readonly api = inject(Api);
  private readonly _donnees = signal<Referentiel | null>(null);
  private chargement: Promise<Referentiel> | null = null;

  readonly donnees = this._donnees.asReadonly();
  readonly communes = computed(() => this._donnees()?.communes ?? []);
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
    return this.communes().find((c) => c.id === communeId)?.quartiers ?? [];
  }
}
