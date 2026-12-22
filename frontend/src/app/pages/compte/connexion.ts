// ==========================================
// CONNEXION
// ==========================================

import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { Icone } from '../../partage/icone';
import { CadreCompte, ErreursFormulaire, suiteSure } from './cadre';

@Component({
  selector: 'ua-page-connexion',
  imports: [FormsModule, RouterLink, CadreCompte, Icone],
  template: `
    <ua-cadre-compte titre="Se connecter" sousTitre="Retrouvez vos signalements et suivez leur traitement." icone="connexion">
      <form class="pile" (ngSubmit)="valider()" novalidate>
        @if (erreurs.generale()) {
          <div class="alerte" [class.info]="erreurs.code() === 'email_non_verifie'" role="alert" animate.enter="entree-fondu">
            <ua-icone [nom]="erreurs.code() === 'email_non_verifie' ? 'mail' : 'alerte'" [taille]="18" />
            <div>
              <p>{{ erreurs.generale() }}</p>
              @if (erreurs.code() === 'email_non_verifie') {
                <a routerLink="/compte/renvoyer-confirmation">Recevoir un nouveau lien de confirmation</a>
              }
            </div>
          </div>
        }

        <div class="champ">
          <label class="etiquette" for="username">Nom d'utilisateur</label>
          <input id="username" class="controle" name="username" autocomplete="username" required autofocus
            [(ngModel)]="username" [attr.aria-invalid]="!!erreurs.champ('username')" />
          @if (erreurs.champ('username')) { <p class="erreur-champ">{{ erreurs.champ('username') }}</p> }
        </div>

        <div class="champ">
          <div class="ligne-etiquette">
            <label class="etiquette" for="password">Mot de passe</label>
            <a routerLink="/mot-de-passe-oublie" class="petit">Mot de passe oublié ?</a>
          </div>
          <div class="mot-de-passe">
            <input id="password" class="controle" name="password" autocomplete="current-password" required
              [type]="visible() ? 'text' : 'password'" [(ngModel)]="password" [attr.aria-invalid]="!!erreurs.champ('password')" />
            <button type="button" class="voir" (click)="visible.set(!visible())" [attr.aria-label]="visible() ? 'Masquer le mot de passe' : 'Afficher le mot de passe'">
              <ua-icone [nom]="visible() ? 'oeil-barre' : 'oeil'" [taille]="18" />
            </button>
          </div>
          @if (erreurs.champ('password')) { <p class="erreur-champ">{{ erreurs.champ('password') }}</p> }
        </div>

        <button type="submit" class="btn btn-encre btn-lg btn-bloc" [disabled]="envoi()">
          @if (envoi()) { <span class="rouage"></span> } Se connecter
        </button>
      </form>

      <p pied>Pas encore de compte ? <a routerLink="/inscription" [queryParams]="suite() ? { suite: suite() } : {}"><strong>Créer un compte</strong></a></p>
    </ua-cadre-compte>
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageConnexion {
  /** ?suite=/page : où revenir après connexion. */
  readonly suite = input<string>();

  private readonly session = inject(Session);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);

  protected readonly username = signal('');
  protected readonly password = signal('');
  protected readonly visible = signal(false);
  protected readonly envoi = signal(false);
  protected readonly erreurs = new ErreursFormulaire();

  protected async valider() {
    this.erreurs.effacer();
    if (!this.username().trim() || !this.password()) {
      this.erreurs.charger({ erreur: 'Indiquez votre nom d’utilisateur et votre mot de passe.' });
      return;
    }
    this.envoi.set(true);
    try {
      const u = await this.session.connexion(this.username().trim(), this.password());
      this.notifications.succes(`Bienvenue, ${u.prenom || u.username} !`);
      await this.router.navigateByUrl(suiteSure(this.suite()) ?? (u.est_gestionnaire ? '/gestion' : '/'));
    } catch (e) {
      this.erreurs.charger(e);
      this.password.set('');
    } finally {
      this.envoi.set(false);
    }
  }
}
