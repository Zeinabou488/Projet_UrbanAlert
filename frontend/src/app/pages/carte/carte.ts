// ==========================================
// CARTE PLEIN ÉCRAN
// Seule la zone affichée est chargée ; avec beaucoup de signalements,
// le serveur regroupe les points proches (pastilles chiffrées).
// Filtres par catégorie et statut appliqués par le serveur.
// Lot 11 : tout le pays au départ ; « Aller à » rapproche la carte d'une
// région ou d'une commune (?region= depuis la carte de l'accueil).
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, effect, inject, signal, untracked } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Subscription, firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { AnnonceTravaux, CodeStatut, GroupeCarte, PointCarte, ZoneCarte } from '../../core/modeles';
import { Session } from '../../core/session';
import { ReferentielStore } from '../../core/referentiel';
import { Carte, CercleCarte, ZoneACadrer, lireVue } from '../../partage/carte';
import { PointChaleur } from '../../partage/chaleur';
import { lireLieu, valeurLieu } from '../../partage/filtres';
import { Icone, iconeCategorie } from '../../partage/icone';
import { PlurielPipe } from '../../partage/outils';

/** Cercle qui contient tout le pays */
const PAYS: ZoneACadrer = { lat: 9.95, lng: -11.3, rayon_m: 300_000, limites: [[7.3, -14.9], [12.6, -7.8]] };

const nombre = (valeur: string | null) => (valeur && /^\d+$/.test(valeur) ? Number(valeur) : null);

@Component({
  selector: 'ua-page-carte',
  imports: [RouterLink, Carte, Icone, PlurielPipe],
  template: `
    <div class="plein-ecran">
      <ua-carte class="carte" coinZoom="topright" [points]="vue() === 'chaleur' ? [] : points()" [groupes]="vue() === 'chaleur' ? [] : groupes()" [animer]="true"
        [ajuster]="premierChargement() && !vueDemandee && !lieu()" [centre]="vueDemandee?.centre ?? null" [zoom]="vueDemandee?.zoom ?? 7"
        [cadrer]="cadre()" [marges]="marges"
        [chaleur]="vue() === 'chaleur' ? chaleur() : null" [cercles]="cerclesTravaux()"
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
            <!-- Lot 8 : repères ou carte de chaleur ; travaux annoncés -->
            <div class="vues" role="group" aria-label="Affichage">
              <button type="button" class="vue" [attr.aria-pressed]="vue() === 'reperes'" (click)="vue.set('reperes')">
                <ua-icone nom="repere" [taille]="15" />Repères
              </button>
              <button type="button" class="vue" [attr.aria-pressed]="vue() === 'chaleur'" (click)="vue.set('chaleur')">
                <ua-icone nom="flamme" [taille]="15" />Carte de chaleur
              </button>
            </div>
            @if (vue() === 'chaleur') {
              <div class="legende-chaleur" aria-hidden="true"><span>Peu</span><i></i><span>Beaucoup de signalements</span></div>
            }
            @if (travaux().length) {
              <label class="case travaux">
                <input type="checkbox" [checked]="avecTravaux()" (change)="avecTravaux.set(!avecTravaux())" />
                <span><ua-icone nom="chantier" [taille]="15" />Travaux annoncés ({{ travaux().length }})</span>
                <a routerLink="/travaux" class="petit">Voir la liste</a>
              </label>
            }

            <label class="aller">
              <span>Aller à</span>
              <select class="controle controle-sm" (change)="allerA($any($event.target).value)">
                <option value="">Toute la Guinée</option>
                @for (r of referentiel.communesParRegion(); track r.id) {
                  <optgroup [label]="r.nom">
                    <option [value]="'r' + r.id" [selected]="lieu() === 'r' + r.id">Région de {{ r.nom }}</option>
                    @for (c of r.communes; track c.id) { <option [value]="'c' + c.id" [selected]="lieu() === 'c' + c.id">{{ c.nom }}</option> }
                  </optgroup>
                }
              </select>
            </label>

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
  // --- Lot 8 ---
  protected readonly vue = signal<'reperes' | 'chaleur'>('reperes');
  protected readonly chaleur = signal<PointChaleur[] | null>(null);
  private requeteChaleur?: Subscription;
  protected readonly travaux = signal<AnnonceTravaux[]>([]);
  protected readonly avecTravaux = signal(true);
  protected readonly cerclesTravaux = computed<CercleCarte[]>(() =>
    this.avecTravaux()
      ? this.travaux().map((a) => ({
          lat: a.latitude, lng: a.longitude, rayon_m: a.rayon_m, couleur: a.service.couleur,
          titre: `${a.nature_libelle} : ${a.titre}`, lien: `/travaux#annonce-${a.id}`, actif: a.etat === 'en_cours',
        }))
      : [],
  );
  private readonly adresse = inject(ActivatedRoute).snapshot.queryParamMap;
  /** Ouverte depuis une pastille : ?lat=&lng=&zoom= */
  protected readonly vueDemandee = lireVue(this.adresse);
  /** Lot 11 : région (« r7 ») ou commune (« c12 ») où la carte est allée ; vide : tout le pays */
  protected readonly lieu = signal(
    this.vueDemandee ? '' : valeurLieu({ region: nombre(this.adresse.get('region')), commune: nombre(this.adresse.get('commune')) }),
  );
  /** Grand écran : le pays s'affiche à droite du panneau des filtres, sous l'en-tête */
  protected readonly marges: [number, number, number, number] =
    window.matchMedia('(min-width: 1000px)').matches ? [100, 60, 24, 24 + 320 + Math.max(16, (innerWidth - 1160) / 2)] : [80, 24, 24, 24];
  private readonly retourAuPays = signal(false);
  protected readonly cadre = computed(() => {
    const { region, commune } = lireLieu(this.lieu());
    if (commune) return this.referentiel.zoneCommune(commune);
    if (region) return this.referentiel.zoneRegion(region);
    return this.retourAuPays() ? PAYS : null;
  });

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
    // Carte de chaleur : tout le pays, mêmes filtres (pas de chargement par zone)
    effect(() => {
      const vue = this.vue();
      const statut = this.statut();
      const urgence = this.urgences();
      const masquees = this.masquees();
      if (vue === 'chaleur') untracked(() => this.chargerChaleur(statut, urgence, masquees));
    });
    inject(DestroyRef).onDestroy(() => {
      this.requete?.unsubscribe();
      this.requeteChaleur?.unsubscribe();
    });
    firstValueFrom(this.api.travaux()).then((r) => this.travaux.set(r.annonces)).catch(() => { /* carte utilisable sans */ });
  }

  private chargerChaleur(statut: CodeStatut | null, urgence: boolean, masquees: Set<number>) {
    const categories = masquees.size
      ? this.referentiel.categories().map((c) => c.id).filter((id) => !masquees.has(id)).join(',') || '0'
      : null;
    this.requeteChaleur?.unsubscribe();
    this.requeteChaleur = this.api.chaleur({ statut, urgence, categories }).subscribe({
      next: (r) => this.chaleur.set(r.points),
      error: () => this.chaleur.set([]),
    });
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

  protected allerA(valeur: string) {
    this.retourAuPays.set(true);
    this.lieu.set(valeur);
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
