// ==========================================
// ACTIONS DE TRAITEMENT D'UN SIGNALEMENT
// Changer de statut (note obligatoire pour une réouverture ; photo des
// travaux terminés obligatoire pour « résolu »), rejeter ou supprimer
// (motif obligatoire, inscrit au journal ; l'auteur est prévenu).
// Compact : menu déroulant (liste) ; sinon : boutons (fiche).
// Lot 6 : « Je m'en occupe » dans le menu de la liste ; rejeter et
// supprimer sont réservés à l'administrateur du service (Q18).
// Lot 6 bis : réponses types au-dessus de la note ou du motif.
// ==========================================

import { CdkMenu, CdkMenuItem, CdkMenuTrigger } from '@angular/cdk/menu';
import { ChangeDetectionStrategy, Component, computed, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ActionsPossibles, DetailGestion, ErreurApi, ReponseType, ResumeSignalement, Statut, UsageReponse } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { DepotPhotos } from '../../partage/depot-photos';
import { Dialogue } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { ChoixReponse } from '../../partage/reponses-types';

type Demande = { type: 'statut'; statut: Statut } | { type: 'rejet' } | { type: 'suppression' };

const ICONES_STATUT: Record<string, string> = {
  en_attente: 'sablier', en_cours: 'chantier', resolu: 'cercle-coche', rejete: 'interdit',
};

@Component({
  selector: 'ua-traitement',
  imports: [CdkMenu, CdkMenuItem, CdkMenuTrigger, FormsModule, Dialogue, Icone, DepotPhotos, ChoixReponse],
  template: `
    @let a = actions();
    @if (compact()) {
      <button type="button" class="btn btn-contour btn-sm" [cdkMenuTriggerFor]="menu" [attr.aria-label]="'Traiter le signalement ' + id()">
        Traiter<ua-icone nom="chevron-bas" [taille]="15" />
      </button>
      <ng-template #menu>
        <div class="menu" cdkMenu>
          @if (peutPrendre()) {
            <button cdkMenuItem type="button" class="prendre" (cdkMenuItemTriggered)="prendre()"><ua-icone nom="prendre" [taille]="17" />Je m'en occupe</button>
            @if (a.statuts_proposes.length || a.rejet_possible || a.administrer) { <hr /> }
          }
          @for (s of a.statuts_proposes; track s.code) {
            <button cdkMenuItem type="button" (cdkMenuItemTriggered)="ouvrir({ type: 'statut', statut: s })">
              <ua-icone [nom]="icone(s.code)" [taille]="17" />{{ libelleAction(s) }}
            </button>
          }
          @if (a.rejet_possible) {
            <button cdkMenuItem type="button" (cdkMenuItemTriggered)="ouvrir({ type: 'rejet' })"><ua-icone nom="interdit" [taille]="17" />Rejeter</button>
          }
          @if (a.administrer) {
            <hr />
            <button cdkMenuItem type="button" class="danger" (cdkMenuItemTriggered)="ouvrir({ type: 'suppression' })"><ua-icone nom="poubelle" [taille]="17" />Supprimer</button>
          }
          @if (!peutPrendre() && !a.statuts_proposes.length && !a.rejet_possible && !a.administrer) {
            <p class="vide">Aucune action pour vous sur ce signalement.</p>
          }
        </div>
      </ng-template>
    } @else {
      <div class="boutons">
        @for (s of a.statuts_proposes; track s.code) {
          <button type="button" class="btn btn-bloc" [class.btn-succes]="s.code === 'resolu'" [class.btn-encre]="s.code === 'en_cours'"
            [class.btn-contour]="s.code !== 'resolu' && s.code !== 'en_cours'" (click)="ouvrir({ type: 'statut', statut: s })">
            <ua-icone [nom]="icone(s.code)" [taille]="18" />{{ libelleAction(s) }}
          </button>
        }
        @if (!a.statuts_proposes.length) {
          @if (a.clore_par_agent) {
            @if (tenuPar(); as nom) {
              <p class="aide">C'est {{ nom }}, qui a le dossier, qui le passe « en cours » puis « résolu », photo à l'appui.</p>
            } @else {
              <p class="aide">C'est l'agent qui passe le dossier « en cours » puis « résolu », photo à l'appui : confiez-le à un agent du service.</p>
            }
          } @else {
            <p class="aide">Aucun changement de statut possible depuis l'état actuel.</p>
          }
        }
        @if (a.administrer) {
          <div class="secondaires">
            @if (a.rejet_possible) {
              <button type="button" class="btn btn-fantome btn-sm" (click)="ouvrir({ type: 'rejet' })"><ua-icone nom="interdit" [taille]="16" />Rejeter</button>
            }
            <button type="button" class="btn btn-fantome btn-sm danger" (click)="ouvrir({ type: 'suppression' })"><ua-icone nom="poubelle" [taille]="16" />Supprimer</button>
          </div>
        }
      </div>
    }

    <ua-dialogue [titre]="titreDialogue()" [ouvert]="!!demande()" (ouvertChange)="!$event && fermer()">
      @if (demande(); as d) {
        <form class="formulaire-dialogue" (ngSubmit)="confirmer()" novalidate>
          <p class="texte-2">
            @switch (d.type) {
              @case ('statut') {
                Le signalement <strong>« {{ titre() }} »</strong> passera au statut <strong>{{ d.statut.libelle.toLowerCase() }}</strong>.
                L'étape et votre note seront visibles publiquement dans son suivi ; l'auteur et les habitants qui l'ont confirmé sont prévenus.
              }
              @case ('rejet') {
                <strong>« {{ titre() }} »</strong> sera marqué comme rejeté et retiré des listes publiques. L'auteur est prévenu avec le motif.
              }
              @case ('suppression') {
                <strong>« {{ titre() }} »</strong> disparaîtra du site. L'auteur est prévenu avec le motif, inscrit au journal.
              }
            }
          </p>
          @if (d.type === 'statut' && d.statut.code === 'resolu' && !a.sans_reparation) {
            <div class="champ">
              <span class="etiquette">Photo des travaux terminés @if (photoRequise()) { * } @else { <span class="facultatif">(facultatif)</span> }</span>
              <ua-depot-photos [max]="4" [(fichiers)]="photos" />
              <p class="aide">Elle est publiée à côté de la photo d'origine : les habitants voient le résultat.</p>
            </div>
          }
          <div class="champ">
            <div class="entete-note">
              <label class="etiquette" for="note-{{ id() }}">
                {{ d.type === 'statut' ? 'Note' : 'Motif' }}
                @if (!texteObligatoire()) { <span class="facultatif">(facultatif)</span> } @else { * }
              </label>
              @if (usage(); as u) {
                @if (signalement(); as contexte) {
                  <ua-choix-reponse [usage]="u" [signalement]="contexte" [reponses]="reponses()" (choisi)="inserer($event)" />
                }
              }
            </div>
            <textarea id="note-{{ id() }}" class="controle" rows="3" maxlength="1000" name="texte" [(ngModel)]="texte"
              [placeholder]="placeholder()" [attr.aria-invalid]="!!erreur()"></textarea>
            @if (erreur()) { <p class="erreur-champ" role="alert">{{ erreur() }}</p> }
          </div>
          <div class="actions-dialogue">
            <button type="button" class="btn btn-fantome" (click)="fermer()">Annuler</button>
            <button type="submit" class="btn" [class.btn-danger]="d.type !== 'statut'" [class.btn-encre]="d.type === 'statut'"
              [disabled]="envoi() || (texteObligatoire() && !texte().trim()) || (photoRequise() && !photos().length)">
              @if (envoi()) { <span class="rouage"></span> }
              {{ libelleConfirmation() }}
            </button>
          </div>
        </form>
      }
    </ua-dialogue>
  `,
  styles: `
    :host { display: block; }
    .boutons { display: flex; flex-direction: column; gap: 0.5rem; }
    .secondaires { display: flex; justify-content: space-between; gap: 0.5rem; margin-top: 0.25rem; }
    .danger { color: var(--laterite-texte); }
    .menu { min-width: 220px; margin-top: 6px; padding: 0.35rem; border: 1px solid var(--trait); border-radius: var(--r-m);
      background: var(--surface); box-shadow: var(--ombre-3); animation: entree-fondu var(--d-court) var(--ease); }
    .menu hr { margin: 0.3rem 0; }
    .menu [cdkMenuItem] { display: flex; align-items: center; gap: 0.6rem; width: 100%; padding: 0.58rem 0.7rem 0.5rem; border: 0;
      border-radius: var(--r-s); background: none; font-weight: 600; text-align: left; color: var(--texte); }
    .menu [cdkMenuItem]:hover, .menu [cdkMenuItem]:focus { outline: none; background: var(--surface-2); }
    .menu .danger { color: var(--laterite-texte); }
    .menu .prendre { color: var(--mangrove-texte); }
    .menu .vide { max-width: 230px; padding: 0.5rem 0.7rem; color: var(--texte-2); font-size: var(--t-sm); }
    .formulaire-dialogue { display: flex; flex-direction: column; gap: 1rem; }
    .entete-note { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem 1rem; flex-wrap: wrap; margin-bottom: 0.35rem; }
    .entete-note .etiquette { margin: 0; }
    .formulaire-dialogue strong { color: var(--texte); }
    .actions-dialogue { display: flex; justify-content: flex-end; gap: 0.5rem; flex-wrap: wrap; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Traitement {
  readonly id = input.required<number>();
  readonly titre = input.required<string>();
  readonly actions = input.required<ActionsPossibles>();
  readonly compact = input(false);
  /** Lot 6 : « Je m'en occupe » proposé dans le menu (liste) */
  readonly peutPrendre = input(false);
  /** Lot 6 bis : de quoi remplir les réponses types ; réponses déjà connues (fiche) */
  readonly signalement = input<Pick<ResumeSignalement, 'id' | 'sous_categorie' | 'quartier' | 'commune' | 'categorie'> | null>(null);
  /** Lot 7 : agent qui tient le dossier (c'est lui qui le clôt) */
  readonly tenuPar = input<string | null>(null);
  readonly reponses = input<ReponseType[] | null>(null);

  readonly modifie = output<DetailGestion>();
  readonly supprime = output<void>();

  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);

  protected readonly demande = signal<Demande | null>(null);
  protected readonly texte = signal('');
  protected readonly envoi = signal(false);
  protected readonly erreur = signal('');
  protected readonly photos = signal<File[]>([]);

  /** « Résolu » sans photo « après » déjà enregistrée : une photo est exigée. */
  protected readonly photoRequise = computed(() => {
    const d = this.demande();
    return !!d && d.type === 'statut' && d.statut.code === 'resolu' && this.actions().photo_apres_requise;
  });

  /** Réponses types proposées : note « en cours » ou « résolu », motif de rejet ou de suppression */
  protected readonly usage = computed<UsageReponse | null>(() => {
    const d = this.demande();
    if (!d) return null;
    if (d.type !== 'statut') return 'rejet';
    return d.statut.code === 'en_cours' || d.statut.code === 'resolu' ? d.statut.code : null;
  });

  protected inserer(texte: string) {
    this.texte.update((actuel) => (actuel.trim() ? `${actuel.trimEnd()}\n${texte}` : texte));
    this.erreur.set('');
  }

  protected readonly texteObligatoire = computed(() => {
    const d = this.demande();
    return !!d && (
      d.type !== 'statut' || this.actions().note_obligatoire
      // Conduite dangereuse : la note dit ce qui a été fait (verbalisé, averti…)
      || (d.statut.code === 'resolu' && this.actions().sans_reparation)
    );
  });

  protected readonly titreDialogue = computed(() => {
    const d = this.demande();
    if (!d) return '';
    if (d.type === 'rejet') return 'Rejeter ce signalement ?';
    if (d.type === 'suppression') return 'Supprimer ce signalement ?';
    return this.libelleAction(d.statut);
  });

  protected readonly libelleConfirmation = computed(() => {
    const d = this.demande();
    if (!d) return '';
    return d.type === 'rejet' ? 'Rejeter' : d.type === 'suppression' ? 'Supprimer' : 'Confirmer';
  });

  protected readonly placeholder = computed(() => {
    const d = this.demande();
    if (!d) return '';
    if (d.type !== 'statut') return 'Ex. : doublon du signalement N° 42, hors du périmètre de la ville…';
    if (d.statut.code === 'resolu' && this.actions().sans_reparation) return 'Ex. : conducteur identifié par la police et verbalisé le 12 mars.';
    if (d.statut.code === 'resolu') return 'Ex. : conduite réparée et chaussée refaite le 12 mars.';
    if (this.actions().note_obligatoire) return 'Expliquez pourquoi ce signalement est rouvert.';
    return 'Ex. : équipe envoyée sur place, intervention prévue jeudi.';
  });

  protected icone(code: string) {
    return ICONES_STATUT[code] ?? 'aide';
  }

  protected libelleAction(s: Statut): string {
    return { en_attente: 'Remettre en attente', en_cours: 'Passer en cours', resolu: 'Marquer comme résolu', rejete: 'Rejeter' }[s.code] ?? s.libelle;
  }

  /** « Je m'en occupe » : le dossier est à moi. */
  protected async prendre() {
    try {
      const r = await firstValueFrom(this.api.priseEnCharge(this.id(), 'moi'));
      this.notifications.succes(`Vous vous occupez du N° ${this.id()}.`);
      this.modifie.emit(r);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    }
  }

  /** Ouvre la confirmation (appelable par le parent). */
  ouvrir(d: Demande) {
    this.texte.set('');
    this.erreur.set('');
    this.photos.set([]);
    this.demande.set(d);
  }

  protected fermer() {
    if (!this.envoi()) this.demande.set(null);
  }

  protected async confirmer() {
    const d = this.demande();
    if (!d || this.envoi()) return;
    if (this.photoRequise() && !this.photos().length) {
      this.erreur.set('Ajoutez une photo des travaux terminés.');
      return;
    }
    if (this.texteObligatoire() && !this.texte().trim()) {
      this.erreur.set(
        d.type !== 'statut' ? 'Indiquez le motif.'
          : d.statut.code === 'resolu' ? 'Expliquez ce qui a été fait : la note est obligatoire pour ce type de signalement.'
            : 'Une note est obligatoire pour rouvrir un signalement.',
      );
      return;
    }
    this.envoi.set(true);
    this.erreur.set('');
    try {
      if (d.type === 'statut') {
        const photos = d.statut.code === 'resolu' ? this.photos() : [];
        const r = await firstValueFrom(this.api.changerStatut(this.id(), d.statut.code, this.texte().trim(), photos));
        this.notifications.succes(`Statut mis à jour : ${d.statut.libelle.toLowerCase()}.`);
        this.modifie.emit(r);
      } else {
        const r = await firstValueFrom(this.api.moderer(this.id(), d.type, this.texte().trim()));
        if ('supprime' in r) {
          this.notifications.succes('Signalement supprimé.');
          this.supprime.emit();
        } else {
          this.notifications.succes('Signalement rejeté.');
          this.modifie.emit(r);
        }
      }
      this.demande.set(null);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
