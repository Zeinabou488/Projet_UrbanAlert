// ==========================================
// PREMIER MOT DE PASSE (lot 6)
// Un agent créé par l'administrateur de son service reçoit un mot de
// passe provisoire. Tant qu'il ne l'a pas remplacé, le serveur refuse
// tout le reste : cette page est la seule qui s'ouvre.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { Icone } from '../../partage/icone';
import { CadreCompte, ErreursFormulaire } from './cadre';
import { LIBELLES_ROBUSTESSE, robustesse } from './inscription';

@Component({
  selector: 'ua-page-premier-mot-de-passe',
  imports: [FormsModule, CadreCompte, Icone],
  template: `
    <ua-cadre-compte titre="Choisissez votre mot de passe" icone="cle"
      [sousTitre]="'Bienvenue ' + bienvenue() + '. Le mot de passe donné par votre administrateur ne sert qu’une fois : remplacez-le par le vôtre.'">
      <form class="pile" (ngSubmit)="valider()" novalidate>
        @if (erreurs.generale()) {
          <div class="alerte" role="alert"><ua-icone nom="alerte" [taille]="18" /><p>{{ erreurs.generale() }}</p></div>
        }
        <div class="champ">
          <label class="etiquette" for="ancien">Mot de passe provisoire</label>
          <input id="ancien" type="password" class="controle" name="ancien" autocomplete="current-password" required autofocus
            [(ngModel)]="ancien" [attr.aria-invalid]="!!erreurs.champ('old_password')" />
          @if (erreurs.champ('old_password')) { <p class="erreur-champ">{{ erreurs.champ('old_password') }}</p> }
          @else { <p class="aide">Celui que votre administrateur vous a donné, par exemple « k7mp-2qxs-r9tw ».</p> }
        </div>
        <div class="champ">
          <label class="etiquette" for="password1">Nouveau mot de passe</label>
          <input id="password1" type="password" class="controle" name="password1" autocomplete="new-password" required
            [(ngModel)]="password1" [attr.aria-invalid]="!!erreurs.champ('new_password1')" />
          @if (password1()) { <div class="force" [attr.data-niveau]="force()" aria-hidden="true"><i></i><i></i><i></i><i></i></div> }
          @if (erreurs.champ('new_password1')) { <p class="erreur-champ">{{ erreurs.champ('new_password1') }}</p> }
          @else { <p class="aide">@if (password1()) { {{ libelles[force()] }} · } 8 caractères minimum, que vous n’utilisez pas ailleurs.</p> }
        </div>
        <div class="champ">
          <label class="etiquette" for="password2">Confirmez</label>
          <input id="password2" type="password" class="controle" name="password2" autocomplete="new-password" required
            [(ngModel)]="password2" [attr.aria-invalid]="!!erreurs.champ('new_password2')" />
          @if (erreurs.champ('new_password2')) { <p class="erreur-champ">{{ erreurs.champ('new_password2') }}</p> }
        </div>
        <button type="submit" class="btn btn-encre btn-lg btn-bloc" [disabled]="envoi()">
          @if (envoi()) { <span class="rouage"></span> } Enregistrer et continuer
        </button>
        <button type="button" class="btn btn-fantome btn-bloc" (click)="session.deconnexion()">Se déconnecter</button>
      </form>
    </ua-cadre-compte>
  `,
  styleUrl: './formulaires.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PagePremierMotDePasse {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);
  protected readonly session = inject(Session);

  protected readonly ancien = signal('');
  protected readonly password1 = signal('');
  protected readonly password2 = signal('');
  protected readonly envoi = signal(false);
  protected readonly erreurs = new ErreursFormulaire();
  protected readonly force = computed(() => robustesse(this.password1()));
  protected readonly libelles = LIBELLES_ROBUSTESSE;
  protected readonly bienvenue = computed(() => {
    const u = this.session.utilisateur();
    return u?.prenom || u?.username || '';
  });

  constructor() {
    // Mot de passe déjà choisi (ou page ouverte par erreur) : rien à faire ici
    const u = this.session.utilisateur();
    if (u && !u.mot_de_passe_provisoire) void this.router.navigateByUrl(u.est_gestionnaire ? '/gestion' : '/');
  }

  protected async valider() {
    this.erreurs.effacer();
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(
        this.api.changerMotDePasse({ old_password: this.ancien(), new_password1: this.password1(), new_password2: this.password2() }),
      );
      this.session.definir(r.utilisateur);
      this.notifications.succes('Mot de passe enregistré. Bienvenue dans l’espace de votre service.');
      await this.router.navigateByUrl(r.utilisateur.est_gestionnaire ? '/gestion' : '/');
    } catch (e) {
      this.erreurs.charger(e);
    } finally {
      this.envoi.set(false);
    }
  }
}
