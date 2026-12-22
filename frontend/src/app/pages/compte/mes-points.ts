// ==========================================
// MES POINTS (profil d'un citoyen) : total, niveau et ce qu'il faut pour
// le suivant, fiabilité, série de semaines, badges, barème et historique.
// Les notifications « +25 points » mènent ici (/profil#points).
// Règles : UrbanAlert/points/services.py (aucun point n'est jamais retiré).
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { MesPoints } from '../../core/modeles';
import { Session } from '../../core/session';
import { MessageErreur, PaginationComposant } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { DateLonguePipe } from '../../partage/outils';

/** Icône de chaque badge (catalogue : points/services.py, BADGES) */
const ICONES_BADGES: Record<string, string> = {
  premier_resolu: 'cercle-coche',
  dix_resolus: 'medaille',
  oeil_de_lynx: 'oeil',
  toutes_communes: 'boussole',
  leve_tot: 'aube',
  pompier: 'sirene',
  fidele: 'flamme',
  verificateur: 'double-coche',
};

@Component({
  selector: 'ua-mes-points',
  imports: [RouterLink, DecimalPipe, MessageErreur, PaginationComposant, Icone, BadgeNiveau, DateLonguePipe],
  template: `
    <section id="points" class="panneau points" aria-labelledby="titre-points">
      <div class="tete">
        <h2 id="titre-points">Mes points</h2>
        <span class="liens-tete">
          <a routerLink="/portefeuille" class="lien-classement"><ua-icone nom="portefeuille" [taille]="16" />Mon portefeuille</a>
          <a routerLink="/classement" class="lien-classement"><ua-icone nom="trophee" [taille]="16" />Voir le classement</a>
        </span>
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
              <p class="aide">
                @if (suivant.manque) {
                  Encore <strong>{{ suivant.manque }}</strong> {{ suivant.manque > 1 ? 'problèmes résolus' : 'problème résolu' }}
                } @else {
                  Nombre de problèmes résolus atteint
                }
                @if (suivant.fiabilite && (d.fiabilite.pourcentage ?? 0) < suivant.fiabilite) {
                  {{ suivant.manque ? 'et' : ', il manque' }} une fiabilité d'au moins <strong>{{ suivant.fiabilite }} %</strong>
                }
                pour devenir « {{ suivant.nom }} » (+{{ bonusSuivant() }} points).
              </p>
            } @else {
              <p class="aide">Vous avez atteint le plus haut niveau. Merci pour votre engagement.</p>
            }
          </div>
        </div>

        <dl class="chiffres-cles">
          <div>
            <dt><ua-icone nom="cercle-coche" [taille]="16" />Problèmes résolus</dt>
            <dd class="chiffres">{{ d.resolus | number }}</dd>
          </div>
          <div>
            <dt><ua-icone nom="jauge" [taille]="16" />Fiabilité</dt>
            @if (d.fiabilite.pourcentage !== null) {
              <dd class="chiffres" [attr.data-fiabilite]="d.fiabilite.pourcentage >= 90 ? 'haute' : d.fiabilite.pourcentage >= 70 ? 'moyenne' : 'basse'">
                {{ d.fiabilite.pourcentage }} %
              </dd>
              <dd class="detail">{{ d.fiabilite.resolus }} résolus sur {{ d.fiabilite.juges }} jugés</dd>
            } @else {
              <dd class="attente">Visible après {{ d.fiabilite_minimum }} signalements jugés</dd>
              <dd class="detail">{{ d.fiabilite.juges }} sur {{ d.fiabilite_minimum }} pour l'instant</dd>
            }
          </div>
          <div>
            <dt><ua-icone nom="flamme" [taille]="16" />Série</dt>
            <dd class="chiffres" [class.allumee]="d.serie.en_cours > 0">
              {{ d.serie.en_cours }} {{ d.serie.en_cours > 1 ? 'semaines' : 'semaine' }}
            </dd>
            <dd class="detail">
              @if (d.serie.record > d.serie.en_cours) { record : {{ d.serie.record }} · }
              +{{ d.bareme.serie }} toutes les {{ d.bareme.semaines_serie }}
            </dd>
          </div>
        </dl>

        <h3 class="sous-titre">Badges <span class="compte">{{ badgesObtenus() }} sur {{ d.badges.length }}</span></h3>
        <ul class="badges">
          @for (b of d.badges; track b.code) {
            <li [class.obtenu]="b.obtenu" [attr.data-badge]="b.code">
              <span class="medaillon" aria-hidden="true"><ua-icone [nom]="icone(b.code)" [taille]="20" [epaisseur]="2" /></span>
              <span class="texte-badge">
                <strong>{{ b.nom }}</strong>
                <span>{{ b.description }}</span>
                @if (b.obtenu) {
                  <span class="date">Obtenu le {{ b.date! | dateLongue }}</span>
                } @else {
                  <span class="avance" role="progressbar" aria-valuemin="0" [attr.aria-valuemax]="b.seuil" [attr.aria-valuenow]="b.valeur"
                    [attr.aria-label]="b.nom + ' : ' + b.valeur + ' sur ' + b.seuil">
                    <i [style.width.%]="(b.valeur / b.seuil) * 100"></i>
                  </span>
                  <span class="date chiffres">{{ b.valeur }} / {{ b.seuil }}</span>
                }
              </span>
            </li>
          }
        </ul>

        <details class="bareme">
          <summary>Comment gagner des points</summary>
          <ul>
            <li><span>Problème résolu, priorité faible</span><strong class="chiffres">+{{ d.bareme.faible }}</strong></li>
            <li><span>Problème résolu, priorité moyenne</span><strong class="chiffres">+{{ d.bareme.moyen }}</strong></li>
            <li><span>Problème résolu, priorité élevée</span><strong class="chiffres">+{{ d.bareme.eleve }}</strong></li>
            <li><span>Classé « urgence » par le service</span><strong class="chiffres">+{{ d.bareme.urgence }}</strong></li>
            <li><span>Quartier peu signalé ce mois-là</span><strong class="chiffres">× 1,5</strong></li>
            <li><span>Signalement jugé exemplaire par le service</span><strong class="chiffres">+{{ d.bareme.exemplaire }}</strong></li>
            <li><span>Parmi les {{ d.bareme.confirmations }} premiers à confirmer un problème, une fois résolu</span><strong class="chiffres">+{{ d.bareme.confirmation }}</strong></li>
            <li><span>{{ d.bareme.semaines_serie }} semaines de suite avec un problème résolu</span><strong class="chiffres">+{{ d.bareme.serie }}</strong></li>
            <li><span>Réparation vérifiée avec une photo, une fois confirmée</span><strong class="chiffres">+{{ d.bareme.verification }}</strong></li>
            <li><span>Faux « résolu » démasqué : le service vous donne raison</span><strong class="chiffres">+{{ d.bareme.faux_resolu }}</strong></li>
            <li><span>Signalement décisif : grâce à vous, le service identifie le responsable d'un dégât</span><strong class="chiffres">+{{ d.bareme.decisif }}</strong></li>
            <li><span>Signalement validé pour une <a routerLink="/missions">mission</a> : bonus fixé par le service</span><strong class="chiffres">+{{ d.bareme.mission_min }} à {{ d.bareme.mission_max }}</strong></li>
            <li><span>Signaleur certifié : chaque problème résolu compte une fois et demie (sans cumul avec un quartier peu couvert)</span><strong class="chiffres">× 1,5</strong></li>
            <li><span>Chaque nouveau niveau</span><strong class="chiffres">+{{ bonusNiveaux() }}</strong></li>
          </ul>
          <p class="aide">
            Aucun point n'est jamais retiré : un rejet ou un doublon ne coûte rien. Si un signalement est retiré du site
            (faux ou abusif), seuls les points qu'il avait rapportés sont annulés. La priorité est fixée par le service, et un
            signalement ne rapporte qu'une fois, même s'il est rouvert.
          </p>
        </details>

        @if (d.historique.length) {
          <h3 class="sous-titre">Historique</h3>
          <ol class="historique" [attr.aria-busy]="chargement()">
            @for (m of d.historique; track m.id) {
              <li [attr.data-motif]="m.motif">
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
    .liens-tete { display: inline-flex; flex-wrap: wrap; gap: 0.4rem 1.1rem; }
    .lien-classement { display: inline-flex; align-items: center; gap: 0.35rem; font-size: var(--t-sm); font-weight: 700; }

    .resume { display: grid; grid-template-columns: auto 1fr; align-items: center; gap: 1.25rem 1.75rem; margin-top: 1.1rem; }
    .total { display: flex; flex-direction: column; line-height: 1; }
    .total strong { font-size: var(--t-3xl); font-weight: 800; color: var(--encre); letter-spacing: -0.02em; }
    .total span { margin-top: 0.3rem; color: var(--texte-2); font-size: var(--t-sm); font-weight: 600; }
    .progression { display: flex; flex-direction: column; align-items: flex-start; gap: 0.5rem; min-width: 0; }
    .piste { width: 100%; height: 10px; border-radius: 5px; background: var(--surface-2); overflow: hidden; }
    .piste span { display: block; height: 100%; min-width: 4px; border-radius: 5px; background: var(--mangrove);
      transition: width var(--d-long) var(--ease-sortie); }

    /* Trois chiffres en une bande, séparés par un filet (pas trois cartes) */
    .chiffres-cles { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); margin: 1.4rem 0 0;
      border-block: 1px solid var(--trait); }
    .chiffres-cles > div { padding: 0.9rem 1rem; border-left: 1px solid var(--trait); min-width: 0; }
    .chiffres-cles > div:first-child { border-left: 0; padding-left: 0; }
    .chiffres-cles dt { display: flex; align-items: center; gap: 0.35rem; color: var(--texte-2); font-size: var(--t-xs); font-weight: 700; }
    .chiffres-cles dd { margin: 0; }
    .chiffres-cles dd.chiffres { margin-top: 0.3rem; font-size: var(--t-xl); font-weight: 800; color: var(--encre); line-height: 1.1; }
    [data-fiabilite='haute'] { color: var(--mangrove-texte) !important; }
    [data-fiabilite='basse'] { color: var(--laterite-texte) !important; }
    .chiffres-cles dd.allumee { color: var(--ambre-texte); }
    .chiffres-cles .attente { margin-top: 0.35rem; font-size: var(--t-sm); font-weight: 650; color: var(--texte-2); }
    .chiffres-cles .detail { margin-top: 0.15rem; color: var(--texte-3); font-size: var(--t-xs); }

    .sous-titre { display: flex; align-items: baseline; gap: 0.6rem; margin-top: 1.5rem; font-size: var(--t-md); }
    .compte { color: var(--texte-3); font-size: var(--t-xs); font-weight: 650; }

    .badges { list-style: none; margin: 0.7rem 0 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr)); gap: 0.6rem 1.25rem; }
    .badges li { display: flex; gap: 0.75rem; align-items: flex-start; padding: 0.35rem 0; }
    .medaillon { flex-shrink: 0; display: grid; place-items: center; width: 44px; height: 44px; border-radius: 50%;
      border: 1.5px dashed var(--trait-fort, var(--trait)); color: var(--texte-3); background: var(--surface); }
    .obtenu .medaillon { border: 0; color: var(--encre); background: var(--signal); box-shadow: inset 0 0 0 3px color-mix(in srgb, var(--encre) 12%, transparent); }
    .obtenu[data-badge='pompier'] .medaillon { background: var(--laterite); color: white; }
    .obtenu[data-badge='fidele'] .medaillon { background: var(--laterite-pale); color: var(--laterite-texte); }
    .obtenu[data-badge='toutes_communes'] .medaillon { background: var(--lagune-pale); color: var(--lagune-texte); }
    .obtenu[data-badge='oeil_de_lynx'] .medaillon { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .texte-badge { display: flex; flex-direction: column; gap: 0.12rem; min-width: 0; font-size: var(--t-xs); color: var(--texte-2); }
    .texte-badge strong { font-size: var(--t-sm); color: var(--encre); }
    li:not(.obtenu) .texte-badge strong { color: var(--texte-2); }
    .avance { display: block; width: 100%; max-width: 9rem; height: 4px; margin-top: 0.3rem; border-radius: 2px; background: var(--surface-2); overflow: hidden; }
    .avance i { display: block; height: 100%; min-width: 2px; background: var(--texte-3); border-radius: 2px; }
    .date { color: var(--texte-3); }

    .bareme { margin-top: 1.4rem; border: 1.5px solid var(--trait); border-radius: var(--r-m); }
    .bareme summary { padding: 0.75rem 1rem; font-weight: 700; cursor: pointer; }
    .bareme ul { list-style: none; margin: 0; padding: 0 1rem; }
    .bareme li { display: flex; justify-content: space-between; gap: 1rem; padding: 0.45rem 0; border-top: 1px solid var(--trait); font-size: var(--t-sm); }
    .bareme li strong { flex-shrink: 0; color: var(--mangrove-texte); }
    .bareme .aide { padding: 0.6rem 1rem 0.9rem; }

    .historique { list-style: none; margin: 0.6rem 0 0; padding: 0; }
    .historique[aria-busy='true'] { opacity: 0.6; }
    .historique li { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: 0.7rem 0; border-top: 1px solid var(--trait); }
    .historique li:first-child { border-top: 0; }
    .ligne-texte { display: flex; flex-direction: column; gap: 0.15rem; min-width: 0; font-size: var(--t-sm); }
    .ligne-texte a, .ligne-texte span { overflow-wrap: anywhere; }
    .ligne-texte a { color: var(--encre); font-weight: 600; }
    time { color: var(--texte-3); font-size: var(--t-xs); }
    .valeur { flex-shrink: 0; color: var(--mangrove-texte); font-weight: 800; }
    .valeur.perte { color: var(--texte-3); }

    @media (max-width: 560px) {
      .resume { grid-template-columns: 1fr; }
      .chiffres-cles { grid-template-columns: 1fr; }
      .chiffres-cles > div { border-left: 0; border-top: 1px solid var(--trait); padding-inline: 0; }
      .chiffres-cles > div:first-child { border-top: 0; }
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

  protected readonly badgesObtenus = computed(() => this.d()?.badges.filter((b) => b.obtenu).length ?? 0);
  /** « +5 à +50 » : bonus du premier et du dernier niveau */
  protected readonly bonusNiveaux = computed(() => {
    const bonus = (this.d()?.niveaux ?? []).map((n) => n.bonus).filter((b) => b > 0);
    return bonus.length ? `${bonus[0]} à ${bonus[bonus.length - 1]}` : '';
  });
  protected readonly bonusSuivant = computed(() => {
    const d = this.d();
    return d?.niveaux.find((n) => n.nom === d.niveau.suivant?.nom)?.bonus ?? 0;
  });

  constructor() {
    this.charger(1);
  }

  protected icone(code: string) {
    return ICONES_BADGES[code] ?? 'medaille';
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
