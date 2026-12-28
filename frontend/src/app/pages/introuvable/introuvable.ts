// ==========================================
// PAGE 404
// ==========================================

import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'ua-page-introuvable',
  imports: [RouterLink],
  template: `
    <section class="introuvable bandeau-nuit">
      <div class="panneau-route" aria-hidden="true">
        <span class="losange"><span>404</span></span>
      </div>
      <h1>Cette page n'existe pas</h1>
      <p class="chapo">L'adresse est peut-être mal saisie, ou la page a été déplacée. Reprenez depuis l'accueil ou parcourez les signalements.</p>
      <div class="actions">
        <a routerLink="/" class="btn btn-signal btn-lg">Retour à l'accueil</a>
        <a routerLink="/signalements" class="btn btn-nuit btn-lg">Voir les signalements</a>
      </div>
    </section>
  `,
  styles: `
    // Lot 10 : page entière sur fond nuit, comme le héros de l'accueil
    .introuvable { display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; gap: 1rem;
      min-height: 100svh; margin: calc(-1 * var(--entete)) 0 calc(-1 * clamp(3rem, 6vw, 5rem)); padding: calc(var(--entete) + 3rem) var(--gouttiere) 4rem;
      background: var(--nuit); color: #fff; }
    .introuvable h1 { color: #fff; font-size: clamp(2.4rem, 1.5rem + 3.5vw, 4.25rem); }
    .introuvable .chapo { margin-inline: auto; color: var(--texte-nuit); }
    .panneau-route { margin-bottom: 1.5rem; }
    .losange { display: grid; place-items: center; width: 120px; height: 120px; border-radius: 18px; background: var(--signal);
      transform: rotate(45deg); box-shadow: 0 0 0 10px rgb(252 209 22 / 0.12), 0 0 0 22px rgb(252 209 22 / 0.06);
      animation: balance 2.8s var(--ease) infinite alternate; }
    .losange span { transform: rotate(-45deg); font-size: 2rem; font-weight: 900; letter-spacing: -0.04em; color: var(--encre); }
    @keyframes balance { from { transform: rotate(41deg); } to { transform: rotate(49deg); } }
    .actions { display: flex; gap: 0.75rem; flex-wrap: wrap; justify-content: center; margin-top: 0.75rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageIntrouvable {}
