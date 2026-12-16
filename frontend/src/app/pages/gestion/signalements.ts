// ==========================================
// TRAITEMENT DES SIGNALEMENTS (liste de gestion)
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { catchError, combineLatest, map, of, switchMap, tap } from 'rxjs';

import { Api } from '../../core/api';
import { CompteursGestion, ErreurApi, Filtres, Pagination, SignalementGestion } from '../../core/modeles';
import { Session } from '../../core/session';
import { BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie } from '../../partage/badges';
import { EtatVide, MessageErreur, PaginationComposant } from '../../partage/elements';
import { BarreFiltres, lireFiltres, TriSignalements, versParametres } from '../../partage/filtres';
import { Icone } from '../../partage/icone';
import { DateLonguePipe, PlurielPipe, TempsRelatifPipe, NomServicePipe } from '../../partage/outils';
import { Traitement } from './traitement';

@Component({
  selector: 'ua-page-gestion-signalements',
  imports: [
    NomServicePipe,
    RouterLink, BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie, EtatVide, MessageErreur, PaginationComposant,
    BarreFiltres, TriSignalements, Icone, DateLonguePipe, PlurielPipe, TempsRelatifPipe, Traitement,
  ],
  templateUrl: './signalements.html',
  styleUrls: ['./gestion.scss', './signalements.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageGestionSignalements {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  protected readonly session = inject(Session);

  protected readonly filtres = signal<Filtres>({});
  protected readonly resultats = signal<SignalementGestion[]>([]);
  protected readonly pagination = signal<Pagination | null>(null);
  protected readonly compteurs = signal<CompteursGestion | null>(null);
  protected readonly chargement = signal(true);
  protected readonly erreur = signal('');
  private readonly essai = signal(0);

  protected readonly onglets = [
    { code: null, libelle: 'Tous', cle: 'total' },
    { code: 'en_attente', libelle: 'En attente', cle: 'en_attente' },
    { code: 'en_cours', libelle: 'En cours', cle: 'en_cours' },
    { code: 'resolu', libelle: 'Résolus', cle: 'resolus' },
    { code: 'rejete', libelle: 'Rejetés', cle: 'rejetes' },
  ] as const;

  constructor() {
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
      });
  }

  protected changer(modif: Partial<Filtres>) {
    const frappe = Object.keys(modif).every((k) => k === 'recherche' || k === 'page');
    this.router.navigate([], { relativeTo: this.route, queryParams: versParametres(modif), queryParamsHandling: 'merge', replaceUrl: frappe });
  }

  protected compte(cle: keyof CompteursGestion): number {
    return this.compteurs()?.[cle] ?? 0;
  }

  /** Après une action : la ligne est rechargée avec la liste (statut, compteurs). */
  protected actualiser() {
    this.essai.update((n) => n + 1);
  }
}
