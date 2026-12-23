// ==========================================
// FICHE D'UN SIGNALEMENT DANS UNE LISTE
// Variante « ligne » (explorateur, tableau de bord) ou « affiche »
// (accueil : photo en grand). Au survol : contour lumineux et reflet qui
// suivent le curseur, inclinaison 3D pour l'affiche. Au clic, la photo et
// le titre sont nommés pour la transition vers la page de détail.
// ==========================================

import { ChangeDetectionStrategy, Component, ElementRef, input, viewChild } from '@angular/core';
import { RouterLink } from '@angular/router';

import { ResumeSignalement } from '../core/modeles';
import { Pointeur } from './animations';
import { BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie } from './badges';
import { Icone, iconeCategorie } from './icone';
import { TempsRelatifPipe } from './outils';

@Component({
  selector: 'ua-fiche-signalement',
  imports: [RouterLink, Pointeur, BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie, Icone, TempsRelatifPipe],
  template: `
    @let s = signalement();
    <a class="fiche contour-lumineux reflet" [class.affiche]="variante() === 'affiche'" [class.active]="active()"
      [routerLink]="lien() ?? ['/signalements', s.id]" (click)="preparerTransition($event)" uaPointeur>
      <div class="visuel" [style.--c]="s.categorie.couleur">
        @if (s.photo) {
          <img #photo [src]="s.photo" [alt]="''" loading="lazy" decoding="async" />
        } @else {
          <span class="sans-photo"><ua-icone [nom]="iconeCat(s.categorie.icone)" [taille]="variante() === 'affiche' ? 40 : 26" [epaisseur]="1.6" /></span>
        }
        @if (s.urgence) { <ua-urgence class="urgence" /> }
      </div>
      <div class="corps">
        <div class="meta">
          <ua-categorie [categorie]="s.categorie" />
          <ua-statut [statut]="s.statut" />
        </div>
        <h3 class="titre" #titre>{{ s.titre }}</h3>
        @if (variante() === 'affiche') { <p class="extrait">{{ s.extrait }}</p> }
        <div class="pied">
          <span class="lieu"><ua-icone nom="repere" [taille]="15" />{{ s.quartier.nom }}, {{ s.commune.nom }}
            @if (s.distance_m !== undefined) { <strong class="distance">· à {{ distance(s.distance_m) }}</strong> }
          </span>
          <span class="chiffres">
            <span title="Confirmations"><ua-icone nom="main" [taille]="15" />{{ s.nb_votes }}</span>
            <span title="Commentaires"><ua-icone nom="bulle" [taille]="15" />{{ s.nb_commentaires }}</span>
          </span>
        </div>
        <div class="date">
          <ua-priorite [priorite]="s.priorite" />
          @if (s.en_retard) {
            <span class="retard"><ua-icone nom="echeance" [taille]="14" />En retard</span>
          }
          <time [attr.datetime]="s.date_creation">{{ s.date_creation | relatif }}</time>
        </div>
      </div>
    </a>
  `,
  styleUrl: './fiche-signalement.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FicheSignalement {
  readonly signalement = input.required<ResumeSignalement>();
  readonly variante = input<'ligne' | 'affiche'>('ligne');
  readonly active = input(false);
  readonly lien = input<unknown[] | null>(null);

  /** Lot 7 : « près de moi » : 160 m, 1,2 km */
  protected distance(m: number): string {
    return m < 1000 ? `${m} m` : `${(m / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} km`;
  }
  protected readonly iconeCat = iconeCategorie;

  private readonly photo = viewChild<ElementRef<HTMLElement>>('photo');
  private readonly titre = viewChild<ElementRef<HTMLElement>>('titre');

  /** Clic simple vers le détail public : la photo et le titre « voyagent » jusqu'à la page suivante. */
  protected preparerTransition(e: MouseEvent) {
    if (this.lien() || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    nommer([
      [this.photo()?.nativeElement, 'photo-signalement'],
      [this.titre()?.nativeElement, 'titre-signalement'],
    ]);
  }
}

/** Un nom de transition ne peut être porté que par un seul élément à la fois. */
let nommes: HTMLElement[] = [];

function nommer(elements: [HTMLElement | undefined, string][]) {
  for (const e of nommes) e.style.viewTransitionName = '';
  nommes = [];
  for (const [element, nom] of elements) {
    if (!element) continue;
    element.style.viewTransitionName = nom;
    nommes.push(element);
  }
}
