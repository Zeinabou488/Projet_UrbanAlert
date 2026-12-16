// ==========================================
// EXPLORATEUR : liste filtrée + carte synchronisée
// Survoler une fiche met son repère en avant, et inversement.
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { takeUntilDestroyed, toObservable } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { catchError, combineLatest, distinctUntilChanged, map, of, shareReplay, switchMap, tap } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, Filtres, GroupeCarte, Pagination, PointCarte, ResumeSignalement, ZoneCarte } from '../../core/modeles';
import { Session } from '../../core/session';
import { Carte } from '../../partage/carte';
import { EtatVide, MessageErreur, PaginationComposant, SqueletteListe } from '../../partage/elements';
import { FicheSignalement } from '../../partage/fiche-signalement';
import { BarreFiltres, lireFiltres, TriSignalements, versParametres } from '../../partage/filtres';
import { Icone } from '../../partage/icone';
import { PlurielPipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-explorateur',
  imports: [
    RouterLink, Carte, FicheSignalement, BarreFiltres, TriSignalements, EtatVide, MessageErreur, PaginationComposant,
    SqueletteListe, Icone, PlurielPipe,
  ],
  templateUrl: './explorateur.html',
  styleUrl: './explorateur.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageExplorateur {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  protected readonly filtres = signal<Filtres>({});
  protected readonly resultats = signal<ResumeSignalement[]>([]);
  protected readonly pagination = signal<Pagination | null>(null);
  protected readonly points = signal<PointCarte[]>([]);
  protected readonly groupes = signal<GroupeCarte[]>([]);
  /** Zone affichée par la carte : les pastilles se séparent quand on zoome. */
  protected readonly zone = signal<ZoneCarte | undefined>(undefined);
  /** Recadrer la carte sur les résultats : à l'arrivée et à chaque changement de filtre. */
  protected readonly recadrer = signal(true);
  protected readonly chargement = signal(true);
  protected readonly erreur = signal('');
  protected readonly survol = signal<number | null>(null);
  /** Sur mobile : liste ou carte. */
  protected readonly vue = signal<'liste' | 'carte'>('liste');
  private readonly essai = signal(0);

  constructor() {
    const filtres$ = this.route.queryParamMap.pipe(
      map(lireFiltres),
      tap((f) => this.filtres.set(f)),
      shareReplay({ bufferSize: 1, refCount: true }),
    );

    combineLatest([filtres$, toObservable(this.essai)])
      .pipe(
        tap(() => {
          this.chargement.set(true);
          this.erreur.set('');
        }),
        switchMap(([f]) =>
          this.api.signalements(f).pipe(
            catchError((e: ErreurApi) => {
              this.erreur.set(e.erreur);
              return of(null);
            }),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe((page) => {
        this.chargement.set(false);
        if (!page) return;
        this.resultats.set(page.resultats);
        this.pagination.set(page.pagination);
      });

    // La carte ne dépend ni de la page ni du tri. Nouveaux filtres : vue
    // d'ensemble recadrée sur les résultats ; ensuite, à chaque zoom ou
    // déplacement, seulement la zone affichée (comme la carte plein écran).
    const zone$ = toObservable(this.zone);
    filtres$
      .pipe(
        map(({ page: _page, tri: _tri, ...reste }) => JSON.stringify(reste)),
        distinctUntilChanged(),
        switchMap((cle) => {
          this.recadrer.set(true);
          let premier = true;
          return zone$.pipe(
            switchMap((zone) => {
              const vueEnsemble = premier;
              premier = false;
              return this.api.carte(JSON.parse(cle), vueEnsemble ? undefined : zone)
                .pipe(catchError(() => of({ points: [] as PointCarte[], groupes: [] as GroupeCarte[] })));
            }),
          );
        }),
        takeUntilDestroyed(),
      )
      .subscribe((r) => {
        this.points.set(r.points);
        this.groupes.set(r.groupes);
        if (this.recadrer()) setTimeout(() => this.recadrer.set(false), 50);
      });
  }

  protected changer(modif: Partial<Filtres>) {
    // La frappe dans la recherche ne doit pas empiler l'historique
    const frappe = Object.keys(modif).every((k) => k === 'recherche' || k === 'page');
    this.router.navigate([], {
      relativeTo: this.route,
      queryParams: versParametres(modif),
      queryParamsHandling: 'merge',
      replaceUrl: frappe,
    });
  }

  protected allerPage(page: number) {
    this.changer({ page });
    document.getElementById('resultats')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  protected reessayer() {
    this.essai.update((n) => n + 1);
  }
}
