// ==========================================
// SIGNALER UN PROBLÈME : assistant en 4 étapes
// Quoi → Où → Détails → Vérification. Le brouillon (sans les photos)
// est gardé dans l'onglet : un rechargement ne fait rien perdre.
// ==========================================

import { HttpEventType } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, ElementRef, computed, effect, inject, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { Api } from '../../core/api';
import { CodePriorite, ErreurApi, Position } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Carte } from '../../partage/carte';
import { DepotPhotos } from '../../partage/depot-photos';
import { Pointeur } from '../../partage/animations';
import { Icone, iconeCategorie } from '../../partage/icone';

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
  priorite: CodePriorite;
  urgence: boolean;
  anonyme: boolean;
}

const VIDE: Brouillon = {
  categorie: null, sousCategorie: null, titre: '', description: '', commune: null, quartier: null,
  adresse: '', position: null, priorite: 'moyen', urgence: false, anonyme: false,
};

/** Champ du serveur → étape où il se corrige. */
const ETAPE_DU_CHAMP: Record<string, number> = {
  sous_categorie: 0, titre: 0, description: 0, quartier: 1, latitude: 1, longitude: 1, adresse_manuelle: 1, __all__: 1,
  photos: 2, priorite: 2, est_urgence: 2, est_anonyme: 2,
};

@Component({
  selector: 'ua-page-signaler',
  imports: [RouterLink, FormsModule, Carte, DepotPhotos, Icone, Pointeur],
  templateUrl: './signaler.html',
  styleUrl: './signaler.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageSignaler {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly session = inject(Session);
  private readonly haut = viewChild<ElementRef<HTMLElement>>('haut');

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
    c: ['#ffc21a', '#12805c', '#d2401e', '#2563c9', '#0f2a3d'][i % 5],
    rond: i % 3 === 0,
  }));
  protected readonly f = signal<Brouillon>(this.lireBrouillon());
  protected readonly photos = signal<File[]>([]);
  protected readonly siteWeb = signal('');

  protected readonly erreurs = signal<Record<string, string>>({});
  protected readonly erreurGenerale = signal('');
  protected readonly envoi = signal(false);
  protected readonly progression = signal(0);
  protected readonly cree = signal<number | null>(null);
  protected readonly localisation = signal<'inactif' | 'recherche' | 'refus'>('inactif');

  protected readonly iconeCat = iconeCategorie;

  protected readonly categorie = computed(() => this.referentiel.categorie(this.f().categorie));
  protected readonly sousCategories = computed(() => this.categorie()?.sous_categories ?? []);
  protected readonly quartiers = computed(() => this.referentiel.quartiers(this.f().commune));
  protected readonly nomSousCategorie = computed(() => this.sousCategories().find((s) => s.id === this.f().sousCategorie)?.nom ?? '');
  protected readonly nomCommune = computed(() => this.referentiel.communes().find((c) => c.id === this.f().commune)?.nom ?? '');
  protected readonly nomQuartier = computed(() => this.quartiers().find((q) => q.id === this.f().quartier)?.nom ?? '');
  protected readonly libellePriorite = computed(() => this.referentiel.priorites().find((p) => p.code === this.f().priorite)?.libelle ?? '');

  protected readonly descriptionsPriorite: Record<string, string> = {
    faible: 'Gêne mineure, peut attendre.',
    moyen: 'Gêne réelle au quotidien.',
    eleve: 'Bloque la circulation, un service ou un quartier.',
  };

  constructor() {
    effect(() => {
      try {
        sessionStorage.setItem(CLE_BROUILLON, JSON.stringify(this.f()));
      } catch {
        /* stockage indisponible (navigation privée) */
      }
    });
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
    if (this.erreurs()[cle as string]) this.erreurs.update((e) => ({ ...e, [cle]: '' }));
  }

  protected choisirCategorie(id: number) {
    if (this.f().categorie === id) return;
    this.f.update((f) => ({ ...f, categorie: id, sousCategorie: null }));
    this.erreurs.update((e) => ({ ...e, categorie: '' }));
  }

  protected choisirCommune(id: string) {
    this.f.update((f) => ({ ...f, commune: id ? Number(id) : null, quartier: null }));
  }

  // --- Localisation ---

  protected placer(position: Position) {
    this.maj('position', position);
    this.erreurs.update((e) => ({ ...e, position: '' }));
  }

  protected horsZone() {
    this.erreurs.update((e) => ({ ...e, position: 'Ce point est en dehors de Conakry. Placez le repère sur le lieu du problème.' }));
  }

  protected maPosition() {
    if (!navigator.geolocation) {
      this.localisation.set('refus');
      return;
    }
    this.localisation.set('recherche');
    navigator.geolocation.getCurrentPosition(
      (p) => {
        this.localisation.set('inactif');
        const zone = this.referentiel.donnees()?.zone;
        const { latitude: lat, longitude: lng } = p.coords;
        if (zone && (lat < zone.sud_ouest[0] || lat > zone.nord_est[0] || lng < zone.sud_ouest[1] || lng > zone.nord_est[1])) {
          this.erreurs.update((e) => ({
            ...e,
            position: 'Votre position actuelle est en dehors de Conakry. Placez le repère à la main sur la carte.',
          }));
          return;
        }
        this.placer({ lat: +lat.toFixed(6), lng: +lng.toFixed(6) });
      },
      () => this.localisation.set('refus'),
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 },
    );
  }

  // --- Navigation entre étapes ---

  private verifier(etape: number): boolean {
    const f = this.f();
    const e: Record<string, string> = {};
    if (etape === 0) {
      if (!f.categorie) e['categorie'] = 'Choisissez le type de problème.';
      else if (!f.sousCategorie) e['sousCategorie'] = 'Précisez le problème.';
      if (f.titre.trim().length < 5) e['titre'] = "Donnez un titre d'au moins 5 caractères.";
      if (f.description.trim().length < 15) e['description'] = 'Décrivez le problème en 15 caractères minimum.';
    }
    if (etape === 1) {
      if (!f.commune) e['commune'] = 'Choisissez la commune.';
      if (!f.quartier) e['quartier'] = 'Choisissez le quartier.';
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
    donnees.append('priorite', f.priorite);
    donnees.append('adresse_manuelle', f.adresse.trim());
    if (f.urgence) donnees.append('est_urgence', 'on');
    if (f.anonyme) donnees.append('est_anonyme', 'on');
    if (f.position) {
      donnees.append('latitude', String(f.position.lat));
      donnees.append('longitude', String(f.position.lng));
    }
    donnees.append('site_web', this.siteWeb());
    for (const photo of this.photos()) donnees.append('photos', photo, photo.name);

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
          this.cree.set(ev.body.id);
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
    this.cree.set(null);
    this.etape.set(0);
    this.erreurs.set({});
  }
}
