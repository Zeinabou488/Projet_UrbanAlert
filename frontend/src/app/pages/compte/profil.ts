// ==========================================
// MON PROFIL (lot 7 : refait sur deux colonnes). À gauche, le menu des
// rubriques ; à droite, la rubrique choisie, mémorisée dans l'adresse
// (/profil#points, #badges, #historique, #bareme, #suivis, #alertes,
// #informations, #mot-de-passe) pour que les notifications et les liens y mènent.
// Les comptes des services n'ont que leurs informations et leur mot de passe.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { MesPoints } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { Avatar, DateLonguePipe } from '../../partage/outils';
import { ErreursFormulaire } from './cadre';
import { LIBELLES_ROBUSTESSE, robustesse } from './inscription';
import { AlertesQuartierComposant } from './alertes-quartier';
import { MesPointsComposant, PartiePoints } from './mes-points';
import { SignalementsSuivis } from './suivis';

export type Rubrique = 'points' | 'badges' | 'historique' | 'bareme' | 'suivis' | 'alertes' | 'informations' | 'mot-de-passe';

interface EntreeMenu {
  id: Rubrique;
  libelle: string;
  icone: string;
  groupe: 'activite' | 'compte';
}

const MENU: EntreeMenu[] = [
  { id: 'points', libelle: 'Mes points', icone: 'medaille', groupe: 'activite' },
  { id: 'badges', libelle: 'Badges', icone: 'etoile', groupe: 'activite' },
  { id: 'historique', libelle: 'Historique des points', icone: 'horloge', groupe: 'activite' },
  { id: 'bareme', libelle: 'Gagner des points', icone: 'aide', groupe: 'activite' },
  { id: 'suivis', libelle: 'Signalements suivis', icone: 'oeil', groupe: 'activite' },
  { id: 'alertes', libelle: 'Alertes de quartier', icone: 'cloche-active', groupe: 'activite' },
  { id: 'informations', libelle: 'Informations', icone: 'utilisateur', groupe: 'compte' },
  { id: 'mot-de-passe', libelle: 'Mot de passe', icone: 'cadenas', groupe: 'compte' },
];

const PARTIES: Partial<Record<Rubrique, PartiePoints>> = {
  points: 'resume', badges: 'badges', historique: 'historique', bareme: 'bareme',
};

@Component({
  selector: 'ua-page-profil',
  imports: [
    FormsModule, RouterLink, DecimalPipe, Icone, Avatar, DateLonguePipe, MessageErreur, MesPointsComposant,
    AlertesQuartierComposant, SignalementsSuivis,
  ],
  templateUrl: './profil.html',
  styleUrls: ['./formulaires.scss', './profil.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageProfil {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly session = inject(Session);

  // --- Rubriques (lot 7) ---
  protected readonly citoyen = computed(() => this.session.utilisateur()?.gagne_des_points ?? false);
  protected readonly menu = computed(() => MENU.filter((m) => this.citoyen() || m.groupe === 'compte'));
  private readonly demandee = signal<string | null>(null);
  protected readonly rubrique = computed<Rubrique>(() => {
    const id = this.demandee();
    const entree = this.menu().find((m) => m.id === id);
    return entree ? entree.id : this.menu()[0].id;
  });
  protected readonly titreRubrique = computed(() => MENU.find((m) => m.id === this.rubrique())!.libelle);
  protected readonly partie = computed(() => PARTIES[this.rubrique()] ?? null);
  /** Libellé du rôle : un administrateur de service n'est pas un agent */
  protected readonly libelleRole = computed(() => {
    const u = this.session.utilisateur();
    if (!u) return '';
    if (!u.service) return u.role;
    return `${u.est_admin_service ? 'Administrateur' : 'Agent'} · ${u.service.service || u.service.nom}`;
  });

  // --- Points du citoyen ---
  protected readonly points = signal<MesPoints | null>(null);
  protected readonly erreurPoints = signal('');
  protected readonly chargementPoints = signal(false);
  protected readonly badgesObtenus = computed(() => this.points()?.badges.filter((b) => b.obtenu).length ?? 0);

  // --- Informations ---
  protected readonly username = signal('');
  protected readonly email = signal('');
  protected readonly telephone = signal('');
  protected readonly recevoirEmails = signal(true);
  /** Lot 7 : profil public (habitants) */
  protected readonly profilPublic = signal(true);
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
        this.profilPublic() !== u.profil_public ||
        !!this.photo() ||
        this.retirerPhoto())
    );
  });

  constructor() {
    this.reinitialiser();
    inject(ActivatedRoute).fragment.pipe(takeUntilDestroyed()).subscribe((f) => this.demandee.set(f));
    if (this.citoyen()) this.chargerPoints(1);
    inject(DestroyRef).onDestroy(() => {
      const url = this.apercu();
      if (url) URL.revokeObjectURL(url);
    });
  }

  protected async chargerPoints(page: number) {
    this.chargementPoints.set(true);
    this.erreurPoints.set('');
    try {
      const d = await firstValueFrom(this.api.mesPoints(page));
      this.points.set(d);
      // Le total du menu du compte suit le dernier état connu
      const u = this.session.utilisateur();
      if (u && u.points !== d.points) this.session.definir({ ...u, points: d.points, niveau: d.niveau });
    } catch {
      this.erreurPoints.set("Vos points n'ont pas pu être chargés.");
    } finally {
      this.chargementPoints.set(false);
    }
  }

  /** Détail affiché à droite d'une entrée du menu */
  protected detail(id: Rubrique): string {
    const d = this.points();
    if (!d) return '';
    if (id === 'points') return String(d.points);
    if (id === 'badges') return `${this.badgesObtenus()} / ${d.badges.length}`;
    return '';
  }

  protected reinitialiser() {
    const u = this.session.utilisateur();
    if (!u) return;
    this.username.set(u.username);
    this.email.set(u.email);
    this.telephone.set(u.telephone);
    this.recevoirEmails.set(u.recevoir_emails);
    this.profilPublic.set(u.profil_public);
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
    if (this.citoyen()) donnees.append('profil_public', this.profilPublic() ? 'true' : 'false');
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
