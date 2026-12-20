// ==========================================
// TRAITER UN SIGNALEMENT (fiche de gestion)
// Le service de la catégorie agit : statut (photo « après » pour
// résolu), priorité et urgence, transfert, doublon, commentaires.
// Les autres services consultent en lecture seule.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CodePriorite, Commentaire, DetailGestion, ErreurApi, SignalementProche } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie } from '../../partage/badges';
import { Carte } from '../../partage/carte';
import { Dialogue, EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { Avatar, DateLonguePipe, NomServicePipe, TempsRelatifPipe, nomService } from '../../partage/outils';
import { ICONES_JOURNAL } from './tableau-de-bord';
import { Traitement } from './traitement';

type Fenetre = 'transfert' | 'doublon' | 'masquage' | 'contestation' | null;

@Component({
  selector: 'ua-page-gestion-signalement',
  imports: [
    RouterLink, FormsModule, BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie, Carte, Dialogue, EtatVide, MessageErreur,
    Icone, Avatar, DateLonguePipe, NomServicePipe, TempsRelatifPipe, Traitement, NgTemplateOutlet,
  ],
  templateUrl: './signalement.html',
  styleUrls: ['./gestion.scss', './signalement.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageGestionSignalement {
  readonly id = input.required<string>();

  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly iconesJournal = ICONES_JOURNAL;

  protected readonly s = signal<DetailGestion | null>(null);
  protected readonly erreur = signal<ErreurApi | null>(null);
  protected readonly photo = signal(0);

  // --- Priorité et urgence (décidées par le service) ---
  protected readonly priorite = signal<CodePriorite>('moyen');
  protected readonly urgence = signal(false);
  protected readonly envoiPriorite = signal(false);
  protected readonly prioriteModifiee = computed(() => {
    const s = this.s();
    return !!s && (s.priorite.code !== this.priorite() || s.urgence !== this.urgence());
  });

  // --- Fenêtres : transfert, doublon, masquage d'un commentaire ---
  protected readonly fenetre = signal<Fenetre>(null);
  protected readonly motif = signal('');
  protected readonly envoi = signal(false);
  protected readonly erreurFenetre = signal('');
  protected readonly cibleCategorie = signal<number | null>(null);
  protected readonly cibleSousCategorie = signal<number | null>(null);
  protected readonly original = signal<number | null>(null);
  protected readonly candidats = signal<SignalementProche[]>([]);
  protected readonly aMasquer = signal<Commentaire | null>(null);
  protected readonly masquage = signal<number | null>(null);
  /** Contestation d'une résolution : confirmer (rouvrir) ou refuser */
  protected readonly decision = signal<'confirmer' | 'refuser' | null>(null);

  // --- Vérification de la réparation par les habitants (lot 3) ---
  protected readonly reponsesActuelles = computed(() => (this.s()?.verifications ?? []).filter((v) => v.tour_actuel));
  protected readonly reponsesAnciennes = computed(() => (this.s()?.verifications ?? []).filter((v) => !v.tour_actuel));
  protected readonly contestations = computed(() =>
    this.reponsesActuelles().filter((v) => v.reponse === 'non' && v.etat === 'en_attente'),
  );
  protected readonly etoiles = [1, 2, 3, 4, 5];

  protected readonly sousCategoriesCible = computed(() => this.referentiel.categorie(this.cibleCategorie())?.sous_categories ?? []);
  protected readonly titreFenetre = computed(
    () =>
      ({
        transfert: 'Transférer à un autre service',
        doublon: 'Marquer comme doublon',
        masquage: 'Masquer ce commentaire',
        contestation: 'Trancher la contestation',
      })[this.fenetre() ?? 'transfert'],
  );

  constructor() {
    effect(() => {
      const id = Number(this.id());
      untracked(() => this.charger(id));
    });
  }

  protected async charger(id = Number(this.id())) {
    this.erreur.set(null);
    try {
      this.miseAJour(await firstValueFrom(this.api.signalementGestion(id)));
    } catch (e) {
      this.erreur.set(e as ErreurApi);
    }
  }

  protected miseAJour(s: DetailGestion) {
    this.s.set(s);
    this.priorite.set(s.priorite.code);
    this.urgence.set(s.urgence);
    if (this.photo() >= s.photos.length) this.photo.set(0);
    document.title = `N° ${s.id} ${s.titre} · UrbanAlert`;
  }

  protected async apresSuppression() {
    await this.router.navigate(['/gestion/signalements']);
  }

  // --- Priorité ---

  protected async enregistrerPriorite() {
    const s = this.s();
    if (!s) return;
    this.envoiPriorite.set(true);
    try {
      this.miseAJour(await firstValueFrom(this.api.changerPriorite(s.id, this.priorite(), this.urgence())));
      this.notifications.succes('Priorité enregistrée.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoiPriorite.set(false);
    }
  }

  // --- Signalement exemplaire (+5 points pour l'auteur à la résolution) ---

  protected readonly envoiExemplaire = signal(false);

  protected async basculerExemplaire() {
    const s = this.s();
    if (!s) return;
    this.envoiExemplaire.set(true);
    try {
      const r = await firstValueFrom(this.api.marquerExemplaire(s.id, !s.est_exemplaire));
      this.miseAJour(r);
      this.notifications.succes(r.est_exemplaire ? 'Signalement jugé exemplaire.' : "Le signalement n'est plus jugé exemplaire.");
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoiExemplaire.set(false);
    }
  }

  // --- Fenêtres ---

  protected ouvrir(fenetre: Exclude<Fenetre, null>) {
    this.motif.set('');
    this.erreurFenetre.set('');
    this.cibleCategorie.set(null);
    this.cibleSousCategorie.set(null);
    this.original.set(null);
    this.decision.set(null);
    this.fenetre.set(fenetre);
    if (fenetre === 'doublon') this.chercherCandidats();
  }

  protected fermer() {
    if (this.envoi()) return;
    this.fenetre.set(null);
    this.aMasquer.set(null);
  }

  /** Signalements ouverts tout près, même catégorie : originaux possibles. */
  private async chercherCandidats() {
    const s = this.s();
    this.candidats.set([]);
    if (!s?.position) return;
    try {
      const r = await firstValueFrom(this.api.proches(s.position.lat, s.position.lng, s.categorie.id));
      this.candidats.set(r.resultats.filter((c) => c.id !== s.id));
    } catch {
      // pas de suggestion : le numéro peut être saisi à la main
    }
  }

  protected choisirCategorie(valeur: string) {
    this.cibleCategorie.set(valeur ? Number(valeur) : null);
    this.cibleSousCategorie.set(null);
  }

  protected async confirmer() {
    const s = this.s();
    const fenetre = this.fenetre();
    if (!s || !fenetre || this.envoi()) return;
    this.erreurFenetre.set('');
    if (fenetre === 'transfert' && !this.cibleSousCategorie()) return this.erreurFenetre.set('Choisissez le type de problème.');
    if (fenetre === 'transfert' && !this.motif().trim()) return this.erreurFenetre.set('Expliquez pourquoi vous transférez.');
    if (fenetre === 'doublon' && !this.original()) return this.erreurFenetre.set('Indiquez le signalement d’origine.');
    if (fenetre === 'masquage' && !this.motif().trim()) return this.erreurFenetre.set('Indiquez le motif du masquage.');
    if (fenetre === 'contestation' && !this.decision()) return this.erreurFenetre.set('Choisissez votre décision.');
    if (fenetre === 'contestation' && !this.motif().trim()) return this.erreurFenetre.set('Expliquez votre décision : l’habitant la recevra.');

    this.envoi.set(true);
    try {
      if (fenetre === 'transfert') {
        const r = await firstValueFrom(this.api.transferer(s.id, this.cibleSousCategorie()!, this.motif().trim()));
        const service = this.referentiel.categorie(this.cibleCategorie());
        this.notifications.succes(`Transféré au ${nomService(service)}. Ses agents sont prévenus.`);
        if ('transfere' in r) {
          this.fenetre.set(null);
          await this.router.navigate(['/gestion/signalements']);
          return;
        }
        this.miseAJour(r);
      } else if (fenetre === 'doublon') {
        this.miseAJour(await firstValueFrom(this.api.marquerDoublon(s.id, this.original()!)));
        this.notifications.succes('Marqué comme doublon : l’auteur et ses soutiens ont été reportés sur l’original.');
      } else if (fenetre === 'contestation') {
        const decision = this.decision()!;
        this.miseAJour(await firstValueFrom(this.api.trancherContestation(s.id, decision, this.motif().trim())));
        this.notifications.succes(
          decision === 'confirmer'
            ? 'Contestation confirmée : le signalement est rouvert, l’habitant gagne 10 points.'
            : 'Contestation refusée : l’habitant reçoit votre motif.',
        );
      } else {
        const c = this.aMasquer();
        if (c) await this.changerMasquage(c, true, this.motif().trim());
      }
      this.fenetre.set(null);
      this.aMasquer.set(null);
    } catch (e) {
      this.erreurFenetre.set((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  // --- Commentaires : masquer (motif obligatoire, journalisé) ou rétablir ---

  protected basculerCommentaire(c: Commentaire) {
    if (c.masque) {
      this.changerMasquage(c, false, '').catch((e) => this.notifications.erreur((e as ErreurApi).erreur));
      return;
    }
    this.aMasquer.set(c);
    this.ouvrir('masquage');
  }

  private async changerMasquage(c: Commentaire, masque: boolean, motif: string) {
    this.masquage.set(c.id);
    try {
      const r = await firstValueFrom(this.api.masquerCommentaire(c.id, masque, motif));
      this.s.update((s) => (s ? { ...s, commentaires: s.commentaires.map((x) => (x.id === c.id ? { ...x, masque: r.masque } : x)) } : s));
      this.notifications.succes(r.masque ? 'Commentaire masqué au public.' : 'Commentaire de nouveau visible.');
    } finally {
      this.masquage.set(null);
    }
  }
}
