// ==========================================
// SESSION : compte connecté, partagé par toute l'application
// ==========================================

import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from './api';
import { UtilisateurSession } from './modeles';

@Injectable({ providedIn: 'root' })
export class Session {
  private readonly api = inject(Api);
  private readonly router = inject(Router);

  private readonly _utilisateur = signal<UtilisateurSession | null>(null);
  private readonly _prete = signal(false);
  private chargement: Promise<UtilisateurSession | null> | null = null;

  readonly utilisateur = this._utilisateur.asReadonly();
  /** true une fois la session connue (connecté ou non). */
  readonly prete = this._prete.asReadonly();
  readonly connecte = computed(() => this._utilisateur() !== null);
  /** Membre d'un service ou administrateur : accès à l'espace de gestion. */
  readonly gestionnaire = computed(() => this._utilisateur()?.est_gestionnaire ?? false);
  /** Lot 6 : agent de terrain d'un service. */
  readonly agent = computed(() => this._utilisateur()?.est_agent ?? false);
  /** Lot 6 : administrateur d'un service. */
  readonly adminService = computed(() => this._utilisateur()?.est_admin_service ?? false);
  /** Agent ou administrateur d'un service. */
  readonly membreService = computed(() => this._utilisateur()?.est_membre_service ?? false);
  /** Administrateur d'un service ou administrateur général : statistiques, délais, rapports, missions. */
  readonly responsable = computed(() => this._utilisateur()?.est_responsable ?? false);
  readonly administrateur = computed(() => this._utilisateur()?.est_administrateur ?? false);
  /** Mot de passe donné par un administrateur : à remplacer avant tout (lot 6). */
  readonly motDePasseProvisoire = computed(() => this._utilisateur()?.mot_de_passe_provisoire ?? false);
  /** Les services et l'administration suivent et traitent les signalements : ils n'en créent pas (lot 7). */
  readonly peutSignaler = computed(() => !this.gestionnaire());
  /** Service du membre connecté (null : citoyen ou administrateur général). */
  readonly service = computed(() => this._utilisateur()?.service ?? null);
  readonly nonLues = computed(() => this._utilisateur()?.notifications_non_lues ?? 0);

  /** Charge la session une seule fois (dépose aussi le cookie CSRF). */
  charger(): Promise<UtilisateurSession | null> {
    this.chargement ??= firstValueFrom(this.api.session())
      .then((r) => r.utilisateur)
      .catch(() => null)
      .then((u) => {
        this._utilisateur.set(u);
        this._prete.set(true);
        return u;
      });
    return this.chargement;
  }

  /** Relit la session (compteur de notifications, email confirmé...). */
  async rafraichir(): Promise<void> {
    try {
      const r = await firstValueFrom(this.api.session());
      this.definir(r.utilisateur);
    } catch {
      // réseau coupé : on garde l'état connu
    }
  }

  definir(utilisateur: UtilisateurSession | null): void {
    this._utilisateur.set(utilisateur);
    this._prete.set(true);
    this.chargement = Promise.resolve(utilisateur);
  }

  /** Met à jour le compteur de la cloche sans relire toute la session. */
  definirNonLues(nombre: number): void {
    this._utilisateur.update((u) => (u ? { ...u, notifications_non_lues: nombre } : u));
  }

  async connexion(username: string, password: string): Promise<UtilisateurSession> {
    const r = await firstValueFrom(this.api.connexion(username, password));
    this.definir(r.utilisateur);
    return r.utilisateur;
  }

  async deconnexion(): Promise<void> {
    try {
      await firstValueFrom(this.api.deconnexion());
    } finally {
      this.definir(null);
      await this.router.navigateByUrl('/');
    }
  }
}
