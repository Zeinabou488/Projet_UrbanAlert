// ==========================================
// LOGO : panneau losange jaune « ! » + nom
// ==========================================

import { ChangeDetectionStrategy, Component, input } from '@angular/core';

@Component({
  selector: 'ua-logo',
  template: `
    <span class="panneau-logo" aria-hidden="true"><span>!</span></span>
    @if (avecNom()) { <span class="nom">Urban<strong>Alert</strong></span> }
  `,
  styles: `
    :host { display: inline-flex; align-items: center; gap: 0.7rem; color: inherit; }
    .panneau-logo { display: grid; place-items: center; width: 30px; height: 30px; margin: 4px; border-radius: 7px;
      background: var(--signal); border: 2px solid var(--encre); transform: rotate(45deg);
      transition: transform var(--d-long) var(--ease-ressort); }
    .panneau-logo span { transform: rotate(-45deg); font-weight: 900; font-size: 17px; line-height: 1; color: var(--encre); margin-top: 2px; }
    :host(.inverse) .panneau-logo { border-color: var(--signal); }
    .nom { font-size: 1.22rem; font-weight: 600; letter-spacing: -0.02em; }
    .nom strong { font-weight: 900; }
    :host(:hover) .panneau-logo { transform: rotate(45deg) scale(1.08); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Logo {
  readonly avecNom = input(true);
}
