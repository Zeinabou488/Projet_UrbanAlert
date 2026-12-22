// ==========================================
// DÉPÔT D'UNE VIDÉO (lot 4 bis)
// Une seule vidéo, filmée au téléphone : 30 secondes conseillées,
// 60 au plus, 45 Mo au plus. Durée et poids sont vérifiés ici pour
// éviter un envoi inutile ; le serveur revérifie tout et efface la
// position GPS enregistrée par le téléphone.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, inject, input, model, signal } from '@angular/core';

import { Icone } from './icone';

const EXTENSIONS = /\.(mp4|m4v|mov|3gp)$/i;

/** Durée d'une vidéo lue par le navigateur (null s'il ne sait pas la lire : le serveur tranchera). */
function lireDuree(url: string): Promise<number | null> {
  return new Promise((ok) => {
    const lecteur = document.createElement('video');
    const fin = (duree: number | null) => {
      lecteur.removeAttribute('src');
      lecteur.load();
      ok(duree);
    };
    lecteur.preload = 'metadata';
    lecteur.muted = true;
    lecteur.onloadedmetadata = () => fin(Number.isFinite(lecteur.duration) ? lecteur.duration : null);
    lecteur.onerror = () => fin(null);
    setTimeout(() => fin(null), 8000);
    lecteur.src = url;
  });
}

@Component({
  selector: 'ua-depot-video',
  imports: [Icone],
  template: `
    @if (url(); as u) {
      <figure class="apercu" animate.enter="entree-pop">
        <video [src]="u" controls muted playsinline preload="metadata"></video>
        <figcaption>
          <span><ua-icone nom="video" [taille]="16" />{{ resume() }}</span>
          <button type="button" class="btn btn-fantome btn-sm" (click)="retirer()"><ua-icone nom="croix" [taille]="15" />Retirer</button>
        </figcaption>
      </figure>
    } @else {
      <label class="ajouter" [class.survol]="survol()" (dragover)="$event.preventDefault(); survol.set(true)" (dragleave)="survol.set(false)" (drop)="deposer($event)">
        <input type="file" accept="video/mp4,video/quicktime,video/3gpp,.mp4,.mov,.3gp" (change)="choisir($event)" class="lecteur-seul" />
        @if (lecture()) { <span class="rouage"></span> } @else { <ua-icone nom="video" [taille]="26" [epaisseur]="1.8" /> }
        <span class="texte">Ajouter une vidéo</span>
        <span class="detail">MP4 ou MOV · 30 secondes conseillées, {{ dureeMax() }} au plus · {{ tailleMaxMo() }} Mo au plus</span>
      </label>
    }
    @if (erreur()) { <p class="erreur-champ" role="alert">{{ erreur() }}</p> }
  `,
  styles: `
    :host { display: block; }
    .ajouter { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.3rem; min-height: 132px; padding: 1rem;
      border: 2px dashed var(--trait-fort); border-radius: var(--r-l); background: var(--surface-2); color: var(--texte-2); text-align: center; cursor: pointer;
      transition: background-color var(--d-court) var(--ease), border-color var(--d-court) var(--ease), color var(--d-court) var(--ease); }
    .ajouter:hover, .ajouter:focus-within, .ajouter.survol { border-color: var(--encre); background: var(--signal-pale); color: var(--encre); }
    .ajouter:focus-within { outline: 3px solid var(--lagune); outline-offset: 2px; }
    .texte { font-weight: 700; font-size: var(--t-sm); }
    .detail { font-size: var(--t-xs); color: var(--texte-3); }
    .apercu { margin: 0; border-radius: var(--r-l); overflow: hidden; background: var(--encre); }
    .apercu video { display: block; width: 100%; max-height: 320px; background: #000; }
    figcaption { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.5rem 0.5rem 0.5rem 0.85rem;
      background: var(--surface-2); font-size: var(--t-sm); color: var(--texte-2); }
    figcaption span { display: inline-flex; align-items: center; gap: 0.4rem; }
    .erreur-champ { margin-top: 0.6rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DepotVideo {
  readonly dureeMax = input(60);
  readonly tailleMaxMo = input(45);
  readonly fichier = model<File | null>(null);

  protected readonly url = signal<string | null>(null);
  protected readonly resume = signal('');
  protected readonly survol = signal(false);
  protected readonly lecture = signal(false);
  protected readonly erreur = signal('');

  constructor() {
    inject(DestroyRef).onDestroy(() => this.liberer());
  }

  protected choisir(e: Event) {
    const champ = e.target as HTMLInputElement;
    const f = champ.files?.[0];
    champ.value = '';
    if (f) void this.ajouter(f);
  }

  protected deposer(e: DragEvent) {
    e.preventDefault();
    this.survol.set(false);
    const f = e.dataTransfer?.files?.[0];
    if (f) void this.ajouter(f);
  }

  protected retirer() {
    this.liberer();
    this.fichier.set(null);
    this.erreur.set('');
  }

  private liberer() {
    const u = this.url();
    if (u) URL.revokeObjectURL(u);
    this.url.set(null);
  }

  private async ajouter(f: File) {
    this.erreur.set('');
    if (!f.type.startsWith('video/') && !EXTENSIONS.test(f.name)) {
      this.erreur.set('Choisissez une vidéo filmée par le téléphone (MP4 ou MOV).');
      return;
    }
    const mo = f.size / (1024 * 1024);
    if (mo > this.tailleMaxMo()) {
      this.erreur.set(`Vidéo trop lourde (${Math.round(mo)} Mo) : ${this.tailleMaxMo()} Mo au plus. Filmez moins longtemps ou en qualité normale.`);
      return;
    }
    const url = URL.createObjectURL(f);
    this.lecture.set(true);
    const duree = await lireDuree(url);
    this.lecture.set(false);
    if (duree !== null && duree > this.dureeMax() + 1) {
      URL.revokeObjectURL(url);
      this.erreur.set(`Vidéo trop longue (${Math.round(duree)} secondes) : ${this.dureeMax()} secondes au plus. Gardez le moment où l'on voit le véhicule.`);
      return;
    }
    this.liberer();
    this.url.set(url);
    const poids = mo < 1 ? `${Math.max(1, Math.round(f.size / 1024))} Ko` : `${mo.toLocaleString('fr-FR', { maximumFractionDigits: 1 })} Mo`;
    this.resume.set([duree !== null ? `${Math.round(duree)} s` : '', poids].filter(Boolean).join(' · '));
    this.fichier.set(f);
  }
}
