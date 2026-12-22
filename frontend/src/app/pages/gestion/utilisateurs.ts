// ==========================================
// COMPTES (administrateur général uniquement)
// Créer les comptes des administrateurs de service (mot de passe
// provisoire à leur transmettre, à changer à la première connexion),
// modifier rôle, service ou coordonnées, désactiver / réactiver.
// Jamais de suppression définitive. Lot 6 : l'administrateur de service
// crée lui-même ses agents depuis « Mon équipe ».
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, PageUtilisateurs as ReponseComptes, Pagination, UtilisateurGestion } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Dialogue, EtatVide, MessageErreur, PaginationComposant } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { Avatar, PlurielPipe, TempsRelatifPipe } from '../../partage/outils';

const ROLES_SERVICE = ['Agent de service', 'Administrateur de service'];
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
  protected readonly compteurs = signal<ReponseComptes['compteurs'] | null>(null);
  protected readonly chargement = signal(true);
  protected readonly erreur = signal('');

  protected readonly recherche = signal('');
  protected readonly role = signal('');
  protected readonly service = signal('');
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
  protected readonly eService = signal('');
  protected readonly envoi = signal(false);
  protected readonly erreursEdition = new ErreursFormulaire();

  // --- Création d'un compte ---
  protected readonly creation = signal(false);
  protected readonly cUsername = signal('');
  protected readonly cEmail = signal('');
  protected readonly cTelephone = signal('');
  protected readonly cRole = signal('');
  protected readonly cService = signal('');
  protected readonly cMdp1 = signal('');
  protected readonly cMdp2 = signal('');
  protected readonly mdpVisible = signal(false);
  protected readonly erreursCreation = new ErreursFormulaire();
  /** Compte tout juste créé : rappel des informations à transmettre */
  protected readonly cree = signal<{ username: string; service: string } | null>(null);

  /** Identifiants des rôles rattachés à un service (agent, administrateur de service) */
  protected readonly idsRolesService = computed(() =>
    this.referentiel.roles().filter((r) => ROLES_SERVICE.includes(r.nom)).map((r) => String(r.id)),
  );
  protected readonly idAdminService = computed(
    () => String(this.referentiel.roles().find((r) => r.nom === 'Administrateur de service')?.id ?? ''),
  );

  // --- Activation ---
  protected readonly aBasculer = signal<UtilisateurGestion | null>(null);

  /** Rôles dans l'ordre hiérarchique (l'API les renvoie par ordre alphabétique). */
  protected readonly roles = computed(() => {
    const ordre = ['Citoyen', 'Agent de service', 'Administrateur de service', 'Administrateur'];
    const rang = (nom: string) => (ordre.includes(nom) ? ordre.indexOf(nom) : ordre.length);
    return [...this.referentiel.roles()].sort((a, b) => rang(a.nom) - rang(b.nom));
  });

  /** Seul un superutilisateur peut nommer un administrateur. */
  protected readonly rolesAttribuables = computed(() =>
    this.session.utilisateur()?.est_superutilisateur ? this.roles() : this.roles().filter((r) => r.nom !== 'Administrateur'),
  );

  constructor() {
    this.charger();
    inject(DestroyRef).onDestroy(() => clearTimeout(this.minuteur));
    // Lien « Créer son compte » du tableau de bord : service présélectionné
    const route = inject(ActivatedRoute);
    const router = inject(Router);
    const nouveau = route.snapshot.queryParamMap.get('nouveau');
    if (nouveau) {
      this.referentiel.charger().then(() => this.ouvrirCreation(nouveau));
      // Retiré de l'adresse : recharger la page ne rouvre pas le formulaire
      router.navigate([], { relativeTo: route, queryParams: { nouveau: null }, queryParamsHandling: 'merge', replaceUrl: true });
    }
  }

  protected async charger() {
    const numero = ++this.requete;
    this.chargement.set(true);
    this.erreur.set('');
    try {
      const r = await firstValueFrom(
        this.api.utilisateurs({
          recherche: this.recherche().trim(), role: this.role(), service: this.service(), actif: this.actif(), page: this.page(),
        }),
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

  protected filtrer(cle: 'role' | 'service' | 'actif', valeur: string) {
    this[cle].set(valeur);
    this.page.set(1);
    this.charger();
  }

  protected allerPage(n: number) {
    this.page.set(n);
    this.charger();
  }

  /** Ce rôle se rattache à un service : le choix du service est obligatoire. */
  protected avecService(idRole: string): boolean {
    return this.idsRolesService().includes(idRole);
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
    this.eService.set(u.service ? String(u.service.id) : '');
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
    donnees.append('service', this.avecService(this.eRole()) ? this.eService() : '');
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

  // --- Création ---

  protected ouvrirCreation(service = '') {
    this.erreursCreation.effacer();
    this.cUsername.set('');
    this.cEmail.set('');
    this.cTelephone.set('');
    this.cRole.set(this.idAdminService());
    this.cService.set(service);
    this.cMdp1.set('');
    this.cMdp2.set('');
    this.mdpVisible.set(false);
    this.creation.set(true);
  }

  /** Mot de passe initial robuste, affiché pour être transmis à l'agent. */
  protected genererMotDePasse() {
    const lettres = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    const tirage = crypto.getRandomValues(new Uint32Array(14));
    const mdp = Array.from(tirage, (n) => lettres[n % lettres.length]).join('');
    const avecSeparateurs = `${mdp.slice(0, 5)}-${mdp.slice(5, 10)}-${mdp.slice(10)}`;
    this.cMdp1.set(avecSeparateurs);
    this.cMdp2.set(avecSeparateurs);
    this.mdpVisible.set(true);
  }

  protected async creer() {
    this.erreursCreation.effacer();
    const estAgent = this.avecService(this.cRole());
    if (estAgent && !this.cService()) {
      this.erreursCreation.champs.set({ service: 'Choisissez le service de ce compte.' });
      return;
    }
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(
        this.api.creerCompte({
          username: this.cUsername().trim(),
          email: this.cEmail().trim(),
          telephone: this.cTelephone().trim(),
          role: this.cRole(),
          service: estAgent ? this.cService() : '',
          password1: this.cMdp1(),
          password2: this.cMdp2(),
        }),
      );
      this.creation.set(false);
      this.cree.set({ username: r.username, service: r.service ? r.service.service || r.service.nom : r.role });
      this.charger();
    } catch (e) {
      this.erreursCreation.charger(e);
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
