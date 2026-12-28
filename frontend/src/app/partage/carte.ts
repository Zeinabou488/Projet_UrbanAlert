// ==========================================
// CARTE LEAFLET DE LA GUINÉE
// - mode « affichage » : repères des signalements (couleur de catégorie,
//   onde rouge pour les urgences ouvertes), survol et sélection
// - mode « choix » : l'utilisateur place un repère (limité au pays)
// - cercles : zones des missions (lot 5) et des travaux annoncés (lot 8) ;
//   rayonChoix trace le cercle autour du repère placé
// - chaleur : carte de chaleur des signalements (lot 8)
// Le contenu des bulles est construit en DOM (jamais de HTML injecté).
// ==========================================

import {
  ChangeDetectionStrategy,
  Component,
  DestroyRef,
  ElementRef,
  afterNextRender,
  effect,
  inject,
  input,
  output,
  untracked,
  viewChild,
} from '@angular/core';
import { ParamMap, Router } from '@angular/router';
import * as L from 'leaflet';

import { GroupeCarte, PointCarte, Position, ZoneCarte } from '../core/modeles';
import { CoucheChaleur, PointChaleur } from './chaleur';
import { enGuinee } from './guinee';

// Lot 11 : les 8 régions sont ouvertes, la carte s'ouvre sur tout le pays
export const CENTRE_GUINEE: L.LatLngTuple = [9.95, -11.3];
// Lot 7 : on se déplace sur toute la Guinée, sans en sortir.
export const GUINEE = L.latLngBounds([7.0, -15.3], [12.9, -7.4]);
export const ZOOM_MIN_GUINEE = 7;
/** Sur un téléphone, le pays entier ne tient qu'un cran plus loin */
export const ZOOM_LE_PLUS_LOIN = 6;
/** En dessous, un clic place le repère à des centaines de mètres près : la carte se rapproche d'abord */
const ZOOM_PRECIS = 14;
// Tuiles OpenStreetMap : sans clé, mais l'en-tête Referer est obligatoire
// (d'où SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin' côté Django).
export const FOND = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
export const ATTRIBUTION = '&copy; les contributeurs d\u2019<a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
// Lot 7 : vue satellite (Esri World Imagery, usage non commercial avec
// mention de la source) et noms des lieux par-dessus. Le choix du fond est
// gardé dans le navigateur.
export const SATELLITE = 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}';
const ETIQUETTES = 'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}';
export const ATTRIBUTION_SATELLITE = 'Imagerie &copy; <a href="https://www.esri.com/">Esri</a>, Maxar, Earthstar Geographics';
const CLE_FOND = 'ua-fond-carte';
type Fond = 'plan' | 'satellite';

function fondMemorise(): Fond {
  try { return localStorage.getItem(CLE_FOND) === 'satellite' ? 'satellite' : 'plan'; } catch { return 'plan'; }
}

/** Couches « Plan » (OpenStreetMap) et « Satellite » (Esri + noms des lieux). */
export function couchesDeFond(): Record<Fond, L.Layer> {
  const options = { maxZoom: 19, referrerPolicy: 'strict-origin-when-cross-origin' } as L.TileLayerOptions;
  return {
    plan: L.tileLayer(FOND, { ...options, attribution: ATTRIBUTION }),
    satellite: L.layerGroup([
      L.tileLayer(SATELLITE, { ...options, maxNativeZoom: 18, attribution: ATTRIBUTION_SATELLITE }),
      L.tileLayer(ETIQUETTES, { ...options, maxNativeZoom: 18 }),
    ]),
  };
}

/**
 * Pose le fond mémorisé et, si `avecBouton`, le bouton « Plan / Satellite »
 * (coin haut droit). Sur la vue satellite, le fond n'est pas adouci.
 */
export function poserFond(carte: L.Map, avecBouton: boolean) {
  const couches = couchesDeFond();
  let actuel: Fond = avecBouton ? fondMemorise() : 'plan';
  const appliquer = (fond: Fond) => {
    carte.removeLayer(couches[actuel]);
    actuel = fond;
    couches[fond].addTo(carte);
    carte.getContainer().classList.toggle('fond-satellite', fond === 'satellite');
  };
  couches[actuel].addTo(carte);
  carte.getContainer().classList.toggle('fond-satellite', actuel === 'satellite');
  if (!avecBouton) return;

  const Bouton = L.Control.extend({
    onAdd: () => {
      const groupe = L.DomUtil.create('div', 'leaflet-bar choix-fond');
      groupe.setAttribute('role', 'group');
      groupe.setAttribute('aria-label', 'Fond de carte');
      const boutons = (['plan', 'satellite'] as Fond[]).map((fond) => {
        const b = L.DomUtil.create('button', '', groupe) as HTMLButtonElement;
        b.type = 'button';
        b.textContent = fond === 'plan' ? 'Plan' : 'Satellite';
        b.setAttribute('aria-pressed', String(fond === actuel));
        L.DomEvent.on(b, 'click', (e) => {
          L.DomEvent.stop(e);
          if (fond === actuel) return;
          appliquer(fond);
          boutons.forEach((x, i) => x.setAttribute('aria-pressed', String((['plan', 'satellite'] as Fond[])[i] === fond)));
          try { localStorage.setItem(CLE_FOND, fond); } catch { /* navigation privée : choix non gardé */ }
        });
        return b;
      });
      L.DomEvent.disableClickPropagation(groupe);
      return groupe;
    },
  });
  new Bouton({ position: 'topright' }).addTo(carte);
}
const LIBELLES_STATUT: Record<string, string> = {
  en_attente: 'En attente', en_cours: 'En cours', resolu: 'Résolu', rejete: 'Rejeté',
};

const LIBELLES_PRIORITE: Record<string, string> = { faible: 'faible', moyen: 'moyenne', eleve: 'élevée' };
const JOUR_MOIS = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long' });

/** Zone d'une mission : centre, rayon en mètres, lien vers sa fiche. */
export interface CercleCarte {
  lat: number;
  lng: number;
  rayon_m: number;
  couleur: string;
  titre?: string;
  /** Adresse ouverte au clic (sinon le cercle laisse passer les clics) */
  lien?: string;
  /** Trait plein (mission ouverte) ; pointillé sinon */
  actif?: boolean;
}

function couleurSure(couleur: string): string {
  return /^#[0-9a-f]{3,8}$/i.test(couleur) ? couleur : '#0f2a3d';
}

function icone(classes: string, couleur: string, delai = 0): L.DivIcon {
  return L.divIcon({
    className: `repere ${classes}`,
    html: `<div class="repere-pastille ${classes}" style="--couleur:${couleurSure(couleur)};--delai:${Math.round(delai)}ms"></div>`,
    iconSize: [26, 26],
    iconAnchor: [13, 31],
    popupAnchor: [0, -30],
  });
}

/**
 * Vue de départ passée dans l'adresse, si elle est plausible (en Guinée, zoom 7 à 18) :
 * ?lat=&lng=&zoom=, posé par une pastille de l'accueil ou du tableau de bord.
 */
export function lireVue(p: ParamMap): { centre: Position; zoom: number } | null {
  const lat = Number(p.get('lat'));
  const lng = Number(p.get('lng'));
  const zoom = Math.round(Number(p.get('zoom') ?? 15));
  if (!p.has('lat') || !p.has('lng') || !Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  if (!GUINEE.contains([lat, lng])) return null;
  return { centre: { lat, lng }, zoom: Number.isFinite(zoom) ? Math.min(18, Math.max(ZOOM_MIN_GUINEE, zoom)) : 15 };
}

/** Cercle, ou rectangle [sud-ouest, nord-est] quand il est connu */
export interface ZoneACadrer {
  lat: number;
  lng: number;
  rayon_m: number;
  limites?: [[number, number], [number, number]];
}

@Component({
  selector: 'ua-carte',
  template: `<div #zone class="zone" role="application" [attr.aria-label]="libelle()"></div>`,
  styles: `
    :host { display: block; position: relative; min-height: 240px; }
    .zone { position: absolute; inset: 0; border-radius: inherit; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Carte {
  /** Signalements à afficher. */
  readonly points = input<PointCarte[]>([]);
  /** Signalements proches regroupés par le serveur (pastille chiffrée). */
  readonly groupes = input<GroupeCarte[]>([]);
  /** Signalement mis en avant (survol dans la liste...). */
  readonly selection = input<number | null>(null);
  /** 'choix' : clic pour placer un repère. */
  readonly mode = input<'affichage' | 'choix'>('affichage');
  /** Position choisie (mode choix) ou position unique à montrer. */
  readonly position = input<Position | null>(null);
  readonly interactive = input(true);
  /** Animation de chute des repères au premier affichage. */
  readonly animer = input(false);
  /** Recadrer sur les repères à chaque changement de la liste. */
  readonly ajuster = input(true);
  readonly zoom = input(ZOOM_MIN_GUINEE);
  /** Centre de départ (sinon toute la Guinée) : ouverture de la carte sur un quartier. */
  readonly centre = input<Position | null>(null);
  /** Coin des boutons + et − (à droite quand un panneau occupe la gauche) */
  readonly coinZoom = input<L.ControlPosition>('topleft');
  /** Marges (haut, droite, bas, gauche) laissées libres au recadrage. */
  readonly marges = input<[number, number, number, number]>([24, 24, 24, 24]);
  readonly libelle = input('Carte de la Guinée');
  /**
   * 'gestion' : la bulle ouvre la fiche de traitement et montre le type,
   * le retard et l'échéance ; les repères en retard sont cerclés de rouge.
   */
  readonly espace = input<'public' | 'gestion'>('public');
  /** Zones des missions (lot 5). */
  readonly cercles = input<CercleCarte[]>([]);
  /** Rayon en mètres du cercle tracé autour du repère choisi (null : aucun). */
  readonly rayonChoix = input<number | null>(null);
  /** Zone à montrer en entier (mission, région ou commune choisie) */
  readonly cadrer = input<ZoneACadrer | null>(null);
  /** Lot 8 : carte de chaleur (null : aucune). */
  readonly chaleur = input<PointChaleur[] | null>(null);
  /** Lot 9 : sans bulle, un clic sur un repère émet pointChoisi (mini-carte du tableau de bord) */
  readonly bulles = input(true);
  readonly pointChoisi = output<number>();

  readonly survol = output<number | null>();
  readonly choix = output<Position>();
  readonly horsZone = output<void>();
  /** Zone affichée après chaque déplacement ou zoom (chargement par zone). */
  readonly zoneChange = output<ZoneCarte>();
  /**
   * Clic sur une pastille d'une carte non interactive (accueil) : la page
   * ouvre la carte complète à cet endroit, où l'on peut zoomer et dézoomer.
   */
  readonly groupeChoisi = output<{ lat: number; lng: number; zoom: number }>();

  private readonly zone = viewChild.required<ElementRef<HTMLDivElement>>('zone');
  private readonly router = inject(Router);
  private readonly detruire = inject(DestroyRef);

  private carte?: L.Map;
  private couche = L.layerGroup();
  private coucheCercles = L.layerGroup();
  private cercleChoix?: L.Circle;
  private coucheChaleur?: CoucheChaleur;
  private reperes = new globalThis.Map<number, L.Marker>();
  private repereChoix?: L.Marker;
  private premierAffichage = true;
  private recadrageEnAttente = false;
  private zoneEnAttente: ZoneACadrer | null = null;

  constructor() {
    afterNextRender(() => this.creer());

    effect(() => {
      const points = this.points();
      const groupes = this.groupes();
      untracked(() => this.dessiner(points, groupes));
    });

    effect(() => {
      const id = this.selection();
      untracked(() => this.mettreEnAvant(id));
    });

    effect(() => {
      const position = this.position();
      untracked(() => this.placer(position, false));
    });

    effect(() => {
      const cercles = this.cercles();
      untracked(() => {
        this.dessinerCercles(cercles);
        // Carte sans repères (travaux annoncés) : cadrée sur les zones dès qu'elles arrivent
        if (cercles.length && !this.points().length && !this.groupes().length) this.recadrer([]);
      });
    });

    effect(() => {
      const rayon = this.rayonChoix();
      untracked(() => this.tracerRayon(rayon, true));
    });

    effect(() => {
      const zone = this.cadrer();
      untracked(() => this.cadrerZone(zone, true));
    });

    effect(() => {
      const chaleur = this.chaleur();
      untracked(() => this.dessinerChaleur(chaleur));
    });
  }

  private dessinerChaleur(points: PointChaleur[] | null) {
    if (!this.carte) return;
    if (!points) {
      this.coucheChaleur?.remove();
      this.coucheChaleur = undefined;
      return;
    }
    if (!this.coucheChaleur) {
      this.coucheChaleur = new CoucheChaleur(points).addTo(this.carte);
    } else {
      this.coucheChaleur.definir(points);
    }
  }

  private cadrerZone(zone: ZoneACadrer | null, animer: boolean) {
    this.zoneEnAttente = null;
    if (!this.carte || !zone) return;
    // Carte masquée (étape pas encore affichée) : à faire quand elle apparaît
    if (this.zone().nativeElement.clientWidth === 0) {
      this.zoneEnAttente = zone;
      return;
    }
    const cadre = zone.limites ? L.latLngBounds(zone.limites) : L.latLng(zone.lat, zone.lng).toBounds(zone.rayon_m * 2).pad(0.15);
    const [haut, droite, bas, gauche] = this.marges();
    this.carte.fitBounds(cadre, {
      animate: animer, maxZoom: 16, paddingTopLeft: [gauche, haut], paddingBottomRight: [droite, bas],
    });
  }

  private creer() {
    const interactive = this.interactive();
    this.carte = L.map(this.zone().nativeElement, {
      center: this.centre() ? [this.centre()!.lat, this.centre()!.lng] : CENTRE_GUINEE,
      zoom: this.zoom(),
      // Petites cartes fixes : le pays entier doit y tenir
      minZoom: interactive ? ZOOM_LE_PLUS_LOIN : 5,
      // Carte fixe (accueil) : pas de limite, pour pouvoir décaler la ville à droite du panneau
      // Grande carte avec un panneau à gauche : de quoi décaler le pays à côté
      maxBounds: interactive ? GUINEE.pad(this.marges()[3] > 100 ? 1.5 : 0.4) : undefined,
      maxBoundsViscosity: 0.8,
      zoomControl: interactive,
      scrollWheelZoom: false,
      dragging: interactive,
      doubleClickZoom: interactive,
      touchZoom: interactive,
      keyboard: interactive,
      attributionControl: true,
    });
    this.carte.zoomControl?.setPosition(this.coinZoom());
    poserFond(this.carte, interactive);
    this.carte.attributionControl.setPrefix(false);
    this.coucheCercles.addTo(this.carte);
    this.couche.addTo(this.carte);

    // Molette active seulement après un clic (évite de « piéger » le défilement)
    if (interactive) {
      this.carte.once('focus click', () => this.carte?.scrollWheelZoom.enable());
    }

    if (this.mode() === 'choix') {
      this.carte.on('click', (e: L.LeafletMouseEvent) => this.choisir(e.latlng));
    }

    let attente: ReturnType<typeof setTimeout> | undefined;
    this.carte.on('moveend', () => {
      clearTimeout(attente);
      attente = setTimeout(() => this.signalerZone(), 250);
    });
    this.detruire.onDestroy(() => clearTimeout(attente));
    // Zone de départ : la page charge tout de suite les bons groupes pour ce zoom
    if (interactive && !this.ajuster()) setTimeout(() => this.signalerZone());

    const observateur = new ResizeObserver(() => {
      this.carte?.invalidateSize();
      // Carte d'abord masquée (onglet « Carte » sur mobile) : recadrer à l'apparition
      if (this.recadrageEnAttente && this.zone().nativeElement.clientWidth > 0) {
        this.recadrageEnAttente = false;
        // Demandé pendant que la carte était masquée : à faire maintenant
        this.recadrer(this.points(), this.groupes(), true);
      }
      if (this.zoneEnAttente && this.zone().nativeElement.clientWidth > 0) this.cadrerZone(this.zoneEnAttente, false);
    });
    observateur.observe(this.zone().nativeElement);
    this.detruire.onDestroy(() => {
      observateur.disconnect();
      this.carte?.remove();
    });

    this.dessinerCercles(this.cercles());
    this.dessinerChaleur(this.chaleur());
    this.dessiner(this.points(), this.groupes());
    this.placer(this.position(), true);
    if (!this.position()) this.cadrerZone(this.cadrer(), false);
  }

  private dessinerCercles(cercles: CercleCarte[]) {
    if (!this.carte) return;
    this.coucheCercles.clearLayers();
    for (const c of cercles) {
      const couleur = couleurSure(c.couleur);
      const cercle = L.circle([c.lat, c.lng], {
        radius: c.rayon_m,
        color: couleur,
        weight: c.actif === false ? 1.5 : 2.5,
        dashArray: c.actif === false ? '6 6' : undefined,
        fillColor: couleur,
        fillOpacity: c.actif === false ? 0.06 : 0.14,
        interactive: !!c.lien,
        bubblingMouseEvents: !c.lien,
      });
      if (c.titre) cercle.bindTooltip(c.titre, { sticky: true, direction: 'top', className: 'bulle-cercle' });
      if (c.lien) cercle.on('click', () => this.router.navigateByUrl(c.lien!));
      cercle.addTo(this.coucheCercles);
    }
    if (!this.points().length && !this.groupes().length) this.recadrer([], []);
  }

  /** Cercle autour du repère choisi ; recadre si le cercle dépasse de la vue. */
  private tracerRayon(rayon: number | null, recadrer: boolean) {
    if (!this.carte) return;
    const position = this.repereChoix?.getLatLng();
    if (!rayon || !position) {
      this.cercleChoix?.remove();
      this.cercleChoix = undefined;
      return;
    }
    const premier = !this.cercleChoix;
    if (!this.cercleChoix) {
      this.cercleChoix = L.circle(position, {
        radius: rayon, color: '#0f2a3d', weight: 2, fillColor: '#fcd116', fillOpacity: 0.2, interactive: false,
      }).addTo(this.carte);
    } else {
      this.cercleChoix.setLatLng(position).setRadius(rayon);
    }
    if (recadrer && (premier || !this.carte.getBounds().contains(this.cercleChoix.getBounds()))) {
      this.carte.fitBounds(this.cercleChoix.getBounds().pad(0.15), { animate: true, maxZoom: 16 });
    }
  }

  private signalerZone() {
    if (!this.carte) return;
    const b = this.carte.getBounds();
    const arrondi = (n: number) => +n.toFixed(5);
    this.zoneChange.emit({
      sud: arrondi(b.getSouth()), ouest: arrondi(b.getWest()),
      nord: arrondi(b.getNorth()), est: arrondi(b.getEast()),
      zoom: this.carte.getZoom(),
    });
  }

  private choisir(latlng: L.LatLng) {
    if (!enGuinee(latlng)) {
      this.horsZone.emit();
      return;
    }
    const position = { lat: +latlng.lat.toFixed(6), lng: +latlng.lng.toFixed(6) };
    this.placer(position, false);
    this.choix.emit(position);
  }

  private placer(position: Position | null, initial: boolean) {
    if (!this.carte) return;
    if (!position) {
      this.repereChoix?.remove();
      this.repereChoix = undefined;
      this.tracerRayon(null, false);
      return;
    }
    const latlng = L.latLng(position.lat, position.lng);
    if (!this.repereChoix) {
      this.repereChoix = L.marker(latlng, {
        icon: icone('repere-choix', '#fcd116'),
        draggable: this.mode() === 'choix',
        keyboard: false,
      }).addTo(this.carte);
      this.repereChoix.on('dragend', () => {
        const p = this.repereChoix!.getLatLng();
        this.choisir(p);
      });
    } else {
      this.repereChoix.setLatLng(latlng);
    }
    const rayon = this.rayonChoix();
    if (rayon) {
      const nouveau = !this.cercleChoix;
      this.tracerRayon(rayon, false);
      const cadre = this.cercleChoix!.getBounds().pad(0.15);
      if (initial) this.carte.fitBounds(cadre, { animate: false, maxZoom: 16 });
      // Premier centre posé : on zoome sur la zone pour voir les rues couvertes
      else if (nouveau || !this.carte.getBounds().contains(cadre)) this.carte.flyToBounds(cadre, { duration: 0.6, maxZoom: 16 });
    } else if (initial || this.mode() === 'affichage') {
      this.carte.setView(latlng, Math.max(this.carte.getZoom(), 15), { animate: !initial });
    } else if (this.carte.getZoom() < ZOOM_PRECIS || !this.carte.getBounds().pad(-0.15).contains(latlng)) {
      this.carte.flyTo(latlng, Math.max(this.carte.getZoom(), 15), { duration: 0.6 });
    }
  }

  private dessiner(points: PointCarte[], groupes: GroupeCarte[] = []) {
    if (!this.carte) return;
    this.couche.clearLayers();
    this.reperes.clear();

    for (const g of groupes) {
      // Diamètre selon le nombre (36 px à 64 px)
      const taille = Math.round(Math.min(64, 30 + Math.log2(g.nb) * 6));
      const groupe = L.marker([g.lat, g.lng], {
        icon: L.divIcon({
          className: 'groupe-reperes',
          html: `<div class="groupe-pastille">${g.nb > 999 ? Math.round(g.nb / 100) / 10 + 'k' : g.nb}</div>`,
          iconSize: [taille, taille],
          iconAnchor: [taille / 2, taille / 2],
        }),
        title: this.interactive() ? `${g.nb} signalements : zoomer pour les voir` : `${g.nb} signalements : les voir sur la carte`,
        alt: `${g.nb} signalements`,
      });
      groupe.on('click', () => {
        const zoom = Math.min((this.carte?.getZoom() ?? 12) + 2, 18);
        // Carte figée (accueil) : on ne zoome pas ici, sans moyen de revenir en arrière
        if (!this.interactive()) this.groupeChoisi.emit({ lat: g.lat, lng: g.lng, zoom });
        else this.carte?.flyTo([g.lat, g.lng], zoom, { duration: 0.5 });
      });
      groupe.addTo(this.couche);
    }
    const animer = this.animer() && this.premierAffichage;
    const pas = Math.min(90, 900 / Math.max(points.length, 1));

    points.forEach((p, i) => {
      const classes = [
        animer ? 'repere-chute' : '',
        p.urgence ? 'urgent' : '',
        p.en_retard ? 'retard' : '',
        p.statut === 'resolu' || p.statut === 'rejete' ? 'resolu' : '',
      ]
        .filter(Boolean)
        .join(' ');
      const repere = L.marker([p.lat, p.lng], {
        icon: icone(classes, p.couleur, animer ? 200 + i * pas : 0),
        title: p.titre,
        riseOnHover: true,
      });
      if (this.bulles()) repere.bindPopup(() => this.bulle(p), { closeButton: true, autoPanPadding: [24, 24] });
      else repere.on('click', () => this.pointChoisi.emit(p.id));
      repere.on('mouseover', () => this.survol.emit(p.id));
      repere.on('mouseout', () => this.survol.emit(null));
      repere.addTo(this.couche);
      this.reperes.set(p.id, repere);
    });

    this.recadrer(points, groupes);
    if (points.length || groupes.length) this.premierAffichage = false;
  }

  private recadrer(points: PointCarte[], groupes: GroupeCarte[] = [], forcer = false) {
    const positions = [...points, ...groupes].map((p) => [p.lat, p.lng] as L.LatLngTuple);
    const cercles = this.cercles();
    if (!this.carte || (!positions.length && !cercles.length) || (!this.ajuster() && !forcer)) return;
    if (this.zone().nativeElement.clientWidth === 0) {
      this.recadrageEnAttente = true;
      return;
    }
    const cadre = positions.length ? L.latLngBounds(positions) : L.latLngBounds([]);
    // Les cercles des missions restent entiers dans la vue
    for (const c of cercles) cadre.extend(L.latLng(c.lat, c.lng).toBounds(c.rayon_m * 2));
    const [haut, droite, bas, gauche] = this.marges();
    this.carte.fitBounds(cadre.pad(0.1), {
      maxZoom: 15,
      animate: !this.premierAffichage,
      paddingTopLeft: [gauche, haut],
      paddingBottomRight: [droite, bas],
    });
  }

  private mettreEnAvant(id: number | null) {
    for (const [cle, repere] of this.reperes) {
      const el = repere.getElement()?.querySelector('.repere-pastille');
      el?.classList.toggle('actif', cle === id);
      if (cle === id) repere.setZIndexOffset(1000);
      else repere.setZIndexOffset(0);
    }
  }

  /** Contenu de la bulle, construit sans innerHTML. */
  private bulle(p: PointCarte): HTMLElement {
    const el = (balise: string, classe: string, texte?: string) => {
      const e = document.createElement(balise);
      e.className = classe;
      if (texte !== undefined) e.textContent = texte;
      return e;
    };
    const gestion = this.espace() === 'gestion';
    const boite = el('div', 'bulle');
    const tete = el('div', 'bulle-tete');
    const statut = el('span', `badge statut-${p.statut}`, LIBELLES_STATUT[p.statut] ?? p.statut);
    tete.append(statut);
    if (p.urgence) tete.append(el('span', 'badge badge-urgence', 'Urgence'));
    if (gestion && p.en_retard) tete.append(el('span', 'badge badge-retard', 'En retard'));
    boite.append(tete, el('strong', 'bulle-titre', p.titre));
    if (gestion && p.sous_categorie) boite.append(el('span', 'bulle-type', p.sous_categorie));
    boite.append(el('span', 'bulle-lieu', `${p.quartier}, ${p.commune}`));
    const pied = el('div', 'bulle-pied');
    if (gestion) {
      const priorite = p.priorite ? `Priorité ${LIBELLES_PRIORITE[p.priorite]}` : '';
      const echeance = p.echeance && p.statut !== 'resolu' && p.statut !== 'rejete'
        ? ` · échéance ${JOUR_MOIS.format(new Date(p.echeance))}` : '';
      pied.append(el('span', 'bulle-votes', priorite + echeance));
    } else {
      pied.append(el('span', 'bulle-votes', `${p.nb_votes} confirmation${p.nb_votes > 1 ? 's' : ''}`));
    }
    const route = gestion ? ['/gestion/signalements', p.id] : ['/signalements', p.id];
    const texte = gestion ? (p.peut_agir ? 'Traiter' : 'Voir la fiche') : 'Voir le signalement';
    const lien = el('a', 'bulle-lien', texte) as HTMLAnchorElement;
    lien.href = route.join('/');
    lien.addEventListener('click', (e) => {
      e.preventDefault();
      this.router.navigate(route);
    });
    pied.append(lien);
    boite.append(pied);
    return boite;
  }
}
