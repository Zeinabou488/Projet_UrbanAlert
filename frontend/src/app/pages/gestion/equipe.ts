// ==========================================
// MON ÉQUIPE (lot 6)
// L'administrateur d'un service crée les comptes de ses agents de terrain :
// prénom, nom, téléphone, secteur. L'identifiant (prenom.nom) et un mot de
// passe provisoire sont fabriqués par le serveur et montrés une seule fois ;
// l'agent choisit le sien à la première connexion. Désactiver un agent
// remet ses dossiers ouverts dans la file du service.
// L'administrateur général voit l'équipe du service qu'il choisit.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { AccesProvisoire, Equipe, ErreurApi, MembreEquipe } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Dialogue, EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { Avatar, PlurielPipe, TempsRelatifPipe } from '../../partage/outils';
import { ErreursFormulaire } from '../compte/cadre';

@Component({
  selector: 'ua-page-equipe',
  imports: [FormsModule, RouterLink, Dialogue, EtatVide, MessageErreur, Icone, Avatar, TempsRelatifPipe, PlurielPipe],
  templateUrl: './equipe.html',
  styleUrls: ['./gestion.scss', './utilisateurs.scss', './equipe.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageEquipe {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly session = inject(Session);

  protected readonly equipe = signal<Equipe | null>(null);
  protected readonly erreur = signal('');
  protected readonly chargement = signal(true);
  /** Administrateur général : service affiché */
  protected readonly service = signal<number | null>(null);

  protected readonly agents = computed(() => (this.equipe()?.membres ?? []).filter((m) => m.est_agent));
  protected readonly responsables = computed(() => (this.equipe()?.membres ?? []).filter((m) => !m.est_agent));
  protected readonly actifs = computed(() => this.agents().filter((m) => m.est_actif).length);
  protected readonly ouverts = computed(() => this.agents().reduce((n, m) => n + (m.dossiers_ouverts ?? 0), 0));

  // --- Création ou modification d'un agent ---
  protected readonly formulaire = signal<'creation' | MembreEquipe | null>(null);
  protected readonly prenom = signal('');
  protected readonly nom = signal('');
  protected readonly telephone = signal('');
  protected readonly email = signal('');
  protected readonly commune = signal<number | null>(null);
  protected readonly quartier = signal<number | null>(null);
  protected readonly photo = signal<File | null>(null);
  protected readonly apercu = signal<string | null>(null);
  protected readonly retirerPhoto = signal(false);
  protected readonly envoi = signal(false);
  protected readonly erreurs = new ErreursFormulaire();
  protected readonly quartiers = computed(() => this.referentiel.quartiers(this.commune()));
  protected readonly titreFormulaire = computed(() => {
    const f = this.formulaire();
    return f === 'creation' ? 'Ajouter un agent' : f ? `Modifier ${f.nom}` : '';
  });
  protected readonly photoAffichee = computed(() => {
    const f = this.formulaire();
    return this.apercu() ?? (this.retirerPhoto() || f === 'creation' || !f ? null : f.photo);
  });

  // --- Identifiant et mot de passe provisoire : montrés une seule fois ---
  protected readonly acces = signal<(AccesProvisoire & { nouveau: boolean }) | null>(null);
  protected readonly copie = signal<'identifiant' | 'mot_de_passe' | null>(null);

  // --- Confirmations ---
  protected readonly aBasculer = signal<MembreEquipe | null>(null);
  protected readonly aReinitialiser = signal<MembreEquipe | null>(null);

  constructor() {
    void this.referentiel.charger();
    void this.charger();
    inject(DestroyRef).onDestroy(() => this.changerApercu(null));
  }

  protected async charger() {
    this.erreur.set('');
    this.chargement.set(true);
    try {
      const e = await firstValueFrom(this.api.equipe(this.service()));
      this.equipe.set(e);
      this.service.set(e.service.id);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    } finally {
      this.chargement.set(false);
    }
  }

  protected choisirService(valeur: string) {
    this.service.set(Number(valeur) || null);
    void this.charger();
  }

  /** Un administrateur de service gère ses agents ; l'administrateur général, tout le monde sauf lui. */
  protected gerable(m: MembreEquipe): boolean {
    return m.id !== this.session.utilisateur()?.id && (m.est_agent || this.session.administrateur());
  }

  // --- Formulaire ---

  protected ouvrirCreation() {
    this.remplir(null);
    this.formulaire.set('creation');
  }

  protected ouvrirModification(m: MembreEquipe) {
    this.remplir(m);
    this.formulaire.set(m);
  }

  private remplir(m: MembreEquipe | null) {
    this.erreurs.effacer();
    this.prenom.set(m?.prenom ?? '');
    this.nom.set(m?.nom_famille ?? '');
    this.telephone.set(m?.telephone ?? '');
    this.email.set(m?.email ?? '');
    const idQuartier = m?.quartier?.id ?? null;
    const commune = idQuartier ? this.referentiel.communes().find((c) => c.quartiers.some((q) => q.id === idQuartier)) : null;
    this.commune.set(commune?.id ?? null);
    this.quartier.set(idQuartier);
    this.changerApercu(null);
    this.retirerPhoto.set(false);
  }

  protected changerCommune(valeur: string) {
    this.commune.set(Number(valeur) || null);
    this.quartier.set(null);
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
    this.erreurs.effacer('photo_profil');
    champ.value = '';
  }

  protected enleverPhoto() {
    this.changerApercu(null);
    this.retirerPhoto.set(true);
  }

  protected fermerFormulaire() {
    if (!this.envoi()) this.formulaire.set(null);
  }

  protected async enregistrer() {
    const f = this.formulaire();
    if (!f || this.envoi()) return;
    this.erreurs.effacer();
    const donnees = new FormData();
    donnees.append('first_name', this.prenom().trim());
    donnees.append('last_name', this.nom().trim());
    donnees.append('telephone', this.telephone().trim());
    donnees.append('email', this.email().trim());
    donnees.append('quartier', this.quartier() ? String(this.quartier()) : '');
    const photo = this.photo();
    if (photo) donnees.append('photo_profil', photo, photo.name);
    if (this.retirerPhoto()) donnees.append('retirer_photo', 'on');
    this.envoi.set(true);
    try {
      if (f === 'creation') {
        if (this.service()) donnees.append('service', String(this.service()));
        const r = await firstValueFrom(this.api.creerAgent(donnees));
        this.formulaire.set(null);
        this.montrerAcces(r, true);
      } else {
        const r = await firstValueFrom(this.api.modifierAgent(f.id, donnees));
        this.remplacer(r);
        this.formulaire.set(null);
        this.notifications.succes(`Fiche de ${r.nom} mise à jour.`);
      }
      void this.charger();
    } catch (e) {
      this.erreurs.charger(e);
    } finally {
      this.envoi.set(false);
    }
  }

  // --- Accès ---

  private montrerAcces(r: AccesProvisoire, nouveau: boolean) {
    this.copie.set(null);
    this.acces.set({ ...r, nouveau });
  }

  protected async copier(quoi: 'identifiant' | 'mot_de_passe') {
    const a = this.acces();
    if (!a) return;
    try {
      await navigator.clipboard.writeText(quoi === 'identifiant' ? a.identifiant : a.mot_de_passe);
      this.copie.set(quoi);
    } catch {
      this.notifications.erreur('Copie impossible : sélectionnez le texte et copiez-le à la main.');
    }
  }

  protected async nouveauMotDePasse() {
    const m = this.aReinitialiser();
    if (!m) return;
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.nouveauMotDePasse(m.id));
      this.remplacer(r.membre);
      this.aReinitialiser.set(null);
      this.montrerAcces(r, false);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  protected async basculer() {
    const m = this.aBasculer();
    if (!m) return;
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.activerAgent(m.id, !m.est_actif));
      this.remplacer(r.membre);
      this.aBasculer.set(null);
      this.notifications.succes(
        r.membre.est_actif ? `${r.membre.nom} peut de nouveau se connecter.`
          : r.dossiers_liberes ? `Compte de ${r.membre.nom} désactivé. ${r.dossiers_liberes} dossier${r.dossiers_liberes > 1 ? 's retournent' : ' retourne'} dans la file.`
            : `Compte de ${r.membre.nom} désactivé.`,
      );
      void this.charger();
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  private remplacer(m: MembreEquipe) {
    this.equipe.update((e) => (e ? { ...e, membres: e.membres.map((x) => (x.id === m.id ? m : x)) } : e));
  }
}
