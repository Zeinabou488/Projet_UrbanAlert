// ==========================================
// TRAITEMENT DES SIGNALEMENTS (liste de gestion)
// Lot 6 bis : cases à cocher et actions groupées, aperçu à droite sur
// grand écran (≥ 1280 px), export CSV, pastilles « Proposés » et
// « Refusés » ; les colonnes secondaires se masquent selon la place.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { catchError, combineLatest, distinctUntilChanged, map, of, switchMap, tap } from 'rxjs';

import { Api } from '../../core/api';
import { AgentCharge, CompteursGestion, ErreurApi, Filtres, MembreService, Pagination, SignalementGestion } from '../../core/modeles';
import { Session } from '../../core/session';
import { BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie } from '../../partage/badges';
import { EtatVide, MessageErreur, PaginationComposant } from '../../partage/elements';
import { BarreFiltres, lireFiltres, TriSignalements, versParametres } from '../../partage/filtres';
import { Icone } from '../../partage/icone';
import { Avatar, DateLonguePipe, PlurielPipe, TempsRelatifPipe, NomServicePipe } from '../../partage/outils';
import { ApercuDossier } from './apercu';
import { BarreSelection } from './barre-selection';
import { Traitement } from './traitement';

const LARGEUR_APERCU = '(min-width: 1280px)';

const CLE_DENSITE = 'ua-file-densite';

function lireDensite(): boolean {
  try { return localStorage.getItem(CLE_DENSITE) === 'compact'; } catch { return false; }
}

@Component({
  selector: 'ua-page-gestion-signalements',
  imports: [
    NomServicePipe,
    RouterLink, BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie, EtatVide, MessageErreur, PaginationComposant,
    BarreFiltres, TriSignalements, Icone, DateLonguePipe, PlurielPipe, TempsRelatifPipe, Traitement, Avatar,
    ApercuDossier, BarreSelection,
  ],
  templateUrl: './signalements.html',
  styleUrls: ['./gestion.scss', './signalements.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageGestionSignalements {
  protected readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  protected readonly session = inject(Session);

  protected readonly filtres = signal<Filtres>({});
  protected readonly resultats = signal<SignalementGestion[]>([]);
  protected readonly pagination = signal<Pagination | null>(null);
  protected readonly compteurs = signal<CompteursGestion | null>(null);
  /** Lot 6 : membres du service (filtre par agent, administrateur du service) */
  protected readonly membres = signal<MembreService[]>([]);
  /** Lot 6 bis : agents à qui confier les dossiers cochés (administrateur du service) */
  protected readonly agents = signal<AgentCharge[]>([]);
  protected readonly coches = signal<Map<number, SignalementGestion>>(new Map());
  protected readonly dossiersCoches = computed(() => [...this.coches().values()]);
  protected readonly toutCoche = computed(() => {
    const r = this.resultats();
    return r.length > 0 && r.every((s) => this.coches().has(s.id));
  });
  protected readonly selectionPossible = computed(() => this.session.membreService() || this.session.administrateur());
  protected readonly apercu = signal<SignalementGestion | null>(null);
  /** Écran assez large pour l'aperçu à droite */
  protected readonly large = signal(false);
  protected readonly chargement = signal(true);
  protected readonly erreur = signal('');
  private readonly essai = signal(0);
  /** Lot 9 : lignes compactes (une ligne par dossier), choix gardé par le navigateur */
  protected readonly compact = signal(lireDensite());

  protected readonly onglets = [
    { code: null, libelle: 'Tous', cle: 'total' },
    { code: 'en_attente', libelle: 'En attente', cle: 'en_attente' },
    { code: 'en_cours', libelle: 'En cours', cle: 'en_cours' },
    { code: 'resolu', libelle: 'Résolus', cle: 'resolus' },
    { code: 'rejete', libelle: 'Rejetés', cle: 'rejetes' },
  ] as const;

  constructor() {
    const media = typeof matchMedia === 'function' ? matchMedia(LARGEUR_APERCU) : null;
    if (media) {
      this.large.set(media.matches);
      const suivre = (e: MediaQueryListEvent) => this.large.set(e.matches);
      media.addEventListener('change', suivre);
      inject(DestroyRef).onDestroy(() => media.removeEventListener('change', suivre));
    }

    // Nouveaux filtres ou nouvelle page : on décoche tout
    this.route.queryParamMap
      .pipe(map((q) => q.toString()), distinctUntilChanged(), takeUntilDestroyed())
      .subscribe(() => this.coches.set(new Map()));

    combineLatest([this.route.queryParamMap.pipe(map(lireFiltres)), toObservable(this.essai)])
      .pipe(
        tap(([f]) => {
          this.filtres.set(f);
          this.chargement.set(true);
          this.erreur.set('');
        }),
        switchMap(([f]) =>
          this.api.signalementsGestion(f).pipe(
            catchError((e: ErreurApi) => {
              this.erreur.set(e.erreur);
              return of(null);
            }),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((r) => {
        this.chargement.set(false);
        if (!r) return;
        this.resultats.set(r.resultats);
        this.pagination.set(r.pagination);
        this.compteurs.set(r.compteurs);
        this.membres.set(r.membres ?? []);
        this.agents.set(r.agents ?? []);
        // Les cases cochées et l'aperçu suivent les données rechargées
        const parId = new Map(r.resultats.map((s) => [s.id, s]));
        this.coches.update((c) => new Map([...c.keys()].filter((id) => parId.has(id)).map((id) => [id, parId.get(id)!])));
        const a = this.apercu();
        if (a && parId.has(a.id)) this.apercu.set(parId.get(a.id)!);
      });
  }

  /** Numéro du membre choisi dans le filtre « Dossiers d'un agent » ('' sinon). */
  protected agentChoisi(): string {
    const d = this.filtres().dossier;
    return d && /^\d+$/.test(d) ? d : '';
  }

  protected choisirAgent(evenement: Event) {
    const valeur = (evenement.target as HTMLSelectElement).value;
    this.changer({ dossier: valeur || null, page: 1 });
  }

  protected changerDensite(compact: boolean) {
    this.compact.set(compact);
    try { localStorage.setItem(CLE_DENSITE, compact ? 'compact' : 'confort'); } catch { /* navigation privée : choix non gardé */ }
  }

  protected changer(modif: Partial<Filtres>) {
    const frappe = Object.keys(modif).every((k) => k === 'recherche' || k === 'page');
    this.router.navigate([], { relativeTo: this.route, queryParams: versParametres(modif), queryParamsHandling: 'merge', replaceUrl: frappe });
  }

  protected compte(cle: keyof CompteursGestion): number {
    return this.compteurs()?.[cle] ?? 0;
  }

  // --- Lot 6 bis : sélection, aperçu ---

  protected cocher(s: SignalementGestion) {
    this.coches.update((c) => {
      const n = new Map(c);
      if (n.has(s.id)) n.delete(s.id);
      else n.set(s.id, s);
      return n;
    });
  }

  protected toutCocher(evenement: Event) {
    const coche = (evenement.target as HTMLInputElement).checked;
    this.coches.set(coche ? new Map(this.resultats().map((s) => [s.id, s])) : new Map());
  }

  protected decocher() {
    this.coches.set(new Map());
  }

  /** Après une action groupée : les dossiers réussis sont décochés, la file se recharge. */
  protected apresGroupe(reussis: number[]) {
    this.coches.update((c) => new Map([...c].filter(([id]) => !reussis.includes(id))));
    this.actualiser();
  }

  protected ouvrirApercu(s: SignalementGestion) {
    this.apercu.set(this.apercu()?.id === s.id ? null : s);
  }

  /** Clic sur une ligne (hors bouton, lien, case) : aperçu sur grand écran, sinon la fiche. */
  protected clicLigne(evenement: MouseEvent, s: SignalementGestion) {
    const cible = evenement.target as Element;
    if (cible.closest('a, button, input, select, label, textarea, ua-traitement')) return;
    if (window.getSelection()?.toString()) return;
    if (this.large()) this.apercu.set(s);
    else void this.router.navigate(['/gestion/signalements', s.id]);
  }

  /** Après une action : la ligne est rechargée avec la liste (statut, compteurs). */
  protected actualiser() {
    this.essai.update((n) => n + 1);
  }
}
