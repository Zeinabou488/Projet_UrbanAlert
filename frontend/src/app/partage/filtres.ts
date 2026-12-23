// ==========================================
// BARRE DE FILTRES DES SIGNALEMENTS
// Les filtres vivent dans l'adresse (?categorie=3&statut=en_cours...) :
// une recherche se partage par lien et survit au retour arrière.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, input, output, signal } from '@angular/core';
import { ParamMap } from '@angular/router';

import { Filtres } from '../core/modeles';
import { ReferentielStore } from '../core/referentiel';
import { Icone } from './icone';

const CLES = [
  'commune', 'categorie', 'statut', 'priorite', 'urgence', 'retard', 'perimetre', 'dossier', 'date_debut', 'date_fin', 'recherche', 'tri', 'page',
] as const;

/** Lit les filtres depuis les paramètres de l'adresse. */
export function lireFiltres(p: ParamMap): Filtres {
  const f: Filtres = {};
  for (const cle of CLES) {
    const v = p.get(cle);
    if (v === null || v === '') continue;
    if (cle === 'urgence' || cle === 'retard') f[cle] = v === '1' || v === 'true';
    else if (cle === 'perimetre') f.perimetre = v === 'tous' ? 'tous' : null;
    else if (cle === 'page') f.page = Math.max(1, Number(v) || 1);
    else (f as Record<string, unknown>)[cle] = v;
  }
  return f;
}

/** Paramètres d'adresse correspondant à des filtres (null = retiré). */
export function versParametres(f: Partial<Filtres>): Record<string, string | null> {
  const p: Record<string, string | null> = {};
  for (const cle of CLES) {
    if (!(cle in f)) continue;
    const v = f[cle];
    p[cle] = v === null || v === undefined || v === '' || v === false || (cle === 'page' && v === 1) ? null : v === true ? '1' : String(v);
  }
  return p;
}

/** Choix de l'ordre des résultats, placé sur la ligne du nombre de résultats. */
@Component({
  selector: 'ua-tri',
  template: `
    <label class="tri-resultats">
      <span class="mini">Trier</span>
      <select class="controle controle-sm" (change)="changer.emit(valeur($event))">
        <option value="">Pertinence</option>
        <option value="recents" [selected]="tri() === 'recents'">Plus récents</option>
        <option value="anciens" [selected]="tri() === 'anciens'">Plus anciens</option>
        <option value="votes" [selected]="tri() === 'votes'">Plus confirmés</option>
        @if (gestion()) { <option value="echeance" [selected]="tri() === 'echeance'">Échéance la plus proche</option> }
      </select>
    </label>
  `,
  styles: `
    :host { display: inline-flex; }
    .tri-resultats { display: inline-flex; align-items: center; gap: 0.4rem; white-space: nowrap; }
    .mini { font-size: var(--t-sm); font-weight: 600; color: var(--texte-2); }
    select { width: auto; }
    @media (max-width: 480px) { select { max-width: 9rem; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TriSignalements {
  readonly tri = input<string | null | undefined>(null);
  readonly gestion = input(false);
  readonly changer = output<string>();

  protected valeur(e: Event): string {
    return (e.target as HTMLSelectElement).value;
  }
}

@Component({
  selector: 'ua-filtres',
  imports: [Icone],
  template: `
    @let f = filtres();
    <div class="filtres" role="search">
      <div class="ligne-recherche">
        <label class="controle-icone recherche">
          <span class="lecteur-seul">Rechercher</span>
          <ua-icone nom="chercher" [taille]="18" />
          <input #champ type="search" class="controle" placeholder="Rechercher un problème, un quartier…"
            [value]="f.recherche ?? ''" (input)="taper(champ.value)" (keydown.enter)="valider(champ.value)" maxlength="100" />
        </label>
        <button type="button" class="btn btn-contour basculer" (click)="ouvert.set(!ouvert())" [attr.aria-expanded]="ouvert()" aria-controls="filtres-detail">
          <ua-icone nom="reglages" [taille]="18" />Filtres
          @if (nbActifs()) { <span class="compteur">{{ nbActifs() }}</span> }
        </button>
      </div>

      <div id="filtres-detail" class="detail" [class.ouvert]="ouvert()">
        <!-- Les menus, en colonnes de même largeur : quatre sur une ligne, ou deux par ligne -->
        <div class="choix">
          <label class="champ-filtre">
            <span class="lecteur-seul">Catégorie</span>
            <select class="controle controle-sm" [class.actif]="f.categorie" (change)="changer.emit({ categorie: valeur($event), page: 1 })">
              <option value="">Toutes les catégories</option>
              @for (c of referentiel.categories(); track c.id) { <option [value]="c.id" [selected]="egal(c.id, f.categorie)">{{ c.nom }}</option> }
            </select>
          </label>
          <label class="champ-filtre">
            <span class="lecteur-seul">Commune</span>
            <select class="controle controle-sm" [class.actif]="f.commune" (change)="changer.emit({ commune: valeur($event), page: 1 })">
              <option value="">Toutes les communes</option>
              @for (c of referentiel.communes(); track c.id) { <option [value]="c.id" [selected]="egal(c.id, f.commune)">{{ c.nom }}</option> }
            </select>
          </label>
          <label class="champ-filtre">
            <span class="lecteur-seul">Statut</span>
            <select class="controle controle-sm" [class.actif]="f.statut" (change)="changer.emit({ statut: valeur($event), page: 1 })">
              <option value="">Tous les statuts</option>
              @for (s of statuts(); track s.code) { <option [value]="s.code" [selected]="s.code === f.statut">{{ s.libelle }}</option> }
            </select>
          </label>
          @if (gestion()) {
            <label class="champ-filtre">
              <span class="lecteur-seul">Priorité</span>
              <select class="controle controle-sm" [class.actif]="f.priorite" (change)="changer.emit({ priorite: valeur($event), page: 1 })">
                <option value="">Toutes les priorités</option>
                @for (p of referentiel.priorites(); track p.code) { <option [value]="p.code" [selected]="p.code === f.priorite">Priorité {{ p.libelle.toLowerCase() }}</option> }
              </select>
            </label>
          } @else {
            <!-- Liste publique : la puce prend la 4e case, à côté des statuts -->
            <button type="button" class="puce urgence" [attr.aria-pressed]="!!f.urgence" (click)="changer.emit({ urgence: !f.urgence, page: 1 })">
              <ua-icone nom="sirene" [taille]="16" />Urgences
            </button>
          }
        </div>

        <!-- Période et puces, alignées à gauche ; le tri est sur la ligne des résultats -->
        @if (gestion() || nbActifs()) {
          <div class="options">
            @if (gestion()) {
              <span class="periode" role="group" aria-label="Période de signalement">
                <label class="champ-filtre date">
                  <span class="mini">Du</span>
                  <input type="date" class="controle controle-sm" [class.actif]="f.date_debut" [value]="f.date_debut ?? ''" (change)="changer.emit({ date_debut: valeur($event), page: 1 })" />
                </label>
                <label class="champ-filtre date">
                  <span class="mini">au</span>
                  <input type="date" class="controle controle-sm" [class.actif]="f.date_fin" [value]="f.date_fin ?? ''" (change)="changer.emit({ date_fin: valeur($event), page: 1 })" />
                </label>
              </span>
            }
            @if (gestion()) {
              <button type="button" class="puce urgence" [attr.aria-pressed]="!!f.urgence" (click)="changer.emit({ urgence: !f.urgence, page: 1 })">
                <ua-icone nom="sirene" [taille]="16" />Urgences
              </button>
              <button type="button" class="puce urgence" [attr.aria-pressed]="!!f.retard" (click)="changer.emit({ retard: !f.retard, page: 1 })">
                <ua-icone nom="echeance" [taille]="16" />En retard
              </button>
            }
            @if (nbActifs()) {
              <button type="button" class="btn btn-fantome btn-sm effacer" (click)="effacer(champ)">
                <ua-icone nom="croix" [taille]="16" />Effacer les filtres
              </button>
            }
          </div>
        }
      </div>
    </div>
  `,
  styleUrl: './filtres.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BarreFiltres {
  protected readonly referentiel = inject(ReferentielStore);
  readonly filtres = input.required<Filtres>();
  readonly gestion = input(false);
  readonly changer = output<Partial<Filtres>>();

  protected readonly ouvert = signal(false);
  private minuteur?: ReturnType<typeof setTimeout>;

  protected readonly statuts = computed(() => (this.gestion() ? this.referentiel.statuts() : this.referentiel.statutsPublics()));

  protected readonly nbActifs = computed(() => {
    const f = this.filtres();
    return [f.categorie, f.commune, f.statut, f.priorite, f.urgence, f.retard, f.date_debut, f.date_fin, f.recherche].filter(Boolean).length;
  });

  constructor() {
    inject(DestroyRef).onDestroy(() => clearTimeout(this.minuteur));
  }

  protected egal(id: number, valeur: unknown): boolean {
    return valeur !== null && valeur !== undefined && String(id) === String(valeur);
  }

  protected valeur(e: Event): string {
    return (e.target as HTMLSelectElement | HTMLInputElement).value;
  }

  protected taper(texte: string) {
    clearTimeout(this.minuteur);
    this.minuteur = setTimeout(() => this.valider(texte), 380);
  }

  protected valider(texte: string) {
    clearTimeout(this.minuteur);
    const propre = texte.trim();
    if (propre !== (this.filtres().recherche ?? '')) this.changer.emit({ recherche: propre, page: 1 });
  }

  protected effacer(champ: HTMLInputElement) {
    champ.value = '';
    this.changer.emit({
      categorie: null, commune: null, statut: null, priorite: null, urgence: null, retard: null,
      date_debut: null, date_fin: null, recherche: null, page: 1,
    });
  }
}
