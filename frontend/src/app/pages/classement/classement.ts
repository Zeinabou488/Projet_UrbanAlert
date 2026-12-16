// ==========================================
// CLASSEMENT DES CITOYENS : ceux dont les signalements ont permis de
// régler le plus de problèmes. On ne montre jamais quels signalements
// (un signalement anonyme compte sans être révélé).
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Classement } from '../../core/modeles';
import { Session } from '../../core/session';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { Avatar } from '../../partage/outils';

@Component({
  selector: 'ua-page-classement',
  imports: [RouterLink, DecimalPipe, EtatVide, MessageErreur, Icone, BadgeNiveau, Avatar],
  template: `
    <div class="conteneur page">
      <header class="tete">
        <h1>Classement des citoyens</h1>
        <p class="chapo">
          Les habitants dont les signalements ont permis de régler le plus de problèmes à Conakry.
          Un signalement rapporte des points quand le service le résout, selon sa gravité.
        </p>
      </header>

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger()" />
      } @else if (d(); as d) {
        <div class="grille">
          <div class="principal">
            @if (d.moi; as moi) {
              <div class="ma-place">
                @if (moi.rang) {
                  <span class="rang-moi chiffres">{{ moi.rang }}<sup>{{ moi.rang === 1 ? 'er' : 'e' }}</sup></span>
                  <div>
                    <p><strong>Votre place</strong> avec {{ moi.points | number }} points</p>
                    <ua-niveau [niveau]="moi.niveau" />
                  </div>
                } @else {
                  <span class="pictogramme"><ua-icone nom="medaille" [taille]="22" /></span>
                  <p>Vous n'êtes pas encore classé : vos points arrivent quand un problème que vous avez signalé est résolu.</p>
                }
                <a routerLink="/profil" fragment="points" class="btn btn-contour btn-sm">Mes points</a>
              </div>
            }

            @if (d.classement.length) {
              <ol class="liste">
                @for (l of d.classement; track l.utilisateur.username) {
                  <li [class.moi]="l.est_moi" [attr.data-podium]="l.rang <= 3 ? l.rang : null">
                    <span class="rang chiffres" [attr.aria-label]="'Rang ' + l.rang">
                      @if (l.rang <= 3) { <ua-icone nom="trophee" [taille]="15" [epaisseur]="2.2" /> }
                      {{ l.rang }}
                    </span>
                    <ua-avatar [photo]="l.utilisateur.photo" [initiales]="l.utilisateur.initiales" [taille]="40" />
                    <div class="qui">
                      <p class="nom">
                        <strong>{{ l.utilisateur.username }}</strong>
                        @if (l.est_moi) { <span class="vous">vous</span> }
                      </p>
                      <p class="details">
                        <ua-niveau [niveau]="l.niveau" [compact]="true" />
                        <span>{{ l.resolus }} {{ l.resolus > 1 ? 'problèmes résolus' : 'problème résolu' }}</span>
                      </p>
                    </div>
                    <p class="score"><strong class="chiffres">{{ l.points | number }}</strong><span>points</span></p>
                  </li>
                }
              </ol>
            } @else {
              <ua-etat-vide icone="trophee" titre="Personne n'a encore de points"
                texte="Les premiers points seront gagnés quand les services résoudront les problèmes signalés par les habitants.">
                @if (session.peutSignaler()) {
                  <a routerLink="/signaler" class="btn btn-signal">Signaler un problème</a>
                }
              </ua-etat-vide>
            }
          </div>

          <aside class="regles" aria-label="Règles des points">
            <section aria-labelledby="titre-bareme">
              <h2 id="titre-bareme">Comment gagner des points</h2>
              <ul class="bareme">
                <li><span>Priorité faible</span><strong class="chiffres">+{{ d.bareme.faible }}</strong></li>
                <li><span>Priorité moyenne</span><strong class="chiffres">+{{ d.bareme.moyen }}</strong></li>
                <li><span>Priorité élevée</span><strong class="chiffres">+{{ d.bareme.eleve }}</strong></li>
                <li><span>Bonus urgence</span><strong class="chiffres">+{{ d.bareme.urgence }}</strong></li>
                <li class="perte"><span>Faux signalement retiré</span><strong class="chiffres">{{ d.bareme.retrait }}</strong></li>
              </ul>
              <p class="aide">
                Les points sont gagnés à la résolution du problème, photo de fin de travaux à l'appui.
                La priorité est fixée par le service, pas par l'auteur.
              </p>
            </section>
            <section aria-labelledby="titre-niveaux">
              <h2 id="titre-niveaux">Les niveaux</h2>
              <ol class="niveaux">
                @for (n of d.niveaux; track n.code) {
                  <li><ua-niveau [niveau]="n" /><span class="chiffres">{{ n.seuil === 0 ? "dès l'inscription" : 'dès ' + n.seuil + ' points' }}</span></li>
                }
              </ol>
            </section>
          </aside>
        </div>
      } @else {
        <div class="squelette" style="height: 480px; border-radius: var(--r-l)"></div>
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 1rem; }
    .tete { max-width: 760px; margin-bottom: 1.75rem; }
    .chapo { margin-top: 0.5rem; font-size: var(--t-md); color: var(--texte-2); }
    .grille { display: grid; grid-template-columns: minmax(0, 1fr) 20rem; gap: 1.75rem; align-items: start; }

    .ma-place { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; margin-bottom: 1rem; padding: 1rem 1.2rem;
      border-radius: var(--r-l); background: var(--surface-2); }
    .ma-place > div, .ma-place > p { flex: 1; min-width: 12rem; display: flex; flex-direction: column; align-items: flex-start; gap: 0.35rem; }
    .ma-place > p { display: block; color: var(--texte-2); }
    .rang-moi { font-size: var(--t-2xl); font-weight: 800; color: var(--encre); line-height: 1; }
    .rang-moi sup { font-size: 0.5em; }
    .pictogramme { display: grid; place-items: center; width: 44px; height: 44px; border-radius: 14px; background: var(--surface); color: var(--ambre-texte); }

    .liste { list-style: none; margin: 0; padding: 0; border: 1px solid var(--trait); border-radius: var(--r-l); background: var(--surface); overflow: hidden; }
    .liste li { display: grid; grid-template-columns: 3rem auto minmax(0, 1fr) auto; align-items: center; gap: 0.85rem; padding: 0.8rem 1.1rem;
      border-top: 1px solid var(--trait); }
    .liste li:first-child { border-top: 0; }
    .liste li.moi { background: var(--lagune-pale); }
    .rang { display: inline-flex; align-items: center; gap: 0.25rem; font-weight: 800; color: var(--texte-2); }
    [data-podium='1'] .rang { color: var(--ambre-texte); }
    [data-podium='2'] .rang { color: var(--gris-texte); }
    [data-podium='3'] .rang { color: var(--laterite-texte); }
    .qui { min-width: 0; display: flex; flex-direction: column; gap: 0.25rem; }
    .nom { display: flex; align-items: center; gap: 0.45rem; min-width: 0; }
    .nom strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--encre); }
    .vous { padding: 0.02rem 0.4rem; border-radius: var(--r-rond); background: var(--lagune); color: white; font-size: var(--t-xs); font-weight: 700; }
    .details { display: flex; align-items: center; gap: 0.5rem; flex-wrap: wrap; color: var(--texte-3); font-size: var(--t-xs); }
    .score { display: flex; flex-direction: column; align-items: flex-end; line-height: 1.1; }
    .score strong { font-size: var(--t-lg); font-weight: 800; color: var(--encre); }
    .score span { color: var(--texte-3); font-size: var(--t-xs); }

    .regles { display: flex; flex-direction: column; gap: 1.25rem; padding: 1.25rem 1.4rem; border-radius: var(--r-l); background: var(--surface-2); }
    .regles h2 { font-size: var(--t-md); }
    .bareme, .niveaux { list-style: none; margin: 0.6rem 0 0; padding: 0; }
    .bareme li { display: flex; justify-content: space-between; gap: 1rem; padding: 0.4rem 0; border-top: 1px solid var(--trait); font-size: var(--t-sm); }
    .bareme li:first-child { border-top: 0; }
    .bareme strong { color: var(--mangrove-texte); }
    .bareme .perte strong { color: var(--laterite-texte); }
    .regles .aide { margin-top: 0.5rem; }
    .niveaux li { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.35rem 0; font-size: var(--t-sm); color: var(--texte-2); }

    @media (max-width: 900px) {
      .grille { grid-template-columns: 1fr; }
    }
    @media (max-width: 480px) {
      .liste li { grid-template-columns: 2.2rem auto minmax(0, 1fr) auto; gap: 0.6rem; padding: 0.75rem 0.8rem; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageClassement {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);

  protected readonly d = signal<Classement | null>(null);
  protected readonly erreur = signal('');

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.classement()));
    } catch {
      this.erreur.set("Le classement n'a pas pu être chargé.");
    }
  }
}
