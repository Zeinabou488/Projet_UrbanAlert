// ==========================================
// DÉGÂTS CAUSÉS PAR UN TIERS (lot 4 bis) : blocs d'affichage
// - <ua-cause> : véhicule en cause et suite donnée (« casseur-payeur ») ;
//   plaque, date et récit seulement pour l'auteur et le service ;
// - <ua-video-signalement> : lecteur de la vidéo ;
// - <ua-reponses-service> : réponses officielles du service.
// Utilisés par la fiche publique et par la fiche de gestion.
// ==========================================

import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

import { CauseDegat, ReponseService, VideoSignalement } from '../core/modeles';
import { Icone } from './icone';
import { DateLonguePipe } from './outils';

@Component({
  selector: 'ua-cause',
  imports: [Icone, DateLonguePipe],
  template: `
    @let c = cause();
    <div class="vehicule">
      <span class="pastille"><ua-icone nom="camion" [taille]="22" /></span>
      <div>
        <span class="texte-3 petit">{{ conduite() ? 'Véhicule signalé' : 'Dégât causé par' }}</span>
        <strong>{{ c.vehicule_libelle }}</strong>
      </div>
    </div>
    <ol class="etapes" aria-label="Suite donnée">
      <li [class.fait]="c.responsable_identifie"><ua-icone [nom]="c.responsable_identifie ? 'cercle-coche' : 'sablier'" [taille]="17" />
        {{ c.responsable_identifie ? 'Responsable identifié' : 'Responsable recherché par le service' }}</li>
      @if (c.vehicule_immobilise) {
        <li class="fait"><ua-icone nom="cercle-coche" [taille]="17" />Véhicule immobilisé</li>
      }
      @if (!conduite()) {
        <li [class.fait]="c.reparation_payee" [class.attente]="!c.reparation_payee"><ua-icone [nom]="c.reparation_payee ? 'cercle-coche' : 'sablier'" [taille]="17" />
          {{ c.reparation_payee ? 'Réparation payée par le responsable' : 'Réparation aux frais du responsable : pas encore' }}</li>
      }
    </ol>
    @if (c.prive; as p) {
      <div class="prive">
        <p class="prive-titre"><ua-icone nom="cadenas" [taille]="15" />Visible de {{ gestion() ? "l'auteur et du service" : 'vous et du service' }} seulement</p>
        <dl>
          <dt>Plaque</dt><dd class="plaque">{{ p.plaque || 'Non relevée' }}</dd>
          <dt>Date des faits</dt><dd>{{ p.date_faits ? (p.date_faits | dateLongue: true) : 'Non indiquée' }}</dd>
          @if (p.recit) { <dt>Récit</dt><dd class="recit">{{ p.recit }}</dd> }
        </dl>
      </div>
    }
  `,
  styles: `
    :host { display: flex; flex-direction: column; gap: 0.9rem; }
    .vehicule { display: flex; align-items: center; gap: 0.75rem; }
    .vehicule div { display: flex; flex-direction: column; }
    .pastille { display: grid; place-items: center; width: 44px; height: 44px; border-radius: var(--r-m); background: var(--signal-pale); color: var(--encre); flex-shrink: 0; }
    .etapes { display: flex; flex-wrap: wrap; gap: 0.5rem; margin: 0; padding: 0; list-style: none; }
    .etapes li { display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.3rem 0.7rem 0.25rem; border-radius: var(--r-rond);
      background: var(--surface-2); color: var(--texte-2); font-size: var(--t-sm); font-weight: 600; }
    .etapes li.fait { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .prive { padding: 0.85rem 1rem; border: 1px dashed var(--trait-fort); border-radius: var(--r-m); background: var(--surface); }
    .prive-titre { display: flex; align-items: center; gap: 0.35rem; margin-bottom: 0.5rem; font-size: var(--t-xs); font-weight: 700; color: var(--texte-3); }
    dl { display: grid; grid-template-columns: max-content 1fr; gap: 0.35rem 1rem; margin: 0; font-size: var(--t-sm); }
    dt { color: var(--texte-3); }
    dd { margin: 0; }
    .plaque { font-weight: 700; letter-spacing: 0.05em; }
    .recit { white-space: pre-line; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BlocCause {
  readonly cause = input.required<CauseDegat>();
  /** Conduite dangereuse : pas de réparation à payer */
  readonly conduite = input(false);
  readonly gestion = input(false);
}

@Component({
  selector: 'ua-video-signalement',
  imports: [Icone],
  template: `
    @let v = video();
    <video [src]="v.url" controls playsinline preload="metadata" [attr.aria-label]="'Vidéo du signalement, ' + duree() + ' secondes'"></video>
    @if (!v.publique) {
      <p class="statut"><ua-icone nom="cadenas" [taille]="15" />
        {{ gestion() ? 'Visible du service et de l’auteur seulement : à valider pour la publier.' : 'Visible de vous et du service seulement. Elle sera publiée quand un agent l’aura validée.' }}</p>
    }
  `,
  styles: `
    :host { display: block; }
    video { display: block; width: 100%; max-height: 460px; border-radius: var(--r-l); background: #000; }
    .statut { display: flex; align-items: center; gap: 0.4rem; margin-top: 0.5rem; font-size: var(--t-sm); color: var(--texte-3); }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class VideoDuSignalement {
  readonly video = input.required<VideoSignalement>();
  readonly gestion = input(false);
  protected duree() { return Math.round(this.video().duree); }
}

@Component({
  selector: 'ua-reponses-service',
  imports: [Icone, DateLonguePipe],
  template: `
    <ol class="reponses">
      @for (r of reponses(); track r.id) {
        <li [class.masquee]="r.masquee" animate.enter="entree-glisse">
          <div class="tete">
            <span class="sceau"><ua-icone nom="institution" [taille]="16" /></span>
            <strong>{{ r.service }}</strong>
            <span class="officiel">Réponse officielle</span>
            <time [attr.datetime]="r.date">{{ r.date | dateLongue: true }}</time>
          </div>
          <p class="texte">{{ r.texte }}</p>
          @if (r.auteur) { <p class="par">Publiée par {{ r.auteur }}</p> }
          @if (r.masquee) {
            <p class="motif"><ua-icone nom="oeil-barre" [taille]="15" />Masquée par l’administration : {{ r.motif_masquage }}</p>
          }
          @if (peutMasquer()) {
            <button type="button" class="btn btn-fantome btn-sm" (click)="masquer.emit(r)">
              <ua-icone [nom]="r.masquee ? 'oeil' : 'oeil-barre'" [taille]="15" />{{ r.masquee ? 'Rétablir' : 'Masquer' }}
            </button>
          }
        </li>
      }
    </ol>
  `,
  styles: `
    .reponses { display: flex; flex-direction: column; gap: 0.85rem; margin: 0; padding: 0; list-style: none; }
    li { padding: 0.95rem 1.1rem; border-left: 4px solid var(--encre); border-radius: 0 var(--r-m) var(--r-m) 0; background: var(--surface-2); }
    li.masquee { opacity: 0.7; border-left-color: var(--trait-fort); }
    .tete { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem 0.6rem; margin-bottom: 0.45rem; }
    .sceau { display: grid; place-items: center; width: 28px; height: 28px; border-radius: 50%; background: var(--encre); color: #fff; }
    .officiel { padding: 0.1rem 0.5rem; border-radius: var(--r-rond); background: var(--signal-pale); color: var(--encre); font-size: var(--t-xs); font-weight: 700; }
    time { margin-left: auto; font-size: var(--t-xs); color: var(--texte-3); }
    .texte { white-space: pre-line; line-height: 1.55; max-width: 68ch; }
    .par { margin-top: 0.35rem; font-size: var(--t-xs); color: var(--texte-3); }
    .motif { display: flex; align-items: center; gap: 0.35rem; margin-top: 0.5rem; font-size: var(--t-sm); font-weight: 600; color: var(--laterite-texte); }
    button { margin-top: 0.5rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ReponsesDuService {
  readonly reponses = input.required<ReponseService[]>();
  readonly peutMasquer = input(false);
  readonly masquer = output<ReponseService>();
}
