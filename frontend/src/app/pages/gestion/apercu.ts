// ==========================================
// APERÇU D'UN DOSSIER À CÔTÉ DE LA FILE (lot 6 bis)
// Sur grand écran, un clic sur une ligne affiche le dossier ici : photo,
// description, prise en charge (Je m'en occupe, accepter / refuser une
// proposition), dernières notes de l'équipe et boutons de traitement,
// sans quitter la liste. La fiche complète reste à un clic.
// ==========================================

import { ChangeDetectionStrategy, Component, effect, inject, input, output, signal, untracked } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { DetailGestion, ErreurApi, NoteInterne, SignalementGestion } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { BadgeStatut, BadgeUrgence, PuceCategorie } from '../../partage/badges';
import { Icone } from '../../partage/icone';
import { Avatar, TempsRelatifPipe } from '../../partage/outils';
import { NotesDossier } from './notes';
import { PropositionDossier } from './proposition';
import { Traitement } from './traitement';

@Component({
  selector: 'ua-apercu-dossier',
  imports: [RouterLink, BadgeStatut, BadgeUrgence, PuceCategorie, Icone, Avatar, TempsRelatifPipe, NotesDossier, PropositionDossier, Traitement],
  template: `
    @let r = resume();
    @let d = detail();
    <header class="tete">
      <span class="texte-3 petit">N° {{ r.id }}</span>
      <button type="button" class="fermer" (click)="fermer.emit()" aria-label="Fermer l'aperçu"><ua-icone nom="croix" [taille]="18" /></button>
    </header>

    @if (d?.photos?.[0]?.url ?? r.photo; as photo) {
      <img class="photo" [src]="photo" alt="" loading="lazy" />
    }

    <h2 class="titre">{{ r.titre }}</h2>
    <div class="badges">
      <ua-statut [statut]="d?.statut ?? r.statut" />
      @if (r.urgence) { <ua-urgence /> }
      <ua-categorie [categorie]="r.categorie" [compact]="true" />
    </div>
    <p class="texte-2 petit lieu"><ua-icone nom="repere" [taille]="14" />{{ r.sous_categorie.nom }} · {{ r.quartier.nom }}, {{ r.commune.nom }}</p>
    <p class="description">{{ d?.description ?? r.extrait }}</p>
    <p class="texte-3 tres-petit">Signalé {{ r.date_creation | relatif }}@if (r.auteur && !r.anonyme) { par {{ r.auteur.username }} }</p>

    @if (erreur()) {
      <p class="erreur-champ" role="alert">{{ erreur() }}</p>
    } @else if (!d) {
      <p class="chargement texte-3 petit"><span class="rouage"></span>Chargement du dossier…</p>
    } @else {
      @if (d.prise_en_charge || d.proposition || d.refus || d.peut_prendre) {
        <section class="bloc" aria-label="Prise en charge">
          @if (d.prise_en_charge; as p) {
            <p class="qui">
              <ua-avatar [photo]="p.photo" [initiales]="p.initiales" [taille]="26" />
              <span>{{ p.id === session.utilisateur()?.id ? 'Vous vous en occupez' : 'Pris en charge par ' + p.nom }}</span>
            </p>
          }
          @if (d.proposition || d.refus) {
            <ua-proposition-dossier [dossier]="d" (modifie)="miseAJour($event)" />
          }
          @if (d.peut_prendre) {
            <button type="button" class="btn btn-encre btn-sm" [disabled]="envoi()" (click)="prendre()">
              @if (envoi()) { <span class="rouage"></span> } @else { <ua-icone nom="prendre" [taille]="16" /> }Je m’en occupe
            </button>
          }
        </section>
      }

      @if (d.actions; as actions) {
        <section class="bloc" aria-label="Traitement">
          <ua-traitement [id]="d.id" [titre]="d.titre" [actions]="actions" [signalement]="d" [reponses]="d.reponses_types"
            (modifie)="miseAJour($event)" (supprime)="change.emit()" />
        </section>
      }

      @if (d.notes; as notes) {
        <section class="bloc" aria-labelledby="apercu-notes">
          <h3 id="apercu-notes" class="sous-titre"><ua-icone nom="note" [taille]="16" />Notes de l'équipe</h3>
          <ua-notes-dossier [signalement]="d.id" [notes]="notes" [limite]="3" (change)="notesModifiees($event)" />
        </section>
      }
    }

    <a class="btn btn-contour btn-bloc ouvrir" [routerLink]="['/gestion/signalements', r.id]">
      <ua-icone nom="document" [taille]="17" />Ouvrir la fiche complète
    </a>
  `,
  styles: `
    :host { display: flex; flex-direction: column; gap: 0.7rem; padding: 1rem; }
    .tete { display: flex; align-items: center; justify-content: space-between; }
    .fermer { display: grid; place-items: center; width: 34px; height: 34px; border: 0; border-radius: var(--r-s); background: none; color: var(--texte-2); }
    .fermer:hover { background: var(--surface-2); color: var(--encre); }
    .photo { width: 100%; aspect-ratio: 16 / 10; object-fit: cover; border-radius: var(--r-m); background: var(--surface-2); }
    .titre { margin: 0; font-size: var(--t-lg); line-height: 1.25; }
    .badges { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; }
    .lieu { display: flex; align-items: center; gap: 0.3rem; margin: 0; }
    .description { margin: 0; font-size: var(--t-sm); white-space: pre-line; overflow-wrap: anywhere;
      display: -webkit-box; -webkit-line-clamp: 6; -webkit-box-orient: vertical; overflow: hidden; }
    .tres-petit { margin: 0; }
    .chargement { display: flex; align-items: center; gap: 0.5rem; }
    .bloc { display: flex; flex-direction: column; gap: 0.6rem; padding-top: 0.8rem; border-top: 1px solid var(--trait); }
    .bloc .btn-sm { align-self: flex-start; }
    .qui { display: flex; align-items: center; gap: 0.5rem; margin: 0; font-size: var(--t-sm); font-weight: 600; }
    .sous-titre { display: flex; align-items: center; gap: 0.4rem; margin: 0; font-size: var(--t-sm); }
    .ouvrir { margin-top: 0.3rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ApercuDossier {
  /** La ligne de la file (affichée tout de suite) */
  readonly resume = input.required<SignalementGestion>();
  readonly fermer = output<void>();
  /** Le dossier a changé : la file se recharge */
  readonly change = output<void>();

  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly session = inject(Session);

  protected readonly detail = signal<DetailGestion | null>(null);
  protected readonly erreur = signal('');
  protected readonly envoi = signal(false);

  constructor() {
    effect(() => {
      const id = this.resume().id;
      untracked(() => this.charger(id));
    });
  }

  private async charger(id: number) {
    if (this.detail()?.id !== id) this.detail.set(null);
    this.erreur.set('');
    try {
      const d = await firstValueFrom(this.api.signalementGestion(id));
      if (this.resume().id === id) this.detail.set(d);
    } catch (e) {
      if (this.resume().id === id) this.erreur.set((e as ErreurApi).erreur);
    }
  }

  protected miseAJour(d: DetailGestion) {
    this.detail.set(d);
    this.change.emit();
  }

  protected notesModifiees(notes: NoteInterne[]) {
    this.detail.update((d) => (d ? { ...d, notes } : d));
    this.change.emit();
  }

  protected async prendre() {
    const d = this.detail();
    if (!d || this.envoi()) return;
    this.envoi.set(true);
    try {
      this.miseAJour(await firstValueFrom(this.api.priseEnCharge(d.id, 'moi')));
      this.notifications.succes(`Vous vous occupez du N° ${d.id}.`);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
