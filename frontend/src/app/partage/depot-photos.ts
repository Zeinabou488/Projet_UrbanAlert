// ==========================================
// DÉPÔT DE PHOTOS
// Glisser-déposer ou choix de fichiers, aperçu, retrait.
// Les photos sont réduites dans le navigateur (1600 px, JPEG) avant
// l'envoi : moins de données mobiles consommées. Le serveur revérifie
// et nettoie tout de toute façon.
// Lot 6 bis : sur un téléphone ou une tablette, « Prendre une photo »
// ouvre directement l'appareil photo (caméra arrière).
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, inject, input, model, signal } from '@angular/core';

import { Icone } from './icone';

const TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const DIMENSION_MAX = 1600;
const TAILLE_MAX = 5 * 1024 * 1024;

interface Apercu {
  fichier: File;
  url: string;
}

async function reduire(fichier: File): Promise<File> {
  try {
    const image = await createImageBitmap(fichier, { imageOrientation: 'from-image' });
    const echelle = Math.min(1, DIMENSION_MAX / Math.max(image.width, image.height));
    if (echelle === 1 && fichier.size < 900 * 1024) {
      image.close();
      return fichier;
    }
    const toile = document.createElement('canvas');
    toile.width = Math.round(image.width * echelle);
    toile.height = Math.round(image.height * echelle);
    toile.getContext('2d')!.drawImage(image, 0, 0, toile.width, toile.height);
    image.close();
    const blob = await new Promise<Blob | null>((ok) => toile.toBlob(ok, 'image/jpeg', 0.82));
    if (!blob || blob.size >= fichier.size) return fichier;
    return new File([blob], fichier.name.replace(/\.\w+$/, '') + '.jpg', { type: 'image/jpeg' });
  } catch {
    return fichier;
  }
}

@Component({
  selector: 'ua-depot-photos',
  imports: [Icone],
  template: `
    <div class="depot" [class.survol]="survol()" (dragover)="$event.preventDefault(); survol.set(true)" (dragleave)="survol.set(false)" (drop)="deposer($event)">
      <div class="grille">
        @for (a of apercus(); track a.url; let i = $index) {
          <figure class="vignette" animate.enter="entree-pop">
            <img [src]="a.url" [alt]="'Photo ' + (i + 1)" />
            <button type="button" class="retirer" (click)="retirer(i)" [attr.aria-label]="'Retirer la photo ' + (i + 1)">
              <ua-icone nom="croix" [taille]="16" />
            </button>
          </figure>
        }
        @if (apercus().length < max() && tactile) {
          <label class="ajouter appareil">
            <input type="file" accept="image/*" capture="environment" (change)="choisir($event)" class="lecteur-seul" />
            <ua-icone nom="photo" [taille]="26" [epaisseur]="1.8" />
            <span class="texte">Prendre une photo</span>
            <span class="detail">avec l'appareil</span>
          </label>
        }
        @if (apercus().length < max()) {
          <label class="ajouter">
            <input type="file" accept="image/jpeg,image/png,image/webp" multiple (change)="choisir($event)" class="lecteur-seul" />
            @if (traitement()) {
              <span class="rouage"></span>
            } @else {
              <ua-icone [nom]="tactile ? 'image' : 'photo'" [taille]="26" [epaisseur]="1.8" />
            }
            <span class="texte">{{ tactile ? 'Choisir dans la galerie' : apercus().length ? 'Ajouter une photo' : 'Ajouter des photos' }}</span>
            <span class="detail">JPG, PNG ou WebP · {{ max() - apercus().length }} restante{{ max() - apercus().length > 1 ? 's' : '' }}</span>
          </label>
        }
      </div>
      @if (erreur()) { <p class="erreur-champ" role="alert">{{ erreur() }}</p> }
    </div>
  `,
  styles: `
    .depot { border: 2px dashed var(--trait-fort); border-radius: var(--r-l); padding: 0.75rem; transition: border-color var(--d-court) var(--ease), background-color var(--d-court) var(--ease); }
    .depot.survol { border-color: var(--encre); background: var(--signal-pale); }
    .grille { display: grid; grid-template-columns: repeat(auto-fill, minmax(130px, 1fr)); gap: 0.75rem; }
    .vignette { position: relative; margin: 0; aspect-ratio: 1; border-radius: var(--r-m); overflow: hidden; background: var(--surface-2); }
    .vignette img { width: 100%; height: 100%; object-fit: cover; }
    .retirer { position: absolute; top: 6px; right: 6px; display: grid; place-items: center; width: 30px; height: 30px; border: 0; border-radius: 50%;
      background: rgb(15 42 61 / 0.78); color: #fff; }
    .retirer:hover { background: var(--laterite); }
    .ajouter { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.3rem; aspect-ratio: 1; padding: 0.5rem;
      border-radius: var(--r-m); background: var(--surface-2); color: var(--texte-2); text-align: center; cursor: pointer;
      transition: background-color var(--d-court) var(--ease), color var(--d-court) var(--ease); }
    .ajouter:hover, .ajouter:focus-within { background: var(--signal-pale); color: var(--encre); }
    .ajouter:focus-within { outline: 3px solid var(--lagune); outline-offset: 2px; }
    .appareil { background: var(--encre); color: #fff; }
    .appareil .detail { color: rgb(255 255 255 / 0.75); }
    .appareil:hover, .appareil:focus-within { background: var(--encre-2, #1b3a52); color: #fff; }
    .texte { font-weight: 700; font-size: var(--t-sm); }
    .detail { font-size: var(--t-xs); color: var(--texte-3); }
    .erreur-champ { margin-top: 0.6rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DepotPhotos {
  readonly max = input(4);
  readonly fichiers = model<File[]>([]);

  protected readonly apercus = signal<Apercu[]>([]);
  protected readonly survol = signal(false);
  protected readonly traitement = signal(false);
  protected readonly erreur = signal('');
  /** Écran tactile (téléphone, tablette) : on propose l'appareil photo */
  protected readonly tactile = typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;

  constructor() {
    inject(DestroyRef).onDestroy(() => this.apercus().forEach((a) => URL.revokeObjectURL(a.url)));
  }

  protected choisir(e: Event) {
    const champ = e.target as HTMLInputElement;
    this.ajouter(Array.from(champ.files ?? []));
    champ.value = '';
  }

  protected deposer(e: DragEvent) {
    e.preventDefault();
    this.survol.set(false);
    this.ajouter(Array.from(e.dataTransfer?.files ?? []));
  }

  protected retirer(i: number) {
    const a = this.apercus()[i];
    URL.revokeObjectURL(a.url);
    this.apercus.update((l) => l.filter((_, j) => j !== i));
    this.fichiers.set(this.apercus().map((x) => x.fichier));
  }

  private async ajouter(nouveaux: File[]) {
    this.erreur.set('');
    const place = this.max() - this.apercus().length;
    const refuses = nouveaux.filter((f) => !TYPES.includes(f.type));
    const acceptes = nouveaux.filter((f) => TYPES.includes(f.type)).slice(0, place);
    if (refuses.length) this.erreur.set('Formats acceptés : JPG, PNG ou WebP.');
    else if (nouveaux.length > place) this.erreur.set(`${this.max()} photos au maximum.`);

    this.traitement.set(true);
    for (const f of acceptes) {
      const fichier = await reduire(f);
      if (fichier.size > TAILLE_MAX) {
        this.erreur.set(`« ${f.name} » dépasse 5 Mo.`);
        continue;
      }
      this.apercus.update((l) => [...l, { fichier, url: URL.createObjectURL(fichier) }]);
    }
    this.traitement.set(false);
    this.fichiers.set(this.apercus().map((x) => x.fichier));
  }
}
