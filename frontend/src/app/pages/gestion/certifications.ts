// ==========================================
// SIGNALEURS CERTIFIÉS (administrateur général, lot 5)
// Demandes à examiner (charte acceptée, Gardien du quartier, fiabilité
// d'au moins 95 %), certifiés (retrait possible avec un motif), refus et
// retraits. Le citoyen est prévenu de chaque décision.
// Règles : UrbanAlert/missions/services.py.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CertificationGestion, ErreurApi, FiltreCertifications, ListeCertifications } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Dialogue, EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { Avatar, DateLonguePipe } from '../../partage/outils';

const ONGLETS: { code: FiltreCertifications; libelle: string }[] = [
  { code: 'demandee', libelle: 'À examiner' },
  { code: 'certifie', libelle: 'Certifiés' },
  { code: 'autres', libelle: 'Refusées ou retirées' },
];

@Component({
  selector: 'ua-page-certifications',
  imports: [FormsModule, DecimalPipe, Dialogue, EtatVide, MessageErreur, Icone, BadgeNiveau, Avatar, DateLonguePipe],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Signaleurs certifiés</h1>
        <p class="texte-2">Les citoyens au niveau Gardien du quartier, fiables à {{ d()?.fiabilite_minimum ?? 95 }} % au moins,
          demandent la certification après avoir accepté la charte.</p>
      </div>
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      <div class="onglets" role="tablist" aria-label="Filtrer">
        @for (o of onglets; track o.code) {
          <button type="button" role="tab" [attr.aria-selected]="d.etat === o.code" (click)="charger(o.code)">
            {{ o.libelle }} <span class="chiffres">{{ d.compteurs[o.code] }}</span>
          </button>
        }
      </div>

      @if (!d.certifications.length) {
        <ua-etat-vide icone="bouclier-ok" [titre]="d.etat === 'demandee' ? 'Aucune demande à examiner' : 'Personne pour l’instant'"
          texte="La demande se fait depuis la page « Signaleur certifié » du citoyen, dès le niveau Gardien du quartier." />
      } @else {
        <ul class="demandes" [attr.aria-busy]="chargement()">
          @for (x of d.certifications; track x.id) {
            <li class="panneau demande" [attr.data-etat]="x.etat">
              <div class="qui">
                <ua-avatar [photo]="x.citoyen.photo" [initiales]="x.citoyen.initiales" [taille]="44" />
                <div>
                  <strong>{{ x.citoyen.username }}</strong>
                  <ua-niveau [niveau]="x.citoyen.niveau" />
                  <span class="texte-3 petit">inscrit le {{ x.citoyen.date_creation | dateLongue }}</span>
                </div>
              </div>

              <dl class="controles">
                <div><dt>Fiabilité</dt>
                  <dd [class.faible]="(x.citoyen.fiabilite.pourcentage ?? 0) < d.fiabilite_minimum">
                    {{ x.citoyen.fiabilite.pourcentage === null ? 'non mesurée' : x.citoyen.fiabilite.pourcentage + ' %' }}
                    <small>({{ x.citoyen.fiabilite.resolus }}/{{ x.citoyen.fiabilite.juges }})</small></dd></div>
                <div><dt>Rejetés</dt><dd class="chiffres">{{ x.citoyen.rejetes }}</dd></div>
                <div><dt>Points</dt><dd class="chiffres">{{ x.citoyen.points | number }}</dd></div>
                <div><dt>Contact vérifié</dt>
                  <dd>{{ x.citoyen.email_verifie ? 'email' : '' }}{{ x.citoyen.email_verifie && x.citoyen.telephone_verifie ? ' et ' : '' }}{{ x.citoyen.telephone_verifie ? 'téléphone' : '' }}
                    @if (!x.citoyen.email_verifie && !x.citoyen.telephone_verifie) { aucun }</dd></div>
              </dl>

              <div class="texte">
                @if (x.motivation) { <p class="motivation">« {{ x.motivation }} »</p> }
                <span class="texte-3 petit">Demande du {{ x.date_demande | dateLongue: true }}, charte acceptée.</span>
                @if (!x.citoyen.est_actif) { <span class="alerte petit"><ua-icone nom="alerte" [taille]="14" />Compte désactivé</span> }
                @if (x.statut === 'suspendue') { <span class="alerte petit"><ua-icone nom="alerte" [taille]="14" />Suspendue : fiabilité sous {{ d.fiabilite_minimum }} %</span> }
              </div>

              <div class="decision">
                @switch (x.etat) {
                  @case ('demandee') {
                    <button type="button" class="btn btn-contour btn-sm" (click)="ouvrir(x, 'refuser')" [disabled]="envoi()">Refuser</button>
                    <button type="button" class="btn btn-succes btn-sm" (click)="decider(x, 'certifier')" [disabled]="envoi()">
                      <ua-icone nom="bouclier-ok" [taille]="16" />Certifier
                    </button>
                  }
                  @case ('certifie') {
                    <span class="pastille">N° {{ x.numero }}</span>
                    <span class="texte-3 petit">depuis le {{ x.certifie_le | dateLongue }}</span>
                    <button type="button" class="btn btn-fantome btn-sm" (click)="ouvrir(x, 'retirer')" [disabled]="envoi()">Retirer</button>
                  }
                  @default {
                    <span class="pastille">{{ x.etat_libelle }}</span>
                    <span class="texte-3 petit">@if (x.decidee_par) { par {{ x.decidee_par }}, } le {{ x.date_decision | dateLongue }}</span>
                    @if (x.motif) { <span class="motif petit">Motif : {{ x.motif }}</span> }
                  }
                }
              </div>
            </li>
          }
        </ul>
      }

      <ua-dialogue [titre]="action() === 'retirer' ? 'Retirer la certification' : 'Refuser la demande'" [(ouvert)]="dialogue">
        @if (enCours(); as x) {
          <p>{{ action() === 'retirer'
            ? x.citoyen.username + ' perd les missions réservées, les points × 1,5 et son attestation.'
            : x.citoyen.username + ' pourra refaire une demande dans 30 jours.' }}</p>
          <label class="champ">
            <span class="etiquette">Motif, envoyé au citoyen</span>
            <textarea class="controle" rows="3" maxlength="500" [ngModel]="motif()" (ngModelChange)="motif.set($event)"
              placeholder="Ex. : plusieurs photos réutilisées d'un signalement à l'autre"></textarea>
          </label>
          <div class="actions-dialogue">
            <button type="button" class="btn btn-fantome" (click)="dialogue.set(false)">Revenir</button>
            <button type="button" class="btn btn-danger" [disabled]="envoi() || motif().trim().length < 5" (click)="confirmer(x)">
              {{ action() === 'retirer' ? 'Retirer' : 'Refuser' }}
            </button>
          </div>
        }
      </ua-dialogue>
    } @else {
      <div class="squelette" style="height: 140px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .onglets { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 1rem; }
    .onglets button { display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.45rem 0.85rem; border-radius: var(--r-rond);
      border: 1.5px solid var(--trait); background: var(--surface); font-weight: 650; font-size: var(--t-sm); }
    .onglets button[aria-selected='true'] { border-color: var(--encre); background: var(--encre); color: white; }
    .onglets span { font-size: var(--t-xs); opacity: 0.8; }
    .demandes { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.75rem; }
    .demandes[aria-busy='true'] { opacity: 0.6; }
    .demande { display: grid; grid-template-columns: minmax(12rem, 1.1fr) minmax(14rem, 1.2fr) minmax(12rem, 1.4fr) auto;
      gap: 0.8rem 1.25rem; align-items: start; padding: 1rem 1.1rem; }
    .qui { display: flex; gap: 0.65rem; align-items: center; min-width: 0; }
    .qui > div { display: flex; flex-direction: column; align-items: flex-start; gap: 0.2rem; min-width: 0; }
    .petit { font-size: var(--t-xs); }
    .controles { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.3rem 0.9rem; margin: 0; font-size: var(--t-xs); }
    .controles dt { color: var(--texte-3); font-weight: 650; }
    .controles dd { margin: 0; font-weight: 700; color: var(--encre); font-size: var(--t-sm); }
    .controles dd small { font-weight: 500; color: var(--texte-3); }
    .controles dd.faible { color: var(--laterite-texte); }
    .texte { display: flex; flex-direction: column; gap: 0.3rem; }
    .motivation { font-style: italic; color: var(--texte); }
    .alerte { display: inline-flex; align-items: center; gap: 0.3rem; color: var(--laterite-texte); font-weight: 700; }
    .decision { display: flex; flex-direction: column; align-items: flex-end; gap: 0.4rem; }
    .pastille { padding: 0.15rem 0.6rem; border-radius: var(--r-rond); font-size: var(--t-xs); font-weight: 700; background: var(--gris-pale); color: var(--gris-texte); }
    [data-etat='certifie'] .pastille { background: var(--mangrove); color: #fff; }
    .motif { color: var(--laterite-texte); max-width: 16rem; text-align: right; }
    .actions-dialogue { display: flex; justify-content: flex-end; gap: 0.6rem; flex-wrap: wrap; margin-top: 0.4rem; }
    @media (max-width: 1100px) {
      .demande { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .decision { grid-column: 1 / -1; flex-direction: row; flex-wrap: wrap; justify-content: flex-end; align-items: center; }
    }
    @media (max-width: 560px) { .demande { grid-template-columns: 1fr; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageCertifications {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly onglets = ONGLETS;

  protected readonly d = signal<ListeCertifications | null>(null);
  protected readonly erreur = signal('');
  protected readonly chargement = signal(false);
  protected readonly envoi = signal(false);
  protected readonly dialogue = signal(false);
  protected readonly enCours = signal<CertificationGestion | null>(null);
  protected readonly action = signal<'refuser' | 'retirer'>('refuser');
  protected readonly motif = signal('');

  constructor() {
    this.charger();
  }

  protected async charger(etat: FiltreCertifications = this.d()?.etat ?? 'demandee') {
    this.chargement.set(true);
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.certifications(etat)));
    } catch {
      this.erreur.set("Les demandes de certification n'ont pas pu être chargées.");
    } finally {
      this.chargement.set(false);
    }
  }

  protected ouvrir(x: CertificationGestion, action: 'refuser' | 'retirer') {
    this.enCours.set(x);
    this.action.set(action);
    this.motif.set('');
    this.dialogue.set(true);
  }

  protected async decider(x: CertificationGestion, decision: 'certifier' | 'refuser' | 'retirer', motif = '') {
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.deciderCertification(x.id, decision, motif, this.d()!.etat));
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

  protected async confirmer(x: CertificationGestion) {
    if (await this.decider(x, this.action(), this.motif().trim())) this.dialogue.set(false);
  }
}
