// ==========================================
// RECHERCHE RAPIDE (lot 7) : la loupe de l'en-tête, ou la touche « / ».
// Un numéro (« 204 ») ouvre ce signalement ; des mots cherchent dans les
// signalements publics (titre, description, type, adresse) et les quartiers.
// ==========================================

import {
  ChangeDetectionStrategy, Component, DestroyRef, ElementRef, inject, signal, viewChild,
} from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../core/api';
import { ResultatRecherche } from '../core/modeles';
import { BadgeStatut } from './badges';
import { Icone, iconeCategorie } from './icone';

@Component({
  selector: 'ua-recherche-rapide',
  imports: [RouterLink, Icone, BadgeStatut],
  template: `
    <button type="button" class="btn btn-fantome btn-icone loupe" (click)="ouvrir()" aria-label="Rechercher un signalement ou un quartier (touche /)"
      title="Rechercher (touche /)">
      <ua-icone nom="chercher" [taille]="21" />
    </button>

    <dialog #boite class="palette" (close)="fermee()" (click)="clicFond($event)" aria-label="Recherche rapide">
      <div class="saisie">
        <ua-icone nom="chercher" [taille]="20" />
        <input #champ type="search" [value]="texte()" (input)="taper(champ.value)" (keydown)="clavier($event)"
          placeholder="Un numéro, un problème, un quartier…" maxlength="100" aria-label="Rechercher"
          aria-controls="resultats-rapides" autocomplete="off" />
        <kbd>Échap</kbd>
      </div>

      <div id="resultats-rapides" class="resultats" aria-live="polite" [attr.aria-busy]="chargement()">
        @if (r(); as r) {
          @if (r.signalements.length) {
            <p class="groupe">Signalements</p>
            <ul>
              @for (s of r.signalements; track s.id) {
                <li>
                  <a [routerLink]="['/signalements', s.id]" (click)="fermer()" (keydown)="fleches($event)">
                    <span class="pastille" [style.--c]="s.categorie.couleur"><ua-icone [nom]="iconeCat(s.categorie.icone)" [taille]="16" /></span>
                    <span class="texte">
                      <strong>{{ s.titre }}</strong>
                      <small>n° {{ s.id }} · {{ s.quartier.nom }}, {{ s.commune.nom }}</small>
                    </span>
                    <ua-statut [statut]="s.statut" />
                  </a>
                </li>
              }
            </ul>
          }
          @if (r.quartiers.length) {
            <p class="groupe">Quartiers</p>
            <ul>
              @for (q of r.quartiers; track q.id) {
                <li>
                  <a routerLink="/signalements" [queryParams]="{ commune: q.commune.id, quartier: q.id, statut: 'ouverts' }" (click)="fermer()" (keydown)="fleches($event)">
                    <span class="pastille"><ua-icone nom="repere" [taille]="16" /></span>
                    <span class="texte">
                      <strong>{{ q.nom }}</strong>
                      <small>{{ q.commune.nom }} · {{ q.ouverts }} {{ q.ouverts > 1 ? 'problèmes en attente ou en cours' : 'problème en attente ou en cours' }}</small>
                    </span>
                  </a>
                </li>
              }
            </ul>
          }
          @if (!r.signalements.length && !r.quartiers.length && texte().trim().length >= 2) {
            <p class="vide">Rien ne correspond à « {{ texte().trim() }} ».</p>
          }
        } @else if (!texte().trim()) {
          <p class="vide">Tapez le numéro d'un signalement (« 204 »), un mot (« caniveau ») ou un quartier (« Kipé »).</p>
        }
      </div>

      @if (texte().trim().length >= 2) {
        <a class="tout" routerLink="/signalements" [queryParams]="{ recherche: texte().trim() }" (click)="fermer()" (keydown)="fleches($event)">
          Voir tous les résultats pour « {{ texte().trim() }} » <ua-icone nom="fleche-droite" [taille]="16" />
        </a>
      }
    </dialog>
  `,
  styles: `
    :host { display: contents; }
    .palette {
      width: min(620px, calc(100vw - 1.5rem)); max-height: min(70dvh, 560px); margin: 9vh auto auto; padding: 0;
      border: 0; border-radius: var(--r-l); background: var(--surface); color: var(--texte); box-shadow: var(--ombre-3);
      overflow: hidden; flex-direction: column;
    }
    .palette[open] { display: flex; animation: entree-pop var(--d-moyen) var(--ease-ressort); }
    .palette::backdrop { background: rgb(15 42 61 / 0.5); backdrop-filter: blur(2px); }
    .saisie {
      display: flex; align-items: center; gap: 0.6rem; padding: 0.9rem 1.1rem; border-bottom: 1px solid var(--trait);
      ua-icone { color: var(--texte-3); flex-shrink: 0; }
      input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; font: inherit; font-size: var(--t-lg); color: var(--encre); }
      kbd { padding: 0.1rem 0.4rem; border: 1px solid var(--trait-fort); border-radius: var(--r-xs); font: inherit; font-size: var(--t-xs); color: var(--texte-3); }
    }
    .resultats { overflow-y: auto; padding: 0.4rem 0.5rem 0.6rem; }
    .groupe { margin: 0.6rem 0.6rem 0.25rem; color: var(--texte-3); font-size: var(--t-xs); font-weight: 700; }
    ul { margin: 0; padding: 0; list-style: none; }
    li a, .tout {
      display: flex; align-items: center; gap: 0.7rem; padding: 0.55rem 0.6rem; border-radius: var(--r-s);
      color: inherit; text-decoration: none; outline: 0;
      &:hover, &:focus-visible { background: var(--signal-pale); }
    }
    .pastille {
      display: grid; place-items: center; flex-shrink: 0; width: 32px; height: 32px; border-radius: var(--r-s);
      background: color-mix(in srgb, var(--c, var(--encre)) 14%, white); color: var(--c, var(--encre));
    }
    .texte { display: flex; flex-direction: column; flex: 1; min-width: 0; }
    .texte strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--encre); font-weight: 650; }
    .texte small { color: var(--texte-3); font-size: var(--t-xs); }
    .vide { margin: 0.9rem 0.7rem; color: var(--texte-2); font-size: var(--t-sm); }
    .tout { justify-content: space-between; margin: 0; padding: 0.8rem 1.1rem; border-top: 1px solid var(--trait); border-radius: 0; font-weight: 600; color: var(--encre); }
    @media (max-width: 600px) { .palette { margin-top: 0.75rem; } kbd { display: none; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(document:keydown)': 'raccourci($event)' },
})
export class RechercheRapide {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly boite = viewChild.required<ElementRef<HTMLDialogElement>>('boite');
  private readonly champ = viewChild.required<ElementRef<HTMLInputElement>>('champ');

  protected readonly texte = signal('');
  protected readonly r = signal<ResultatRecherche | null>(null);
  protected readonly chargement = signal(false);
  protected readonly iconeCat = iconeCategorie;
  private minuteur?: ReturnType<typeof setTimeout>;
  private requete = 0;

  constructor() {
    inject(DestroyRef).onDestroy(() => clearTimeout(this.minuteur));
  }

  /** « / » (ou Ctrl+K) ouvre la recherche, sauf pendant la saisie d'un texte. */
  protected raccourci(e: KeyboardEvent) {
    const cible = e.target as HTMLElement | null;
    const saisie = !!cible && (cible.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(cible.tagName));
    if ((e.key === '/' && !saisie) || (e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey))) {
      e.preventDefault();
      this.ouvrir();
    }
  }

  protected ouvrir() {
    const el = this.boite().nativeElement;
    if (!el.open) el.showModal();
    setTimeout(() => this.champ().nativeElement.select());
  }

  protected fermer() {
    const el = this.boite().nativeElement;
    if (el.open) el.close();
  }

  protected fermee() {
    clearTimeout(this.minuteur);
  }

  protected clicFond(e: MouseEvent) {
    if (e.target === this.boite().nativeElement) this.fermer();
  }

  protected taper(valeur: string) {
    this.texte.set(valeur);
    clearTimeout(this.minuteur);
    const q = valeur.trim();
    if (!q) {
      this.r.set(null);
      return;
    }
    this.minuteur = setTimeout(() => this.chercher(q), 220);
  }

  private async chercher(q: string) {
    const numero = ++this.requete;
    this.chargement.set(true);
    try {
      const r = await firstValueFrom(this.api.recherche(q));
      if (numero === this.requete) this.r.set(r);
    } catch {
      if (numero === this.requete) this.r.set({ signalements: [], quartiers: [] });
    } finally {
      if (numero === this.requete) this.chargement.set(false);
    }
  }

  /** Entrée : le seul signalement trouvé (un numéro), sinon tous les résultats. */
  protected clavier(e: KeyboardEvent) {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      this.liens()[0]?.focus();
      return;
    }
    if (e.key !== 'Enter') return;
    e.preventDefault();
    const q = this.texte().trim();
    if (!q) return;
    const r = this.r();
    const seul = r && r.signalements.length === 1 && !r.quartiers.length ? r.signalements[0] : null;
    this.fermer();
    if (seul && /^\D*\d+\D*$/.test(q)) this.router.navigate(['/signalements', seul.id]);
    else this.router.navigate(['/signalements'], { queryParams: { recherche: q } });
  }

  /** Flèches haut et bas entre les résultats. */
  protected fleches(e: KeyboardEvent) {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    e.preventDefault();
    const liens = this.liens();
    const i = liens.indexOf(e.target as HTMLAnchorElement);
    const suivant = liens[i + (e.key === 'ArrowDown' ? 1 : -1)];
    if (suivant) suivant.focus();
    else if (e.key === 'ArrowUp') this.champ().nativeElement.focus();
  }

  private liens(): HTMLAnchorElement[] {
    return Array.from(this.boite().nativeElement.querySelectorAll<HTMLAnchorElement>('.resultats a, a.tout'));
  }
}
