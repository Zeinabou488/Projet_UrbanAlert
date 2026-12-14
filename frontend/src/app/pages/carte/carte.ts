// ==========================================
// CARTE PLEIN ÉCRAN
// Tous les signalements géolocalisés, filtrables par catégorie et statut.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CodeStatut, PointCarte } from '../../core/modeles';
import { ReferentielStore } from '../../core/referentiel';
import { Carte } from '../../partage/carte';
import { Icone, iconeCategorie } from '../../partage/icone';
import { PlurielPipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-carte',
  imports: [RouterLink, Carte, Icone, PlurielPipe],
  template: `
    <div class="plein-ecran">
      <ua-carte class="carte" [points]="visibles()" [animer]="true" [ajuster]="premierChargement()" libelle="Carte de tous les signalements" />

      <section class="panneau-filtres" [class.replie]="replie()" aria-label="Filtres de la carte">
        <header>
          <div>
            <h1>Carte des signalements</h1>
            <p class="texte-2 petit chiffres">{{ visibles().length | pluriel: 'repère' }} sur {{ points().length }}</p>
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
                  </label>
                </li>
              }
            </ul>
            <div class="pied">
              <button type="button" class="btn btn-fantome btn-sm" (click)="reinitialiser()">Tout afficher</button>
              <a routerLink="/signaler" class="btn btn-signal btn-sm"><ua-icone nom="plus" [taille]="16" [epaisseur]="2.6" />Signaler</a>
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
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly iconeCat = iconeCategorie;

  protected readonly points = signal<PointCarte[]>([]);
  protected readonly statut = signal<CodeStatut | null>(null);
  protected readonly urgences = signal(false);
  protected readonly masquees = signal(new Set<number>());
  protected readonly replie = signal(window.matchMedia('(max-width: 640px)').matches);
  protected readonly premierChargement = signal(true);

  protected readonly statuts: { code: CodeStatut; libelle: string }[] = [
    { code: 'en_attente', libelle: 'En attente' },
    { code: 'en_cours', libelle: 'En cours' },
    { code: 'resolu', libelle: 'Résolus' },
  ];

  protected readonly visibles = computed(() => {
    const statut = this.statut();
    const urgences = this.urgences();
    const masquees = this.masquees();
    return this.points().filter(
      (p) => (!statut || p.statut === statut) && (!urgences || p.urgence) && !masquees.has(p.categorie_id),
    );
  });

  protected readonly parCategorie = computed(() => {
    const total: Record<number, number> = {};
    for (const p of this.points()) total[p.categorie_id] = (total[p.categorie_id] ?? 0) + 1;
    return total;
  });

  constructor() {
    firstValueFrom(this.api.carte())
      .then((r) => {
        this.points.set(r.points);
        // Recadrage au premier affichage seulement : filtrer ne fait pas « sauter » la vue
        setTimeout(() => this.premierChargement.set(false), 50);
      })
      .catch(() => this.points.set([]));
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
