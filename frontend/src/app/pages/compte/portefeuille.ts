// ==========================================
// MON PORTEFEUILLE (citoyen, lot 4) : rémunération SIMULÉE
// Points en attente / disponibles, conditions, vérification du téléphone
// (SMS simulé : le code s'affiche à l'écran), demande de paiement
// (crédit, Orange Money, MTN MoMo ou cagnotte d'un quartier), historique
// et relevés PDF. Règles : UrbanAlert/remuneration/services.py.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, effect, inject, signal, untracked } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CodeTelephone, ErreurApi, MoyenPaiement, Portefeuille } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Dialogue, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { DateLonguePipe } from '../../partage/outils';

const ICONES_MOYENS: Record<MoyenPaiement, string> = {
  credit: 'telephone',
  orange_money: 'mobile',
  mtn_momo: 'mobile',
  cagnotte: 'cagnotte',
};

@Component({
  selector: 'ua-page-portefeuille',
  imports: [FormsModule, RouterLink, DecimalPipe, MessageErreur, Dialogue, Icone, DateLonguePipe],
  template: `
    <header class="entete-page bandeau-nuit">
      <div class="conteneur tete">
        <div>
          <h1>Mon portefeuille</h1>
          <p class="texte-2">Vos points disponibles se changent en crédit, en mobile money ou en don pour votre quartier.</p>
        </div>
        <a routerLink="/profil" fragment="points" class="btn btn-contour btn-sm"><ua-icone nom="medaille" [taille]="16" />Mes points</a>
      </div>
    </header>
    <div class="conteneur page">

      <p class="simulation" role="note">
        <ua-icone nom="info" [taille]="18" />
        <span><strong>Paiement simulé.</strong> Aucun argent réel n'est versé : les montants et les références servent aux essais.</span>
      </p>

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger()" />
      } @else if (d(); as d) {
        @if (!d.citoyen) {
          <section class="panneau panneau-pad">
            <h2>Réservé aux citoyens</h2>
            <p class="texte-2">Les agents des services et l'administration ne gagnent pas de points et ne reçoivent pas de paiement.</p>
          </section>
        } @else {
          <section class="panneau solde" aria-label="Solde du portefeuille">
            <div class="montant">
              <span class="etiquette-solde">Vous pouvez demander</span>
              <strong class="chiffres">{{ d.soldes.disponibles_gnf | number }}<small> GNF</small></strong>
              <span class="texte-2">{{ d.soldes.disponibles | number }} points disponibles × {{ d.reglages.valeur_point }} GNF par point</span>
            </div>
            <div class="repartition">
              <div class="barre" role="img" [attr.aria-label]="resumeBarre()">
                @for (part of parts(); track part.code) {
                  @if (part.valeur > 0) {
                    <span [attr.data-part]="part.code" [style.flex-grow]="part.valeur"></span>
                  }
                }
              </div>
              <dl class="legende">
                @for (part of parts(); track part.code) {
                  <div [attr.data-part]="part.code">
                    <dt><i aria-hidden="true"></i>{{ part.libelle }}</dt>
                    <dd class="chiffres">{{ part.valeur | number }}</dd>
                  </div>
                }
              </dl>
              <p class="egalite">
                <strong class="chiffres">{{ d.soldes.gagnes | number }}</strong> points gagnés au total =
                <strong class="chiffres">{{ d.soldes.disponibles | number }}</strong> disponibles +
                <strong class="chiffres">{{ d.soldes.en_attente | number }}</strong> en attente +
                <strong class="chiffres">{{ d.soldes.reserves | number }}</strong> demandés +
                <strong class="chiffres">{{ d.soldes.payes | number }}</strong> déjà payés
              </p>
              <p class="aide">
                Seuls les points disponibles se changent en argent. Ceux d'un signalement restent « en attente » jusqu'à ce que
                les habitants confirment la réparation (7 jours au plus).
                @if (d.soldes.verse_gnf) { Vous avez déjà reçu {{ d.soldes.verse_gnf | number }} GNF. }
              </p>
            </div>
          </section>

          <div class="colonnes">
            <section class="panneau panneau-pad" aria-labelledby="titre-demande">
              <h2 id="titre-demande">Demander un paiement</h2>

              @if (d.en_cours; as c) {
                <div class="en-cours">
                  <ua-icone nom="sablier" [taille]="22" />
                  <div>
                    <strong>Demande en attente de validation</strong>
                    <p>{{ c.points | number }} points, soit {{ c.montant | number }} GNF, par {{ destination(c) }}.
                      Envoyée le {{ c.date | dateLongue }}.</p>
                    @if (d.budget_epuise) {
                      <p class="attente-budget">Le budget du mois est épuisé : elle sera payée le mois prochain.</p>
                    }
                  </div>
                  <button type="button" class="btn btn-fantome btn-sm" [disabled]="envoi()" (click)="annuler(c.id)">Annuler</button>
                </div>
              }

              <ul class="conditions">
                @for (c of d.conditions; track c.code) {
                  <li [class.rempli]="c.rempli">
                    <ua-icone [nom]="c.rempli ? 'cercle-coche' : 'cercle-croix'" [taille]="18" />
                    <span><strong>{{ c.libelle }}</strong>@if (c.detail) {<small>{{ c.detail }}</small>}</span>
                  </li>
                }
              </ul>

              @if (!d.telephone.verifie) {
                <div class="telephone" id="telephone">
                  <h3>Vérifier mon numéro</h3>
                  @if (!code()) {
                    <form class="ligne-form" (ngSubmit)="envoyerCode()">
                      <label class="champ">
                        <span class="etiquette">Numéro de téléphone</span>
                        <input class="controle" name="numero" inputmode="tel" autocomplete="tel" placeholder="620 00 00 00"
                          [ngModel]="numero()" (ngModelChange)="numero.set($event)" [attr.aria-invalid]="!!erreurTelephone()" />
                      </label>
                      <button type="submit" class="btn btn-encre" [disabled]="envoi() || !numero().trim()">Recevoir un code</button>
                    </form>
                  } @else {
                    <p class="sms" role="status">
                      <ua-icone nom="bulle" [taille]="18" />
                      <span><small>SMS simulé pour le {{ code()!.telephone }}</small>Votre code UrbanAlert : <strong class="chiffres">{{ code()!.code_simule }}</strong></span>
                    </p>
                    <form class="ligne-form" (ngSubmit)="verifierCode()">
                      <label class="champ">
                        <span class="etiquette">Code reçu</span>
                        <input class="controle chiffres" name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6"
                          [ngModel]="saisieCode()" (ngModelChange)="saisieCode.set($event)" [attr.aria-invalid]="!!erreurTelephone()" />
                      </label>
                      <button type="submit" class="btn btn-encre" [disabled]="envoi() || saisieCode().trim().length < 6">Vérifier</button>
                      <button type="button" class="btn btn-fantome" (click)="code.set(null)">Changer de numéro</button>
                    </form>
                  }
                  @if (erreurTelephone()) { <p class="erreur-champ" role="alert">{{ erreurTelephone() }}</p> }
                </div>
              }

              @if (d.peut_demander) {
                <form class="demande" (ngSubmit)="confirmation.set(true)">
                  <label class="champ">
                    <span class="etiquette">Points à changer <span class="facultatif">({{ d.reglages.seuil_points }} au moins)</span></span>
                    <div class="points-saisie">
                      <input type="range" name="curseur" [min]="d.reglages.seuil_points" [max]="d.soldes.disponibles" step="10"
                        [ngModel]="points()" (ngModelChange)="points.set(+$event)" aria-label="Points à changer" />
                      <input class="controle chiffres" type="number" name="points" [min]="d.reglages.seuil_points" [max]="d.soldes.disponibles"
                        [ngModel]="points()" (ngModelChange)="points.set(+$event)" />
                    </div>
                    <span class="equivalent">soit <strong class="chiffres">{{ montant() | number }} GNF</strong></span>
                  </label>

                  <fieldset class="moyens">
                    <legend class="etiquette">Recevoir par</legend>
                    @for (m of d.moyens; track m.code) {
                      <label class="moyen" [class.choisi]="moyen() === m.code" [attr.data-moyen]="m.code">
                        <input type="radio" name="moyen" [value]="m.code" [ngModel]="moyen()" (ngModelChange)="moyen.set($event)" />
                        <ua-icone [nom]="iconeMoyen(m.code)" [taille]="20" />
                        <span>{{ m.libelle }}</span>
                      </label>
                    }
                  </fieldset>
                  @if (moyen() === 'cagnotte') {
                    <div class="cagnotte">
                      <label class="champ">
                        <span class="etiquette">Commune</span>
                        <select class="controle" name="commune" [ngModel]="commune()" (ngModelChange)="commune.set(+$event); quartier.set(null)">
                          <option [ngValue]="null" disabled>Choisir</option>
                          @for (r of referentiel.communesParRegion(); track r.id) {
                            <optgroup [label]="r.nom">
                              @for (c of r.communes; track c.id) { <option [ngValue]="c.id">{{ c.nom }}</option> }
                            </optgroup>
                          }
                        </select>
                      </label>
                      <label class="champ">
                        <span class="etiquette">Quartier qui reçoit le don</span>
                        <select class="controle" name="quartier" [ngModel]="quartier()" (ngModelChange)="quartier.set(+$event)" [disabled]="!commune()">
                          <option [ngValue]="null" disabled>Choisir</option>
                          @for (q of referentiel.quartiers(commune()); track q.id) { <option [ngValue]="q.id">{{ q.nom }}</option> }
                        </select>
                      </label>
                    </div>
                  } @else if (moyen()) {
                    <p class="aide">Envoi au numéro vérifié {{ d.telephone.masque }}.</p>
                  }
                  <button type="submit" class="btn btn-signal btn-lg" [disabled]="!pret()">
                    <ua-icone nom="billet" [taille]="20" />Demander {{ montant() | number }} GNF
                  </button>
                </form>
              } @else if (!d.en_cours) {
                <p class="aide pas-encore">Dès que toutes les conditions sont remplies, vous pourrez demander un paiement.</p>
              }
            </section>

            <aside class="colonne-droite">
              <section class="panneau panneau-pad" aria-labelledby="titre-releves">
                <h2 id="titre-releves">Relevés mensuels</h2>
                <p class="aide">Points gagnés, points devenus disponibles et paiements du mois, en PDF.</p>
                @if (d.releves.length) {
                  <div class="ligne-form">
                    <select class="controle" name="mois" [ngModel]="mois()" (ngModelChange)="mois.set($event)" aria-label="Mois du relevé">
                      @for (r of d.releves; track r.mois) { <option [value]="r.mois">{{ r.libelle }}</option> }
                    </select>
                    <a class="btn btn-contour" [href]="api.urlReleve(mois())" download><ua-icone nom="telecharger" [taille]="18" />Télécharger</a>
                  </div>
                }
              </section>

              <section class="panneau panneau-pad" aria-labelledby="titre-historique">
                <h2 id="titre-historique">Mes demandes</h2>
                @if (d.demandes.length) {
                  <ol class="historique">
                    @for (h of d.demandes; track h.id) {
                      <li [attr.data-etat]="h.etat">
                        <div>
                          <strong>{{ h.montant | number }} GNF</strong>
                          <span>{{ destination(h) }}, {{ h.date | dateLongue }}</span>
                          @if (h.reference) { <span class="reference chiffres">{{ h.reference }}</span> }
                          @if (h.motif_refus) { <span class="motif">Motif : {{ h.motif_refus }}</span> }
                        </div>
                        <span class="pastille">{{ h.etat_libelle }}</span>
                      </li>
                    }
                  </ol>
                } @else {
                  <p class="aide">Aucune demande pour l'instant.</p>
                }
              </section>
            </aside>
          </div>

          <ua-dialogue titre="Confirmer la demande" [(ouvert)]="confirmation">
            <p>
              Changer <strong>{{ points() | number }} points</strong> contre <strong>{{ montant() | number }} GNF</strong>,
              par {{ libelleChoix() }} ?
            </p>
            <p class="aide">L'administration valide chaque demande. En cas de refus, vos points redeviennent disponibles.
              Paiement simulé : aucun argent réel n'est versé.</p>
            <div class="actions-dialogue">
              <button type="button" class="btn btn-fantome" (click)="confirmation.set(false)">Revenir</button>
              <button type="button" class="btn btn-signal" [disabled]="envoi()" (click)="demander()">
                @if (envoi()) { <span class="rouage"></span> } Envoyer la demande
              </button>
            </div>
          </ua-dialogue>
        }
      } @else {
        <div class="squelette" style="height: 180px; border-radius: var(--r-l)"></div>
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 2.5rem; }
    .tete { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
    .tete p { margin-top: 0.35rem; max-width: 60ch; }

    /* Bandeau « simulation », rayé comme un ruban de chantier : impossible à manquer */
    .simulation { display: flex; align-items: flex-start; gap: 0.6rem; margin: 0 0 1.25rem; padding: 0.7rem 1rem;
      border-radius: var(--r-m); background: var(--signal-pale); color: var(--ambre-texte); font-size: var(--t-sm);
      border-left: 6px solid transparent;
      border-image: repeating-linear-gradient(135deg, var(--encre) 0 6px, var(--signal) 6px 12px) 1; }
    .simulation ua-icone { flex-shrink: 0; margin-top: 0.1rem; }

    .solde { display: grid; grid-template-columns: minmax(14rem, auto) 1fr; gap: 1.5rem 2.5rem; align-items: center;
      padding: clamp(1.25rem, 0.9rem + 1.5vw, 2rem); margin-bottom: 1.25rem; }
    .montant { display: flex; flex-direction: column; gap: 0.2rem; }
    .etiquette-solde { font-size: var(--t-sm); font-weight: 700; color: var(--texte-2); }
    .montant strong { font-size: var(--t-affiche); font-weight: 800; color: var(--encre); letter-spacing: -0.03em; line-height: 0.95; }
    .montant small { font-size: 0.35em; letter-spacing: 0; color: var(--texte-2); }
    .barre { display: flex; gap: 2px; height: 14px; border-radius: 7px; overflow: hidden; background: var(--surface-2); }
    .barre span { min-width: 6px; }
    [data-part='disponibles'] span, .barre [data-part='disponibles'], [data-part='disponibles'] i { background: var(--mangrove); }
    .barre [data-part='en_attente'], [data-part='en_attente'] i {
      background: repeating-linear-gradient(135deg, var(--ambre) 0 4px, color-mix(in srgb, var(--ambre) 55%, white) 4px 8px); }
    .barre [data-part='reserves'], [data-part='reserves'] i { background: var(--lagune); }
    .barre [data-part='payes'], [data-part='payes'] i { background: var(--trait-fort); }
    .legende { display: flex; flex-wrap: wrap; gap: 0.5rem 1.75rem; margin: 0.75rem 0 0; }
    .legende div { display: flex; flex-direction: column; }
    .legende dt { display: flex; align-items: center; gap: 0.4rem; font-size: var(--t-xs); font-weight: 700; color: var(--texte-2); }
    .legende i { width: 10px; height: 10px; border-radius: 3px; }
    .legende dd { margin: 0.1rem 0 0 1.05rem; font-size: var(--t-md); font-weight: 800; color: var(--encre); }
    .aide { margin-top: 0.6rem; color: var(--texte-2); font-size: var(--t-sm); }
    .egalite { margin-top: 0.9rem; padding: 0.55rem 0.75rem; border-radius: var(--r-s); background: var(--surface-2);
      color: var(--texte-2); font-size: var(--t-sm); }
    .egalite strong { color: var(--encre); }

    .colonnes { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 1.25rem; align-items: start; }
    .colonne-droite { display: flex; flex-direction: column; gap: 1.25rem; }
    h2 { font-size: var(--t-lg); }
    h3 { font-size: var(--t-md); }

    .en-cours { display: flex; gap: 0.8rem; align-items: flex-start; margin-top: 1rem; padding: 0.9rem 1rem;
      border-radius: var(--r-m); background: var(--lagune-pale); color: var(--lagune-texte); }
    .en-cours > div { flex: 1; min-width: 0; }
    .en-cours p { margin-top: 0.2rem; font-size: var(--t-sm); color: var(--texte); }
    .attente-budget { color: var(--ambre-texte) !important; font-weight: 650; }

    .conditions { list-style: none; margin: 1rem 0 0; padding: 0; display: grid; gap: 0.15rem; }
    .conditions li { display: flex; gap: 0.6rem; align-items: flex-start; padding: 0.45rem 0; color: var(--laterite-texte); }
    .conditions li.rempli { color: var(--mangrove-texte); }
    .conditions li ua-icone { flex-shrink: 0; margin-top: 0.1rem; }
    .conditions span { display: flex; flex-direction: column; font-size: var(--t-sm); }
    .conditions strong { color: var(--encre); font-weight: 650; }
    .conditions small { color: var(--texte-2); font-size: var(--t-xs); }

    .telephone { margin-top: 1rem; padding-top: 1rem; border-top: 1px solid var(--trait); scroll-margin-top: calc(var(--entete) + 1rem); }
    .ligne-form { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 0.6rem; margin-top: 0.6rem; }
    .ligne-form .champ { flex: 1 1 12rem; }
    .ligne-form select { flex: 1 1 10rem; width: auto; }
    .sms { display: flex; gap: 0.6rem; align-items: flex-start; margin-top: 0.6rem; padding: 0.7rem 0.9rem; max-width: 24rem;
      border-radius: var(--r-m) var(--r-m) var(--r-m) 4px; background: var(--gris-pale); }
    .sms span { display: flex; flex-direction: column; font-size: var(--t-sm); }
    .sms small { color: var(--texte-3); font-size: var(--t-xs); }
    .sms strong { font-size: var(--t-md); letter-spacing: 0.12em; }
    .erreur-champ { margin-top: 0.4rem; color: var(--laterite-texte); font-size: var(--t-sm); font-weight: 650; }

    .demande { display: flex; flex-direction: column; gap: 1.1rem; margin-top: 1.1rem; padding-top: 1.1rem; border-top: 1px solid var(--trait); }
    .points-saisie { display: flex; align-items: center; gap: 0.8rem; }
    .points-saisie input[type='range'] { flex: 1; accent-color: var(--mangrove); }
    .points-saisie .controle { width: 7.5rem; flex-shrink: 0; }
    .equivalent { font-size: var(--t-sm); color: var(--texte-2); }
    .moyens { border: 0; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.5rem; }
    .moyens legend { margin-bottom: 0.45rem; }
    .moyen { position: relative; display: flex; align-items: center; gap: 0.55rem; padding: 0.7rem 0.8rem; cursor: pointer;
      border: 1.5px solid var(--trait); border-radius: var(--r-m); background: var(--surface); font-size: var(--t-sm); font-weight: 650;
      transition: border-color var(--d-court) var(--ease), background-color var(--d-court) var(--ease); }
    .moyen input { position: absolute; opacity: 0; pointer-events: none; }
    .moyen:hover { border-color: var(--texte-3); }
    .moyen:has(input:focus-visible) { outline: 3px solid rgb(47 125 225 / 0.35); outline-offset: 2px; }
    .moyen.choisi { border-color: var(--encre); background: var(--signal-pale); }
    .cagnotte { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.6rem; }
    .demande > .btn { align-self: flex-start; }
    .pas-encore { margin-top: 1rem; }

    .historique { list-style: none; margin: 0.6rem 0 0; padding: 0; }
    .historique li { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.8rem; padding: 0.7rem 0; border-top: 1px solid var(--trait); }
    .historique li:first-child { border-top: 0; }
    .historique li > div { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; font-size: var(--t-sm); }
    .historique li > div span { color: var(--texte-2); }
    .reference { font-size: var(--t-xs); color: var(--texte-3) !important; }
    .motif { color: var(--laterite-texte) !important; }
    .pastille { flex-shrink: 0; padding: 0.15rem 0.55rem; border-radius: var(--r-rond); font-size: var(--t-xs); font-weight: 700;
      background: var(--gris-pale); color: var(--gris-texte); }
    [data-etat='payee'] .pastille { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    [data-etat='en_attente'] .pastille { background: var(--lagune-pale); color: var(--lagune-texte); }
    [data-etat='refusee'] .pastille { background: var(--laterite-pale); color: var(--laterite-texte); }

    .actions-dialogue { display: flex; justify-content: flex-end; gap: 0.6rem; flex-wrap: wrap; }

    @media (max-width: 900px) { .colonnes { grid-template-columns: 1fr; } }
    @media (max-width: 640px) {
      .solde { grid-template-columns: 1fr; }
      .moyens, .cagnotte { grid-template-columns: 1fr; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PagePortefeuille {
  protected readonly api = inject(Api);
  protected readonly referentiel = inject(ReferentielStore);
  private readonly notifications = inject(Notifications);

  protected readonly d = signal<Portefeuille | null>(null);
  protected readonly erreur = signal('');
  protected readonly envoi = signal(false);

  // Téléphone
  protected readonly numero = signal('');
  protected readonly code = signal<CodeTelephone | null>(null);
  protected readonly saisieCode = signal('');
  protected readonly erreurTelephone = signal('');

  // Demande
  protected readonly points = signal(0);
  protected readonly moyen = signal<MoyenPaiement | null>(null);
  protected readonly commune = signal<number | null>(null);
  protected readonly quartier = signal<number | null>(null);
  protected readonly confirmation = signal(false);
  protected readonly mois = signal('');

  protected readonly montant = computed(() => (this.points() || 0) * (this.d()?.reglages.valeur_point ?? 0));
  protected readonly pret = computed(() => {
    const d = this.d();
    if (!d || !this.moyen()) return false;
    const p = this.points();
    if (!Number.isInteger(p) || p < d.reglages.seuil_points || p > d.soldes.disponibles) return false;
    return this.moyen() !== 'cagnotte' || !!this.quartier();
  });
  protected readonly parts = computed(() => {
    const s = this.d()?.soldes;
    if (!s) return [];
    return [
      { code: 'disponibles', libelle: 'Disponibles', valeur: s.disponibles },
      { code: 'en_attente', libelle: 'En attente', valeur: s.en_attente },
      { code: 'reserves', libelle: 'Demandés', valeur: s.reserves },
      { code: 'payes', libelle: 'Déjà payés', valeur: s.payes },
    ];
  });
  protected readonly resumeBarre = computed(() =>
    this.parts().map((p) => `${p.libelle} : ${p.valeur} points`).join(', '),
  );
  protected readonly libelleChoix = computed(() => {
    const d = this.d();
    const m = this.moyen();
    if (!d || !m) return '';
    if (m === 'cagnotte') {
      const q = this.referentiel.quartiers(this.commune()).find((x) => x.id === this.quartier());
      return `don à la cagnotte de ${q?.nom ?? 'ce quartier'}`;
    }
    return `${d.moyens.find((x) => x.code === m)?.libelle} au ${d.telephone.masque}`;
  });

  constructor() {
    this.referentiel.charger();
    this.charger();
    // Valeurs proposées à chaque chargement (seul le portefeuille est suivi :
    // vider le champ des points pendant la saisie ne le remplit pas aussitôt)
    effect(() => {
      const d = this.d();
      if (!d) return;
      untracked(() => {
        // Montant proposé : tout le disponible, arrondi à la dizaine
        if (this.points() === 0 && d.soldes.disponibles >= d.reglages.seuil_points) {
          this.points.set(Math.floor(d.soldes.disponibles / 10) * 10);
        }
        if (!this.mois() && d.releves.length) this.mois.set(d.releves[0].mois);
        // Numéro du profil proposé d'office (il reste modifiable)
        if (!d.telephone.verifie && d.telephone.numero && !this.numero()) this.numero.set(d.telephone.numero);
      });
    });
  }

  protected iconeMoyen(code: MoyenPaiement) {
    return ICONES_MOYENS[code];
  }

  protected destination(h: { moyen: MoyenPaiement; moyen_libelle: string; quartier: { nom: string } | null }) {
    return h.quartier ? `cagnotte de ${h.quartier.nom}` : h.moyen_libelle;
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.portefeuille()));
    } catch {
      this.erreur.set("Votre portefeuille n'a pas pu être chargé.");
    }
  }

  private async executer(action: () => Promise<Portefeuille>) {
    this.envoi.set(true);
    try {
      const d = await action();
      this.d.set(d);
      if (d.message) this.notifications.succes(d.message);
      return true;
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
      return false;
    } finally {
      this.envoi.set(false);
    }
  }

  protected async envoyerCode() {
    this.envoi.set(true);
    this.erreurTelephone.set('');
    try {
      this.code.set(await firstValueFrom(this.api.envoyerCodeTelephone(this.numero())));
      this.saisieCode.set('');
    } catch (e) {
      this.erreurTelephone.set((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  protected async verifierCode() {
    this.envoi.set(true);
    this.erreurTelephone.set('');
    try {
      const d = await firstValueFrom(this.api.verifierTelephone(this.saisieCode().trim()));
      this.d.set(d);
      this.code.set(null);
      this.notifications.succes('Numéro vérifié : il recevra vos paiements.');
    } catch (e) {
      this.erreurTelephone.set((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  protected async demander() {
    const moyen = this.moyen();
    if (!moyen) return;
    const ok = await this.executer(() =>
      firstValueFrom(this.api.demanderPaiement(this.points(), moyen, moyen === 'cagnotte' ? this.quartier() : null)),
    );
    if (ok) {
      this.confirmation.set(false);
      this.moyen.set(null);
      this.points.set(0);
    }
  }

  protected annuler(id: number) {
    this.executer(() => firstValueFrom(this.api.annulerDemande(id)));
  }
}
