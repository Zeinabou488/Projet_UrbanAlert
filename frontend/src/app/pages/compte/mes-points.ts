// ==========================================
// MES POINTS (profil d'un citoyen) : total, niveau, progression vers le
// niveau suivant, barème et historique de chaque gain ou perte.
// Les notifications « +25 points » mènent ici (/profil#points).
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { MesPoints } from '../../core/modeles';
import { Session } from '../../core/session';
import { MessageErreur, PaginationComposant } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { DateLonguePipe } from '../../partage/outils';

@Component({
  selector: 'ua-mes-points',
  imports: [RouterLink, DecimalPipe, MessageErreur, PaginationComposant, Icone, BadgeNiveau, DateLonguePipe],
  template: `
    <section id="points" class="panneau points" aria-labelledby="titre-points">
      <div class="tete">
        <h2 id="titre-points">Mes points</h2>
        <a routerLink="/classement" class="lien-classement"><ua-icone nom="trophee" [taille]="16" />Voir le classement</a>
      </div>

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger(page())" />
      } @else if (d(); as d) {
        <div class="resume">
          <p class="total">
            <strong class="chiffres">{{ d.points | number }}</strong>
            <span>{{ d.points === 1 || d.points === -1 ? 'point' : 'points' }}</span>
          </p>
          <div class="progression">
            <ua-niveau [niveau]="d.niveau" />
            @if (d.niveau.suivant; as suivant) {
              <div class="piste" role="progressbar" aria-valuemin="0" aria-valuemax="100" [attr.aria-valuenow]="d.niveau.progression"
                [attr.aria-label]="'Progression vers le niveau ' + suivant.nom">
                <span [style.width.%]="d.niveau.progression"></span>
              </div>
              <p class="aide">Encore <strong>{{ suivant.manque }}</strong> points pour devenir « {{ suivant.nom }} ».</p>
            } @else {
              <p class="aide">Vous avez atteint le plus haut niveau. Merci pour votre engagement.</p>
            }
          </div>
        </div>

        <p class="resolus">
          @if (d.resolus) {
            <ua-icone nom="cercle-coche" [taille]="17" />
            {{ d.resolus }} {{ d.resolus > 1 ? 'problèmes résolus' : 'problème résolu' }} grâce à vos signalements.
          } @else {
            <ua-icone nom="info" [taille]="17" />
            Vos points arrivent quand un service résout un problème que vous avez signalé.
          }
        </p>

        <details class="bareme">
          <summary>Comment gagner des points</summary>
          <ul>
            <li><span>Problème résolu, priorité faible</span><strong class="chiffres">+{{ d.bareme.faible }}</strong></li>
            <li><span>Problème résolu, priorité moyenne</span><strong class="chiffres">+{{ d.bareme.moyen }}</strong></li>
            <li><span>Problème résolu, priorité élevée</span><strong class="chiffres">+{{ d.bareme.eleve }}</strong></li>
            <li><span>Classé « urgence » par le service</span><strong class="chiffres">+{{ d.bareme.urgence }}</strong></li>
            <li class="perte"><span>Signalement retiré du site (faux ou abusif)</span><strong class="chiffres">{{ d.bareme.retrait }}</strong></li>
          </ul>
          <p class="aide">
            La priorité est fixée par le service qui traite le problème. Un signalement ne rapporte qu'une fois, même s'il est
            rouvert. Un doublon ou un signalement rejeté ne rapporte rien et ne coûte rien.
          </p>
        </details>

        @if (d.historique.length) {
          <h3 class="titre-historique">Historique</h3>
          <ol class="historique" [attr.aria-busy]="chargement()">
            @for (m of d.historique; track m.id) {
              <li>
                <div class="ligne-texte">
                  @if (m.signalement) {
                    <a [routerLink]="['/signalements', m.signalement]">{{ m.libelle }}</a>
                  } @else {
                    <span>{{ m.libelle }}</span>
                  }
                  <time [attr.datetime]="m.date">{{ m.date | dateLongue }}</time>
                </div>
                <strong class="chiffres valeur" [class.perte]="m.points < 0">{{ m.points > 0 ? '+' : '' }}{{ m.points }}</strong>
              </li>
            }
          </ol>
          <ua-pagination [page]="d.pagination.page" [pages]="d.pagination.pages" (changer)="charger($event)" />
        }
      } @else {
        <div class="squelette" style="height: 132px; border-radius: var(--r-m); margin-top: 1.1rem"></div>
      }
    </section>
  `,
  styles: `
    .points { padding: clamp(1.25rem, 0.9rem + 1.5vw, 1.9rem); scroll-margin-top: calc(var(--entete, 64px) + 1rem); }
    .tete { display: flex; align-items: baseline; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
    h2 { font-size: var(--t-lg); }
    .lien-classement { display: inline-flex; align-items: center; gap: 0.35rem; font-size: var(--t-sm); font-weight: 700; }

    .resume { display: grid; grid-template-columns: auto 1fr; align-items: center; gap: 1.25rem 1.75rem; margin-top: 1.1rem; }
    .total { display: flex; flex-direction: column; line-height: 1; }
    .total strong { font-size: var(--t-3xl); font-weight: 800; color: var(--encre); letter-spacing: -0.02em; }
    .total span { margin-top: 0.3rem; color: var(--texte-2); font-size: var(--t-sm); font-weight: 600; }
    .progression { display: flex; flex-direction: column; align-items: flex-start; gap: 0.5rem; min-width: 0; }
    .piste { width: 100%; height: 10px; border-radius: 5px; background: var(--surface-2); overflow: hidden; }
    .piste span { display: block; height: 100%; min-width: 4px; border-radius: 5px; background: var(--mangrove);
      transition: width var(--d-long) var(--ease-sortie); }

    .resolus { display: flex; align-items: center; gap: 0.45rem; margin-top: 1.1rem; color: var(--texte-2); font-size: var(--t-sm); }
    .resolus ua-icone { color: var(--mangrove-texte); }

    .bareme { margin-top: 1rem; border: 1.5px solid var(--trait); border-radius: var(--r-m); }
    .bareme summary { padding: 0.75rem 1rem; font-weight: 700; cursor: pointer; }
    .bareme ul { list-style: none; margin: 0; padding: 0 1rem; }
    .bareme li { display: flex; justify-content: space-between; gap: 1rem; padding: 0.45rem 0; border-top: 1px solid var(--trait); font-size: var(--t-sm); }
    .bareme li strong { color: var(--mangrove-texte); }
    .bareme li.perte strong { color: var(--laterite-texte); }
    .bareme .aide { padding: 0.6rem 1rem 0.9rem; }

    .titre-historique { margin-top: 1.5rem; font-size: var(--t-md); }
    .historique { list-style: none; margin: 0.6rem 0 0; padding: 0; }
    .historique[aria-busy='true'] { opacity: 0.6; }
    .historique li { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: 0.7rem 0; border-top: 1px solid var(--trait); }
    .historique li:first-child { border-top: 0; }
    .ligne-texte { display: flex; flex-direction: column; gap: 0.15rem; min-width: 0; font-size: var(--t-sm); }
    .ligne-texte a, .ligne-texte span { overflow-wrap: anywhere; }
    .ligne-texte a { color: var(--encre); font-weight: 600; }
    time { color: var(--texte-3); font-size: var(--t-xs); }
    .valeur { flex-shrink: 0; color: var(--mangrove-texte); font-weight: 800; }
    .valeur.perte { color: var(--laterite-texte); }

    @media (max-width: 480px) {
      .resume { grid-template-columns: 1fr; }
    }
    @media (prefers-reduced-motion: reduce) { .piste span { transition: none; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MesPointsComposant {
  private readonly api = inject(Api);
  private readonly session = inject(Session);

  protected readonly d = signal<MesPoints | null>(null);
  protected readonly page = signal(1);
  protected readonly chargement = signal(false);
  protected readonly erreur = signal('');

  constructor() {
    this.charger(1);
  }

  protected async charger(page: number) {
    this.page.set(page);
    this.chargement.set(true);
    this.erreur.set('');
    try {
      const d = await firstValueFrom(this.api.mesPoints(page));
      this.d.set(d);
      // Le total du menu du compte suit le dernier état connu
      const u = this.session.utilisateur();
      if (u && u.points !== d.points) this.session.definir({ ...u, points: d.points, niveau: d.niveau });
    } catch {
      this.erreur.set("Vos points n'ont pas pu être chargés.");
    } finally {
      this.chargement.set(false);
    }
  }
}
