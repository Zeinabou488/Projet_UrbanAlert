// ==========================================
// PAGE 404
// ==========================================

import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'ua-page-introuvable',
  imports: [RouterLink],
  template: `
    <section class="conteneur introuvable">
      <div class="panneau-route" aria-hidden="true">
        <span class="losange"><span>404</span></span>
      </div>
      <h1>Cette page n'existe pas</h1>
      <p class="chapo">L'adresse est peut-être mal saisie, ou la page a été déplacée. Reprenez depuis l'accueil ou parcourez les signalements.</p>
      <div class="actions">
        <a routerLink="/" class="btn btn-encre btn-lg">Retour à l'accueil</a>
        <a routerLink="/signalements" class="btn btn-contour btn-lg">Voir les signalements</a>
      </div>
    </section>
  `,
  styles: `
    .introuvable { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 1rem; padding-block: clamp(3rem, 8vw, 6rem) 1rem; }
    .introuvable .chapo { margin-inline: auto; }
    .panneau-route { margin-bottom: 1.5rem; }
    .losange { display: grid; place-items: center; width: 120px; height: 120px; border-radius: 18px; background: var(--signal);
      border: 4px solid var(--encre); transform: rotate(45deg); box-shadow: 8px 8px 0 rgb(15 42 61 / 0.15);
      animation: balance 2.8s var(--ease) infinite alternate; }
    .losange span { transform: rotate(-45deg); font-size: 2rem; font-weight: 900; letter-spacing: -0.04em; color: var(--encre); }
    @keyframes balance { from { transform: rotate(41deg); } to { transform: rotate(49deg); } }
    .actions { display: flex; gap: 0.75rem; flex-wrap: wrap; justify-content: center; margin-top: 0.75rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageIntrouvable {}
