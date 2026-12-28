// ==========================================
// CHOIX D'UNE PÉRIODE (lot 9)
// Un bouton qui ouvre des périodes rapides (aujourd'hui, 7 jours, ce
// mois…) et un calendrier aux couleurs du site : un premier clic choisit le
// premier jour, un second le dernier. Dates au format AAAA-MM-JJ, en heure
// locale, comme les champs « date » qu'il remplace.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, ElementRef, Injector, afterNextRender, computed, inject, input, output, signal, viewChild } from '@angular/core';

import { Icone } from './icone';

export interface Periode {
  debut: string | null;
  fin: string | null;
}

interface PeriodeRapide extends Periode {
  code: string;
  libelle: string;
}

interface Jour {
  iso: string;
  numero: number;
  /** Colonne de la semaine (1 = lundi) : seul le premier jour du mois en a besoin */
  colonne: number;
  etiquette: string;
}

const MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'];
const MOIS_COURTS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.'];
const JOURS = [
  { court: 'lu', long: 'lundi' }, { court: 'ma', long: 'mardi' }, { court: 'me', long: 'mercredi' },
  { court: 'je', long: 'jeudi' }, { court: 've', long: 'vendredi' }, { court: 'sa', long: 'samedi' }, { court: 'di', long: 'dimanche' },
];

/** Date locale vers AAAA-MM-JJ */
export function versIso(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

/** AAAA-MM-JJ vers une date locale (minuit), ou null */
export function depuisIso(s: string | null | undefined): Date | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s ?? '');
  return m ? new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])) : null;
}

function decaler(d: Date, jours: number): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate() + jours);
}

/** Les périodes proposées d'un clic, calculées à partir d'aujourd'hui */
export function periodesRapides(maintenant = new Date()): PeriodeRapide[] {
  const j = new Date(maintenant.getFullYear(), maintenant.getMonth(), maintenant.getDate());
  const aujourdhui = versIso(j);
  const hier = versIso(decaler(j, -1));
  return [
    { code: 'aujourdhui', libelle: "Aujourd'hui", debut: aujourdhui, fin: aujourdhui },
    { code: 'hier', libelle: 'Hier', debut: hier, fin: hier },
    { code: '7j', libelle: '7 derniers jours', debut: versIso(decaler(j, -6)), fin: aujourdhui },
    { code: '30j', libelle: '30 derniers jours', debut: versIso(decaler(j, -29)), fin: aujourdhui },
    { code: 'mois', libelle: 'Ce mois-ci', debut: versIso(new Date(j.getFullYear(), j.getMonth(), 1)), fin: aujourdhui },
    {
      code: 'mois-dernier', libelle: 'Le mois dernier',
      debut: versIso(new Date(j.getFullYear(), j.getMonth() - 1, 1)), fin: versIso(new Date(j.getFullYear(), j.getMonth(), 0)),
    },
    { code: 'annee', libelle: 'Cette année', debut: versIso(new Date(j.getFullYear(), 0, 1)), fin: aujourdhui },
  ];
}

function jourCourt(d: Date, avecAnnee: boolean): string {
  return `${d.getDate() === 1 ? '1er' : d.getDate()} ${MOIS_COURTS[d.getMonth()]}${avecAnnee ? ' ' + d.getFullYear() : ''}`;
}

/** Texte du bouton : « 7 derniers jours », « Du 3 au 12 déc. », « Le 5 nov. »… */
export function libellePeriode(debut: string | null | undefined, fin: string | null | undefined, vide = 'Toutes les dates', maintenant = new Date()): string {
  if (!debut && !fin) return vide;
  const rapide = periodesRapides(maintenant).find((p) => p.debut === debut && p.fin === fin);
  if (rapide) return rapide.libelle;
  const annee = maintenant.getFullYear();
  const d = depuisIso(debut);
  const f = depuisIso(fin);
  if (d && f) {
    if (debut === fin) return `Le ${jourCourt(d, d.getFullYear() !== annee)}`;
    const memeAnnee = d.getFullYear() === f.getFullYear();
    const anneeFin = !memeAnnee || f.getFullYear() !== annee;
    if (memeAnnee && d.getMonth() === f.getMonth()) return `Du ${d.getDate() === 1 ? '1er' : d.getDate()} au ${jourCourt(f, anneeFin)}`;
    return `Du ${jourCourt(d, !memeAnnee)} au ${jourCourt(f, anneeFin)}`;
  }
  if (d) return `Depuis le ${jourCourt(d, d.getFullYear() !== annee)}`;
  return `Jusqu'au ${jourCourt(f!, f!.getFullYear() !== annee)}`;
}

@Component({
  selector: 'ua-periode',
  imports: [Icone],
  host: {
    '(document:pointerdown)': 'dehors($event)',
    '(document:keydown.escape)': 'fermer(true)',
    '(window:resize)': 'placer()',
  },
  template: `
    <button type="button" class="controle controle-sm declencheur" [class.actif]="!!debut() || !!fin()"
      aria-haspopup="dialog" [attr.aria-expanded]="ouvert()" [attr.aria-label]="etiquette() + ' : ' + libelle()" (click)="basculer()">
      <ua-icone nom="calendrier" [taille]="16" />
      <span class="texte">{{ libelle() }}</span>
      <ua-icone nom="chevron-bas" [taille]="15" class="chevron" />
    </button>

    <!-- Au premier plan du navigateur (popover) : rien ne la coupe ni ne passe dessus -->
    <div #panneau class="panneau" popover="manual" role="dialog" [attr.aria-label]="etiquette()">
      @if (ouvert()) {
        <div class="rapides" role="group" aria-label="Périodes rapides">
          @for (p of rapides(); track p.code) {
            <button type="button" class="rapide" [attr.aria-pressed]="p.debut === debut() && p.fin === fin()" (click)="choisir(p.debut, p.fin)">{{ p.libelle }}</button>
          }
          <button type="button" class="rapide" [attr.aria-pressed]="!debut() && !fin()" (click)="choisir(null, null)">{{ vide() }}</button>
        </div>

        <div class="calendrier">
          <div class="tete-mois">
            <button type="button" class="nav" (click)="changerMois(-1)" aria-label="Mois précédent"><ua-icone nom="chevron-gauche" [taille]="18" /></button>
            <strong aria-live="polite">{{ titreMois() }}</strong>
            <button type="button" class="nav" (click)="changerMois(1)" [disabled]="!moisSuivant()" aria-label="Mois suivant"><ua-icone nom="chevron-droite" [taille]="18" /></button>
          </div>
          <div class="semaine" aria-hidden="true">
            @for (j of joursSemaine; track j.court) { <span>{{ j.court }}</span> }
          </div>
          <div class="jours" role="group" [attr.aria-label]="titreMois()" (keydown)="clavier($event)" (pointerleave)="survol.set(null)">
            @for (j of jours(); track j.iso) {
              <button type="button" class="jour" [attr.data-iso]="j.iso" [style.grid-column-start]="j.colonne || null"
                [class.debut]="j.iso === bornes().debut" [class.fin]="j.iso === bornes().fin"
                [class.dans]="dans(j.iso)" [class.aujourdhui]="j.iso === aujourdhui"
                [disabled]="!!max() && j.iso > max()!" [attr.tabindex]="j.iso === focus() ? 0 : -1"
                [attr.aria-pressed]="j.iso === bornes().debut || j.iso === bornes().fin" [attr.aria-label]="j.etiquette"
                (click)="cliquer(j.iso)" (pointerenter)="survol.set(j.iso)" (focus)="focus.set(j.iso)">
                <span class="numero">{{ j.numero }}</span>
              </button>
            }
          </div>
          <p class="consigne" aria-live="polite">
            @if (ancre()) { Choisissez le dernier jour (ou le même jour). } @else { Choisissez le premier jour, puis le dernier. }
          </p>
        </div>
      }
    </div>
  `,
  styles: `
    :host { position: relative; display: inline-flex; }

    .declencheur {
      display: inline-flex;
      align-items: center;
      gap: 0.45rem;
      width: auto;
      max-width: 100%;
      cursor: pointer;
      white-space: nowrap;
      text-align: left;

      .texte { overflow: hidden; text-overflow: ellipsis; }
      .chevron { margin-left: 0.15rem; color: var(--texte-3); transition: rotate var(--d-court) var(--ease); }
      &[aria-expanded='true'] .chevron { rotate: 180deg; }

      &.actif {
        border-color: var(--encre);
        background-color: var(--signal-pale);
        font-weight: 700;
      }
    }

    .panneau {
      position: fixed;
      inset: auto;
      margin: 0;
      overflow: visible;
      color: var(--texte);
      display: grid;
      grid-template-columns: 10.5rem 17.5rem;
      gap: 0.85rem;
      padding: 0.85rem;
      border: 1px solid var(--trait);
      border-radius: var(--r-l);
      background: var(--surface);
      box-shadow: var(--ombre-3);
      animation: entree-glisse var(--d-moyen) var(--ease);
    }

    .panneau:not(:popover-open) { display: none; }

    .rapides {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding-right: 0.85rem;
      border-right: 1px solid var(--trait);
    }

    .rapide {
      padding: 0.5rem 0.7rem 0.42rem;
      border: 0;
      border-radius: var(--r-s);
      background: none;
      color: var(--texte);
      font: inherit;
      font-size: var(--t-sm);
      text-align: left;
      cursor: pointer;

      &:hover { background: var(--surface-2); }
      &[aria-pressed='true'] {
        background: var(--signal-pale);
        box-shadow: inset 3px 0 0 var(--signal-fonce);
        font-weight: 700;
      }
    }

    .tete-mois {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 0.4rem;

      strong { font-size: var(--t-base); }
      strong::first-letter { text-transform: uppercase; }
    }

    .nav {
      display: grid;
      place-items: center;
      width: 34px;
      height: 34px;
      border: 1px solid var(--trait);
      border-radius: var(--r-rond);
      background: var(--surface);
      color: var(--encre);
      cursor: pointer;

      &:hover:not(:disabled) { background: var(--surface-2); }
      &:disabled { opacity: 0.35; cursor: default; }
    }

    .semaine, .jours {
      display: grid;
      grid-template-columns: repeat(7, 1fr);
    }

    .semaine span {
      padding-block: 0.3rem;
      color: var(--texte-3);
      font-size: var(--t-xs);
      font-weight: 700;
      text-align: center;
    }

    .jours { row-gap: 3px; }

    .jour {
      display: grid;
      place-items: center;
      height: 2.4rem;
      padding: 0;
      border: 0;
      background: none;
      color: var(--texte);
      font: inherit;
      font-size: var(--t-sm);
      font-variant-numeric: tabular-nums;
      cursor: pointer;

      .numero {
        display: grid;
        place-items: center;
        width: 2.2rem;
        height: 2.2rem;
        border-radius: var(--r-rond);
        transition: background-color var(--d-court) var(--ease);
      }

      &:hover:not(:disabled) .numero { background: var(--surface-3); }
      &:focus-visible { outline: none; }
      &:focus-visible .numero { box-shadow: 0 0 0 3px rgb(47 125 225 / 0.35); }
      &:disabled { color: var(--trait-fort); cursor: default; }

      // Aujourd'hui : un anneau jaune signal
      &.aujourdhui .numero { box-shadow: inset 0 0 0 2px var(--signal-fonce); font-weight: 700; }

      // La bande de la période, d'un bord à l'autre de la semaine
      &.dans { background: var(--signal-pale); }
      &.dans .numero { background: none; }
      &.debut:not(.fin) { background: linear-gradient(to right, transparent 50%, var(--signal-pale) 50%); }
      &.fin:not(.debut) { background: linear-gradient(to left, transparent 50%, var(--signal-pale) 50%); }
      &.debut .numero, &.fin .numero, &.debut:hover .numero, &.fin:hover .numero {
        background: var(--encre);
        color: #fff;
        font-weight: 700;
      }
    }

    .consigne {
      margin: 0.55rem 0 0;
      color: var(--texte-3);
      font-size: var(--t-xs);
    }

    // Téléphone : la fenêtre se centre, les périodes rapides passent au-dessus
    @media (max-width: 600px) {
      .panneau {
        top: 50%;
        left: 50%;
        grid-template-columns: minmax(0, 1fr);
        width: min(21rem, calc(100vw - 1.5rem));
        max-height: calc(100dvh - 2rem);
        overflow: auto;
        translate: -50% -50%;
        animation: none;
      }

      .rapides {
        flex-direction: row;
        flex-wrap: wrap;
        gap: 0.35rem;
        padding: 0 0 0.75rem;
        border-right: 0;
        border-bottom: 1px solid var(--trait);
      }
      .rapide {
        border: 1px solid var(--trait-fort);
        border-radius: var(--r-rond);
        &[aria-pressed='true'] { border-color: var(--signal-fonce); box-shadow: none; }
      }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ChoixPeriode {
  private readonly hote = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly injecteur = inject(Injector);
  private readonly panneau = viewChild.required<ElementRef<HTMLElement>>('panneau');
  /** Le défilement d'une page ou d'un conteneur déplace le bouton : la fenêtre le suit */
  private readonly suivre = () => this.placer();

  constructor() {
    inject(DestroyRef).onDestroy(() => document.removeEventListener('scroll', this.suivre, true));
  }

  readonly debut = input<string | null | undefined>(null);
  readonly fin = input<string | null | undefined>(null);
  /** Nom de la période, lu par les lecteurs d'écran (« Période de signalement ») */
  readonly etiquette = input('Période');
  /** Texte quand aucune date n'est choisie */
  readonly vide = input('Toutes les dates');
  /** Dernier jour possible : aujourd'hui par défaut */
  readonly max = input<string | null>(versIso(new Date()));
  /** « fin » : la fenêtre s'ouvre vers la gauche (bouton au bord droit) */
  readonly aligner = input<'debut' | 'fin'>('debut');
  readonly changer = output<Periode>();

  protected readonly joursSemaine = JOURS;
  protected readonly aujourdhui = versIso(new Date());
  protected readonly ouvert = signal(false);
  /** Premier jour cliqué, en attendant le second */
  protected readonly ancre = signal<string | null>(null);
  protected readonly survol = signal<string | null>(null);
  /** Jour qui reçoit le focus au clavier (un seul arrêt de tabulation) */
  protected readonly focus = signal(this.aujourdhui);
  /** Premier jour du mois affiché */
  protected readonly mois = signal(new Date());

  protected readonly rapides = computed(() => periodesRapides());
  protected readonly libelle = computed(() => libellePeriode(this.debut(), this.fin(), this.vide()));
  protected readonly titreMois = computed(() => `${MOIS[this.mois().getMonth()]} ${this.mois().getFullYear()}`);
  protected readonly moisSuivant = computed(() => {
    const max = depuisIso(this.max());
    const m = this.mois();
    return !max || new Date(m.getFullYear(), m.getMonth() + 1, 1) <= max;
  });

  protected readonly jours = computed<Jour[]>(() => {
    const m = this.mois();
    const nb = new Date(m.getFullYear(), m.getMonth() + 1, 0).getDate();
    const resultat: Jour[] = [];
    for (let n = 1; n <= nb; n++) {
      const d = new Date(m.getFullYear(), m.getMonth(), n);
      const semaine = (d.getDay() + 6) % 7;
      resultat.push({
        iso: versIso(d),
        numero: n,
        colonne: n === 1 ? semaine + 1 : 0,
        etiquette: `${JOURS[semaine].long} ${n === 1 ? '1er' : n} ${MOIS[d.getMonth()]} ${d.getFullYear()}`,
      });
    }
    return resultat;
  });

  /** Bornes affichées : la période choisie, ou celle en cours de choix (premier clic + survol) */
  protected readonly bornes = computed<Periode>(() => {
    const ancre = this.ancre();
    if (ancre) {
      const autre = this.survol() ?? ancre;
      return autre < ancre ? { debut: autre, fin: ancre } : { debut: ancre, fin: autre };
    }
    return { debut: this.debut() ?? null, fin: this.fin() ?? null };
  });

  protected dans(iso: string): boolean {
    const { debut, fin } = this.bornes();
    return !!debut && !!fin && iso > debut && iso < fin;
  }

  protected basculer() {
    if (this.ouvert()) {
      this.fermer(false);
      return;
    }
    const repere = depuisIso(this.fin()) ?? depuisIso(this.debut()) ?? depuisIso(this.max()) ?? new Date();
    this.mois.set(new Date(repere.getFullYear(), repere.getMonth(), 1));
    this.focus.set(versIso(repere));
    this.ancre.set(null);
    this.ouvert.set(true);
    this.panneau().nativeElement.showPopover();
    document.addEventListener('scroll', this.suivre, true);
    afterNextRender(() => this.placer(), { injector: this.injecteur });
  }

  /** Sous le bouton (ou au-dessus s'il n'y a pas la place), sans sortir de l'écran */
  protected placer() {
    if (!this.ouvert()) return;
    const panneau = this.panneau().nativeElement;
    if (matchMedia('(max-width: 600px)').matches) {
      panneau.style.top = panneau.style.left = '';
      return;
    }
    const bouton = this.hote.nativeElement.querySelector('.declencheur')!.getBoundingClientRect();
    const { width, height } = panneau.getBoundingClientRect();
    const marge = 8;
    let gauche = this.aligner() === 'fin' ? bouton.right - width : bouton.left;
    gauche = Math.max(marge, Math.min(gauche, innerWidth - width - marge));
    let haut = bouton.bottom + 6;
    if (haut + height > innerHeight - marge && bouton.top - 6 - height >= marge) haut = bouton.top - 6 - height;
    panneau.style.left = `${Math.round(gauche)}px`;
    panneau.style.top = `${Math.round(haut)}px`;
  }

  protected fermer(rendreFocus: boolean) {
    if (!this.ouvert()) return;
    this.ouvert.set(false);
    this.panneau().nativeElement.hidePopover();
    document.removeEventListener('scroll', this.suivre, true);
    this.ancre.set(null);
    this.survol.set(null);
    if (rendreFocus) this.hote.nativeElement.querySelector<HTMLElement>('.declencheur')?.focus();
  }

  protected dehors(e: PointerEvent) {
    if (this.ouvert() && !this.hote.nativeElement.contains(e.target as Node)) this.fermer(false);
  }

  protected choisir(debut: string | null, fin: string | null) {
    this.changer.emit({ debut, fin });
    this.fermer(true);
  }

  protected cliquer(iso: string) {
    const ancre = this.ancre();
    if (!ancre) {
      this.ancre.set(iso);
      this.focus.set(iso);
      return;
    }
    this.choisir(iso < ancre ? iso : ancre, iso < ancre ? ancre : iso);
  }

  protected changerMois(sens: number) {
    const m = this.mois();
    this.mois.set(new Date(m.getFullYear(), m.getMonth() + sens, 1));
    const focus = depuisIso(this.focus());
    if (focus) {
      const voulu = new Date(focus.getFullYear(), focus.getMonth() + sens, 1);
      const dernier = new Date(voulu.getFullYear(), voulu.getMonth() + 1, 0).getDate();
      this.focus.set(this.borner(versIso(new Date(voulu.getFullYear(), voulu.getMonth(), Math.min(focus.getDate(), dernier)))));
    }
    // Au dernier mois possible, « Mois suivant » se désactive : le focus passe sur un jour
    if (!this.moisSuivant() && document.activeElement?.closest('.nav')) this.focaliser(this.focus());
  }

  private focaliser(iso: string) {
    setTimeout(() => this.hote.nativeElement.querySelector<HTMLElement>(`[data-iso="${iso}"]`)?.focus());
  }

  /** Flèches : jour par jour ou semaine par semaine ; Page préc./suiv. : mois par mois */
  protected clavier(e: KeyboardEvent) {
    const pas: Record<string, number> = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
    const actuel = depuisIso(this.focus());
    if (!actuel) return;
    let cible: Date | null = null;
    if (e.key in pas) cible = decaler(actuel, pas[e.key]);
    else if (e.key === 'PageUp' || e.key === 'PageDown') {
      const sens = e.key === 'PageUp' ? -1 : 1;
      const dernier = new Date(actuel.getFullYear(), actuel.getMonth() + sens + 1, 0).getDate();
      cible = new Date(actuel.getFullYear(), actuel.getMonth() + sens, Math.min(actuel.getDate(), dernier));
    } else if (e.key === 'Home') cible = decaler(actuel, -((actuel.getDay() + 6) % 7));
    else if (e.key === 'End') cible = decaler(actuel, 6 - ((actuel.getDay() + 6) % 7));
    if (!cible) return;
    e.preventDefault();
    const iso = this.borner(versIso(cible));
    const d = depuisIso(iso)!;
    this.mois.set(new Date(d.getFullYear(), d.getMonth(), 1));
    this.focus.set(iso);
    if (this.ancre()) this.survol.set(iso);
    this.focaliser(iso);
  }

  private borner(iso: string): string {
    const max = this.max();
    return max && iso > max ? max : iso;
  }
}
