// ==========================================
// PAGES OUVERTES DEPUIS UN EMAIL
// Confirmation du compte, confirmation d'une nouvelle adresse,
// nouveau lien, mot de passe oublié, choix d'un nouveau mot de passe.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, input, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Session } from '../../core/session';
import { Icone } from '../../partage/icone';
import { CadreCompte, ErreursFormulaire } from './cadre';
import { LIBELLES_ROBUSTESSE, robustesse } from './inscription';

@Component({
  selector: 'ua-page-activation',
  imports: [RouterLink, CadreCompte],
  template: `
    @switch (etat()) {
      @case ('attente') {
        <ua-cadre-compte titre="Confirmation en cours…" icone="sablier" ton="info">
          <div class="actions-centre"><span class="rouage" style="width: 28px; height: 28px; margin: 0.5rem auto"></span></div>
        </ua-cadre-compte>
      }
      @case ('ok') {
        <ua-cadre-compte titre="Compte confirmé" sousTitre="Votre adresse email est vérifiée. Vous pouvez maintenant vous connecter." icone="cercle-coche" ton="succes">
          <div class="actions-centre"><a routerLink="/connexion" class="btn btn-encre btn-lg btn-bloc">Se connecter</a></div>
        </ua-cadre-compte>
      }
      @default {
        <ua-cadre-compte titre="Lien invalide ou expiré" sousTitre="Ce lien de confirmation a déjà servi ou n'est plus valable." icone="alerte" ton="erreur">
          <div class="actions-centre">
            <a routerLink="/compte/renvoyer-confirmation" class="btn btn-encre btn-lg btn-bloc">Recevoir un nouveau lien</a>
            <a routerLink="/connexion" class="btn btn-fantome btn-bloc">Se connecter</a>
          </div>
        </ua-cadre-compte>
      }
    }
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageActivation implements OnInit {
  readonly uid = input.required<string>();
  readonly jeton = input.required<string>();
  private readonly api = inject(Api);
  protected readonly etat = signal<'attente' | 'ok' | 'erreur'>('attente');

  async ngOnInit() {
    try {
      await firstValueFrom(this.api.activation(this.uid(), this.jeton()));
      this.etat.set('ok');
    } catch {
      this.etat.set('erreur');
    }
  }
}

@Component({
  selector: 'ua-page-confirmation-email',
  imports: [RouterLink, CadreCompte],
  template: `
    @switch (etat()) {
      @case ('attente') {
        <ua-cadre-compte titre="Confirmation en cours…" icone="sablier" ton="info">
          <div class="actions-centre"><span class="rouage" style="width: 28px; height: 28px; margin: 0.5rem auto"></span></div>
        </ua-cadre-compte>
      }
      @case ('ok') {
        <ua-cadre-compte titre="Nouvelle adresse confirmée" sousTitre="Votre compte utilise désormais cette adresse email." icone="cercle-coche" ton="succes">
          <div class="actions-centre">
            @if (session.connecte()) {
              <a routerLink="/profil" class="btn btn-encre btn-lg btn-bloc">Voir mon profil</a>
            } @else {
              <a routerLink="/connexion" class="btn btn-encre btn-lg btn-bloc">Se connecter</a>
            }
          </div>
        </ua-cadre-compte>
      }
      @default {
        <ua-cadre-compte titre="Lien invalide ou expiré" [sousTitre]="message()" icone="alerte" ton="erreur">
          <div class="actions-centre">
            <a routerLink="/profil" class="btn btn-encre btn-lg btn-bloc">Refaire la demande depuis mon profil</a>
          </div>
        </ua-cadre-compte>
      }
    }
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageConfirmationEmail implements OnInit {
  readonly jeton = input.required<string>();
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  protected readonly etat = signal<'attente' | 'ok' | 'erreur'>('attente');
  protected readonly message = signal('');

  async ngOnInit() {
    try {
      await firstValueFrom(this.api.confirmerEmail(this.jeton()));
      this.etat.set('ok');
      if (this.session.connecte()) await this.session.rafraichir();
    } catch (e) {
      this.message.set((e as { erreur?: string }).erreur ?? '');
      this.etat.set('erreur');
    }
  }
}

/** Formulaire « une adresse email » réutilisé par deux pages. */
abstract class DemandeParEmail {
  protected readonly email = signal('');
  protected readonly envoi = signal(false);
  protected readonly envoye = signal(false);
  protected readonly erreurs = new ErreursFormulaire();
  protected abstract demander(email: string): Promise<unknown>;

  protected async valider() {
    this.erreurs.effacer();
    if (!this.email().includes('@')) {
      this.erreurs.champs.set({ email: 'Indiquez une adresse email valide.' });
      return;
    }
    this.envoi.set(true);
    try {
      await this.demander(this.email().trim());
      this.envoye.set(true);
    } catch (e) {
      this.erreurs.charger(e);
    } finally {
      this.envoi.set(false);
    }
  }
}

const FORMULAIRE_EMAIL = `
  <form class="pile" (ngSubmit)="valider()" novalidate>
    @if (erreurs.generale()) {
      <div class="alerte" role="alert"><ua-icone nom="alerte" [taille]="18" /><p>{{ erreurs.generale() }}</p></div>
    }
    <div class="champ">
      <label class="etiquette" for="email">Adresse email du compte</label>
      <input id="email" type="email" class="controle" name="email" autocomplete="email" required autofocus
        [(ngModel)]="email" [attr.aria-invalid]="!!erreurs.champ('email')" />
      @if (erreurs.champ('email')) { <p class="erreur-champ">{{ erreurs.champ('email') }}</p> }
    </div>
    <button type="submit" class="btn btn-encre btn-lg btn-bloc" [disabled]="envoi()">
      @if (envoi()) { <span class="rouage"></span> } Envoyer le lien
    </button>
  </form>
`;

@Component({
  selector: 'ua-page-renvoi-activation',
  imports: [FormsModule, RouterLink, CadreCompte, Icone],
  template: `
    @if (envoye()) {
      <ua-cadre-compte titre="Lien envoyé" icone="mail" ton="info">
        <p class="texte-compte">Si un compte non confirmé utilise <strong>{{ email() }}</strong>, un nouveau lien de confirmation vient d'y être envoyé.</p>
        <div class="actions-centre"><a routerLink="/connexion" class="btn btn-encre btn-lg btn-bloc">Aller à la connexion</a></div>
      </ua-cadre-compte>
    } @else {
      <ua-cadre-compte titre="Nouveau lien de confirmation" sousTitre="Le lien reçu à l'inscription a expiré ? Recevez-en un nouveau." icone="mail">
        ${FORMULAIRE_EMAIL}
        <p pied><a routerLink="/connexion">Retour à la connexion</a></p>
      </ua-cadre-compte>
    }
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageRenvoiActivation extends DemandeParEmail {
  private readonly api = inject(Api);
  protected demander(email: string) {
    return firstValueFrom(this.api.renvoyerActivation(email));
  }
}

@Component({
  selector: 'ua-page-mot-de-passe-oublie',
  imports: [FormsModule, RouterLink, CadreCompte, Icone],
  template: `
    @if (envoye()) {
      <ua-cadre-compte titre="Vérifiez votre boîte mail" icone="mail" ton="info">
        <p class="texte-compte">Si un compte utilise <strong>{{ email() }}</strong>, vous allez recevoir un lien pour choisir un nouveau mot de passe. Il reste valable quelques jours.</p>
        <div class="actions-centre"><a routerLink="/connexion" class="btn btn-encre btn-lg btn-bloc">Retour à la connexion</a></div>
      </ua-cadre-compte>
    } @else {
      <ua-cadre-compte titre="Mot de passe oublié" sousTitre="Indiquez l'adresse de votre compte : nous vous enverrons un lien pour en choisir un nouveau." icone="cle">
        ${FORMULAIRE_EMAIL}
        <p pied><a routerLink="/connexion">Retour à la connexion</a></p>
      </ua-cadre-compte>
    }
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageMotDePasseOublie extends DemandeParEmail {
  private readonly api = inject(Api);
  protected demander(email: string) {
    return firstValueFrom(this.api.motDePasseOublie(email));
  }
}

@Component({
  selector: 'ua-page-nouveau-mot-de-passe',
  imports: [FormsModule, RouterLink, CadreCompte, Icone],
  template: `
    @if (fait()) {
      <ua-cadre-compte titre="Mot de passe modifié" sousTitre="Vous pouvez vous connecter avec votre nouveau mot de passe." icone="cercle-coche" ton="succes">
        <div class="actions-centre"><a routerLink="/connexion" class="btn btn-encre btn-lg btn-bloc">Se connecter</a></div>
      </ua-cadre-compte>
    } @else if (erreurs.code() === 'lien_invalide') {
      <ua-cadre-compte titre="Lien invalide ou expiré" sousTitre="Ce lien a déjà servi ou n'est plus valable. Faites une nouvelle demande." icone="alerte" ton="erreur">
        <div class="actions-centre"><a routerLink="/mot-de-passe-oublie" class="btn btn-encre btn-lg btn-bloc">Nouvelle demande</a></div>
      </ua-cadre-compte>
    } @else {
      <ua-cadre-compte titre="Nouveau mot de passe" sousTitre="Choisissez un mot de passe que vous n'utilisez pas ailleurs." icone="cle">
        <form class="pile" (ngSubmit)="valider()" novalidate>
          @if (erreurs.generale()) {
            <div class="alerte" role="alert"><ua-icone nom="alerte" [taille]="18" /><p>{{ erreurs.generale() }}</p></div>
          }
          <div class="champ">
            <label class="etiquette" for="password1">Nouveau mot de passe</label>
            <input id="password1" type="password" class="controle" name="password1" autocomplete="new-password" required autofocus
              [(ngModel)]="password1" [attr.aria-invalid]="!!erreurs.champ('new_password1')" />
            @if (password1()) { <div class="force" [attr.data-niveau]="force()" aria-hidden="true"><i></i><i></i><i></i><i></i></div> }
            @if (erreurs.champ('new_password1')) { <p class="erreur-champ">{{ erreurs.champ('new_password1') }}</p> }
            @else { <p class="aide">@if (password1()) { {{ libelles[force()] }} · } 8 caractères minimum.</p> }
          </div>
          <div class="champ">
            <label class="etiquette" for="password2">Confirmez</label>
            <input id="password2" type="password" class="controle" name="password2" autocomplete="new-password" required
              [(ngModel)]="password2" [attr.aria-invalid]="!!erreurs.champ('new_password2')" />
            @if (erreurs.champ('new_password2')) { <p class="erreur-champ">{{ erreurs.champ('new_password2') }}</p> }
          </div>
          <button type="submit" class="btn btn-encre btn-lg btn-bloc" [disabled]="envoi()">
            @if (envoi()) { <span class="rouage"></span> } Enregistrer
          </button>
        </form>
      </ua-cadre-compte>
    }
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageNouveauMotDePasse {
  readonly uid = input.required<string>();
  readonly jeton = input.required<string>();
  private readonly api = inject(Api);

  protected readonly password1 = signal('');
  protected readonly password2 = signal('');
  protected readonly envoi = signal(false);
  protected readonly fait = signal(false);
  protected readonly erreurs = new ErreursFormulaire();
  protected readonly force = computed(() => robustesse(this.password1()));
  protected readonly libelles = LIBELLES_ROBUSTESSE;

  protected async valider() {
    this.erreurs.effacer();
    this.envoi.set(true);
    try {
      await firstValueFrom(
        this.api.reinitialiser({
          uid: this.uid(), jeton: this.jeton(), new_password1: this.password1(), new_password2: this.password2(),
        }),
      );
      this.fait.set(true);
    } catch (e) {
      this.erreurs.charger(e);
    } finally {
      this.envoi.set(false);
    }
  }
}
