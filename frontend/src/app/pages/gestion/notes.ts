// ==========================================
// NOTES INTERNES D'UN DOSSIER (lot 6 bis)
// Petites remarques de l'équipe (« il faut une échelle », « le gardien
// ouvre après 10 h »…), jamais visibles du public ni de l'auteur.
// - L'auteur d'une note la corrige ou la supprime.
// - L'administrateur du service peut supprimer la note d'un autre (sans
//   motif, mais pas la modifier) : l'auteur est prévenu.
// Utilisé dans la fiche et dans l'aperçu de la file (compact : les 3
// dernières notes).
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, NoteInterne } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { Icone } from '../../partage/icone';
import { Avatar, DateLonguePipe, TempsRelatifPipe } from '../../partage/outils';

const NOTE_MAX = 1000;

@Component({
  selector: 'ua-notes-dossier',
  imports: [FormsModule, Icone, Avatar, DateLonguePipe, TempsRelatifPipe],
  template: `
    @if (cachees() > 0) {
      <p class="texte-3 petit plus-anciennes">{{ cachees() }} note{{ cachees() > 1 ? 's' : '' }} plus ancienne{{ cachees() > 1 ? 's' : '' }} sur la fiche.</p>
    }
    @if (affichees().length) {
      <ol class="notes">
        @for (n of affichees(); track n.id) {
          <li class="note" [class.mienne]="n.auteur?.id === moi()">
            <ua-avatar [photo]="n.auteur?.photo ?? null" [initiales]="n.auteur?.initiales ?? '?'" [taille]="28" />
            <div class="corps">
              <p class="entete">
                <strong>{{ n.auteur?.id === moi() ? 'Vous' : (n.auteur?.nom ?? 'Compte supprimé') }}</strong>
                <time class="texte-3" [attr.datetime]="n.date" [title]="n.date | dateLongue: true">{{ n.date | relatif }}</time>
                @if (n.modifiee_le) { <span class="texte-3" [title]="'Modifiée ' + (n.modifiee_le | relatif)">· modifiée</span> }
              </p>
              @if (enEdition() === n.id) {
                <form class="edition" (ngSubmit)="enregistrer(n)" novalidate>
                  <label class="lecteur-seul" [for]="'note-edition-' + n.id">Corriger la note</label>
                  <textarea class="controle" rows="2" [maxlength]="max" [id]="'note-edition-' + n.id" name="edition" [(ngModel)]="texteEdition"></textarea>
                  <div class="boutons">
                    <button type="button" class="btn btn-fantome btn-sm" (click)="enEdition.set(null)">Annuler</button>
                    <button type="submit" class="btn btn-encre btn-sm" [disabled]="envoi() || !texteEdition().trim()">Enregistrer</button>
                  </div>
                </form>
              } @else {
                <p class="texte">{{ n.texte }}</p>
                @if (aSupprimer() === n.id) {
                  <p class="confirmation" role="alert">
                    {{ n.auteur?.id === moi() ? 'Supprimer votre note ?' : 'Supprimer cette note ? ' + (n.auteur?.nom ?? 'La personne qui l’a écrite') + ' recevra une notification.' }}
                    <button type="button" class="lien danger" [disabled]="envoi()" (click)="supprimer(n)">Supprimer</button>
                    <button type="button" class="lien" (click)="aSupprimer.set(null)">Garder</button>
                  </p>
                } @else if (n.peut_modifier || n.peut_supprimer) {
                  <p class="actions">
                    @if (n.peut_modifier) {
                      <button type="button" class="lien" (click)="editer(n)"><ua-icone nom="crayon" [taille]="13" />Corriger</button>
                    }
                    @if (n.peut_supprimer) {
                      <button type="button" class="lien" (click)="aSupprimer.set(n.id)"><ua-icone nom="poubelle" [taille]="13" />Supprimer</button>
                    }
                  </p>
                }
              }
            </div>
          </li>
        }
      </ol>
    } @else {
      <p class="texte-3 petit vide">Aucune note pour l'instant. Notez ici ce qui aidera l'équipe : accès, matériel, contact sur place…</p>
    }
    <form class="ajout" (ngSubmit)="ajouter()" novalidate>
      <label class="lecteur-seul" [for]="'nouvelle-note-' + signalement()">Nouvelle note interne</label>
      <textarea class="controle" rows="2" [maxlength]="max" [id]="'nouvelle-note-' + signalement()" name="texte" [(ngModel)]="texte"
        placeholder="Ex. : il faut une échelle de 4 m."></textarea>
      <div class="pied">
        <span class="texte-3 tres-petit"><ua-icone nom="cadenas" [taille]="12" />Visible du service seulement</span>
        <button type="submit" class="btn btn-contour btn-sm" [disabled]="envoi() || !texte().trim()">
          @if (envoi()) { <span class="rouage"></span> } @else { <ua-icone nom="note" [taille]="15" /> }Ajouter
        </button>
      </div>
    </form>
  `,
  styles: `
    :host { display: block; }
    .notes { display: flex; flex-direction: column; gap: 0.75rem; margin: 0 0 0.85rem; padding: 0; list-style: none; }
    .note { display: grid; grid-template-columns: auto 1fr; gap: 0.6rem; }
    .corps { min-width: 0; padding: 0.5rem 0.7rem; border-radius: var(--r-m); background: var(--signal-pale, #fff8dc); }
    .mienne .corps { background: var(--surface-2); }
    .entete { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.2rem 0.45rem; margin: 0 0 0.15rem; font-size: var(--t-xs); }
    .entete strong { color: var(--texte); font-size: var(--t-sm); }
    .texte { margin: 0; white-space: pre-line; overflow-wrap: anywhere; font-size: var(--t-sm); }
    .actions, .confirmation { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; margin: 0.3rem 0 0; font-size: var(--t-xs); }
    .lien { display: inline-flex; align-items: center; gap: 0.25rem; padding: 0; border: 0; background: none; color: var(--texte-2); font-weight: 700; cursor: pointer; }
    .lien:hover { color: var(--encre); text-decoration: underline; }
    .lien.danger { color: var(--laterite-texte); }
    .edition { display: flex; flex-direction: column; gap: 0.4rem; margin-top: 0.25rem; }
    .boutons { display: flex; justify-content: flex-end; gap: 0.4rem; }
    .vide, .plus-anciennes { margin: 0 0 0.6rem; }
    .ajout { display: flex; flex-direction: column; gap: 0.4rem; }
    .pied { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; flex-wrap: wrap; }
    .pied span { display: inline-flex; align-items: center; gap: 0.25rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class NotesDossier {
  readonly signalement = input.required<number>();
  readonly notes = input.required<NoteInterne[]>();
  /** Aperçu : seulement les dernières notes */
  readonly limite = input<number | null>(null);
  readonly change = output<NoteInterne[]>();

  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  private readonly session = inject(Session);

  protected readonly max = NOTE_MAX;
  protected readonly texte = signal('');
  protected readonly texteEdition = signal('');
  protected readonly enEdition = signal<number | null>(null);
  protected readonly aSupprimer = signal<number | null>(null);
  protected readonly envoi = signal(false);
  protected readonly moi = computed(() => this.session.utilisateur()?.id ?? null);

  protected readonly affichees = computed(() => {
    const l = this.limite();
    return l ? this.notes().slice(-l) : this.notes();
  });
  protected readonly cachees = computed(() => this.notes().length - this.affichees().length);

  protected editer(n: NoteInterne) {
    this.aSupprimer.set(null);
    this.texteEdition.set(n.texte);
    this.enEdition.set(n.id);
  }

  protected async ajouter() {
    await this.envoyer(() => this.api.ajouterNote(this.signalement(), this.texte().trim()), 'Note ajoutée.');
    this.texte.set('');
  }

  protected async enregistrer(n: NoteInterne) {
    if (await this.envoyer(() => this.api.modifierNote(n.id, this.texteEdition().trim()), 'Note corrigée.')) {
      this.enEdition.set(null);
    }
  }

  protected async supprimer(n: NoteInterne) {
    const autre = n.auteur?.id !== this.moi();
    if (await this.envoyer(() => this.api.supprimerNote(n.id), autre ? `Note supprimée : ${n.auteur?.nom ?? 'la personne qui l’a écrite'} reçoit une notification.` : 'Note supprimée.')) {
      this.aSupprimer.set(null);
    }
  }

  private async envoyer(appel: () => ReturnType<Api['ajouterNote']>, message: string): Promise<boolean> {
    if (this.envoi()) return false;
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(appel());
      this.change.emit(r.notes);
      this.notifications.succes(message);
      return true;
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
      return false;
    } finally {
      this.envoi.set(false);
    }
  }
}
