// ==========================================
// SIGNALER UN PROBLÈME : assistant en 4 étapes
// Quoi → Où → Détails → Vérification. Le brouillon (sans les photos)
// est gardé dans l'onglet : un rechargement ne fait rien perdre.
// Lot 5 : « Signaler pour cette mission » (?mission=CODE), proposition
// automatique quand le repère tombe dans la zone d'une mission où le
// citoyen a une place, ou code tapé à la main.
// Lot 11 : tout le pays. La carte se rapproche de la commune choisie ; le
// repère posé d'abord propose la commune la plus proche.
// ==========================================

import { HttpEventType } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, ElementRef, afterNextRender, computed, effect, inject, signal, untracked, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api, SignalementEnvoye } from '../../core/api';
import { AnnonceTravaux, CodeVehicule, ErreurApi, MissionDuCitoyen, Position, SignalementProche } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Carte, CercleCarte } from '../../partage/carte';
import { DepotPhotos } from '../../partage/depot-photos';
import { DepotVideo } from '../../partage/depot-video';
import { Pointeur } from '../../partage/animations';
import { BadgeStatut } from '../../partage/badges';
import { enGuinee } from '../../partage/guinee';
import { Icone, iconeCategorie } from '../../partage/icone';
import { DateLonguePipe, NomServicePipe } from '../../partage/outils';

const CLE_BROUILLON = 'urbanalert-brouillon';

interface Brouillon {
  categorie: number | null;
  sousCategorie: number | null;
  titre: string;
  description: string;
  commune: number | null;
  quartier: number | null;
  adresse: string;
  position: Position | null;
  anonyme: boolean;
  /** Lot 4 bis : « Je sais ce qui a causé ce dégât » */
  causeConnue: boolean;
  causeVehicule: CodeVehicule | '';
  causePlaque: string;
  /** Date et heure des faits (champ datetime-local : AAAA-MM-JJTHH:MM) */
  causeDate: string;
  causeRecit: string;
  /** Lot 5 : code de la mission (vide : signalement ordinaire) */
  mission: string;
}

// La gravité et l'urgence ne sont plus choisies par le citoyen :
// le service les fixe après examen.
const VIDE: Brouillon = {
  categorie: null, sousCategorie: null, titre: '', description: '', commune: null, quartier: null,
  adresse: '', position: null, anonyme: false,
  causeConnue: false, causeVehicule: '', causePlaque: '', causeDate: '', causeRecit: '', mission: '',
};

/** Code tapé en minuscules, avec un tiret ou des espaces : comme le serveur. */
export function normaliserCode(code: string): string {
  return code.replace(/[\s-]/g, '').toUpperCase();
}

/** Distance en mètres entre deux points (formule de haversine). */
export function distanceM(a: Position, b: Position): number {
  const rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad;
  const dLng = (b.lng - a.lng) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLng / 2) ** 2;
  return 2 * 6_371_000 * Math.asin(Math.sqrt(h));
}

const RECIT_MAX = 500;

const DESCRIPTION_MIN = 15;

/** Champ du serveur → étape où il se corrige. */
const ETAPE_DU_CHAMP: Record<string, number> = {
  sous_categorie: 0, titre: 0, description: 0, quartier: 1, latitude: 1, longitude: 1, adresse_manuelle: 1, __all__: 1, mission: 1,
  photos: 2, est_anonyme: 2,
  video: 2, cause_connue: 2, cause_vehicule: 2, cause_plaque: 2, cause_date: 2, cause_recit: 2,
};

@Component({
  selector: 'ua-page-signaler',
  imports: [NomServicePipe, RouterLink, FormsModule, Carte, DepotPhotos, DepotVideo, Icone, Pointeur, BadgeStatut, DateLonguePipe],
  templateUrl: './signaler.html',
  styleUrl: './signaler.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageSignaler {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly session = inject(Session);
  private readonly route = inject(ActivatedRoute);
  private readonly haut = viewChild<ElementRef<HTMLElement>>('haut');

  // --- Lot 5 : missions ---
  /** Missions ouvertes où le citoyen a une place */
  protected readonly mesMissions = signal<MissionDuCitoyen[]>([]);
  protected readonly codeMission = computed(() => normaliserCode(this.f().mission));
  protected readonly missionChoisie = computed(() => this.mesMissions().find((m) => m.code === this.codeMission()) ?? null);
  /** Missions dont la zone contient le repère, pour le type choisi */
  protected readonly missionsDuLieu = computed(() => {
    const { position, categorie, sousCategorie } = this.f();
    if (!position) return [];
    return this.mesMissions().filter(
      (m) =>
        distanceM(position, m.zone) <= m.zone.rayon_m &&
        (!categorie || m.categorie_id === categorie) &&
        (!sousCategorie || !m.sous_categories.length || m.sous_categories.includes(sousCategorie)),
    );
  });
  protected readonly cerclesMissions = computed<CercleCarte[]>(() =>
    this.mesMissions().map((m) => ({ ...m.zone, couleur: '#2f7de1', titre: `Mission « ${m.titre} »`, actif: m.code === this.codeMission() })),
  );
  /** Le repère est hors de la zone de la mission choisie */
  protected readonly horsMission = computed(() => {
    const m = this.missionChoisie();
    const p = this.f().position;
    return !!m && !!p && distanceM(p, m.zone) > m.zone.rayon_m;
  });

  protected readonly etapes = ['Le problème', 'Le lieu', 'Les détails', 'Vérification'];
  protected readonly etape = signal(0);
  /** 1 quand on avance, -1 quand on revient : sens du glissement de l'étape. */
  protected readonly sens = signal(1);

  /** Confettis de l'écran de réussite (positions tirées une fois pour toutes). */
  protected readonly confettis = Array.from({ length: 42 }, (_, i) => ({
    x: Math.round((Math.random() - 0.5) * 640),
    y: Math.round(50 + Math.random() * 110),
    chute: Math.round(240 + Math.random() * 240),
    r: Math.round((Math.random() - 0.5) * 1080),
    d: Math.round(Math.random() * 180),
    c: ['#fcd116', '#009460', '#ce1126', '#2f7de1', '#0f2a3d'][i % 5],
    rond: i % 3 === 0,
  }));
  protected readonly f = signal<Brouillon>(this.lireBrouillon());
  protected readonly photos = signal<File[]>([]);
  /** Vidéo du dégât ou du véhicule (pas gardée dans le brouillon) */
  protected readonly video = signal<File | null>(null);
  protected readonly siteWeb = signal('');
  protected readonly recitMax = RECIT_MAX;

  protected readonly erreurs = signal<Record<string, string>>({});
  protected readonly erreurGenerale = signal('');
  protected readonly envoi = signal(false);
  protected readonly progression = signal(0);
  protected readonly cree = signal<SignalementEnvoye | null>(null);
  /** Signalements ouverts à moins de 100 m, même catégorie : doublons possibles. */
  protected readonly proches = signal<SignalementProche[]>([]);
  /** Lot 8 : travaux annoncés qui couvrent le repère (pour le type choisi) */
  protected readonly travaux = signal<AnnonceTravaux[]>([]);
  private requeteTravaux = 0;
  private requeteProches = 0;
  protected readonly descriptionMin = DESCRIPTION_MIN;
  protected readonly descriptionMax = computed(() => this.referentiel.donnees()?.description_max ?? 3000);
  protected readonly localisation = signal<'inactif' | 'recherche' | 'refus'>('inactif');
  /** Lot 7 (Q11) : repère posé tout seul à l'ouverture, d'après la position du téléphone */
  protected readonly positionAuto = signal(false);

  protected readonly iconeCat = iconeCategorie;

  protected readonly categorie = computed(() => this.referentiel.categorie(this.f().categorie));
  // Lot 8 : un type retiré par l'administration n'est plus proposé
  protected readonly sousCategories = computed(() => (this.categorie()?.sous_categories ?? []).filter((s) => s.active !== false));
  protected readonly quartiers = computed(() => this.referentiel.quartiers(this.f().commune));
  protected readonly sousCategorie = computed(() => this.sousCategories().find((s) => s.id === this.f().sousCategorie) ?? null);
  protected readonly nomSousCategorie = computed(() => this.sousCategorie()?.nom ?? '');
  protected readonly nomCommune = computed(() => this.referentiel.commune(this.f().commune)?.nom ?? '');
  /** Lot 11 : commune remplie toute seule d'après le repère */
  protected readonly communeAuto = signal(false);
  /** La carte montre la mission choisie, sinon la commune choisie, sinon tout le pays */
  protected readonly zoneAMontrer = computed(() =>
    this.f().position ? null : (this.missionChoisie()?.zone ?? this.referentiel.zoneCommune(this.f().commune)),
  );
  protected readonly nomQuartier = computed(() => this.quartiers().find((q) => q.id === this.f().quartier)?.nom ?? '');
  /** Conduite dangereuse : le véhicule est le sujet du signalement, la cause est obligatoire */
  protected readonly conduite = computed(() => !!this.sousCategorie()?.sans_reparation);
  protected readonly causeOuverte = computed(() => this.f().causeConnue || this.conduite());
  protected readonly vehicules = computed(() => this.referentiel.donnees()?.vehicules ?? []);
  protected readonly nomVehicule = computed(() => this.vehicules().find((v) => v.code === this.f().causeVehicule)?.nom ?? '');
  /** Pas de date des faits dans le futur (minute près) */
  protected readonly maintenant = signal(new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16));
  constructor() {
    // « Signaler pour cette mission » : code dans l'adresse
    const code = this.route.snapshot.queryParamMap.get('mission');
    if (code) this.f.update((f) => ({ ...f, mission: normaliserCode(code).slice(0, 20) }));
    // Missions du citoyen, dès que la session est connue
    let chargees = false;
    effect(() => {
      const citoyen = !!this.session.utilisateur()?.gagne_des_points;
      untracked(() => {
        if (citoyen && !chargees) {
          chargees = true;
          this.chargerMissions();
        }
      });
    });

    // Lot 7 (Q11) : sur téléphone, la position est demandée dès l'ouverture
    // (la carte reste là pour corriger). Sur ordinateur, seulement si le
    // navigateur l'a déjà autorisée : pas de question surprise.
    afterNextRender(() => {
      if (this.f().position || !('geolocation' in navigator)) return;
      if (window.matchMedia('(pointer: coarse)').matches) {
        this.maPosition(true);
        return;
      }
      navigator.permissions?.query({ name: 'geolocation' })
        .then((p) => { if (p.state === 'granted' && !this.f().position) this.maPosition(true); })
        .catch(() => { /* API des permissions absente : rien */ });
    });

    // Dès que le repère est posé : déjà signalé tout près ?
    effect(() => {
      const { position, categorie } = this.f();
      untracked(() => this.chercherProches(position, categorie));
    });
    // Lot 8 : des travaux sont-ils annoncés à cet endroit ?
    effect(() => {
      const { position, sousCategorie } = this.f();
      untracked(() => this.chercherTravaux(position, sousCategorie));
    });
    effect(() => {
      try {
        sessionStorage.setItem(CLE_BROUILLON, JSON.stringify(this.f()));
      } catch {
        /* stockage indisponible (navigation privée) */
      }
    });
  }

  // --- Missions (lot 5) ---

  private async chargerMissions() {
    try {
      const { missions } = await firstValueFrom(this.api.mesMissions());
      this.mesMissions.set(missions);
      // Mission demandée par l'adresse : service choisi d'avance
      const m = this.missionChoisie();
      if (m && !this.f().categorie) this.choisirCategorie(m.categorie_id);
    } catch {
      /* sans les missions, le formulaire reste utilisable (le code se tape à la main) */
    }
  }

  protected choisirMission(code: string) {
    this.maj('mission', code);
  }

  // --- Brouillon ---

  private lireBrouillon(): Brouillon {
    try {
      const brut = sessionStorage.getItem(CLE_BROUILLON);
      return brut ? { ...VIDE, ...JSON.parse(brut) } : { ...VIDE };
    } catch {
      return { ...VIDE };
    }
  }

  protected maj<K extends keyof Brouillon>(cle: K, valeur: Brouillon[K]) {
    this.f.update((f) => ({ ...f, [cle]: valeur }));
    // causeVehicule → erreur « cause_vehicule » (nom du champ côté serveur)
    const champ = (cle as string).replace(/^cause([A-Z])/, (_, l: string) => 'cause_' + l.toLowerCase());
    if (this.erreurs()[cle as string] || this.erreurs()[champ]) this.erreurs.update((e) => ({ ...e, [cle]: '', [champ]: '' }));
  }

  protected choisirVideo(fichier: File | null) {
    this.video.set(fichier);
    if (fichier) this.erreurs.update((e) => ({ ...e, video: '' }));
  }

  protected choisirCategorie(id: number) {
    if (this.f().categorie === id) return;
    this.f.update((f) => ({ ...f, categorie: id, sousCategorie: null }));
    this.erreurs.update((e) => ({ ...e, categorie: '' }));
  }

  protected choisirCommune(id: string) {
    this.communeAuto.set(false);
    this.f.update((f) => ({ ...f, commune: id ? Number(id) : null, quartier: null }));
    this.erreurs.update((e) => ({ ...e, commune: '', quartier: '' }));
  }

  /** Sans commune choisie à la main, le repère propose la plus proche */
  private proposerCommune(position: Position) {
    if (this.f().commune && !this.communeAuto()) return;
    const proche = this.referentiel.communeLaPlusProche(position);
    if (!proche || proche.id === this.f().commune) return;
    this.f.update((f) => ({ ...f, commune: proche.id, quartier: null }));
    this.erreurs.update((e) => ({ ...e, commune: '' }));
    this.communeAuto.set(true);
  }

  // --- Localisation ---

  protected placer(position: Position) {
    this.positionAuto.set(false);
    this.maj('position', position);
    this.erreurs.update((e) => ({ ...e, position: '' }));
    this.proposerCommune(position);
  }

  protected horsZone() {
    this.erreurs.update((e) => ({ ...e, position: 'Ce point est en dehors de la Guinée. Placez le repère sur le lieu du problème.' }));
  }

  protected maPosition(auto = false) {
    if (!navigator.geolocation) {
      this.localisation.set('refus');
      return;
    }
    this.localisation.set('recherche');
    navigator.geolocation.getCurrentPosition(
      (p) => {
        this.localisation.set('inactif');
        const { latitude: lat, longitude: lng } = p.coords;
        if (!enGuinee({ lat, lng })) {
          this.erreurs.update((e) => ({
            ...e,
            position: 'Votre position actuelle est en dehors de la Guinée. Placez le repère à la main sur la carte.',
          }));
          return;
        }
        // Ouverture automatique : on ne remplace pas un repère posé entre-temps
        if (auto && this.f().position) return;
        this.placer({ lat: +lat.toFixed(6), lng: +lng.toFixed(6) });
        this.positionAuto.set(auto);
      },
      () => this.localisation.set('refus'),
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 },
    );
  }

  // --- Doublons possibles ---

  private async chercherProches(position: Position | null, categorie: number | null) {
    const numero = ++this.requeteProches;
    if (!position) {
      this.proches.set([]);
      return;
    }
    try {
      const r = await firstValueFrom(this.api.proches(position.lat, position.lng, categorie));
      if (numero === this.requeteProches) this.proches.set(r.resultats);
    } catch {
      if (numero === this.requeteProches) this.proches.set([]);
    }
  }

  private async chercherTravaux(position: Position | null, sousCategorie: number | null) {
    const numero = ++this.requeteTravaux;
    if (!position) {
      this.travaux.set([]);
      return;
    }
    try {
      const r = await firstValueFrom(this.api.travauxAuPoint(position.lat, position.lng, sousCategorie));
      if (numero === this.requeteTravaux) this.travaux.set(r.annonces);
    } catch {
      if (numero === this.requeteTravaux) this.travaux.set([]);
    }
  }

  /** « Moi aussi » sur un signalement existant au lieu d'en créer un nouveau. */
  protected async soutenir(s: SignalementProche) {
    if (s.a_vote || s.est_auteur || !this.session.connecte()) return;
    try {
      const r = await firstValueFrom(this.api.voter(s.id));
      this.proches.update((l) => l.map((x) => (x.id === s.id ? { ...x, a_vote: r.a_vote, nb_votes: r.nb_votes } : x)));
      this.notifications.succes('Merci, votre soutien est compté. Inutile d’envoyer un nouveau signalement pour le même problème.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    }
  }

  // --- Navigation entre étapes ---

  private verifier(etape: number): boolean {
    const f = this.f();
    const e: Record<string, string> = {};
    if (etape === 0) {
      if (!f.categorie) e['categorie'] = 'Choisissez le type de problème.';
      else if (!f.sousCategorie) e['sousCategorie'] = 'Précisez le problème.';
      if (f.titre.trim().length < 5) e['titre'] = "Donnez un titre d'au moins 5 caractères.";
      if (f.description.trim().length < DESCRIPTION_MIN) e['description'] = `Décrivez le problème en ${DESCRIPTION_MIN} caractères minimum.`;
      else if (f.description.length > this.descriptionMax()) e['description'] = `${this.descriptionMax()} caractères au maximum.`;
    }
    if (etape === 1) {
      if (!f.commune) e['commune'] = 'Choisissez la commune.';
      if (!f.quartier) e['quartier'] = 'Choisissez le quartier.';
    }
    if (etape === 2 && this.causeOuverte()) {
      if (!f.causeVehicule) e['cause_vehicule'] = 'Indiquez le type de véhicule.';
      if (f.causeDate && f.causeDate > this.maintenant()) e['cause_date'] = 'La date des faits ne peut pas être dans le futur.';
      if (f.causeRecit.length > RECIT_MAX) e['cause_recit'] = `${RECIT_MAX} caractères au plus.`;
      if (this.conduite() && !this.video() && !this.photos().length) {
        e['video'] = 'Ajoutez une vidéo ou une photo du véhicule : sans elle, le service ne peut rien vérifier.';
      }
    }
    this.erreurs.set(e);
    if (Object.keys(e).length) {
      queueMicrotask(() => document.querySelector<HTMLElement>('[aria-invalid="true"], .erreur-champ')?.scrollIntoView({ block: 'center', behavior: 'smooth' }));
      return false;
    }
    return true;
  }

  protected suivant() {
    if (!this.verifier(this.etape())) return;
    this.aller(this.etape() + 1);
  }

  protected aller(etape: number) {
    // On ne saute pas une étape incomplète
    for (let i = 0; i < etape; i++) {
      if (!this.verifier(i)) {
        this.sens.set(i >= this.etape() ? 1 : -1);
        this.etape.set(i);
        return;
      }
    }
    this.erreurGenerale.set('');
    this.sens.set(etape >= this.etape() ? 1 : -1);
    this.etape.set(etape);
    this.haut()?.nativeElement.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  // --- Envoi ---

  protected envoyer() {
    if (this.envoi()) return;
    this.maintenant.set(new Date(Date.now() - new Date().getTimezoneOffset() * 60000 + 60000).toISOString().slice(0, 16));
    for (let i = 0; i < 3; i++) {
      if (!this.verifier(i)) {
        this.etape.set(i);
        return;
      }
    }
    const f = this.f();
    const donnees = new FormData();
    donnees.append('titre', f.titre.trim());
    donnees.append('description', f.description.trim());
    donnees.append('sous_categorie', String(f.sousCategorie));
    donnees.append('quartier', String(f.quartier));
    donnees.append('adresse_manuelle', f.adresse.trim());
    if (f.anonyme) donnees.append('est_anonyme', 'on');
    if (f.position) {
      donnees.append('latitude', String(f.position.lat));
      donnees.append('longitude', String(f.position.lng));
    }
    donnees.append('site_web', this.siteWeb());
    for (const photo of this.photos()) donnees.append('photos', photo, photo.name);
    const video = this.video();
    if (video) donnees.append('video', video, video.name);
    if (this.codeMission()) donnees.append('mission', this.codeMission());
    if (this.causeOuverte()) {
      donnees.append('cause_connue', 'true');
      donnees.append('cause_vehicule', f.causeVehicule);
      donnees.append('cause_plaque', f.causePlaque.trim());
      if (f.causeDate) donnees.append('cause_date', f.causeDate);
      donnees.append('cause_recit', f.causeRecit.trim());
    }

    this.envoi.set(true);
    this.progression.set(0);
    this.erreurGenerale.set('');
    this.api.soumettre(donnees).subscribe({
      next: (ev) => {
        if (ev.type === HttpEventType.UploadProgress && ev.total) {
          this.progression.set(Math.round((ev.loaded / ev.total) * 100));
        }
        if (ev.type === HttpEventType.Response && ev.body) {
          this.envoi.set(false);
          this.cree.set(ev.body);
          sessionStorage.removeItem(CLE_BROUILLON);
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }
      },
      error: (e: ErreurApi) => {
        this.envoi.set(false);
        this.erreurGenerale.set(e.erreur);
        if (e.champs) {
          const erreurs: Record<string, string> = {};
          let premiere = 3;
          for (const [champ, messages] of Object.entries(e.champs)) {
            const cle = { sous_categorie: 'sousCategorie', adresse_manuelle: 'adresse', __all__: 'position', latitude: 'position', longitude: 'position' }[champ] ?? champ;
            erreurs[cle] = messages[0];
            premiere = Math.min(premiere, ETAPE_DU_CHAMP[champ] ?? 3);
          }
          this.erreurs.set(erreurs);
          if (premiere < 3) this.etape.set(premiere);
        }
      },
    });
  }

  protected recommencer() {
    this.f.set({ ...VIDE });
    this.photos.set([]);
    this.video.set(null);
    this.cree.set(null);
    this.proches.set([]);
    this.etape.set(0);
    this.erreurs.set({});
  }
}
