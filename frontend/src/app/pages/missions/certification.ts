// ==========================================
// SIGNALEUR CERTIFIÉ (citoyen, lot 5)
// Conditions (Gardien du quartier, fiabilité d'au moins 95 %), charte à
// accepter, demande examinée par l'administration générale. Une fois
// certifié : missions réservées, points × 1,5 (sans cumul avec un quartier
// peu couvert) et attestation d'engagement citoyen en PDF. Sous 95 % de
// fiabilité, la certification est suspendue jusqu'à remonter.
// Règles : UrbanAlert/missions/services.py.
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Certification, ErreurApi } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { DateLonguePipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-certification',
  imports: [FormsModule, RouterLink, MessageErreur, Icone, DateLonguePipe],
  template: `
    <header class="entete-page bandeau-nuit">
      <div class="conteneur-etroit tete">
        <h1>Signaleur certifié</h1>
        <p class="texte-2">Les habitants les plus fiables peuvent être certifiés par la ville. Leur engagement est reconnu
          et les services leur confient des missions réservées.</p>
      </div>
    </header>
    <div class="conteneur-etroit page">

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger()" />
      } @else if (d(); as d) {
        @switch (d.statut) {
          @case ('certifie') {
            <section class="panneau statut certifie">
              <span class="sceau" aria-hidden="true"><ua-icone nom="bouclier-ok" [taille]="30" [epaisseur]="2.2" /></span>
              <div>
                <h2>Vous êtes signaleur certifié</h2>
                <p>Attestation n° <strong class="chiffres">{{ d.demande?.numero }}</strong>, depuis le {{ d.demande?.certifie_le | dateLongue }}.</p>
                <a class="btn btn-encre btn-sm" [href]="urlAttestation" download>
                  <ua-icone nom="dossier" [taille]="16" />Télécharger mon attestation (PDF)
                </a>
              </div>
            </section>
          }
          @case ('suspendue') {
            <section class="panneau statut suspendue">
              <span class="sceau" aria-hidden="true"><ua-icone nom="alerte" [taille]="28" /></span>
              <div>
                <h2>Certification suspendue</h2>
                <p>Votre fiabilité est de {{ d.fiabilite }} %, sous les {{ d.fiabilite_minimum }} % demandés. Les missions réservées,
                  les points × 1,5 et l'attestation reviennent dès qu'elle remonte : rien à redemander.</p>
              </div>
            </section>
          }
          @case ('demandee') {
            <section class="panneau statut attente">
              <span class="sceau" aria-hidden="true"><ua-icone nom="sablier" [taille]="28" /></span>
              <div>
                <h2>Demande en cours d'examen</h2>
                <p>Envoyée le {{ d.demande?.date | dateLongue }}. L'administration de la ville vous répondra par une notification.</p>
              </div>
            </section>
          }
          @case ('refusee') {
            <section class="panneau statut refus">
              <span class="sceau" aria-hidden="true"><ua-icone nom="cercle-croix" [taille]="28" /></span>
              <div>
                <h2>Demande refusée</h2>
                <p>Le {{ d.demande?.date_decision | dateLongue }}. Motif : {{ d.demande?.motif }}</p>
              </div>
            </section>
          }
          @case ('retiree') {
            <section class="panneau statut refus">
              <span class="sceau" aria-hidden="true"><ua-icone nom="interdit" [taille]="28" /></span>
              <div>
                <h2>Certification retirée</h2>
                <p>Le {{ d.demande?.date_decision | dateLongue }}. Motif : {{ d.demande?.motif }}</p>
              </div>
            </section>
          }
        }

        <section class="panneau panneau-pad">
          <h2>Ce que la certification apporte</h2>
          <ul class="avantages">
            <li><ua-icone nom="cible" [taille]="20" /><span><strong>Les missions réservées</strong> : certains services confient
              une zone sensible aux seuls signaleurs certifiés. <a routerLink="/missions">Voir les missions</a></span></li>
            <li><ua-icone nom="medaille" [taille]="20" /><span><strong>Points × 1,5</strong> sur chaque problème résolu,
              sans se cumuler avec le bonus « quartier peu couvert ».</span></li>
            <li><ua-icone nom="document" [taille]="20" /><span><strong>Une attestation d'engagement citoyen</strong> en PDF,
              numérotée, à joindre à un CV ou à un dossier.</span></li>
          </ul>
        </section>

        <section class="panneau panneau-pad" aria-labelledby="titre-attribution">
          <h2 id="titre-attribution">Comment les points sont attribués</h2>
          <ol class="etapes-points">
            <li><strong>Vous signalez un problème.</strong> Quand le service le résout, vous recevez des points selon sa
              priorité, et davantage si le service le classe « urgence ».</li>
            <li><strong>Les points restent en attente</strong> 7 jours au plus, le temps que les habitants confirment la
              réparation. Ils deviennent alors disponibles.</li>
            <li><strong>Des bonus s'ajoutent</strong> : quartier peu signalé, signalement jugé exemplaire, parmi les premiers
              à confirmer un problème, réparation vérifiée avec une photo, mission, nouveau niveau, et × 1,5 une fois certifié.</li>
            <li><strong>Les points disponibles se changent</strong> en crédit, en mobile money ou en don pour votre quartier,
              depuis <a routerLink="/portefeuille">votre portefeuille</a>. Aucun point n'est jamais retiré.</li>
          </ol>
          <a routerLink="/profil" fragment="bareme" class="btn btn-contour btn-sm"><ua-icone nom="aide" [taille]="16" />Voir le barème complet</a>
        </section>

        @if (d.statut !== 'certifie' && d.statut !== 'demandee') {
          <section class="panneau panneau-pad">
            <h2>Conditions</h2>
            <ul class="conditions">
              @for (c of d.conditions; track c.code) {
                <li [class.manque]="!c.rempli"><ua-icone [nom]="c.rempli ? 'cercle-coche' : 'cercle-croix'" [taille]="18" />{{ c.libelle }}</li>
              }
            </ul>
          </section>
        }

        <section class="panneau panneau-pad">
          <h2>La charte du signaleur certifié</h2>
          <ol class="charte">
            @for (e of d.charte; track $index) { <li>{{ e }}</li> }
          </ol>

          @if (d.peut_demander) {
            <form class="demande" (ngSubmit)="demander()">
              <label class="champ">
                <span class="etiquette">Pourquoi voulez-vous être certifié ? <span class="texte-3">(facultatif)</span></span>
                <textarea class="controle" name="motivation" rows="3" [maxlength]="d.motivation_max" [(ngModel)]="motivation"
                  placeholder="Ex. : je signale chaque semaine les problèmes de mon quartier"></textarea>
              </label>
              <label class="case">
                <input type="checkbox" name="charte" [(ngModel)]="charte" />
                <span>J'ai lu la charte et je m'engage à la respecter.</span>
              </label>
              <button type="submit" class="btn btn-signal" [disabled]="envoi() || !charte">
                <ua-icone nom="envoyer" [taille]="18" />Demander ma certification
              </button>
            </form>
          }
        </section>
      } @else {
        <div class="squelette" style="height: 260px; border-radius: var(--r-l)"></div>
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 2.5rem; display: grid; gap: 1.1rem; }
    .tete p { margin-top: 0.35rem; }
    h2 { font-size: var(--t-lg); margin-bottom: 0.7rem; }
    .statut { display: flex; gap: 1rem; align-items: flex-start; padding: 1.1rem 1.25rem; }
    .statut h2 { margin-bottom: 0.3rem; }
    .statut p { color: inherit; margin-bottom: 0.7rem; }
    .statut p:last-child { margin-bottom: 0; }
    .sceau { flex-shrink: 0; display: grid; place-items: center; width: 56px; height: 56px; border-radius: 50%; }
    .certifie { background: var(--mangrove-pale); color: var(--mangrove-texte); border-color: color-mix(in srgb, var(--mangrove) 40%, var(--trait)); }
    .certifie .sceau { background: var(--mangrove); color: #fff; box-shadow: 0 0 0 4px var(--surface), 0 0 0 6px var(--mangrove); }
    .suspendue, .attente { background: var(--signal-pale); color: var(--ambre-texte); }
    .suspendue .sceau, .attente .sceau { background: var(--signal); color: var(--encre); }
    .refus { background: var(--laterite-pale); color: var(--laterite-texte); }
    .refus .sceau { background: var(--surface); color: var(--laterite-texte); }
    .avantages, .conditions { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.7rem; }
    .etapes-points { margin: 0 0 1rem; padding-left: 1.3rem; display: grid; gap: 0.6rem; color: var(--texte-2); }
    .etapes-points li::marker { color: var(--encre); font-weight: 800; }
    .etapes-points strong { color: var(--encre); }
    .avantages li, .conditions li { display: flex; gap: 0.65rem; align-items: flex-start; }
    .avantages ua-icone { flex-shrink: 0; color: var(--mangrove-texte); margin-top: 0.1rem; }
    .avantages strong { color: var(--encre); }
    .conditions li { color: var(--mangrove-texte); font-weight: 600; }
    .conditions li.manque { color: var(--laterite-texte); }
    .conditions ua-icone { flex-shrink: 0; margin-top: 0.1rem; }
    .charte { margin: 0; padding-left: 1.4rem; display: grid; gap: 0.5rem; line-height: 1.5; }
    .charte li::marker { font-weight: 800; color: var(--encre); }
    .demande { display: grid; gap: 0.9rem; margin-top: 1.25rem; padding-top: 1.1rem; border-top: 1px solid var(--trait); }
    .case { display: flex; gap: 0.6rem; align-items: flex-start; font-weight: 650; cursor: pointer; }
    .case input { width: 20px; height: 20px; margin-top: 0.1rem; accent-color: var(--encre); }
    .demande .btn { justify-self: start; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageCertification {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  private readonly session = inject(Session);
  protected readonly urlAttestation = this.api.urlAttestation();

  protected readonly d = signal<Certification | null>(null);
  protected readonly erreur = signal('');
  protected readonly envoi = signal(false);
  protected charte = false;
  protected motivation = '';

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.certification()));
    } catch {
      this.erreur.set("L'état de votre certification n'a pas pu être chargé.");
    }
  }

  protected async demander() {
    this.envoi.set(true);
    try {
      const d = await firstValueFrom(this.api.demanderCertification(this.charte, this.motivation.trim()));
      this.d.set(d);
      if (d.message) this.notifications.succes(d.message);
      this.session.rafraichir();
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
