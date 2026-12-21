// ==========================================
// PAIEMENTS DES CITOYENS (administrateur général, lot 4) : SIMULÉS
// Budget du mois, demandes à valider ou refuser (avec motif), alerte
// « toujours le même agent » (signalée, jamais bloquante), réglages :
// valeur du point, seuil, budget mensuel, fiabilité minimum.
// Règles : UrbanAlert/remuneration/services.py.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { DemandeGestion, ErreurApi, FiltreDemandes, ListePaiements } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Dialogue, EtatVide, MessageErreur, PaginationComposant } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { Avatar, DateLonguePipe } from '../../partage/outils';

const ONGLETS: { code: FiltreDemandes; libelle: string }[] = [
  { code: 'en_attente', libelle: 'À traiter' },
  { code: 'payee', libelle: 'Payées' },
  { code: 'refusee', libelle: 'Refusées' },
  { code: 'annulee', libelle: 'Annulées' },
  { code: 'toutes', libelle: 'Toutes' },
];

@Component({
  selector: 'ua-page-paiements',
  imports: [FormsModule, DecimalPipe, MessageErreur, EtatVide, PaginationComposant, Dialogue, Icone, BadgeNiveau, Avatar, DateLonguePipe],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Paiements des citoyens</h1>
        <p class="texte-2">Chaque demande se valide ou se refuse avec un motif. Les premières arrivées passent en premier.</p>
      </div>
      <div class="actions-tete">
        <button type="button" class="btn btn-contour" (click)="ouvrirReglages()" [disabled]="!d()">
          <ua-icone nom="reglages" [taille]="18" />Réglages
        </button>
      </div>
    </header>

    <p class="simulation" role="note">
      <ua-icone nom="info" [taille]="18" />
      <span><strong>Paiements simulés.</strong> Valider une demande ne verse aucun argent : elle reçoit une référence d'essai SIM-….</span>
    </p>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      <section class="indicateurs budget" aria-label="Budget du mois">
        <div class="indicateur accent">
          <span class="libelle"><ua-icone nom="billet" [taille]="17" />Reste en {{ d.budget.mois }}</span>
          <strong class="chiffres">{{ d.budget.reste | number }}</strong>
          <span class="detail">GNF sur {{ d.budget.budget | number }}</span>
        </div>
        <div class="indicateur vert">
          <span class="libelle"><ua-icone nom="cercle-coche" [taille]="17" />Versé ce mois</span>
          <strong class="chiffres">{{ d.budget.verse | number }}</strong>
          <span class="detail">GNF</span>
        </div>
        <div class="indicateur bleu">
          <span class="libelle"><ua-icone nom="sablier" [taille]="17" />Demandé, à traiter</span>
          <strong class="chiffres">{{ d.budget.en_attente | number }}</strong>
          <span class="detail">GNF, {{ d.budget.demandes_en_attente }} demande{{ d.budget.demandes_en_attente > 1 ? 's' : '' }}</span>
        </div>
        <div class="indicateur">
          <span class="libelle"><ua-icone nom="reglages" [taille]="17" />Règles</span>
          <strong class="chiffres">{{ d.reglages.valeur_point }} GNF</strong>
          <span class="detail">par point, dès {{ d.reglages.seuil_points }} points, fiabilité {{ d.reglages.fiabilite_minimum }} %</span>
        </div>
      </section>
      <div class="jauge" role="img" [attr.aria-label]="'Budget consommé : ' + partVersee() + ' %'">
        <span class="part-versee" [style.width.%]="partVersee()"></span>
        <span class="part-demandee" [style.width.%]="partDemandee()"></span>
      </div>

      <div class="onglets" role="tablist" aria-label="Filtrer les demandes">
        @for (o of onglets; track o.code) {
          <button type="button" role="tab" [attr.aria-selected]="d.etat === o.code" (click)="charger(o.code, 1)">
            {{ o.libelle }}
            @if (o.code !== 'toutes') { <span class="chiffres">{{ d.compteurs[o.code] }}</span> }
          </button>
        }
      </div>

      @if (!d.demandes.length) {
        <ua-etat-vide icone="billet" [titre]="d.etat === 'en_attente' ? 'Aucune demande à traiter' : 'Aucune demande'"
          [texte]="'Les citoyens demandent un paiement depuis leur portefeuille, dès ' + d.reglages.seuil_points + ' points disponibles.'" />
      } @else {
        <ul class="demandes" [attr.aria-busy]="chargement()">
          @for (x of d.demandes; track x.id) {
            <li class="panneau demande" [attr.data-etat]="x.etat">
              <div class="qui">
                <ua-avatar [photo]="x.citoyen.photo" [initiales]="x.citoyen.initiales" [taille]="40" />
                <div>
                  <strong>{{ x.citoyen.username }}</strong>
                  <ua-niveau [niveau]="x.citoyen.niveau" />
                </div>
              </div>

              <div class="combien">
                <strong class="chiffres">{{ x.montant | number }} GNF</strong>
                <span>{{ x.points | number }} points × {{ x.valeur_point }}</span>
              </div>

              <div class="vers">
                <span class="moyen"><ua-icone [nom]="x.moyen === 'cagnotte' ? 'cagnotte' : 'mobile'" [taille]="16" />{{ x.moyen_libelle }}</span>
                @if (x.quartier) {
                  <span>{{ x.quartier.nom }} ({{ x.quartier.commune }})</span>
                } @else {
                  <span class="chiffres">{{ x.telephone }}</span>
                }
                <span class="texte-3">Demandée le {{ x.date | dateLongue: true }}</span>
              </div>

              <dl class="controles">
                <div><dt>Fiabilité</dt>
                  <dd [class.faible]="(x.citoyen.fiabilite.pourcentage ?? 100) < d.reglages.fiabilite_minimum">
                    {{ x.citoyen.fiabilite.pourcentage === null ? 'pas encore mesurée' : x.citoyen.fiabilite.pourcentage + ' %' }}
                    <small>({{ x.citoyen.fiabilite.resolus }}/{{ x.citoyen.fiabilite.juges }})</small></dd></div>
                @if (x.soldes; as s) {
                  <div><dt>Disponibles après</dt><dd class="chiffres">{{ s.disponibles | number }} pts</dd></div>
                  <div><dt>En attente</dt><dd class="chiffres">{{ s.en_attente | number }} pts</dd></div>
                  <div><dt>Déjà reçu</dt><dd class="chiffres">{{ s.verse_gnf | number }} GNF</dd></div>
                }
              </dl>

              @if (x.alertes.length || x.blocages.length) {
                <ul class="signaux">
                  @for (a of x.alertes; track a.code) {
                    <li class="alerte"><ua-icone nom="alerte" [taille]="16" /><span>{{ a.texte }} <em>À vérifier, rien n'est bloqué.</em></span></li>
                  }
                  @for (b of x.blocages; track b) {
                    <li class="blocage"><ua-icone nom="interdit" [taille]="16" /><span>{{ b }}</span></li>
                  }
                </ul>
              }

              <div class="decision">
                @if (x.etat === 'en_attente') {
                  <button type="button" class="btn btn-contour btn-sm" (click)="ouvrirRefus(x)" [disabled]="envoi()">Refuser</button>
                  <button type="button" class="btn btn-succes btn-sm" (click)="valider(x)" [disabled]="envoi() || x.blocages.length > 0"
                    [attr.title]="x.blocages[0] ?? null">
                    <ua-icone nom="coche" [taille]="16" />Payer (simulé)
                  </button>
                } @else {
                  <span class="pastille">{{ x.etat_libelle }}</span>
                  <span class="texte-3 petit">
                    @if (x.traitee_par) { par {{ x.traitee_par }}, } le {{ x.date_traitement | dateLongue }}
                  </span>
                  @if (x.reference) { <span class="chiffres petit">{{ x.reference }}</span> }
                  @if (x.motif_refus) { <span class="motif-refus petit">Motif : {{ x.motif_refus }}</span> }
                }
              </div>
            </li>
          }
        </ul>
        <ua-pagination [page]="d.pagination.page" [pages]="d.pagination.pages" (changer)="charger(d.etat, $event)" />
      }

      <ua-dialogue titre="Refuser la demande" [(ouvert)]="refusOuvert">
        @if (enRefus(); as x) {
          <p>{{ x.citoyen.username }} demande {{ x.montant | number }} GNF ({{ x.points | number }} points).
            Ses points redeviendront disponibles.</p>
          <label class="champ">
            <span class="etiquette">Motif, envoyé au citoyen</span>
            <textarea class="controle" rows="3" maxlength="500" [ngModel]="motif()" (ngModelChange)="motif.set($event)"
              placeholder="Ex. : plusieurs signalements retirés ce mois-ci"></textarea>
          </label>
          <div class="actions-dialogue">
            <button type="button" class="btn btn-fantome" (click)="refusOuvert.set(false)">Revenir</button>
            <button type="button" class="btn btn-danger" [disabled]="envoi() || motif().trim().length < 5" (click)="refuser(x)">Refuser</button>
          </div>
        }
      </ua-dialogue>

      <ua-dialogue titre="Réglages de la rémunération" [(ouvert)]="reglagesOuverts">
        <form class="reglages" (ngSubmit)="enregistrerReglages()">
          <label class="champ"><span class="etiquette">Valeur d'un point (GNF)</span>
            <input class="controle chiffres" type="number" name="valeur_point" min="1" max="1000" [(ngModel)]="brouillon.valeur_point" /></label>
          <label class="champ"><span class="etiquette">Seuil d'une demande (points)</span>
            <input class="controle chiffres" type="number" name="seuil_points" min="50" [(ngModel)]="brouillon.seuil_points" /></label>
          <label class="champ"><span class="etiquette">Budget mensuel (GNF)</span>
            <input class="controle chiffres" type="number" name="budget_mensuel" min="0" step="1000" [(ngModel)]="brouillon.budget_mensuel" /></label>
          <label class="champ"><span class="etiquette">Fiabilité minimum (%)</span>
            <input class="controle chiffres" type="number" name="fiabilite_minimum" min="0" max="100" [(ngModel)]="brouillon.fiabilite_minimum" /></label>
          <p class="aide">
            Une nouvelle valeur du point vaut pour les demandes suivantes ; celles déjà envoyées gardent leur montant.
            @if (d.reglages.modifie_par) { Dernière modification par {{ d.reglages.modifie_par }}, le {{ d.reglages.date_modification | dateLongue }}. }
          </p>
          <div class="actions-dialogue">
            <button type="button" class="btn btn-fantome" (click)="reglagesOuverts.set(false)">Annuler</button>
            <button type="submit" class="btn btn-encre" [disabled]="envoi()">Enregistrer</button>
          </div>
        </form>
      </ua-dialogue>
    } @else {
      <div class="squelette" style="height: 140px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .simulation { display: flex; align-items: flex-start; gap: 0.6rem; margin: 0 0 1.25rem; padding: 0.7rem 1rem;
      border-radius: var(--r-m); background: var(--signal-pale); color: var(--ambre-texte); font-size: var(--t-sm);
      border-left: 6px solid transparent;
      border-image: repeating-linear-gradient(135deg, var(--encre) 0 6px, var(--signal) 6px 12px) 1; }
    .simulation ua-icone { flex-shrink: 0; margin-top: 0.1rem; }
    .budget { grid-template-columns: repeat(4, minmax(0, 1fr)); margin-bottom: 0.6rem; }
    .budget strong { font-size: 1.6rem; }
    .jauge { display: flex; height: 8px; margin-bottom: 1.4rem; border-radius: 4px; overflow: hidden; background: var(--surface-2); }
    .jauge .part-versee { background: var(--mangrove); }
    .jauge .part-demandee { background: repeating-linear-gradient(135deg, var(--lagune) 0 4px, color-mix(in srgb, var(--lagune) 50%, white) 4px 8px); }

    .onglets { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 1rem; }
    .onglets button { display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.45rem 0.85rem; border-radius: var(--r-rond);
      border: 1.5px solid var(--trait); background: var(--surface); font-weight: 650; font-size: var(--t-sm); }
    .onglets button[aria-selected='true'] { border-color: var(--encre); background: var(--encre); color: white; }
    .onglets span { font-size: var(--t-xs); opacity: 0.8; }

    .demandes { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.75rem; }
    .demandes[aria-busy='true'] { opacity: 0.6; }
    .demande { display: grid; grid-template-columns: minmax(10rem, 1.1fr) minmax(8rem, 0.8fr) minmax(10rem, 1.1fr) minmax(12rem, 1.4fr) auto;
      gap: 0.8rem 1.25rem; align-items: start; padding: 1rem 1.1rem; }
    .qui { display: flex; gap: 0.65rem; align-items: center; min-width: 0; }
    .qui > div { display: flex; flex-direction: column; align-items: flex-start; gap: 0.2rem; min-width: 0; }
    .combien { display: flex; flex-direction: column; }
    .combien strong { font-size: var(--t-lg); font-weight: 800; color: var(--encre); }
    .combien span, .vers { font-size: var(--t-sm); color: var(--texte-2); }
    .vers { display: flex; flex-direction: column; gap: 0.1rem; }
    .moyen { display: inline-flex; align-items: center; gap: 0.35rem; font-weight: 700; color: var(--encre); }
    .controles { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.3rem 0.9rem; margin: 0; font-size: var(--t-xs); }
    .controles dt { color: var(--texte-3); font-weight: 650; }
    .controles dd { margin: 0; font-weight: 700; color: var(--encre); font-size: var(--t-sm); }
    .controles dd small { font-weight: 500; color: var(--texte-3); }
    .controles dd.faible { color: var(--laterite-texte); }
    .signaux { grid-column: 1 / -1; list-style: none; margin: 0; padding: 0; display: grid; gap: 0.35rem; }
    .signaux li { display: flex; gap: 0.5rem; align-items: flex-start; padding: 0.45rem 0.7rem; border-radius: var(--r-s); font-size: var(--t-sm); }
    .signaux ua-icone { flex-shrink: 0; margin-top: 0.1rem; }
    .signaux .alerte { background: var(--ambre-pale); color: var(--ambre-texte); }
    .signaux .alerte em { font-style: normal; font-weight: 700; }
    .signaux .blocage { background: var(--laterite-pale); color: var(--laterite-texte); }
    .decision { display: flex; flex-direction: column; align-items: flex-end; gap: 0.4rem; }
    .pastille { padding: 0.15rem 0.6rem; border-radius: var(--r-rond); font-size: var(--t-xs); font-weight: 700; background: var(--gris-pale); color: var(--gris-texte); }
    [data-etat='payee'] .pastille { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    [data-etat='refusee'] .pastille { background: var(--laterite-pale); color: var(--laterite-texte); }
    .petit { font-size: var(--t-xs); text-align: right; }
    .motif-refus { color: var(--laterite-texte); max-width: 16rem; }

    .reglages { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.9rem; }
    .reglages .aide, .reglages .actions-dialogue { grid-column: 1 / -1; }
    .aide { color: var(--texte-2); font-size: var(--t-sm); }
    .actions-dialogue { display: flex; justify-content: flex-end; gap: 0.6rem; flex-wrap: wrap; margin-top: 0.4rem; }

    @media (max-width: 1100px) {
      .demande { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .decision { grid-column: 1 / -1; flex-direction: row; flex-wrap: wrap; justify-content: flex-end; align-items: center; }
    }
    @media (max-width: 760px) { .budget { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 560px) { .demande, .reglages { grid-template-columns: 1fr; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PagePaiements {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);

  protected readonly onglets = ONGLETS;
  protected readonly d = signal<ListePaiements | null>(null);
  protected readonly erreur = signal('');
  protected readonly chargement = signal(false);
  protected readonly envoi = signal(false);

  protected readonly refusOuvert = signal(false);
  protected readonly enRefus = signal<DemandeGestion | null>(null);
  protected readonly motif = signal('');
  protected readonly reglagesOuverts = signal(false);
  protected brouillon = { valeur_point: 10, seuil_points: 500, budget_mensuel: 0, fiabilite_minimum: 80 };

  protected readonly partVersee = computed(() => {
    const b = this.d()?.budget;
    return b && b.budget ? Math.min(100, Math.round((b.verse * 100) / b.budget)) : 0;
  });
  protected readonly partDemandee = computed(() => {
    const b = this.d()?.budget;
    return b && b.budget ? Math.min(100 - this.partVersee(), Math.round((b.en_attente * 100) / b.budget)) : 0;
  });

  constructor() {
    this.charger();
  }

  protected async charger(etat: FiltreDemandes = this.d()?.etat ?? 'en_attente', page = this.d()?.pagination.page ?? 1) {
    this.chargement.set(true);
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.paiements(etat, page)));
    } catch {
      this.erreur.set("Les demandes de paiement n'ont pas pu être chargées.");
    } finally {
      this.chargement.set(false);
    }
  }

  private async executer(action: (etat: FiltreDemandes, page: number) => Promise<ListePaiements>) {
    const d = this.d();
    if (!d) return false;
    this.envoi.set(true);
    try {
      const r = await action(d.etat, d.pagination.page);
      this.d.set(r);
      if (r.message) this.notifications.succes(r.message);
      return true;
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
      return false;
    } finally {
      this.envoi.set(false);
    }
  }

  protected valider(x: DemandeGestion) {
    this.executer((etat, page) => firstValueFrom(this.api.deciderPaiement(x.id, 'valider', '', etat, page)));
  }

  protected ouvrirRefus(x: DemandeGestion) {
    this.enRefus.set(x);
    this.motif.set('');
    this.refusOuvert.set(true);
  }

  protected async refuser(x: DemandeGestion) {
    const ok = await this.executer((etat, page) =>
      firstValueFrom(this.api.deciderPaiement(x.id, 'refuser', this.motif().trim(), etat, page)),
    );
    if (ok) this.refusOuvert.set(false);
  }

  protected ouvrirReglages() {
    const r = this.d()?.reglages;
    if (!r) return;
    this.brouillon = {
      valeur_point: r.valeur_point,
      seuil_points: r.seuil_points,
      budget_mensuel: r.budget_mensuel,
      fiabilite_minimum: r.fiabilite_minimum,
    };
    this.reglagesOuverts.set(true);
  }

  protected async enregistrerReglages() {
    const ok = await this.executer((etat, page) => firstValueFrom(this.api.reglerPaiements({ ...this.brouillon }, etat, page)));
    if (ok) this.reglagesOuverts.set(false);
  }
}
