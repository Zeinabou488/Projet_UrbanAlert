// ==========================================
// TRAITER UN SIGNALEMENT (fiche de gestion)
// Le service de la catégorie agit : statut (photo « après » pour
// résolu), priorité et urgence, transfert, doublon, commentaires ;
// lot 4 bis : suivi du responsable du dégât, vidéo, réponse officielle,
// dossier PDF. Les autres services consultent en lecture seule.
// Lot 6 : prise en charge (« Je m'en occupe », libérer, confier à un
// agent), « Je suis sur place » (position du téléphone à moins de
// 200 m) ; un agent ne voit que les actions que la question Q18 lui donne.
// Lot 6 bis : l'administrateur du service ne prend pas de dossier, il le
// propose à un agent qui accepte ou refuse ; notes de l'équipe ; réponses
// types (traitement, réponse du service).
// ==========================================

import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CodePriorite, Commentaire, DetailGestion, ErreurApi, NoteInterne, ReponseService, SignalementProche, SuiviDegat } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie } from '../../partage/badges';
import { Carte } from '../../partage/carte';
import { BlocCause, ReponsesDuService, VideoDuSignalement } from '../../partage/degats';
import { Dialogue, EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { Avatar, DateLonguePipe, NomServicePipe, TempsRelatifPipe, nomService } from '../../partage/outils';
import { ChoixReponse } from '../../partage/reponses-types';
import { libelleAgent } from './barre-selection';
import { NotesDossier } from './notes';
import { PropositionDossier } from './proposition';
import { ICONES_JOURNAL } from './tableau-de-bord';
import { Traitement } from './traitement';

type Fenetre = 'transfert' | 'doublon' | 'masquage' | 'contestation' | 'reponse' | 'mission' | null;

const SUIVI_VIDE: SuiviDegat = {
  responsable_identifie: false, vehicule_immobilise: false, reparation_payee: false,
  proces_verbal: '', montant_prejudice: null, note: '',
};

@Component({
  selector: 'ua-page-gestion-signalement',
  imports: [
    RouterLink, FormsModule, BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie, Carte, Dialogue, EtatVide, MessageErreur,
    Icone, Avatar, DateLonguePipe, NomServicePipe, TempsRelatifPipe, Traitement, NgTemplateOutlet,
    BlocCause, VideoDuSignalement, ReponsesDuService, NotesDossier, ChoixReponse, PropositionDossier,
  ],
  templateUrl: './signalement.html',
  styleUrls: ['./gestion.scss', './signalement.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageGestionSignalement {
  readonly id = input.required<string>();

  protected readonly api = inject(Api);
  protected readonly session = inject(Session);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly iconesJournal = ICONES_JOURNAL;

  protected readonly s = signal<DetailGestion | null>(null);

  // --- Lot 6 : prise en charge et « Je suis sur place » ---
  protected readonly envoiPrise = signal(false);
  protected readonly localisation = signal(false);
  protected readonly erreurSurPlace = signal('');
  /** Le compte fait partie du service qui traite ce signalement (ou l'administration générale). */
  protected readonly duService = computed(() => {
    const s = this.s();
    return !!s && (this.session.administrateur() || this.session.service()?.id === s.categorie.id);
  });
  protected readonly aMoi = computed(() => this.s()?.prise_en_charge?.id === this.session.utilisateur()?.id);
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
  protected readonly libelleAgent = libelleAgent;

  protected readonly sousCategoriesCible = computed(() => this.referentiel.categorie(this.cibleCategorie())?.sous_categories ?? []);
  protected readonly titreFenetre = computed(
    () =>
      ({
        transfert: 'Transférer à un autre service',
        doublon: 'Marquer comme doublon',
        masquage: 'Masquer ce commentaire',
        contestation: 'Trancher la contestation',
        reponse: 'Masquer cette réponse du service',
        mission: 'Refuser pour la mission',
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
    const c = s.cause;
    this.suivi.set(c ? {
      responsable_identifie: c.responsable_identifie, vehicule_immobilise: c.vehicule_immobilise, reparation_payee: c.reparation_payee,
      proces_verbal: c.suivi?.proces_verbal ?? '', montant_prejudice: c.suivi?.montant_prejudice ?? null, note: c.suivi?.note ?? '',
    } : { ...SUIVI_VIDE });
    if (this.photo() >= s.photos.length) this.photo.set(0);
    document.title = `N° ${s.id} ${s.titre} · UrbanAlert`;
  }

  protected async apresSuppression() {
    await this.router.navigate(['/gestion/signalements']);
  }

  // --- Lot 6 : prise en charge ---

  /** membre : 'moi' (« Je m'en occupe »), null (libérer) ou un membre du service (confier). */
  protected async attribuer(membre: 'moi' | number | null) {
    const s = this.s();
    if (!s || this.envoiPrise()) return;
    this.envoiPrise.set(true);
    try {
      const r = await firstValueFrom(this.api.priseEnCharge(s.id, membre));
      this.miseAJour(r);
      const p = r.prise_en_charge;
      this.notifications.succes(
        r.message ?? (
          membre === null ? (p ? 'Dossier rendu.' : 'Dossier remis dans la file du service.')
            : membre === 'moi' ? 'C’est noté : vous vous occupez de ce signalement.'
              : `Dossier proposé à ${r.proposition?.nom ?? 'l’agent'}, qui doit l’accepter.`
        ),
      );
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoiPrise.set(false);
    }
  }

  protected notesModifiees(notes: NoteInterne[]) {
    this.s.update((s) => (s ? { ...s, notes } : s));
  }

  protected confier(evenement: Event) {
    const select = evenement.target as HTMLSelectElement;
    const valeur = select.value;
    select.value = '';
    if (valeur) void this.attribuer(Number(valeur));
  }

  /** « Je suis sur place » : la position du téléphone est vérifiée par le serveur (moins de 200 m). */
  protected surPlace() {
    const s = this.s();
    if (!s || this.localisation()) return;
    this.erreurSurPlace.set('');
    if (!('geolocation' in navigator)) {
      this.erreurSurPlace.set('Ce navigateur ne donne pas la position : ouvrez la fiche sur votre téléphone.');
      return;
    }
    this.localisation.set(true);
    navigator.geolocation.getCurrentPosition(
      async (position) => {
        try {
          const r = await firstValueFrom(this.api.surPlace(s.id, position.coords.latitude, position.coords.longitude));
          this.miseAJour(r);
          this.notifications.succes(r.message ?? 'Présence enregistrée.');
        } catch (e) {
          this.erreurSurPlace.set((e as ErreurApi).erreur);
        } finally {
          this.localisation.set(false);
        }
      },
      (erreur) => {
        this.localisation.set(false);
        this.erreurSurPlace.set(
          erreur.code === erreur.PERMISSION_DENIED
            ? 'Autorisez la localisation pour ce site dans les réglages du téléphone, puis réessayez.'
            : 'Position introuvable. Sortez à découvert ou activez le GPS, puis réessayez.',
        );
      },
      { enableHighAccuracy: true, timeout: 15000, maximumAge: 30000 },
    );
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

  // --- Lot 7 : un simple avis « toujours là » devient une contestation ---

  protected readonly envoiAvis = signal(false);

  protected async retenirAvis(verification: number) {
    const s = this.s();
    if (!s) return;
    this.envoiAvis.set(true);
    try {
      this.miseAJour(await firstValueFrom(this.api.retenirAvis(s.id, verification)));
      this.notifications.succes('Avis transformé en contestation : tranchez-la après vérification.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoiAvis.set(false);
    }
  }

  // --- Lot 4 bis : suivi « casseur-payeur » du responsable ---

  protected readonly suivi = signal<SuiviDegat>({ ...SUIVI_VIDE });
  protected readonly envoiSuivi = signal(false);
  protected readonly erreurSuivi = signal('');

  protected majSuivi<K extends keyof SuiviDegat>(cle: K, valeur: SuiviDegat[K]) {
    this.suivi.update((v) => {
      const suite = { ...v, [cle]: valeur };
      // Une réparation payée suppose un responsable identifié
      if (cle === 'reparation_payee' && valeur) suite.responsable_identifie = true;
      return suite;
    });
    this.erreurSuivi.set('');
  }

  protected async enregistrerSuivi() {
    const s = this.s();
    if (!s || this.envoiSuivi()) return;
    const v = this.suivi();
    const deja = s.cause?.responsable_identifie ?? false;
    this.envoiSuivi.set(true);
    this.erreurSuivi.set('');
    try {
      this.miseAJour(await firstValueFrom(this.api.enregistrerSuivi(s.id, {
        ...v, proces_verbal: v.proces_verbal.trim(), note: v.note.trim(),
      })));
      this.notifications.succes(
        v.responsable_identifie && !deja
          ? 'Responsable identifié : l’auteur reçoit 10 points et un message de remerciement.'
          : 'Suivi enregistré.',
      );
    } catch (e) {
      this.erreurSuivi.set((e as ErreurApi).erreur);
    } finally {
      this.envoiSuivi.set(false);
    }
  }

  // --- Lot 4 bis : vidéo publique après validation ---

  protected readonly envoiVideo = signal(false);

  protected async basculerVideo() {
    const s = this.s();
    if (!s?.video || this.envoiVideo()) return;
    this.envoiVideo.set(true);
    try {
      const r = await firstValueFrom(this.api.publierVideo(s.id, !s.video.publique));
      this.miseAJour(r);
      this.notifications.succes(r.video?.publique ? 'Vidéo validée : elle est visible de tous.' : 'Vidéo retirée du public.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoiVideo.set(false);
    }
  }

  // --- Lot 4 bis : réponse officielle du service ---

  protected readonly texteReponse = signal('');
  protected readonly envoiReponse = signal(false);
  protected readonly erreurReponse = signal('');
  protected readonly reponseAMasquer = signal<ReponseService | null>(null);

  protected async publierReponse() {
    const s = this.s();
    const texte = this.texteReponse().trim();
    if (!s || this.envoiReponse()) return;
    if (texte.length < 10) return this.erreurReponse.set('Écrivez une réponse d’au moins 10 caractères.');
    this.envoiReponse.set(true);
    this.erreurReponse.set('');
    try {
      this.miseAJour(await firstValueFrom(this.api.repondreService(s.id, texte)));
      this.texteReponse.set('');
      this.notifications.succes('Réponse publiée sur la fiche. L’auteur et les habitants qui suivent ce signalement sont prévenus.');
    } catch (e) {
      this.erreurReponse.set((e as ErreurApi).erreur);
    } finally {
      this.envoiReponse.set(false);
    }
  }

  /** L'administrateur général masque (motif obligatoire) ou rétablit une réponse */
  protected basculerReponse(r: ReponseService) {
    if (r.masquee) {
      firstValueFrom(this.api.masquerReponse(r.id, false, ''))
        .then((d) => { this.miseAJour(d); this.notifications.succes('Réponse de nouveau visible.'); })
        .catch((e) => this.notifications.erreur((e as ErreurApi).erreur));
      return;
    }
    this.reponseAMasquer.set(r);
    this.ouvrir('reponse');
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
    this.reponseAMasquer.set(null);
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
    if ((fenetre === 'masquage' || fenetre === 'reponse') && !this.motif().trim()) return this.erreurFenetre.set('Indiquez le motif du masquage.');
    if (fenetre === 'contestation' && !this.decision()) return this.erreurFenetre.set('Choisissez votre décision.');
    if (fenetre === 'contestation' && !this.motif().trim()) return this.erreurFenetre.set('Expliquez votre décision : l’habitant la recevra.');
    if (fenetre === 'mission' && this.motif().trim().length < 5) return this.erreurFenetre.set('Indiquez le motif du refus (5 caractères au moins).');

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
      } else if (fenetre === 'mission') {
        const r = await firstValueFrom(this.api.deciderContribution(s.mission!.id!, 'refuser', this.motif().trim()));
        this.notifications.succes(r.message);
        await this.charger(s.id);
      } else if (fenetre === 'reponse') {
        const r = this.reponseAMasquer();
        if (r) this.miseAJour(await firstValueFrom(this.api.masquerReponse(r.id, true, this.motif().trim())));
        this.notifications.succes('Réponse masquée au public. Le motif est inscrit au journal.');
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

  // --- Lot 5 : signalement envoyé pour une mission ---

  protected async validerMission() {
    const s = this.s();
    if (!s?.mission?.id || this.envoi()) return;
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.deciderContribution(s.mission.id, 'valider'));
      this.notifications.succes(r.message);
      await this.charger(s.id);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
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
