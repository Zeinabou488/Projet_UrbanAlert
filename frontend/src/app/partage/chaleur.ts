// ==========================================
// COUCHE « CARTE DE CHALEUR » POUR LEAFLET (lot 8)
// Sans bibliothèque de plus : chaque signalement dépose une tache floue
// (dégradé radial) sur un canevas en niveaux de gris, puis l'intensité
// est recolorée avec une rampe séquentielle (clair → foncé : peu → beaucoup).
// Rayon adapté au zoom ; redessinée après chaque déplacement.
// ==========================================

import * as L from 'leaflet';

/** [latitude, longitude, poids] */
export type PointChaleur = [number, number, number];

/** Rampe séquentielle d'une seule famille chaude, du jaune pâle au brun : lisible sur le plan comme sur le satellite. */
export const RAMPE_CHALEUR: [number, string][] = [
  [0.0, 'rgba(255, 237, 160, 0)'],
  [0.2, '#ffeda0'],
  [0.4, '#fec44f'],
  [0.6, '#fe9929'],
  [0.8, '#d95f0e'],
  [1.0, '#8c2d04'],
];

function palette(): Uint8ClampedArray {
  const canevas = document.createElement('canvas');
  canevas.width = 256;
  canevas.height = 1;
  const ctx = canevas.getContext('2d')!;
  const degrade = ctx.createLinearGradient(0, 0, 256, 0);
  for (const [arret, couleur] of RAMPE_CHALEUR) degrade.addColorStop(arret, couleur);
  ctx.fillStyle = degrade;
  ctx.fillRect(0, 0, 256, 1);
  return ctx.getImageData(0, 0, 256, 1).data;
}

export class CoucheChaleur extends L.Layer {
  private canevas?: HTMLCanvasElement;
  private couleurs?: Uint8ClampedArray;
  private points: PointChaleur[] = [];

  constructor(points: PointChaleur[] = []) {
    super();
    this.points = points;
  }

  definir(points: PointChaleur[]) {
    this.points = points;
    this.redessiner();
  }

  override onAdd(carte: L.Map): this {
    this.canevas = L.DomUtil.create('canvas', 'couche-chaleur leaflet-zoom-hide') as HTMLCanvasElement;
    this.canevas.style.pointerEvents = 'none';
    this.canevas.setAttribute('aria-hidden', 'true');
    carte.getPanes().overlayPane.appendChild(this.canevas);
    carte.on('moveend zoomend resize', this.redessiner, this);
    this.redessiner();
    return this;
  }

  override onRemove(carte: L.Map): this {
    carte.off('moveend zoomend resize', this.redessiner, this);
    this.canevas?.remove();
    this.canevas = undefined;
    return this;
  }

  private redessiner() {
    const carte = this._map;
    const canevas = this.canevas;
    if (!carte || !canevas) return;
    const taille = carte.getSize();
    canevas.width = taille.x;
    canevas.height = taille.y;
    // Taille CSS explicite : la règle globale « max-width: 100% » des médias
    // écraserait sinon le canevas à 0 px dans le calque Leaflet (sans taille)
    canevas.style.width = `${taille.x}px`;
    canevas.style.height = `${taille.y}px`;
    canevas.style.maxWidth = 'none';
    L.DomUtil.setPosition(canevas, carte.containerPointToLayerPoint([0, 0]));
    const ctx = canevas.getContext('2d', { willReadFrequently: true });
    if (!ctx || !taille.x || !taille.y) return;
    ctx.clearRect(0, 0, taille.x, taille.y);
    if (!this.points.length) return;

    // Rayon qui grandit avec le zoom (quartier à la ville entière)
    const zoom = carte.getZoom();
    const rayon = Math.max(10, Math.min(46, 6 + (zoom - 10) * 6));
    const limites = carte.getBounds().pad(0.2);

    for (const [lat, lng, poids] of this.points) {
      if (!limites.contains([lat, lng])) continue;
      const p = carte.latLngToContainerPoint([lat, lng]);
      const degrade = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, rayon);
      // Faible par point : l'intensité vient de l'accumulation
      const alpha = Math.min(0.3, 0.07 * poids);
      degrade.addColorStop(0, `rgba(0,0,0,${alpha})`);
      degrade.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = degrade;
      ctx.fillRect(p.x - rayon, p.y - rayon, rayon * 2, rayon * 2);
    }

    // Recoloration : l'opacité accumulée, ramenée au point le plus chaud
    // de la vue, choisit la couleur de la rampe (le plus foncé = le plus dense)
    this.couleurs ??= palette();
    const image = ctx.getImageData(0, 0, taille.x, taille.y);
    const px = image.data;
    let plusChaud = 0;
    for (let i = 3; i < px.length; i += 4) if (px[i] > plusChaud) plusChaud = px[i];
    if (!plusChaud) return;
    const echelle = 255 / Math.max(plusChaud, 60);
    for (let i = 3; i < px.length; i += 4) {
      const a = px[i];
      if (!a) continue;
      const n = Math.min(255, Math.round(a * echelle));
      const j = n * 4;
      px[i - 3] = this.couleurs[j];
      px[i - 2] = this.couleurs[j + 1];
      px[i - 1] = this.couleurs[j + 2];
      px[i] = Math.min(230, n * 1.5);
    }
    ctx.putImageData(image, 0, 0);
  }
}
