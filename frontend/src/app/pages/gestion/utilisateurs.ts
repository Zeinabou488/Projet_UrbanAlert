// ==========================================
// COMPTES (administrateurs uniquement)
// Modifier le rôle ou les coordonnées, désactiver / réactiver.
// Jamais de suppression définitive.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, Pagination, UtilisateurGestion } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Dialogue, EtatVide, MessageErreur, PaginationComposant } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { Avatar, PlurielPipe, TempsRelatifPipe } from '../../partage/outils';
import { ErreursFormulaire } from '../compte/cadre';

@Component({
  selector: 'ua-page-utilisateurs',
  imports: [FormsModule, Dialogue, EtatVide, MessageErreur, PaginationComposant, Icone, Avatar, TempsRelatifPipe, PlurielPipe],
  templateUrl: './utilisateurs.html',
  styleUrls: ['./gestion.scss', './signalements.scss', './utilisateurs.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageUtilisateurs {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly session = inject(Session);

  protected readonly liste = signal<UtilisateurGestion[]>([]);
  protected readonly pagination = signal<Pagination | null>(null);
  protected readonly compteurs = signal<{ total: number; actifs: number; non_confirmes: number } | null>(null);
  protected readonly chargement = signal(true);
  protected readonly erreur = signal('');

  protected readonly recherche = signal('');
  protected readonly role = signal('');
  protected readonly actif = signal('');
  protected readonly page = signal(1);
  private minuteur?: ReturnType<typeof setTimeout>;
  private requete = 0;

  // --- Édition ---
  protected readonly edite = signal<UtilisateurGestion | null>(null);
  protected readonly eUsername = signal('');
  protected readonly eEmail = signal('');
  protected readonly eTelephone = signal('');
  protected readonly eRole = signal('');
  protected readonly envoi = signal(false);
  protected readonly erreursEdition = new ErreursFormulaire();

  // --- Activation ---
  protected readonly aBasculer = signal<UtilisateurGestion | null>(null);

  /** Rôles dans l'ordre hiérarchique (l'API les renvoie par ordre alphabétique). */
  protected readonly roles = computed(() => {
    const ordre = ['Citoyen', 'Modérateur', 'Administrateur'];
    const rang = (nom: string) => (ordre.includes(nom) ? ordre.indexOf(nom) : ordre.length);
    return [...this.referentiel.roles()].sort((a, b) => rang(a.nom) - rang(b.nom));
  });

  constructor() {
    this.charger();
    inject(DestroyRef).onDestroy(() => clearTimeout(this.minuteur));
  }

  protected async charger() {
    const numero = ++this.requete;
    this.chargement.set(true);
    this.erreur.set('');
    try {
      const r = await firstValueFrom(
        this.api.utilisateurs({ recherche: this.recherche().trim(), role: this.role(), actif: this.actif(), page: this.page() }),
      );
      if (numero !== this.requete) return;
      this.liste.set(r.resultats);
      this.pagination.set(r.pagination);
      this.compteurs.set(r.compteurs);
    } catch (e) {
      if (numero === this.requete) this.erreur.set((e as ErreurApi).erreur);
    } finally {
      if (numero === this.requete) this.chargement.set(false);
    }
  }

  protected chercher(texte: string) {
    this.recherche.set(texte);
    clearTimeout(this.minuteur);
    this.minuteur = setTimeout(() => {
      this.page.set(1);
      this.charger();
    }, 350);
  }

  protected filtrer(cle: 'role' | 'actif', valeur: string) {
    this[cle].set(valeur);
    this.page.set(1);
    this.charger();
  }

  protected allerPage(n: number) {
    this.page.set(n);
    this.charger();
  }

  protected modifiable(u: UtilisateurGestion): boolean {
    return !u.est_superutilisateur || !!this.session.utilisateur()?.est_superutilisateur;
  }

  // --- Édition ---

  protected editer(u: UtilisateurGestion) {
    this.erreursEdition.effacer();
    this.eUsername.set(u.username);
    this.eEmail.set(u.email);
    this.eTelephone.set(u.telephone);
    // Sans rôle = citoyen côté serveur : on présélectionne donc « Citoyen »
    const citoyen = this.roles().find((r) => r.nom === 'Citoyen');
    this.eRole.set(u.role_id ? String(u.role_id) : citoyen ? String(citoyen.id) : '');
    this.edite.set(u);
  }

  protected async enregistrer() {
    const u = this.edite();
    if (!u) return;
    this.erreursEdition.effacer();
    const donnees = new FormData();
    donnees.append('username', this.eUsername().trim());
    donnees.append('email', this.eEmail().trim());
    donnees.append('telephone', this.eTelephone().trim());
    donnees.append('role', this.eRole());
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.modifierUtilisateur(u.id, donnees));
      this.liste.update((l) => l.map((x) => (x.id === r.id ? r : x)));
      this.edite.set(null);
      this.notifications.succes(`Compte de ${r.username} mis à jour.`);
    } catch (e) {
      this.erreursEdition.charger(e);
    } finally {
      this.envoi.set(false);
    }
  }

  // --- Activation ---

  protected async basculer() {
    const u = this.aBasculer();
    if (!u) return;
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.activerCompte(u.id, !u.est_actif));
      this.liste.update((l) => l.map((x) => (x.id === r.id ? r : x)));
      this.notifications.succes(r.est_actif ? `Compte de ${r.username} réactivé.` : `Compte de ${r.username} désactivé.`);
      this.aBasculer.set(null);
      this.charger();
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
