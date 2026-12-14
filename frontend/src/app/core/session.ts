// ==========================================
// SESSION : compte connecté, partagé par toute l'application
// ==========================================

import { Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from './api';
import { Utilisateur } from './modeles';

@Injectable({ providedIn: 'root' })
export class Session {
  private readonly api = inject(Api);
  private readonly router = inject(Router);

  private readonly _utilisateur = signal<Utilisateur | null>(null);
  private readonly _prete = signal(false);
  private chargement: Promise<Utilisateur | null> | null = null;

  readonly utilisateur = this._utilisateur.asReadonly();
  /** true une fois la session connue (connecté ou non). */
  readonly prete = this._prete.asReadonly();
  readonly connecte = computed(() => this._utilisateur() !== null);
  readonly moderateur = computed(() => this._utilisateur()?.est_moderateur ?? false);
  readonly administrateur = computed(() => this._utilisateur()?.est_administrateur ?? false);

  /** Charge la session une seule fois (dépose aussi le cookie CSRF). */
  charger(): Promise<Utilisateur | null> {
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

  definir(utilisateur: Utilisateur | null): void {
    this._utilisateur.set(utilisateur);
    this._prete.set(true);
    this.chargement = Promise.resolve(utilisateur);
  }

  async connexion(username: string, password: string): Promise<Utilisateur> {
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
