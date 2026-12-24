// ==========================================
// LOGO : losange jaune « ! » + nom
// Lot 10 : dessin de la maquette nationale. Le losange fait un tour
// et demi au survol ; « Alert » prend la couleur de --logo-accent
// (jaune sur fond nuit, encre sur fond clair).
// ==========================================

import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'ua-logo',
  template: `
    <span class="losange" aria-hidden="true"><b>!</b></span>
    @if (avecNom()) { <span class="nom">Urban<strong>Alert</strong></span> }
  `,
  styles: `
    :host { display: inline-flex; align-items: center; gap: 0.65rem; color: inherit; }
    .losange { display: grid; place-items: center; flex-shrink: 0; width: 26px; height: 26px; margin: 3px;
      border-radius: 4px; background: var(--jaune); rotate: 45deg; transition: rotate 600ms var(--ease-ressort); }
    .losange b { rotate: -45deg; color: var(--encre); font-weight: 900; font-size: 15px; line-height: 1; margin-top: 2px;
      transition: rotate 600ms var(--ease-ressort); }
    .nom { font-size: 1.19rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1; padding-top: 2px; }
    .nom strong { font-weight: 800; color: var(--logo-accent, inherit); transition: color 400ms; }
    :host(.inverse) { --logo-accent: var(--jaune); }
    :host(:hover) .losange { rotate: 225deg; }
    :host(:hover) .losange b { rotate: -225deg; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Logo {
  readonly avecNom = input(true);
}
