// ==========================================
// ANIMATIONS RÉUTILISABLES
// - uaApparition : l'élément apparaît quand il entre dans l'écran
// - uaPointeur   : position du curseur exposée en variables CSS
//                  (inclinaison 3D, reflet, lueur : c'est le CSS qui décide)
// - uaAimant     : le bouton est légèrement attiré par le curseur
// - uaPastille   : une pastille glisse sous le lien survolé d'un menu
// - ua-compteur  : un nombre qui défile jusqu'à sa valeur
// Les écouteurs sont posés hors détection de changements (aucun cycle
// Angular à chaque mouvement de souris).
// ==========================================

import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  Directive,
  ElementRef,
  afterNextRender,
  effect,
  inject,
  input,
  untracked,
} from '@angular/core';

const calme = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const souris = () => matchMedia('(hover: hover) and (pointer: fine)').matches;

// --- Observateur partagé : une seule instance pour toute l'application ---

const rappels = new WeakMap<Element, () => void>();
const observateurs = new Map<string, IntersectionObserver>();

/** Appelle `rappel` une fois, quand l'élément entre dans l'écran. Renvoie de quoi annuler. */
export function quandVisible(element: Element, rappel: () => void, marge = '0px 0px -8% 0px') {
  let obs = observateurs.get(marge);
  if (!obs) {
    obs = new IntersectionObserver(
      (entrees, o) => {
        for (const entree of entrees) {
          if (!entree.isIntersecting) continue;
          rappels.get(entree.target)?.();
          rappels.delete(entree.target);
          o.unobserve(entree.target);
        }
      },
      { rootMargin: marge, threshold: 0.08 },
    );
    observateurs.set(marge, obs);
  }
  rappels.set(element, rappel);
  obs.observe(element);
  return () => {
    rappels.delete(element);
    obs.unobserve(element);
  };
}

/**
 * Apparition à l'entrée dans l'écran.
 * Variantes : '' (monte), 'gauche', 'droite', 'zoom', 'groupe' (les enfants
 * s'animent eux-mêmes en CSS, décalés grâce à --i).
 */
@Directive({
  selector: '[uaApparition]',
  host: {
    class: 'apparition',
    '[class.apparition-gauche]': "variante() === 'gauche'",
    '[class.apparition-droite]': "variante() === 'droite'",
    '[class.apparition-zoom]': "variante() === 'zoom'",
    '[class.apparition-groupe]': "variante() === 'groupe'",
  },
})
export class Apparition {
  readonly variante = input('', { alias: 'uaApparition' });
  private arret?: () => void;

  constructor() {
    const element = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
    afterNextRender(() => {
      this.arret = quandVisible(element, () => element.classList.add('visible'));
    });
    inject(DestroyRef).onDestroy(() => this.arret?.());
  }
}

/** Variables CSS --px/--py (pixels) et --nx/--ny (-0,5 à 0,5) selon le curseur. */
@Directive({ selector: '[uaPointeur]' })
export class Pointeur {
  constructor() {
    const element = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
    let image = 0;
    let dernier: PointerEvent | undefined;

    const ecrire = () => {
      image = 0;
      if (!dernier) return;
      const r = element.getBoundingClientRect();
      const px = dernier.clientX - r.left;
      const py = dernier.clientY - r.top;
      element.style.setProperty('--px', `${px.toFixed(0)}px`);
      element.style.setProperty('--py', `${py.toFixed(0)}px`);
      element.style.setProperty('--nx', (px / r.width - 0.5).toFixed(3));
      element.style.setProperty('--ny', (py / r.height - 0.5).toFixed(3));
    };
    const bouger = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse') return;
      dernier = e;
      image ||= requestAnimationFrame(ecrire);
    };
    const quitter = () => {
      dernier = undefined;
      element.style.setProperty('--nx', '0');
      element.style.setProperty('--ny', '0');
    };

    if (!souris() || calme()) return;
    element.addEventListener('pointermove', bouger, { passive: true });
    element.addEventListener('pointerleave', quitter, { passive: true });
    inject(DestroyRef).onDestroy(() => {
      cancelAnimationFrame(image);
      element.removeEventListener('pointermove', bouger);
      element.removeEventListener('pointerleave', quitter);
    });
  }
}

/** Bouton « aimanté » : il glisse de quelques pixels vers le curseur. */
@Directive({ selector: '[uaAimant]', host: { class: 'aimant' } })
export class Aimant {
  /** Déplacement maximal en pixels. */
  readonly force = input(7, { alias: 'uaAimant', transform: (v: unknown) => Number(v) || 7 });

  constructor() {
    const element = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
    let image = 0;

    const bouger = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse') return;
      cancelAnimationFrame(image);
      image = requestAnimationFrame(() => {
        const r = element.getBoundingClientRect();
        const dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2);
        const dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
        const f = this.force();
        element.style.translate = `${(dx * f).toFixed(1)}px ${(dy * f * 0.6).toFixed(1)}px`;
      });
    };
    const quitter = () => {
      cancelAnimationFrame(image);
      element.style.translate = '';
    };

    if (!souris() || calme()) return;
    element.addEventListener('pointermove', bouger, { passive: true });
    element.addEventListener('pointerleave', quitter, { passive: true });
    inject(DestroyRef).onDestroy(() => {
      cancelAnimationFrame(image);
      element.removeEventListener('pointermove', bouger);
      element.removeEventListener('pointerleave', quitter);
    });
  }
}

/**
 * Pastille glissante d'un menu : elle suit le lien survolé et revient sur
 * le lien actif (classe « actif ») quand le curseur quitte le menu.
 */
@Directive({ selector: '[uaPastille]', host: { class: 'avec-pastille', '[class.pastille-repos]': 'repos()' } })
export class Pastille {
  /** Lot 10 : uaPastille="repos" laisse la pastille posée sur le lien actif (menu du site public). */
  readonly repos = input(false, { alias: 'uaPastille', transform: (v: unknown) => v === 'repos' });

  constructor() {
    const menu = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
    const pastille = document.createElement('span');
    pastille.className = 'pastille-nav';
    pastille.setAttribute('aria-hidden', 'true');

    const placer = (lien: HTMLElement | null) => {
      if (!lien || !menu.contains(lien) || lien.offsetParent === null) {
        pastille.classList.remove('visible');
        return;
      }
      const m = menu.getBoundingClientRect();
      const r = lien.getBoundingClientRect();
      const s = pastille.style;
      s.translate = `${r.left - m.left + menu.scrollLeft}px ${r.top - m.top + menu.scrollTop}px`;
      s.width = `${r.width}px`;
      s.height = `${r.height}px`;
      if (!pastille.classList.contains('visible')) {
        // Apparition sur place, sans glisser depuis l'ancienne position
        pastille.classList.add('sans-transition');
        requestAnimationFrame(() => pastille.classList.remove('sans-transition'));
      }
      pastille.classList.add('visible');
    };
    const survol = (e: PointerEvent) => {
      const lien = (e.target as Element).closest<HTMLElement>('a, button');
      if (lien && menu.contains(lien)) placer(lien);
    };
    const quitter = () => placer(menu.querySelector<HTMLElement>('.actif'));

    // Posée sur le lien actif : elle suit les changements de page et de taille
    let suivi: MutationObserver | null = null;
    let taille: ResizeObserver | null = null;
    afterNextRender(() => {
      menu.prepend(pastille);
      if (this.repos()) {
        const reposer = () => requestAnimationFrame(quitter);
        document.fonts?.ready.then(reposer);
        // (les classes de la pastille elle-même ne comptent pas : sinon elle se relancerait sans fin)
        suivi = new MutationObserver((changements) => { if (changements.some((c) => c.target !== pastille)) reposer(); });
        suivi.observe(menu, { subtree: true, attributes: true, attributeFilter: ['class'] });
        taille = new ResizeObserver(reposer);
        taille.observe(menu);
      }
      if (!souris()) return;
      menu.addEventListener('pointerover', survol, { passive: true });
      menu.addEventListener('pointerleave', quitter, { passive: true });
    });
    inject(DestroyRef).onDestroy(() => {
      suivi?.disconnect();
      taille?.disconnect();
      menu.removeEventListener('pointerover', survol);
      menu.removeEventListener('pointerleave', quitter);
      pastille.remove();
    });
  }
}

/** Nombre qui défile de 0 (ou de l'ancienne valeur) jusqu'à la nouvelle, une fois visible. */
@Component({
  selector: 'ua-compteur',
  template: `<span class="lecteur-seul">{{ texte(valeur()) }}</span><span aria-hidden="true" #nombre></span>`,
  styles: ':host { font-variant-numeric: tabular-nums; }',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Compteur {
  readonly valeur = input.required<number>();
  readonly decimales = input(0);
  readonly suffixe = input('');
  readonly duree = input(1400);

  private readonly hote = inject<ElementRef<HTMLElement>>(ElementRef).nativeElement;
  private affiche = 0;
  private image = 0;
  private visible = false;
  private arret?: () => void;

  constructor() {
    afterNextRender(() => {
      this.ecrire(0);
      this.arret = quandVisible(this.hote, () => {
        this.visible = true;
        this.lancer(this.valeur());
      }, '0px');
    });

    effect(() => {
      const v = this.valeur();
      untracked(() => {
        if (this.visible) this.lancer(v);
      });
    });

    inject(DestroyRef).onDestroy(() => {
      this.arret?.();
      cancelAnimationFrame(this.image);
    });
  }

  protected texte(n: number): string {
    return (
      n.toLocaleString('fr-FR', { minimumFractionDigits: this.decimales(), maximumFractionDigits: this.decimales() }) +
      this.suffixe()
    );
  }

  private ecrire(n: number) {
    const cible = this.hote.lastElementChild;
    if (cible) cible.textContent = this.texte(n);
  }

  private lancer(fin: number) {
    cancelAnimationFrame(this.image);
    const debut = this.affiche;
    if (calme() || debut === fin) {
      this.affiche = fin;
      this.ecrire(fin);
      return;
    }
    const t0 = performance.now();
    const duree = this.duree();
    const pas = (t: number) => {
      const p = Math.min(1, (t - t0) / duree);
      const e = 1 - Math.pow(1 - p, 4); // décélération marquée en fin de course
      const brut = debut + (fin - debut) * e;
      const facteur = 10 ** this.decimales();
      this.affiche = p === 1 ? fin : Math.round(brut * facteur) / facteur;
      this.ecrire(this.affiche);
      if (p < 1) this.image = requestAnimationFrame(pas);
    };
    this.image = requestAnimationFrame(pas);
  }
}
