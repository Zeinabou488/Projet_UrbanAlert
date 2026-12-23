// ==========================================
// ACCUEIL
// La carte de Conakry en direct occupe tout le haut de page : les repères
// « tombent » un à un, le titre se dévoile mot par mot, la plaque jaune
// s'incline vers le curseur. Plus bas, chaque bloc apparaît en entrant
// dans l'écran et les chiffres défilent jusqu'à leur valeur.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Accueil, GroupeCarte, PointCarte } from '../../core/modeles';
import { Session } from '../../core/session';
import { Aimant, Apparition, Compteur, Pointeur } from '../../partage/animations';
import { Carte } from '../../partage/carte';
import { MessageErreur } from '../../partage/elements';
import { FicheSignalement } from '../../partage/fiche-signalement';
import { Icone, iconeCategorie } from '../../partage/icone';

@Component({
  selector: 'ua-page-accueil',
  imports: [RouterLink, Carte, FicheSignalement, Icone, MessageErreur, Aimant, Apparition, Compteur, Pointeur],
  templateUrl: './accueil.html',
  styleUrl: './accueil.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageAccueil {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  private readonly router = inject(Router);

  protected readonly donnees = signal<Accueil | null>(null);
  protected readonly points = signal<PointCarte[]>([]);
  protected readonly groupes = signal<GroupeCarte[]>([]);
  protected readonly erreur = signal('');
  protected readonly iconeCat = iconeCategorie;
  protected readonly titre = 'Signalez ce qui ne va pas dans votre quartier.';
  protected readonly motsTitre = this.titre.split(' ');

  /** Sur grand écran, le panneau couvre le bord gauche de la carte : on recadre à droite de lui. */
  protected readonly marges = computed<[number, number, number, number]>(() =>
    window.matchMedia('(min-width: 900px)').matches ? [60, 60, 60, Math.min(670, window.innerWidth * 0.62)] : [30, 30, 30, 30],
  );

  protected readonly maxCategorie = computed(() => Math.max(1, ...(this.donnees()?.par_categorie ?? []).map((c) => c.nb)));

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      const [accueil, carte] = await Promise.all([firstValueFrom(this.api.accueil()), firstValueFrom(this.api.carte())]);
      this.donnees.set(accueil);
      this.points.set(carte.points);
      this.groupes.set(carte.groupes);
    } catch (e) {
      this.erreur.set((e as { erreur?: string }).erreur ?? 'Chargement impossible.');
    }
  }

  protected nombre(n: number | undefined): string {
    return (n ?? 0).toLocaleString('fr-FR');
  }

  /** Pastille de la carte d'accueil : ouvrir la carte complète sur ce quartier. */
  protected ouvrirCarte(vue: { lat: number; lng: number; zoom: number }) {
    // Au moins le niveau du quartier : les signalements y apparaissent un par un
    const zoom = Math.max(vue.zoom, 15);
    this.router.navigate(['/carte'], { queryParams: { lat: vue.lat.toFixed(5), lng: vue.lng.toFixed(5), zoom } });
  }
}
