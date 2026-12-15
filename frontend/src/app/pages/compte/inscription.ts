// ==========================================
// INSCRIPTION
// Le compte est actif après confirmation de l'adresse email.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Icone } from '../../partage/icone';
import { Avatar } from '../../partage/outils';
import { CadreCompte, ErreursFormulaire } from './cadre';

/** Note de 0 à 4, indicative (le serveur applique les vraies règles). */
export function robustesse(mdp: string): number {
  if (!mdp) return 0;
  let points = 0;
  if (mdp.length >= 8) points++;
  if (mdp.length >= 12) points++;
  if (/[a-z]/.test(mdp) && /[A-Z]/.test(mdp)) points++;
  if (/\d/.test(mdp) && /[^\w]/.test(mdp)) points++;
  return Math.max(1, points);
}

export const LIBELLES_ROBUSTESSE = ['', 'Trop faible', 'Moyen', 'Bon', 'Excellent'];

@Component({
  selector: 'ua-page-inscription',
  imports: [FormsModule, RouterLink, CadreCompte, Icone, Avatar],
  template: `
    @if (envoyeA(); as email) {
      <ua-cadre-compte titre="Vérifiez votre boîte mail" icone="mail" ton="info">
        <p class="texte-compte">Nous avons envoyé un lien de confirmation à <strong>{{ email }}</strong>. Cliquez dessus pour activer votre compte, puis connectez-vous.</p>
        <p class="texte-compte petit">Rien reçu après quelques minutes ? Regardez dans les courriers indésirables.</p>
        <div class="actions-centre">
          <a routerLink="/connexion" class="btn btn-encre btn-lg btn-bloc">Aller à la connexion</a>
          <a routerLink="/compte/renvoyer-confirmation" class="btn btn-fantome btn-bloc">Renvoyer le lien</a>
        </div>
      </ua-cadre-compte>
    } @else {
      <ua-cadre-compte titre="Créer un compte" sousTitre="Suivez vos signalements et confirmez ceux de vos voisins." icone="inscription" [large]="true">
        <form class="pile" (ngSubmit)="valider()" novalidate>
          @if (erreurs.generale()) {
            <div class="alerte" role="alert" animate.enter="entree-fondu"><ua-icone nom="alerte" [taille]="18" /><p>{{ erreurs.generale() }}</p></div>
          }

          <div class="photo-choix">
            <ua-avatar [photo]="apercu()" [initiales]="initiales()" [taille]="64" />
            <div>
              <label class="btn btn-contour btn-sm">
                <ua-icone nom="photo" [taille]="16" />{{ photo() ? 'Changer la photo' : 'Ajouter une photo' }}
                <input type="file" accept="image/jpeg,image/png,image/webp" class="lecteur-seul" (change)="choisirPhoto($event)" />
              </label>
              <p class="aide">Facultatif · 2 Mo maximum</p>
              @if (erreurs.champ('photo_profil')) { <p class="erreur-champ">{{ erreurs.champ('photo_profil') }}</p> }
            </div>
          </div>

          <div class="champ">
            <label class="etiquette" for="username">Nom d'utilisateur *</label>
            <input id="username" class="controle" name="username" autocomplete="username" maxlength="150" required
              [(ngModel)]="username" (ngModelChange)="erreurs.effacer('username')" [attr.aria-invalid]="!!erreurs.champ('username')" />
            @if (erreurs.champ('username')) { <p class="erreur-champ">{{ erreurs.champ('username') }}</p> }
            @else { <p class="aide">Visible publiquement. Lettres, chiffres et &#64; . + - _ uniquement.</p> }
          </div>

          <div class="deux">
            <div class="champ">
              <label class="etiquette" for="email">Email *</label>
              <input id="email" type="email" class="controle" name="email" autocomplete="email" required
                [(ngModel)]="email" (ngModelChange)="erreurs.effacer('email')" [attr.aria-invalid]="!!erreurs.champ('email')" />
              @if (erreurs.champ('email')) { <p class="erreur-champ">{{ erreurs.champ('email') }}</p> }
            </div>
            <div class="champ">
              <label class="etiquette" for="telephone">Téléphone *</label>
              <input id="telephone" type="tel" class="controle" name="telephone" autocomplete="tel" placeholder="+224 6XX XX XX XX" required
                [(ngModel)]="telephone" (ngModelChange)="erreurs.effacer('telephone')" [attr.aria-invalid]="!!erreurs.champ('telephone')" />
              @if (erreurs.champ('telephone')) { <p class="erreur-champ">{{ erreurs.champ('telephone') }}</p> }
            </div>
          </div>

          <div class="champ">
            <label class="etiquette" for="password1">Mot de passe *</label>
            <div class="mot-de-passe">
              <input id="password1" class="controle" name="password1" autocomplete="new-password" required
                [type]="visible() ? 'text' : 'password'" [(ngModel)]="password1" (ngModelChange)="erreurs.effacer('password1')"
                [attr.aria-invalid]="!!erreurs.champ('password1')" aria-describedby="force-mdp" />
              <button type="button" class="voir" (click)="visible.set(!visible())" [attr.aria-label]="visible() ? 'Masquer le mot de passe' : 'Afficher le mot de passe'">
                <ua-icone [nom]="visible() ? 'oeil-barre' : 'oeil'" [taille]="18" />
              </button>
            </div>
            @if (password1()) {
              <div class="force" [attr.data-niveau]="force()" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
            }
            @if (erreurs.champ('password1')) { <p class="erreur-champ">{{ erreurs.champ('password1') }}</p> }
            @else {
              <p class="aide" id="force-mdp">
                @if (password1()) { {{ libelles[force()] }} · } 8 caractères minimum, pas uniquement des chiffres.
              </p>
            }
          </div>

          <div class="champ">
            <label class="etiquette" for="password2">Confirmez le mot de passe *</label>
            <input id="password2" class="controle" name="password2" autocomplete="new-password" required
              [type]="visible() ? 'text' : 'password'" [(ngModel)]="password2" (ngModelChange)="erreurs.effacer('password2')"
              [attr.aria-invalid]="!!erreurs.champ('password2') || (!!password2() && password2() !== password1())" />
            @if (erreurs.champ('password2')) { <p class="erreur-champ">{{ erreurs.champ('password2') }}</p> }
            @else if (password2() && password2() !== password1()) { <p class="erreur-champ">Les deux mots de passe ne correspondent pas.</p> }
          </div>

          <button type="submit" class="btn btn-encre btn-lg btn-bloc" [disabled]="envoi()">
            @if (envoi()) { <span class="rouage"></span> } Créer mon compte
          </button>
        </form>

        <p pied>Déjà inscrit ? <a routerLink="/connexion"><strong>Se connecter</strong></a></p>
      </ua-cadre-compte>
    }
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageInscription {
  private readonly api = inject(Api);

  protected readonly username = signal('');
  protected readonly email = signal('');
  protected readonly telephone = signal('');
  protected readonly password1 = signal('');
  protected readonly password2 = signal('');
  protected readonly photo = signal<File | null>(null);
  protected readonly apercu = signal<string | null>(null);
  protected readonly visible = signal(false);
  protected readonly envoi = signal(false);
  protected readonly envoyeA = signal<string | null>(null);
  protected readonly erreurs = new ErreursFormulaire();
  protected readonly libelles = LIBELLES_ROBUSTESSE;

  protected readonly force = computed(() => robustesse(this.password1()));
  protected readonly initiales = computed(() => this.username().slice(0, 2).toUpperCase() || '?');

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      const url = this.apercu();
      if (url) URL.revokeObjectURL(url);
    });
  }

  protected choisirPhoto(e: Event) {
    const fichier = (e.target as HTMLInputElement).files?.[0] ?? null;
    const ancien = this.apercu();
    if (ancien) URL.revokeObjectURL(ancien);
    this.photo.set(fichier);
    this.apercu.set(fichier ? URL.createObjectURL(fichier) : null);
    this.erreurs.effacer('photo_profil');
  }

  protected async valider() {
    this.erreurs.effacer();
    if (this.password1() !== this.password2()) return;
    const donnees = new FormData();
    donnees.append('username', this.username().trim());
    donnees.append('email', this.email().trim());
    donnees.append('telephone', this.telephone().trim());
    donnees.append('password1', this.password1());
    donnees.append('password2', this.password2());
    const photo = this.photo();
    if (photo) donnees.append('photo_profil', photo, photo.name);

    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.inscription(donnees));
      this.envoyeA.set(r.email);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (e) {
      this.erreurs.charger(e);
    } finally {
      this.envoi.set(false);
    }
  }
}
