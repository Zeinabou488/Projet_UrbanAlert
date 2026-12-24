// ==========================================
// ACCUEIL (lot 10 : maquette « plateforme nationale »)
// Héros nuit : le titre change de mot, la Guinée s'allume en points
// depuis Conakry et les derniers signalements défilent en cartes
// empilées. Puis le ruban jaune des catégories, les chiffres publics
// (compteurs et jauge), le trajet d'un signalement qui se remplit au
// défilement, et ce qui mobilise les habitants.
// ==========================================

import { afterNextRender, ChangeDetectionStrategy, Component, DestroyRef, ElementRef, inject, signal, viewChild } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Accueil, ResumeSignalement } from '../../core/modeles';
import { Session } from '../../core/session';
import { Aimant, Apparition, Compteur, Pointeur, quandVisible } from '../../partage/animations';
import { CarteGuinee } from '../../partage/carte-guinee';
import { MessageErreur } from '../../partage/elements';
import { FicheSignalement } from '../../partage/fiche-signalement';
import { Icone } from '../../partage/icone';

/** État affiché dans une carte du flux */
export type EtatFlux = 'attente' | 'cours' | 'urgent' | 'resolu';

export interface EntreeFlux {
  cle: number;
  titre: string;
  lieu: string;
  etat: EtatFlux;
  libelle: string;
  /** 'entre' : pas encore posée ; 'sort' : en train de disparaître */
  phase: '' | 'entre' | 'sort';
}

const COULEURS: Record<EtatFlux, string> = { attente: '#fcd116', cours: '#6aa8ff', urgent: '#ff4d5e', resolu: '#2bd18f' };

/**
 * Carte du flux pour un signalement : son type, son lieu et son état.
 * Une urgence non résolue s'affiche « Urgent » ; un problème résolu sans
 * travaux (type « sans réparation ») s'affiche « Résolu », sinon « Réparé ».
 */
export function versFlux(s: ResumeSignalement): Omit<EntreeFlux, 'cle' | 'phase'> {
  const etat: EtatFlux = s.statut.code === 'resolu' ? 'resolu' : s.urgence ? 'urgent' : s.statut.code === 'en_cours' ? 'cours' : 'attente';
  const libelles: Record<EtatFlux, string> = {
    attente: 'Signalé',
    cours: 'En cours',
    urgent: 'Urgent',
    resolu: s.sous_categorie.sans_reparation ? 'Résolu' : 'Réparé',
  };
  return {
    titre: s.sous_categorie.nom,
    lieu: [s.quartier?.nom, s.commune?.nom].filter(Boolean).join(', '),
    etat,
    libelle: libelles[etat],
  };
}

/** Les mots qui défilent dans la plaque jaune du titre */
const MOTS = ['une route abîmée', "une fuite d'eau", 'des ordures', 'un égout bouché', 'une inondation'];

@Component({
  selector: 'ua-page-accueil',
  imports: [DecimalPipe, RouterLink, CarteGuinee, FicheSignalement, Icone, MessageErreur, Aimant, Apparition, Compteur, Pointeur],
  templateUrl: './accueil.html',
  styleUrl: './accueil.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(window:scroll)': 'avancer()', '(window:resize)': 'avancer()' },
})
export class PageAccueil {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);

  protected readonly donnees = signal<Accueil | null>(null);
  protected readonly communes = signal<number | null>(null);
  protected readonly delai = signal<number | null>(null);
  protected readonly erreur = signal('');
  protected readonly flux = signal<EntreeFlux[]>([]);
  /** Remplissage du trajet (0 à 1) */
  protected readonly progression = signal(0);
  protected readonly jaugeVue = signal(false);
  protected readonly titre = 'Signalez une route abîmée. Suivez sa réparation.';
  protected readonly etapes = [
    { titre: 'Vous signalez', texte: 'Une photo, un point sur la carte, deux lignes de description.' },
    { titre: 'Le service vérifie', texte: 'Un agent valide le signalement et fixe sa priorité.' },
    { titre: 'Les équipes interviennent', texte: 'Le statut passe « en cours » et chacun suit l\'avancement.' },
    { titre: "C'est réparé", texte: 'Le point passe au vert sur la carte et une notification vous prévient.' },
  ];

  private readonly carte = viewChild(CarteGuinee);
  private readonly plaque = viewChild<ElementRef<HTMLElement>>('plaque');
  private readonly trajet = viewChild<ElementRef<HTMLElement>>('trajet');
  private readonly jauge = viewChild<ElementRef<HTMLElement>>('jauge');

  private readonly reduit = matchMedia('(prefers-reduced-motion: reduce)').matches;
  private derniers: Omit<EntreeFlux, 'cle' | 'phase'>[] = [];
  private positions: [number | null, number | null][] = [];
  private iFlux = 0;
  private cle = 0;
  private iMot = 0;
  private readonly minuteurs: ReturnType<typeof setTimeout>[] = [];
  private intervalles: ReturnType<typeof setInterval>[] = [];

  constructor() {
    this.charger();

    afterNextRender(() => {
      document.fonts.ready.then(() => {
        this.changerMot();
        if (!this.reduit) this.minuteurs.push(setTimeout(() => this.intervalles.push(setInterval(() => this.changerMot(), 2600)), 1400));
      });
      this.avancer();
      const jauge = this.jauge()?.nativeElement;
      if (jauge) this.arretJauge = quandVisible(jauge, () => this.jaugeVue.set(true));
    });

    inject(DestroyRef).onDestroy(() => {
      this.minuteurs.forEach(clearTimeout);
      this.intervalles.forEach(clearInterval);
      this.arretJauge?.();
    });
  }

  private arretJauge?: () => void;

  protected async charger() {
    this.erreur.set('');
    try {
      const [accueil, recents] = await Promise.all([
        firstValueFrom(this.api.accueil()),
        firstValueFrom(this.api.signalements({ tri: 'recents' })),
      ]);
      this.donnees.set(accueil);
      this.preparerFlux(recents.resultats);
    } catch (e) {
      this.erreur.set((e as { erreur?: string }).erreur ?? 'Chargement impossible.');
    }
    // Chiffres secondaires : la page reste utile s'ils manquent
    firstValueFrom(this.api.referentiel()).then((r) => this.communes.set(r.communes.length), () => {});
    firstValueFrom(this.api.transparence()).then((t) => this.delai.set(t.global.delai_moyen_jours), () => {});
  }

  // --- Mot qui change dans le titre (animation de la maquette) ---

  private changerMot() {
    const plaque = this.plaque()?.nativeElement;
    if (!plaque) return;
    const tous = plaque.querySelectorAll<HTMLElement>('.mot');
    tous.forEach((m, i) => { if (i < tous.length - 1) m.remove(); });
    const ancien = tous[tous.length - 1];
    const mot = document.createElement('span');
    mot.className = 'mot';
    mot.textContent = MOTS[this.iMot++ % MOTS.length];
    plaque.append(mot);
    plaque.style.width = mot.offsetWidth + 'px';
    if (!ancien) return;
    mot.animate([{ transform: 'translateY(105%)' }, { transform: 'none' }], { duration: 750, easing: 'cubic-bezier(.16,1,.3,1)' });
    ancien
      .animate([{ transform: 'none' }, { transform: 'translateY(-105%)' }], { duration: 520, easing: 'cubic-bezier(.7,0,.84,0)', fill: 'forwards' })
      .finished.then(() => ancien.remove(), () => ancien.remove());
  }

  // --- Flux des derniers signalements de Conakry ---

  private preparerFlux(liste: ResumeSignalement[]) {
    const retenus = liste.filter((s) => s.statut.code !== 'rejete').slice(0, 10);
    this.derniers = retenus.map(versFlux);
    this.positions = retenus.map((s) => [s.position?.lat ?? null, s.position?.lng ?? null]);
    if (!this.derniers.length) return;
    // Trois cartes posées l'une après l'autre, puis une nouvelle toutes les 3,2 s
    this.minuteurs.push(
      setTimeout(() => {
        this.ajouter();
        this.minuteurs.push(setTimeout(() => this.ajouter(), 500), setTimeout(() => this.ajouter(), 1000));
        if (!this.reduit) this.intervalles.push(setInterval(() => this.ajouter(), 3200));
      }, 2300),
    );
  }

  private ajouter() {
    const i = this.iFlux++ % this.derniers.length;
    const entree: EntreeFlux = { ...this.derniers[i], cle: this.cle++, phase: 'entre' };
    const liste = [entree, ...this.flux().filter((e) => e.phase !== 'sort')].map((e, rang) =>
      rang > 2 ? { ...e, phase: 'sort' as const } : e,
    );
    this.flux.set(liste);
    // Deux images plus tard, la carte glisse à sa place
    requestAnimationFrame(() => requestAnimationFrame(() =>
      this.flux.update((l) => l.map((e) => (e.cle === entree.cle ? { ...e, phase: '' } : e))),
    ));
    setTimeout(() => this.flux.update((l) => l.filter((e) => e.phase !== 'sort')), 600);
    const [lat, lng] = this.positions[i] ?? [null, null];
    this.carte()?.ping(COULEURS[entree.etat], lat, lng);
  }

  /** Rang de chaque carte affichée (les cartes qui sortent gardent leur place) */
  protected rang(e: EntreeFlux): number {
    return this.flux().indexOf(e);
  }

  // --- Trajet : la ligne se remplit au défilement ---

  protected avancer() {
    const trajet = this.trajet()?.nativeElement;
    if (!trajet) return;
    const r = trajet.getBoundingClientRect();
    const vh = window.innerHeight;
    this.progression.set(Math.max(0, Math.min(1, (vh * 0.95 - r.top) / (vh * 0.4))));
  }

  protected atteint(i: number): boolean {
    const p = this.progression();
    return p > 0 && p >= i / (this.etapes.length - 1) - 0.001;
  }
}
