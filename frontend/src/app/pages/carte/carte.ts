// ==========================================
// CARTE PLEIN ÉCRAN
// Seule la zone affichée est chargée ; avec beaucoup de signalements,
// le serveur regroupe les points proches (pastilles chiffrées).
// Filtres par catégorie et statut appliqués par le serveur.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, effect, inject, signal, untracked } from '@angular/core';
import { ActivatedRoute, ParamMap, RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';

import { Api } from '../../core/api';
import { CodeStatut, GroupeCarte, PointCarte, Position, ZoneCarte } from '../../core/modeles';
import { Session } from '../../core/session';
import { ReferentielStore } from '../../core/referentiel';
import { Carte } from '../../partage/carte';
import { Icone, iconeCategorie } from '../../partage/icone';
import { PlurielPipe } from '../../partage/outils';

/** Vue de départ passée dans l'adresse, si elle est plausible (Conakry, zoom 10 à 18). */
function lireVue(p: ParamMap): { centre: Position; zoom: number } | null {
  const lat = Number(p.get('lat'));
  const lng = Number(p.get('lng'));
  const zoom = Math.round(Number(p.get('zoom') ?? 15));
  if (!p.has('lat') || !p.has('lng') || !Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  if (lat < 9 || lat > 10.5 || lng < -14.5 || lng > -13) return null;
  return { centre: { lat, lng }, zoom: Number.isFinite(zoom) ? Math.min(18, Math.max(10, zoom)) : 15 };
}

@Component({
  selector: 'ua-page-carte',
  imports: [RouterLink, Carte, Icone, PlurielPipe],
  template: `
    <div class="plein-ecran">
      <ua-carte class="carte" coinZoom="topright" [points]="points()" [groupes]="groupes()" [animer]="true"
        [ajuster]="premierChargement() && !vueDemandee" [centre]="vueDemandee?.centre ?? null" [zoom]="vueDemandee?.zoom ?? 12"
        (zoneChange)="zone.set($event)" libelle="Carte de tous les signalements" />

      <section class="panneau-filtres" [class.replie]="replie()" aria-label="Filtres de la carte">
        <header>
          <div>
            <h1>Carte des signalements</h1>
            <p class="texte-2 petit chiffres" aria-live="polite">
              @if (chargement()) { Chargement… } @else { {{ total() | pluriel: 'signalement' }} dans cette zone }
            </p>
          </div>
          <button type="button" class="btn btn-fantome btn-icone btn-sm" (click)="replie.set(!replie())" [attr.aria-expanded]="!replie()"
            [attr.aria-label]="replie() ? 'Afficher les filtres' : 'Masquer les filtres'">
            <ua-icone [nom]="replie() ? 'reglages' : 'chevron-bas'" [taille]="18" />
          </button>
        </header>

        @if (!replie()) {
          <div class="corps" animate.enter="entree-fondu">
            <div class="groupe" role="group" aria-label="Statut">
              @for (s of statuts; track s.code) {
                <button type="button" class="puce" [attr.aria-pressed]="statut() === s.code" (click)="statut.set(statut() === s.code ? null : s.code)">
                  {{ s.libelle }}
                </button>
              }
              <button type="button" class="puce urgence" [attr.aria-pressed]="urgences()" (click)="urgences.set(!urgences())">
                <ua-icone nom="sirene" [taille]="15" />Urgences
              </button>
            </div>

            <ul class="categories">
              @for (c of referentiel.categories(); track c.id) {
                <li>
                  <label [style.--c]="c.couleur">
                    <input type="checkbox" [checked]="!masquees().has(c.id)" (change)="basculer(c.id)" />
                    <span class="pastille"><ua-icone [nom]="iconeCat(c.icone)" [taille]="15" /></span>
                    <span class="nom">{{ c.nom }}</span>
                    <span class="nb chiffres">{{ parCategorie()[c.id] ?? 0 }}</span>
                    <span class="lecteur-seul">signalements</span>
                  </label>
                </li>
              }
            </ul>
            <div class="pied">
              <button type="button" class="btn btn-fantome btn-sm" (click)="reinitialiser()">Tout afficher</button>
              @if (session.peutSignaler()) {
                <a routerLink="/signaler" class="btn btn-signal btn-sm"><ua-icone nom="plus" [taille]="16" [epaisseur]="2.6" />Signaler</a>
              }
            </div>
          </div>
        }
      </section>
    </div>
  `,
  styleUrl: './carte.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageCarte {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly iconeCat = iconeCategorie;

  protected readonly points = signal<PointCarte[]>([]);
  protected readonly groupes = signal<GroupeCarte[]>([]);
  protected readonly total = signal(0);
  protected readonly parCategorie = signal<Record<string, number>>({});
  protected readonly chargement = signal(true);
  protected readonly zone = signal<ZoneCarte | undefined>(undefined);
  private requete?: Subscription;
  protected readonly statut = signal<CodeStatut | null>(null);
  protected readonly urgences = signal(false);
  protected readonly masquees = signal(new Set<number>());
  protected readonly replie = signal(window.matchMedia('(max-width: 640px)').matches);
  protected readonly premierChargement = signal(true);
  /** Ouverte depuis une pastille de l'accueil : ?lat=&lng=&zoom= */
  protected readonly vueDemandee = lireVue(inject(ActivatedRoute).snapshot.queryParamMap);

  protected readonly statuts: { code: CodeStatut; libelle: string }[] = [
    { code: 'en_attente', libelle: 'En attente' },
    { code: 'en_cours', libelle: 'En cours' },
    { code: 'resolu', libelle: 'Résolus' },
  ];

  constructor() {
    // Rechargé à chaque déplacement de la carte ou changement de filtre
    effect(() => {
      const zone = this.zone();
      const statut = this.statut();
      const urgence = this.urgences();
      const masquees = this.masquees();
      untracked(() => this.charger(zone, statut, urgence, masquees));
    });
    inject(DestroyRef).onDestroy(() => this.requete?.unsubscribe());
  }

  private charger(zone: ZoneCarte | undefined, statut: CodeStatut | null, urgence: boolean, masquees: Set<number>) {
    const categories = masquees.size
      ? this.referentiel.categories().map((c) => c.id).filter((id) => !masquees.has(id))
      : null;
    this.requete?.unsubscribe();
    this.chargement.set(true);
    this.requete = this.api.carte({ statut, urgence }, zone, categories).subscribe({
      next: (r) => {
        this.points.set(r.points);
        this.groupes.set(r.groupes);
        this.total.set(r.total);
        this.parCategorie.set(r.par_categorie);
        this.chargement.set(false);
        // Recadrage au premier affichage seulement : déplacer ou filtrer ne fait pas « sauter » la vue
        if (this.premierChargement()) setTimeout(() => this.premierChargement.set(false), 50);
      },
      error: () => this.chargement.set(false),
    });
  }

  protected basculer(id: number) {
    this.masquees.update((s) => {
      const copie = new Set(s);
      if (copie.has(id)) copie.delete(id);
      else copie.add(id);
      return copie;
    });
  }

  protected reinitialiser() {
    this.statut.set(null);
    this.urgences.set(false);
    this.masquees.set(new Set());
  }
}
