// ==========================================
// CLASSEMENT DES CITOYENS : ceux dont les signalements ont permis de
// régler le plus de problèmes, depuis le début ou ce mois-ci, dans tout
// le pays, une région, une commune, un quartier ou pour un service. On ne montre
// jamais quels signalements (un signalement anonyme compte sans être révélé).
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Classement, FiltresClassement, PeriodeClassement } from '../../core/modeles';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { lireLieu, valeurLieu } from '../../partage/filtres';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { Avatar } from '../../partage/outils';

@Component({
  selector: 'ua-page-classement',
  imports: [RouterLink, DecimalPipe, EtatVide, MessageErreur, Icone, BadgeNiveau, Avatar],
  template: `
    <header class="entete-page bandeau-nuit">
      <div class="conteneur tete">
        <h1>Classement des citoyens</h1>
        <p class="chapo">
          Les habitants dont les signalements ont permis de régler le plus de problèmes en Guinée.
          Un signalement rapporte des points quand le service le résout, selon sa gravité.
        </p>
      </div>
    </header>
    <div class="conteneur page">

      <div class="filtres" role="group" aria-label="Filtrer le classement">
        <div class="segments" role="group" aria-label="Période">
          <button type="button" [attr.aria-pressed]="periode() === 'tout'" (click)="changerPeriode('tout')">Depuis le début</button>
          <button type="button" [attr.aria-pressed]="periode() === 'mois'" (click)="changerPeriode('mois')">{{ moisEnCours }}</button>
        </div>
        <label class="filtre">
          <span>Lieu</span>
          <select class="controle controle-sm" (change)="changerLieu($any($event.target).value)">
            <option value="" [selected]="!lieu()">Toute la Guinée</option>
            @for (r of referentiel.communesParRegion(); track r.id) {
              <optgroup [label]="r.nom">
                <option [value]="'r' + r.id" [selected]="lieu() === 'r' + r.id">Région de {{ r.nom }}</option>
                @for (c of r.communes; track c.id) { <option [value]="'c' + c.id" [selected]="lieu() === 'c' + c.id">{{ c.nom }}</option> }
              </optgroup>
            }
          </select>
        </label>
        <label class="filtre">
          <span>Quartier</span>
          <select class="controle controle-sm" [value]="filtres().quartier ?? ''" [disabled]="!filtres().commune"
            (change)="changer('quartier', $any($event.target).value)">
            <option value="">{{ filtres().commune ? 'Toute la commune' : 'Choisissez une commune' }}</option>
            @for (q of quartiers(); track q.id) { <option [value]="q.id">{{ q.nom }}</option> }
          </select>
        </label>
        <label class="filtre">
          <span>Service</span>
          <select class="controle controle-sm" [value]="filtres().service ?? ''" (change)="changer('service', $any($event.target).value)">
            <option value="">Tous les services</option>
            @for (c of referentiel.categories(); track c.id) { <option [value]="c.id">{{ c.nom }}</option> }
          </select>
        </label>
      </div>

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
                  <p>
                    @if (filtre()) {
                      Vous n'avez pas encore de points {{ periode() === 'mois' ? 'ce mois-ci' : '' }} pour cette sélection.
                    } @else {
                      Vous n'êtes pas encore classé : vos points arrivent quand un problème que vous avez signalé est résolu.
                    }
                  </p>
                }
                <a routerLink="/profil" fragment="points" class="btn btn-contour btn-sm">Mes points</a>
              </div>
            }

            @if (d.classement.length) {
              <p class="portee">
                {{ d.participants }} {{ d.participants > 1 ? 'citoyens classés' : 'citoyen classé' }}{{ portee() }}
              </p>
              <ol class="liste" [attr.aria-busy]="chargement()">
                @for (l of d.classement; track l.utilisateur.username) {
                  <li [class.moi]="l.est_moi" [attr.data-podium]="l.rang <= 3 ? l.rang : null">
                    <span class="rang chiffres" [attr.aria-label]="'Rang ' + l.rang">
                      @if (l.rang <= 3) { <ua-icone nom="trophee" [taille]="15" [epaisseur]="2.2" /> }
                      {{ l.rang }}
                    </span>
                    <ua-avatar [photo]="l.utilisateur.photo" [initiales]="l.utilisateur.initiales" [taille]="40" />
                    <div class="qui">
                      <p class="nom">
                        @if (l.utilisateur.profil) {
                          <a class="lien-profil" [routerLink]="['/citoyens', l.utilisateur.username]"><strong>{{ l.utilisateur.username }}</strong></a>
                        } @else {
                          <strong>{{ l.utilisateur.username }}</strong>
                        }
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
              @if (filtre()) {
                <ua-etat-vide icone="trophee" titre="Personne n'a encore de points ici"
                  texte="Aucun problème signalé par un habitant n'a encore été résolu pour cette sélection.">
                  <button type="button" class="btn btn-contour" (click)="toutAfficher()">Voir tout le pays, depuis le début</button>
                </ua-etat-vide>
              } @else {
                <ua-etat-vide icone="trophee" titre="Personne n'a encore de points"
                  texte="Les premiers points seront gagnés quand les services résoudront les problèmes signalés par les habitants.">
                  @if (session.peutSignaler()) {
                    <a routerLink="/signaler" class="btn btn-signal">Signaler un problème</a>
                  }
                </ua-etat-vide>
              }
            }
          </div>

          <aside class="regles" aria-label="Règles des points">
            <section aria-labelledby="titre-bareme">
              <h2 id="titre-bareme">Comment gagner des points</h2>
              <ul class="bareme">
                <li><span>Problème résolu, priorité faible</span><strong class="chiffres">+{{ d.bareme.faible }}</strong></li>
                <li><span>Priorité moyenne</span><strong class="chiffres">+{{ d.bareme.moyen }}</strong></li>
                <li><span>Priorité élevée</span><strong class="chiffres">+{{ d.bareme.eleve }}</strong></li>
                <li><span>Bonus urgence</span><strong class="chiffres">+{{ d.bareme.urgence }}</strong></li>
                <li><span>Quartier peu signalé</span><strong class="chiffres">× 1,5</strong></li>
                <li><span>Signalement exemplaire</span><strong class="chiffres">+{{ d.bareme.exemplaire }}</strong></li>
                <li><span>{{ d.bareme.confirmations }} premiers à confirmer</span><strong class="chiffres">+{{ d.bareme.confirmation }}</strong></li>
                <li><span>{{ d.bareme.semaines_serie }} semaines de suite</span><strong class="chiffres">+{{ d.bareme.serie }}</strong></li>
              </ul>
              <p class="aide">
                Points gagnés à la résolution, photo de fin de travaux à l'appui. Aucun point n'est jamais retiré :
                un rejet ou un doublon ne coûte rien.
              </p>
            </section>
            <section aria-labelledby="titre-niveaux">
              <h2 id="titre-niveaux">Les niveaux</h2>
              <ol class="niveaux">
                @for (n of d.niveaux; track n.code) {
                  <li>
                    <div class="niveau-tete">
                      <ua-niveau [niveau]="n" />
                      <span class="condition chiffres">
                        @if (n.resolus === 0) { dès l'inscription } @else {
                          {{ n.resolus }} résolus{{ n.fiabilite ? ' · ' + n.fiabilite + ' % fiable' : '' }}
                        }
                      </span>
                    </div>
                    <ul class="avantages">
                      @if (n.bonus) { <li>+{{ n.bonus }} points en l'atteignant</li> }
                      @for (a of n.avantages; track a.texte) {
                        <li [class.a-venir]="a.a_venir">{{ a.texte }}@if (a.a_venir) { <span class="bientot">bientôt</span> }</li>
                      }
                    </ul>
                  </li>
                }
              </ol>
              <p class="aide">
                Fiabilité : part de vos signalements résolus parmi ceux qui ont été jugés (résolus, rejetés ou retirés ;
                les doublons ne comptent pas), affichée après {{ d.fiabilite_minimum }}.
              </p>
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
    .tete > * { max-width: 760px; }

    .filtres { display: flex; align-items: flex-end; gap: 0.75rem 1rem; flex-wrap: wrap; margin-bottom: 1.5rem; }
    .segments { display: flex; padding: 3px; border-radius: var(--r-s); background: var(--surface-2); }
    .segments button { min-height: 34px; padding: 0 0.9rem; border: 0; border-radius: calc(var(--r-s) - 3px); background: none;
      color: var(--texte-2); font-size: var(--t-sm); font-weight: 700; cursor: pointer; white-space: nowrap;
      transition: background-color var(--d-court) var(--ease), color var(--d-court) var(--ease); }
    .segments button:hover { color: var(--encre); }
    .segments button[aria-pressed='true'] { background: var(--surface); color: var(--encre); box-shadow: var(--ombre-1); }
    .filtre { display: flex; flex-direction: column; gap: 0.25rem; min-width: 11rem; flex: 0 1 13rem; }
    .filtre > span { color: var(--texte-2); font-size: var(--t-xs); font-weight: 700; }
    .portee { margin-bottom: 0.6rem; color: var(--texte-3); font-size: var(--t-xs); font-weight: 650; }
    .liste[aria-busy='true'] { opacity: 0.6; }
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
    .niveaux > li { padding: 0.55rem 0; border-top: 1px solid var(--trait); }
    .niveaux > li:first-child { border-top: 0; }
    .niveau-tete { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; }
    .condition { color: var(--texte-2); font-size: var(--t-xs); font-weight: 650; text-align: right; }
    .avantages { list-style: none; margin: 0.35rem 0 0; padding: 0; display: flex; flex-direction: column; gap: 0.15rem; }
    .avantages li { position: relative; padding-left: 0.9rem; color: var(--texte-2); font-size: var(--t-xs); }
    .avantages li::before { content: ''; position: absolute; left: 0.15rem; top: 0.55em; width: 4px; height: 4px; border-radius: 50%; background: var(--mangrove); }
    .avantages li.a-venir { color: var(--texte-3); }
    .avantages li.a-venir::before { background: var(--trait-fort); }
    .bientot { margin-left: 0.35rem; padding: 0 0.35rem; border-radius: var(--r-rond); background: var(--surface); color: var(--texte-3); font-size: 0.68rem; font-weight: 700; }

    @media (max-width: 900px) {
      .grille { grid-template-columns: 1fr; }
    }
    @media (max-width: 560px) {
      .segments, .filtre { flex: 1 1 100%; }
      .segments button { flex: 1; }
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
  protected readonly referentiel = inject(ReferentielStore);

  protected readonly d = signal<Classement | null>(null);
  protected readonly erreur = signal('');
  protected readonly chargement = signal(false);
  protected readonly periode = signal<PeriodeClassement>('tout');
  protected readonly filtres = signal<FiltresClassement>({ region: null, commune: null, quartier: null, service: null });

  /** « Décembre 2026 » */
  protected readonly moisEnCours = new Intl.DateTimeFormat('fr-FR', { month: 'long', year: 'numeric' })
    .format(new Date()).replace(/^./, (c) => c.toUpperCase());
  protected readonly quartiers = computed(() => this.referentiel.quartiers(this.filtres().commune));
  protected readonly lieu = computed(() => valeurLieu(this.filtres()));
  protected readonly filtre = computed(() => {
    const f = this.filtres();
    return this.periode() !== 'tout' || !!(f.region || f.commune || f.quartier || f.service);
  });
  /** « à Kaloum, pour Routes et voirie, en décembre 2026 » */
  protected readonly portee = computed(() => {
    const f = this.filtres();
    const morceaux: string[] = [];
    const commune = this.referentiel.commune(f.commune);
    const quartier = this.quartiers().find((q) => q.id === f.quartier);
    if (quartier) morceaux.push(`à ${quartier.nom} (${commune?.nom})`);
    else if (commune) morceaux.push(`à ${commune.nom}`);
    else if (f.region) morceaux.push(`dans la région de ${this.referentiel.region(f.region)?.nom ?? ''}`);
    const service = this.referentiel.categorie(f.service);
    if (service) morceaux.push(`pour ${service.nom}`);
    if (this.periode() === 'mois') morceaux.push(`en ${this.moisEnCours.toLowerCase()}`);
    return morceaux.length ? ' ' + morceaux.join(', ') : '';
  });

  constructor() {
    this.referentiel.charger().catch(() => undefined);
    this.charger();
  }

  protected changerPeriode(periode: PeriodeClassement) {
    if (periode === this.periode()) return;
    this.periode.set(periode);
    this.charger();
  }

  protected changerLieu(valeur: string) {
    this.filtres.update((f) => ({ ...f, ...lireLieu(valeur), quartier: null }));
    this.charger();
  }

  protected changer(cle: 'quartier' | 'service', valeur: string) {
    this.filtres.update((f) => ({ ...f, [cle]: valeur ? Number(valeur) : null }));
    this.charger();
  }

  protected toutAfficher() {
    this.periode.set('tout');
    this.filtres.set({ region: null, commune: null, quartier: null, service: null });
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    this.chargement.set(true);
    try {
      this.d.set(await firstValueFrom(this.api.classement(this.periode(), this.filtres())));
    } catch {
      this.erreur.set("Le classement n'a pas pu être chargé.");
    } finally {
      this.chargement.set(false);
    }
  }
}
