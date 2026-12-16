// ==========================================
// MON PROFIL : informations du compte et mot de passe
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { Icone } from '../../partage/icone';
import { Avatar, DateLonguePipe } from '../../partage/outils';
import { ErreursFormulaire } from './cadre';
import { LIBELLES_ROBUSTESSE, robustesse } from './inscription';
import { MesPointsComposant } from './mes-points';

@Component({
  selector: 'ua-page-profil',
  imports: [FormsModule, Icone, Avatar, DateLonguePipe, MesPointsComposant],
  templateUrl: './profil.html',
  styleUrls: ['./formulaires.scss', './profil.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageProfil {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly session = inject(Session);

  // --- Informations ---
  protected readonly username = signal('');
  protected readonly email = signal('');
  protected readonly telephone = signal('');
  protected readonly recevoirEmails = signal(true);
  protected readonly photo = signal<File | null>(null);
  protected readonly apercu = signal<string | null>(null);
  protected readonly retirerPhoto = signal(false);
  protected readonly envoiInfos = signal(false);
  protected readonly erreursInfos = new ErreursFormulaire();

  // --- Mot de passe ---
  protected readonly ancien = signal('');
  protected readonly nouveau1 = signal('');
  protected readonly nouveau2 = signal('');
  protected readonly envoiMdp = signal(false);
  protected readonly erreursMdp = new ErreursFormulaire();
  protected readonly force = computed(() => robustesse(this.nouveau1()));
  protected readonly libelles = LIBELLES_ROBUSTESSE;

  protected readonly photoAffichee = computed(() =>
    this.apercu() ?? (this.retirerPhoto() ? null : (this.session.utilisateur()?.photo ?? null)),
  );

  protected readonly modifie = computed(() => {
    const u = this.session.utilisateur();
    return (
      !!u &&
      (this.username() !== u.username ||
        this.email() !== u.email ||
        this.telephone() !== u.telephone ||
        this.recevoirEmails() !== u.recevoir_emails ||
        !!this.photo() ||
        this.retirerPhoto())
    );
  });

  constructor() {
    this.reinitialiser();
    inject(DestroyRef).onDestroy(() => {
      const url = this.apercu();
      if (url) URL.revokeObjectURL(url);
    });
  }

  protected reinitialiser() {
    const u = this.session.utilisateur();
    if (!u) return;
    this.username.set(u.username);
    this.email.set(u.email);
    this.telephone.set(u.telephone);
    this.recevoirEmails.set(u.recevoir_emails);
    this.changerApercu(null);
    this.retirerPhoto.set(false);
    this.erreursInfos.effacer();
  }

  private changerApercu(fichier: File | null) {
    const ancien = this.apercu();
    if (ancien) URL.revokeObjectURL(ancien);
    this.photo.set(fichier);
    this.apercu.set(fichier ? URL.createObjectURL(fichier) : null);
  }

  protected choisirPhoto(e: Event) {
    const champ = e.target as HTMLInputElement;
    this.changerApercu(champ.files?.[0] ?? null);
    this.retirerPhoto.set(false);
    this.erreursInfos.effacer('photo_profil');
    champ.value = '';
  }

  protected supprimerPhoto() {
    this.changerApercu(null);
    this.retirerPhoto.set(true);
  }

  protected async enregistrerInfos() {
    this.erreursInfos.effacer();
    const donnees = new FormData();
    donnees.append('username', this.username().trim());
    donnees.append('email', this.email().trim());
    donnees.append('telephone', this.telephone().trim());
    donnees.append('recevoir_emails', this.recevoirEmails() ? 'true' : 'false');
    const photo = this.photo();
    if (photo) donnees.append('photo_profil', photo, photo.name);
    if (this.retirerPhoto()) donnees.append('retirer_photo', 'on');

    this.envoiInfos.set(true);
    try {
      const r = await firstValueFrom(this.api.modifierProfil(donnees));
      this.session.definir(r.utilisateur);
      this.reinitialiser();
      if (r.email_a_confirmer) {
        this.notifications.info(`Lien de confirmation envoyé à ${r.email_a_confirmer}. L'adresse changera après votre clic.`);
      } else {
        this.notifications.succes('Profil enregistré.');
      }
    } catch (e) {
      this.erreursInfos.charger(e);
    } finally {
      this.envoiInfos.set(false);
    }
  }

  protected async changerMotDePasse() {
    this.erreursMdp.effacer();
    this.envoiMdp.set(true);
    try {
      await firstValueFrom(
        this.api.changerMotDePasse({ old_password: this.ancien(), new_password1: this.nouveau1(), new_password2: this.nouveau2() }),
      );
      this.ancien.set('');
      this.nouveau1.set('');
      this.nouveau2.set('');
      this.notifications.succes('Mot de passe modifié.');
    } catch (e) {
      this.erreursMdp.charger(e);
    } finally {
      this.envoiMdp.set(false);
    }
  }
}
