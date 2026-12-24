// ==========================================
// CARTE DE GESTION (carte de travail des services)
// L'agent voit les signalements de SON service là où ils sont : ouverts par
// défaut, avec les retards cerclés de rouge et les urgences qui pulsent.
// « Tous les services » : les autres en lecture seule. L'administrateur
// général voit tout. La liste de gauche suit la zone affichée ; la bulle
// d'un repère ouvre la fiche de traitement.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, effect, inject, signal, untracked } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';

import { Api } from '../../core/api';
import { CodePriorite, CodeStatut, EtatCarte, GroupeCarte, PointCarte, ZoneCarte } from '../../core/modeles';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Carte, lireVue } from '../../partage/carte';
import { PointChaleur } from '../../partage/chaleur';
import { Icone } from '../../partage/icone';
import { NomServicePipe, PlurielPipe } from '../../partage/outils';

type ModeCouleur = 'statut' | 'priorite' | 'service';

const ETATS: { code: EtatCarte; libelle: string }[] = [
  { code: 'ouverts', libelle: 'Ouverts' },
  { code: 'en_attente', libelle: 'À traiter' },
  { code: 'en_cours', libelle: 'En cours' },
  { code: 'retard', libelle: 'En retard' },
  { code: 'urgences', libelle: 'Urgences' },
  { code: 'contestes', libelle: 'Contestés' },
  { code: 'resolu', libelle: 'Résolus' },
  { code: 'rejete', libelle: 'Rejetés' },
  { code: 'tous', libelle: 'Tous' },
];

/** Couleurs des statuts et des priorités : celles des badges et des statistiques. */
const COULEURS_STATUT: Record<CodeStatut, string> = {
  en_attente: '#e0a800', en_cours: '#2f7de1', resolu: '#009460', rejete: '#6a7a86',
};
const COULEURS_PRIORITE: Record<CodePriorite, string> = { faible: '#6a7a86', moyen: '#e0a800', eleve: '#ce1126' };
const LIBELLES_STATUT: Record<CodeStatut, string> = {
  en_attente: 'En attente', en_cours: 'En cours', resolu: 'Résolu', rejete: 'Rejeté',
};
const LIBELLES_PRIORITE: Record<CodePriorite, string> = { faible: 'Faible', moyen: 'Moyenne', eleve: 'Élevée' };

/** Ordre de la liste : urgences, retards, échéance la plus proche, puis les plus récents. */
function ordre(a: PointCarte, b: PointCarte): number {
  return (
    Number(b.urgence) - Number(a.urgence) ||
    Number(!!b.en_retard) - Number(!!a.en_retard) ||
    (a.echeance ?? '9').localeCompare(b.echeance ?? '9') ||
    b.date_creation.localeCompare(a.date_creation)
  );
}

const LISTE_MAX = 80;

@Component({
  selector: 'ua-page-carte-gestion',
  imports: [RouterLink, Carte, Icone, PlurielPipe, NomServicePipe],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Carte</h1>
        <p class="texte-2">
          @if (session.service(); as service) {
            @if (perimetre() === 'tous') {
              Les signalements de tous les services ; ceux des autres services sont en lecture seule.
            } @else {
              Les signalements du {{ service | service }}, là où ils sont.
            }
          } @else {
            Les signalements des 9 services, là où ils sont.
          }
        </p>
      </div>
      @if (session.membreService()) {
        <div class="perimetre" role="group" aria-label="Signalements affichés">
          <button type="button" class="puce" [attr.aria-pressed]="perimetre() === 'service'" (click)="changerPerimetre('service')">Mon service</button>
          <button type="button" class="puce" [attr.aria-pressed]="perimetre() === 'tous'" (click)="changerPerimetre('tous')">Tous les services</button>
        </div>
      }
    </header>

    <div class="espace-carte">
      <aside class="panneau volet" aria-label="Filtres et signalements de la zone">
        <div class="etats" role="group" aria-label="État des signalements">
          @for (e of etats; track e.code) {
            <button type="button" class="etat" [attr.data-etat]="e.code" [attr.aria-pressed]="etat() === e.code" (click)="etat.set(e.code)">
              {{ e.libelle }}<span class="chiffres">{{ compteurs()?.[e.code] ?? '–' }}</span>
            </button>
          }
        </div>

        <div class="reglages">
          <label>
            <span class="mini">{{ parType() ? 'Type de problème' : 'Service' }}</span>
            @if (parType()) {
              <select class="controle controle-sm" [class.actif]="sousCategorie()" (change)="sousCategorie.set(valeur($event))">
                <option value="">Tous les types</option>
                @for (t of types(); track t.id) { <option [value]="t.id" [selected]="sousCategorie() === '' + t.id">{{ t.nom }}</option> }
              </select>
            } @else {
              <select class="controle controle-sm" [class.actif]="categorie()" (change)="categorie.set(valeur($event))">
                <option value="">Tous les services</option>
                @for (c of referentiel.categories(); track c.id) { <option [value]="c.id" [selected]="categorie() === '' + c.id">{{ c.nom }}</option> }
              </select>
            }
          </label>
          <label>
            <span class="mini">Priorité</span>
            <select class="controle controle-sm" [class.actif]="priorite()" (change)="priorite.set(valeur($event))">
              <option value="">Toutes</option>
              <option value="eleve" [selected]="priorite() === 'eleve'">Élevée</option>
              <option value="moyen" [selected]="priorite() === 'moyen'">Moyenne</option>
              <option value="faible" [selected]="priorite() === 'faible'">Faible</option>
            </select>
          </label>
        </div>

        <!-- Lot 8 : carte de chaleur, mêmes filtres -->
        <div class="couleur" role="group" aria-label="Affichage">
          <span class="mini">Affichage</span>
          <div class="segments">
            <button type="button" [attr.aria-pressed]="!chaleurActive()" (click)="chaleurActive.set(false)">Repères</button>
            <button type="button" [attr.aria-pressed]="chaleurActive()" (click)="chaleurActive.set(true)">Chaleur</button>
          </div>
        </div>

        @if (!chaleurActive()) {
          <div class="couleur" role="group" aria-label="Couleur des repères">
            <span class="mini">Couleur</span>
            <div class="segments">
              @for (m of modes(); track m.code) {
                <button type="button" [attr.aria-pressed]="couleur() === m.code" (click)="couleur.set(m.code)">{{ m.libelle }}</button>
              }
            </div>
          </div>
        }

        <div class="tete-liste">
          <h2>Dans cette zone</h2>
          <span class="texte-2 petit chiffres" aria-live="polite">
            @if (chargement()) { Chargement… } @else { {{ total() | pluriel: 'signalement' }} }
          </span>
        </div>

        @if (groupes().length) {
          <p class="regroupes">
            <ua-icone nom="calques" [taille]="16" />
            Les signalements proches sont regroupés en pastilles : zoomez pour les voir un par un.
          </p>
        }

        @if (liste().length) {
          <ol class="liste">
            @for (p of liste(); track p.id) {
              <li>
                <a [routerLink]="['/gestion/signalements', p.id]" class="element" [class.survole]="survole() === p.id"
                  (mouseenter)="selection.set(p.id)" (mouseleave)="selection.set(null)" (focus)="selection.set(p.id)" (blur)="selection.set(null)">
                  <span class="point" [style.background]="p.couleur" aria-hidden="true"></span>
                  <span class="contenu">
                    <strong>{{ p.titre }}</strong>
                    <span class="meta">{{ p.quartier }} · {{ p.sous_categorie }}</span>
                    <span class="marques">
                      <span class="badge statut-{{ p.statut }}">{{ libelleStatut(p.statut) }}</span>
                      @if (p.urgence) { <span class="badge badge-urgence">Urgence</span> }
                      @if (p.en_retard) { <span class="badge badge-retard">En retard</span> }
                      @if (!p.peut_agir) { <span class="lecture" title="Autre service : lecture seule"><ua-icone nom="oeil" [taille]="14" />Lecture seule</span> }
                    </span>
                  </span>
                </a>
              </li>
            }
          </ol>
          @if (reste() > 0) {
            <p class="regroupes">Et {{ reste() | pluriel: 'autre' : 'autres' }}, urgences et retards listés d'abord : zoomez pour réduire la zone.</p>
          }
        } @else if (!chargement() && !groupes().length) {
          <p class="vide">
            <ua-icone nom="cercle-coche" [taille]="22" />
            Aucun signalement {{ libelleEtatVide() }} dans cette zone.
          </p>
        }
      </aside>

      <div class="zone-carte">
        <ua-carte class="carte" espace="gestion" coinZoom="topright" [points]="chaleurActive() ? [] : pointsColores()" [groupes]="chaleurActive() ? [] : groupes()"
          [chaleur]="chaleurActive() ? chaleur() : null"
          [selection]="selection()" [ajuster]="premierChargement() && !vueDemandee" [centre]="vueDemandee?.centre ?? null" [zoom]="vueDemandee?.zoom ?? 12"
          (zoneChange)="zone.set($event)" (survol)="survole.set($event)"
          libelle="Carte des signalements à traiter" />

        <div class="legende" aria-label="Légende">
          @if (chaleurActive()) {
            <span>Peu</span><i class="rampe-chaleur"></i><span>Beaucoup de signalements</span>
          } @else {
            @for (l of legende(); track l.libelle) {
              <span><i class="pastille" [style.background]="l.couleur"></i>{{ l.libelle }}</span>
            }
            <span><i class="pastille anneau"></i>En retard</span>
            <span><i class="pastille onde"></i>Urgence</span>
          }
        </div>
      </div>
    </div>
  `,
  styleUrls: ['./gestion.scss', './carte.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageCarteGestion {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly etats = ETATS;

  private readonly parametres = inject(ActivatedRoute).snapshot.queryParamMap;
  /** Lot 9 : ouverte depuis une pastille de la mini-carte du tableau de bord (?lat=&lng=&zoom=) */
  protected readonly vueDemandee = lireVue(this.parametres);
  protected readonly etat = signal<EtatCarte>(
    ETATS.some((e) => e.code === this.parametres.get('etat')) ? (this.parametres.get('etat') as EtatCarte) : 'ouverts',
  );
  protected readonly perimetre = signal<'service' | 'tous'>('service');
  protected readonly sousCategorie = signal('');
  protected readonly categorie = signal('');
  protected readonly priorite = signal('');
  /** Agent : couleur des statuts (tout son service a la même couleur) ; administrateur : celle des services. */
  protected readonly couleur = signal<ModeCouleur>(this.session.membreService() ? 'statut' : 'service');

  protected readonly zone = signal<ZoneCarte | undefined>(undefined);
  protected readonly points = signal<PointCarte[]>([]);
  protected readonly groupes = signal<GroupeCarte[]>([]);
  protected readonly total = signal(0);
  protected readonly compteurs = signal<Record<EtatCarte, number> | null>(null);
  protected readonly chargement = signal(true);
  protected readonly premierChargement = signal(true);
  /** Survol d'une ligne de la liste → repère mis en avant ; survol d'un repère → ligne surlignée. */
  protected readonly selection = signal<number | null>(null);
  protected readonly survole = signal<number | null>(null);
  private requete?: Subscription;
  // Lot 8 : carte de chaleur
  protected readonly chaleurActive = signal(false);
  protected readonly chaleur = signal<PointChaleur[] | null>(null);
  private requeteChaleur?: Subscription;

  /** Agent sur son service : filtre par type de problème ; sinon par service. */
  protected readonly parType = computed(() => this.session.membreService() && this.perimetre() === 'service');
  protected readonly types = computed(() => this.referentiel.categorie(this.session.service()?.id)?.sous_categories ?? []);

  protected readonly modes = computed(() => {
    const modes: { code: ModeCouleur; libelle: string }[] = [
      { code: 'statut', libelle: 'Statut' },
      { code: 'priorite', libelle: 'Priorité' },
    ];
    if (!this.parType()) modes.push({ code: 'service', libelle: 'Service' });
    return modes;
  });

  protected readonly pointsColores = computed(() => {
    const mode = this.couleur();
    return this.points().map((p) => ({
      ...p,
      couleur: mode === 'statut' ? COULEURS_STATUT[p.statut]
        : mode === 'priorite' ? COULEURS_PRIORITE[p.priorite ?? 'moyen']
        : p.couleur,
    }));
  });

  private readonly tries = computed(() => [...this.pointsColores()].sort(ordre));
  protected readonly liste = computed(() => this.tries().slice(0, LISTE_MAX));
  protected readonly reste = computed(() => this.tries().length - this.liste().length);

  protected readonly legende = computed(() => {
    const mode = this.couleur();
    if (mode === 'statut') {
      return (Object.keys(COULEURS_STATUT) as CodeStatut[]).map((c) => ({ libelle: LIBELLES_STATUT[c], couleur: COULEURS_STATUT[c] }));
    }
    if (mode === 'priorite') {
      return (['eleve', 'moyen', 'faible'] as CodePriorite[]).map((c) => ({ libelle: LIBELLES_PRIORITE[c], couleur: COULEURS_PRIORITE[c] }));
    }
    // Services présents sur la carte seulement (9 couleurs, c'est déjà beaucoup)
    const presents = new Set(this.points().map((p) => p.categorie_id));
    return this.referentiel.categories().filter((c) => presents.has(c.id)).map((c) => ({ libelle: c.nom, couleur: c.couleur }));
  });

  constructor() {
    effect(() => {
      const zone = this.zone();
      const filtres = {
        etat: this.etat(),
        perimetre: this.perimetre() === 'tous' ? 'tous' : null,
        sous_categorie: this.parType() ? this.sousCategorie() : null,
        categorie: this.parType() ? null : this.categorie(),
        priorite: this.priorite(),
      };
      untracked(() => this.charger(filtres, zone));
    });
    // Carte de chaleur : tout le périmètre, mêmes filtres que les repères
    effect(() => {
      if (!this.chaleurActive()) return;
      const filtres = {
        etat: this.etat(),
        perimetre: this.perimetre() === 'tous' ? 'tous' : null,
        sous_categorie: this.parType() ? this.sousCategorie() : null,
        categorie: this.parType() ? null : this.categorie(),
        priorite: this.priorite(),
      };
      untracked(() => {
        this.requeteChaleur?.unsubscribe();
        this.requeteChaleur = this.api.chaleurGestion(filtres).subscribe({
          next: (r) => this.chaleur.set(r.points),
          error: () => this.chaleur.set([]),
        });
      });
    });
    inject(DestroyRef).onDestroy(() => this.requeteChaleur?.unsubscribe());
    // Le mode « service » n'existe pas pour un agent sur son seul service
    effect(() => {
      if (this.parType() && this.couleur() === 'service') this.couleur.set('statut');
    });
    inject(DestroyRef).onDestroy(() => this.requete?.unsubscribe());
  }

  private charger(filtres: Record<string, unknown>, zone: ZoneCarte | undefined) {
    this.requete?.unsubscribe();
    this.chargement.set(true);
    this.requete = this.api.carteGestion(filtres, zone).subscribe({
      next: (r) => {
        this.points.set(r.points);
        this.groupes.set(r.groupes);
        this.total.set(r.total);
        this.compteurs.set(r.compteurs);
        this.chargement.set(false);
        // Recadrage au premier affichage seulement : filtrer ne fait pas « sauter » la vue
        if (this.premierChargement()) setTimeout(() => this.premierChargement.set(false), 50);
      },
      error: () => this.chargement.set(false),
    });
  }

  protected changerPerimetre(perimetre: 'service' | 'tous') {
    this.perimetre.set(perimetre);
    this.sousCategorie.set('');
    this.categorie.set('');
  }

  protected valeur(e: Event): string {
    return (e.target as HTMLSelectElement).value;
  }

  protected libelleStatut(code: CodeStatut) {
    return LIBELLES_STATUT[code];
  }

  protected libelleEtatVide() {
    return {
      ouverts: 'ouvert', en_attente: 'à traiter', en_cours: 'en cours', retard: 'en retard',
      urgences: 'urgent', contestes: 'contesté', resolu: 'résolu', rejete: 'rejeté', tous: '',
    }[this.etat()];
  }
}
