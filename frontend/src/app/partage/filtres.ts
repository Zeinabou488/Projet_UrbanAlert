// ==========================================
// BARRE DE FILTRES DES SIGNALEMENTS
// Les filtres vivent dans l'adresse (?categorie=3&statut=en_cours...) :
// une recherche se partage par lien et survit au retour arrière.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, input, output, signal } from '@angular/core';
import { ParamMap } from '@angular/router';

import { Filtres } from '../core/modeles';
import { ReferentielStore } from '../core/referentiel';
import { Session } from '../core/session';
import { enGuinee } from './guinee';
import { Icone } from './icone';
import { ChoixPeriode } from './periode';

const CLES = [
  'region', 'commune', 'quartier', 'lat', 'lng', 'rayon', 'categorie', 'sous_categorie', 'statut', 'priorite', 'urgence', 'retard', 'perimetre', 'dossier', 'date_debut', 'date_fin', 'recherche', 'tri', 'page',
] as const;

/** Lot 7 : rayons de « près de moi » (Q10) */
export const RAYONS_PRES = [
  { valeur: 100, libelle: '100 m' },
  { valeur: 500, libelle: '500 m' },
  { valeur: 1000, libelle: '1 km' },
];

/**
 * Lot 11 : un seul menu pour le lieu, régions et communes ensemble. Valeur
 * « r7 » (toute la région) ou « c12 » (une commune), vide pour tout le pays.
 */
export function valeurLieu(f: { region?: unknown; commune?: unknown }): string {
  return f.commune ? `c${f.commune}` : f.region ? `r${f.region}` : '';
}

export function lireLieu(valeur: string): { region: number | null; commune: number | null } {
  const id = Number(valeur.slice(1)) || null;
  return { region: valeur[0] === 'r' ? id : null, commune: valeur[0] === 'c' ? id : null };
}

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
  imports: [Icone, ChoixPeriode],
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
        @if (!gestion()) {
          <button type="button" class="btn btn-contour pres-de-moi" [attr.aria-pressed]="!!f.rayon" (click)="f.rayon ? retirerPres() : presDeMoi()"
            [disabled]="localisation() === 'recherche'" title="Les signalements autour de vous">
            @if (localisation() === 'recherche') { <span class="rouage"></span> } @else { <ua-icone nom="localiser" [taille]="18" /> }
            <span class="libelle-pres">Près de moi</span>
          </button>
        }
        <button type="button" class="btn btn-contour basculer" (click)="ouvert.set(!ouvert())" [attr.aria-expanded]="ouvert()" aria-controls="filtres-detail">
          <ua-icone nom="reglages" [taille]="18" />Filtres
          @if (nbActifs()) { <span class="compteur">{{ nbActifs() }}</span> }
        </button>
      </div>

      <!-- Lot 7 : « près de moi », rayon de 100 m à 1 km -->
      @if (f.rayon) {
        <div class="pres" role="group" aria-label="Rayon autour de votre position">
          <span class="mini"><ua-icone nom="localiser" [taille]="16" />Autour de vous :</span>
          @for (r of rayons; track r.valeur) {
            <button type="button" class="puce" [attr.aria-pressed]="+f.rayon === r.valeur" (click)="changer.emit({ rayon: r.valeur, page: 1 })">{{ r.libelle }}</button>
          }
          <button type="button" class="btn btn-fantome btn-sm" (click)="retirerPres()"><ua-icone nom="croix" [taille]="15" />Retirer</button>
        </div>
      } @else if (localisation() === 'refus') {
        <p class="message-pres" role="alert"><ua-icone nom="info" [taille]="16" />Position indisponible : autorisez la localisation dans le navigateur, ou choisissez une région ou une commune dans les filtres.</p>
      } @else if (localisation() === 'hors_zone') {
        <p class="message-pres" role="alert"><ua-icone nom="info" [taille]="16" />Vous semblez être hors de Guinée : choisissez une région ou une commune dans les filtres.</p>
      }

      <div id="filtres-detail" class="detail" [class.ouvert]="ouvert()">
        <!-- Les menus, en colonnes de même largeur : quatre sur une ligne, ou deux par ligne -->
        <div class="choix">
          <!-- Lot 9 : dans son service, un agent choisit parmi les types de problème du service -->
          @if (parType()) {
            <label class="champ-filtre">
              <span class="lecteur-seul">Type de problème</span>
              <select class="controle controle-sm" [class.actif]="f.sous_categorie" (change)="changer.emit({ sous_categorie: valeur($event), page: 1 })">
                <option value="">Tous les types</option>
                @for (t of types(); track t.id) { <option [value]="t.id" [selected]="egal(t.id, f.sous_categorie)">{{ t.nom }}</option> }
              </select>
            </label>
          } @else {
            <label class="champ-filtre">
              <span class="lecteur-seul">Catégorie</span>
              <select class="controle controle-sm" [class.actif]="f.categorie" (change)="changer.emit({ categorie: valeur($event), page: 1 })">
                <option value="">Toutes les catégories</option>
                @for (c of referentiel.categories(); track c.id) { <option [value]="c.id" [selected]="egal(c.id, f.categorie)">{{ c.nom }}</option> }
              </select>
            </label>
          }
          <label class="champ-filtre">
            <span class="lecteur-seul">Région ou commune</span>
            <select class="controle controle-sm" [class.actif]="f.commune || f.region" (change)="changerLieu(valeur($event))">
              <option value="">Toute la Guinée</option>
              @for (r of referentiel.communesParRegion(); track r.id) {
                <optgroup [label]="r.nom">
                  <option [value]="'r' + r.id" [selected]="!f.commune && egal(r.id, f.region)">Région de {{ r.nom }}</option>
                  @for (c of r.communes; track c.id) { <option [value]="'c' + c.id" [selected]="egal(c.id, f.commune)">{{ c.nom }}</option> }
                </optgroup>
              }
            </select>
          </label>
          <label class="champ-filtre">
            <span class="lecteur-seul">Statut</span>
            <select class="controle controle-sm" [class.actif]="f.statut" (change)="changer.emit({ statut: valeur($event), page: 1 })">
              <option value="">Tous les statuts</option>
              <option value="ouverts" [selected]="f.statut === 'ouverts'">En attente ou en cours</option>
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
            <!-- Lot 7 : un quartier de la commune choisie -->
            @if (f.commune && quartiers().length) {
              <label class="champ-filtre quartier">
                <span class="mini">Quartier</span>
                <select class="controle controle-sm" [class.actif]="f.quartier" (change)="changer.emit({ quartier: valeur($event), page: 1 })">
                  <option value="">Tous les quartiers</option>
                  @for (q of quartiers(); track q.id) { <option [value]="q.id" [selected]="egal(q.id, f.quartier)">{{ q.nom }}</option> }
                </select>
              </label>
            }
            @if (gestion()) {
              <!-- Lot 9 : périodes rapides et calendrier aux couleurs du site -->
              <ua-periode etiquette="Période de signalement" vide="Toutes les dates" [debut]="f.date_debut" [fin]="f.date_fin"
                (changer)="changer.emit({ date_debut: $event.debut, date_fin: $event.fin, page: 1 })" />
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
  protected readonly rayons = RAYONS_PRES;
  /** Lot 7 : recherche de la position pour « près de moi » */
  protected readonly localisation = signal<'inactif' | 'recherche' | 'refus' | 'hors_zone'>('inactif');
  protected readonly quartiers = computed(() => {
    const commune = Number(this.filtres().commune);
    return commune ? this.referentiel.quartiers(commune) : [];
  });

  protected readonly statuts = computed(() => (this.gestion() ? this.referentiel.statuts() : this.referentiel.statutsPublics()));

  /** Lot 9 : « Tous les types » pour un membre de service qui regarde son service */
  private readonly session = inject(Session);
  protected readonly parType = computed(() => this.gestion() && this.session.membreService() && this.filtres().perimetre !== 'tous');
  protected readonly types = computed(() => this.referentiel.categorie(this.session.service()?.id)?.sous_categories ?? []);

  protected readonly nbActifs = computed(() => {
    const f = this.filtres();
    return [f.categorie, f.sous_categorie, f.region, f.commune, f.quartier, f.rayon, f.statut, f.priorite, f.urgence, f.retard, f.date_debut, f.date_fin, f.recherche].filter(Boolean).length;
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

  protected changerLieu(valeur: string) {
    this.changer.emit({ ...lireLieu(valeur), quartier: null, page: 1 });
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
      categorie: null, sous_categorie: null, region: null, commune: null, quartier: null, lat: null, lng: null, rayon: null, statut: null, priorite: null,
      urgence: null, retard: null, date_debut: null, date_fin: null, recherche: null, page: 1,
    });
  }

  /** Lot 7 : position du téléphone, puis les signalements à moins de 500 m */
  presDeMoi(rayon = 500) {
    if (!('geolocation' in navigator)) {
      this.localisation.set('refus');
      return;
    }
    this.localisation.set('recherche');
    navigator.geolocation.getCurrentPosition(
      (p) => {
        const { latitude: lat, longitude: lng } = p.coords;
        if (!enGuinee({ lat, lng })) {
          this.localisation.set('hors_zone');
          return;
        }
        this.localisation.set('inactif');
        this.changer.emit({ lat: +lat.toFixed(5), lng: +lng.toFixed(5), rayon, page: 1 });
      },
      () => this.localisation.set('refus'),
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 },
    );
  }

  protected retirerPres() {
    this.localisation.set('inactif');
    this.changer.emit({ lat: null, lng: null, rayon: null, page: 1 });
  }
}
