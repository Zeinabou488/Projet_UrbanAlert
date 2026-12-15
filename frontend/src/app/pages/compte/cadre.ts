// ==========================================
// CADRE DES PAGES DE COMPTE (connexion, inscription, liens email)
// Le petit panneau en tête de carte arrive en se balançant.
// ==========================================

import { ChangeDetectionStrategy, Component, input, signal } from '@angular/core';

import { ErreurApi } from '../../core/modeles';
import { Icone } from '../../partage/icone';

@Component({
  selector: 'ua-cadre-compte',
  imports: [Icone],
  template: `
    <div class="fond">
      <section class="carte-compte" [class.large]="large()" animate.enter="entree-glisse">
        <span class="signe" [attr.data-ton]="ton()" aria-hidden="true"><ua-icone [nom]="icone()" [taille]="24" [epaisseur]="2.2" /></span>
        <h1>{{ titre() }}</h1>
        @if (sousTitre()) { <p class="sous-titre">{{ sousTitre() }}</p> }
        <ng-content />
      </section>
      <div class="pied-compte"><ng-content select="[pied]" /></div>
    </div>
  `,
  styles: `
    .fond { display: flex; flex-direction: column; align-items: center; gap: 1.25rem; padding: clamp(1.5rem, 5vw, 3.5rem) var(--gouttiere) 1rem; }
    .carte-compte { width: 100%; max-width: 440px; padding: clamp(1.5rem, 1rem + 2vw, 2.25rem); border: 1px solid var(--trait);
      border-radius: var(--r-xl); background: var(--surface); box-shadow: var(--ombre-2); }
    .carte-compte.large { max-width: 560px; }
    .signe { display: grid; place-items: center; width: 48px; height: 48px; margin-bottom: 1.1rem; border-radius: 14px;
      background: var(--signal); color: var(--encre); border: 2px solid var(--encre);
      transform-origin: 50% -14px; animation: balancier 1100ms var(--ease) 180ms backwards; }
    @keyframes balancier {
      0% { opacity: 0; rotate: -28deg; translate: 0 -10px; }
      35% { opacity: 1; rotate: 14deg; translate: 0 0; }
      60% { rotate: -6deg; }
      80% { rotate: 2.5deg; }
    }
    .signe[data-ton='succes'] { background: var(--mangrove); border-color: var(--mangrove); color: #fff; }
    .signe[data-ton='erreur'] { background: var(--laterite-pale); border-color: var(--laterite); color: var(--laterite-texte); }
    .signe[data-ton='info'] { background: var(--lagune-pale); border-color: var(--lagune); color: var(--lagune-texte); }
    h1 { font-size: var(--t-2xl); }
    .sous-titre { margin-top: 0.45rem; color: var(--texte-2); }
    .pied-compte { color: var(--texte-2); text-align: center; }
    .pied-compte:empty { display: none; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CadreCompte {
  readonly titre = input.required<string>();
  readonly sousTitre = input('');
  readonly icone = input('utilisateur');
  readonly ton = input<'normal' | 'succes' | 'erreur' | 'info'>('normal');
  readonly large = input(false);
}

/** Erreurs d'un formulaire renvoyées par l'API, champ par champ. */
export class ErreursFormulaire {
  readonly generale = signal('');
  readonly code = signal('');
  readonly champs = signal<Record<string, string>>({});

  charger(e: unknown) {
    const err = e as ErreurApi;
    this.code.set(err.code ?? '');
    const champs: Record<string, string> = {};
    for (const [cle, messages] of Object.entries(err.champs ?? {})) champs[cle] = messages[0];
    this.champs.set(champs);
    // Message général seulement s'il n'est pas déjà porté par un champ
    const nonChamp = champs['__all__'];
    this.generale.set(nonChamp ?? (Object.keys(champs).length ? '' : err.erreur));
  }

  champ(nom: string): string {
    return this.champs()[nom] ?? '';
  }

  effacer(nom?: string) {
    if (nom) {
      if (this.champs()[nom]) this.champs.update((c) => ({ ...c, [nom]: '' }));
      return;
    }
    this.generale.set('');
    this.code.set('');
    this.champs.set({});
  }
}

/** Adresse de retour sûre (interne au site uniquement). */
export function suiteSure(suite: string | null | undefined): string | null {
  return suite && suite.startsWith('/') && !suite.startsWith('//') && !suite.startsWith('/\\') ? suite : null;
}
