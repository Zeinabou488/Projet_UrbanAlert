// ==========================================
// DÉTAIL D'UN SIGNALEMENT
// Photos, description, suivi du statut, « Moi aussi », commentaires.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { DetailPublic, ErreurApi, VerificationPublique } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie } from '../../partage/badges';
import { Carte } from '../../partage/carte';
import { Dialogue, EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { Aimant, Apparition, Pointeur } from '../../partage/animations';
import { Avatar, DateLonguePipe, PlurielPipe, TempsRelatifPipe } from '../../partage/outils';
import { BlocCause, ReponsesDuService, VideoDuSignalement } from '../../partage/degats';
import { BlocVerification } from './verification';

@Component({
  selector: 'ua-page-detail',
  imports: [
    RouterLink, FormsModule, BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie, Carte, Dialogue, EtatVide,
    MessageErreur, Icone, BadgeNiveau, Avatar, DateLonguePipe, PlurielPipe, TempsRelatifPipe, Aimant, Apparition, Pointeur,
    BlocVerification, BlocCause, VideoDuSignalement, ReponsesDuService,
  ],
  templateUrl: './detail.html',
  styleUrl: './detail.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageDetail {
  /** Paramètre :id de l'adresse. */
  readonly id = input.required<string>();
  /** Détail déjà chargé par le résolveur de la route (null en cas d'erreur). */
  readonly precharge = input<DetailPublic | null>(null);

  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);
  protected readonly session = inject(Session);

  protected readonly s = signal<DetailPublic | null>(null);
  protected readonly erreur = signal<ErreurApi | null>(null);
  protected readonly vote = signal(false);
  protected readonly bond = signal(0);
  /** Angles des étincelles qui jaillissent du bouton « Moi aussi ». */
  protected readonly rayons = [0, 45, 90, 135, 180, 225, 270, 315];

  protected readonly photoActive = signal(0);
  protected readonly visionneuse = signal(false);

  protected readonly commentaire = signal('');
  protected readonly envoiCommentaire = signal(false);
  protected readonly erreurCommentaire = signal('');
  protected readonly aSupprimer = signal<number | null>(null);

  protected readonly suite = computed(() => `/signalements/${this.id()}`);
  protected readonly etapes = computed(() => [...(this.s()?.historique ?? [])].reverse());

  constructor() {
    effect(() => {
      const id = Number(this.id());
      const precharge = this.precharge();
      untracked(() => (precharge?.id === id ? this.afficher(precharge) : this.charger(id)));
    });
  }

  protected async charger(id = Number(this.id())) {
    this.erreur.set(null);
    if (!Number.isInteger(id) || id <= 0) {
      this.erreur.set({ erreur: 'Ce signalement est introuvable.', statut: 404 });
      return;
    }
    try {
      this.afficher(await firstValueFrom(this.api.signalement(id)));
    } catch (e) {
      this.erreur.set(e as ErreurApi);
    }
  }

  private afficher(s: DetailPublic) {
    this.erreur.set(null);
    this.s.set(s);
    this.photoActive.set(0);
    document.title = `${s.titre} · UrbanAlert`;
  }

  protected async voter() {
    const s = this.s();
    if (!s || this.vote()) return;
    if (!this.session.connecte()) {
      this.router.navigate(['/connexion'], { queryParams: { suite: this.suite() } });
      return;
    }
    // Mise à jour immédiate, corrigée par la réponse du serveur
    const avant = { a_vote: s.a_vote, nb_votes: s.nb_votes };
    this.s.set({ ...s, a_vote: !s.a_vote, nb_votes: s.nb_votes + (s.a_vote ? -1 : 1) });
    this.bond.update((n) => n + 1);
    this.vote.set(true);
    try {
      const r = await firstValueFrom(this.api.voter(s.id));
      this.s.update((x) => (x ? { ...x, ...r } : x));
      if (r.a_vote) this.notifications.succes('Merci ! Votre confirmation fait remonter ce signalement.');
    } catch (e) {
      this.s.update((x) => (x ? { ...x, ...avant } : x));
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.vote.set(false);
    }
  }

  protected async commenter() {
    const s = this.s();
    const contenu = this.commentaire().trim();
    if (!s || !contenu) return;
    this.envoiCommentaire.set(true);
    this.erreurCommentaire.set('');
    try {
      const c = await firstValueFrom(this.api.commenter(s.id, contenu));
      this.s.update((x) => (x ? { ...x, commentaires: [...x.commentaires, c], nb_commentaires: x.nb_commentaires + 1 } : x));
      this.commentaire.set('');
      this.notifications.succes('Commentaire publié.');
    } catch (e) {
      const err = e as ErreurApi;
      this.erreurCommentaire.set(err.champs?.['contenu']?.[0] ?? err.erreur);
    } finally {
      this.envoiCommentaire.set(false);
    }
  }

  protected async supprimerCommentaire() {
    const id = this.aSupprimer();
    if (id === null) return;
    this.aSupprimer.set(null);
    try {
      await firstValueFrom(this.api.supprimerCommentaire(id));
      this.s.update((x) =>
        x ? { ...x, commentaires: x.commentaires.filter((c) => c.id !== id), nb_commentaires: x.nb_commentaires - 1 } : x,
      );
      this.notifications.succes('Commentaire supprimé.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    }
  }

  protected ouvrirPhoto(i: number) {
    this.photoActive.set(i);
    this.visionneuse.set(true);
  }

  protected photoSuivante(pas: number) {
    const n = this.s()?.photos.length ?? 0;
    if (n) this.photoActive.update((i) => (i + pas + n) % n);
  }

  // --- Lot 7 : partage et suivi ---

  /** Partage du téléphone (menu du système), s'il existe */
  protected readonly partageNatif = typeof navigator !== 'undefined' && 'share' in navigator;
  protected readonly envoiSuivi = signal(false);

  private adresse(): string {
    return `${location.origin}/signalements/${this.s()?.id ?? ''}`;
  }

  /** Message WhatsApp prêt à envoyer : titre, quartier et lien */
  protected readonly lienWhatsapp = computed(() => {
    const s = this.s();
    if (!s) return '';
    const texte = `${s.titre} (${s.quartier.nom}, ${s.commune.nom}) : signalé sur UrbanAlert. Confirmez-le si vous l'avez vu, ou suivez sa résolution : ${this.adresse()}`;
    return `https://wa.me/?text=${encodeURIComponent(texte)}`;
  });

  /** Facebook lit l'aperçu (photo, titre, quartier, statut) écrit par Django dans la page */
  protected readonly lienFacebook = computed(() =>
    this.s() ? `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(this.adresse())}` : '',
  );

  protected async partager() {
    const s = this.s();
    if (!s || !navigator.share) return;
    try {
      await navigator.share({ title: s.titre, text: `Signalement UrbanAlert : ${s.titre}`, url: this.adresse() });
    } catch {
      /* partage annulé */
    }
  }

  protected async copierLien() {
    try {
      await navigator.clipboard.writeText(this.adresse());
      this.notifications.succes('Lien copié : collez-le dans un message.');
    } catch {
      this.notifications.erreur('Copie impossible : copiez l’adresse depuis la barre du navigateur.');
    }
  }

  protected async basculerSuivi() {
    const s = this.s();
    if (!s?.suivi || this.envoiSuivi()) return;
    this.envoiSuivi.set(true);
    try {
      const r = await firstValueFrom(this.api.suivre(s.id, !s.suivi.suit));
      this.s.update((x) => (x ? { ...x, suivi: r.suivi } : x));
      this.notifications.succes(r.suivi.suit
        ? 'Vous suivez ce signalement : une notification vous arrive à chaque étape.'
        : 'Vous ne suivez plus ce signalement.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoiSuivi.set(false);
    }
  }

  /** Réponse à « Est-ce vraiment réparé ? » enregistrée : le bloc se met à jour. */
  protected verificationMiseAJour(verification: VerificationPublique) {
    this.s.update((s) => (s ? { ...s, verification } : s));
  }

}
