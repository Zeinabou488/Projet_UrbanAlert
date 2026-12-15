// ==========================================
// NOTIFICATIONS (« toasts ») : confirmation d'une action
// ==========================================

import { Injectable, signal } from '@angular/core';

export type GenreNotification = 'succes' | 'erreur' | 'info';

export interface Notification {
  id: number;
  genre: GenreNotification;
  message: string;
}

@Injectable({ providedIn: 'root' })
export class Notifications {
  private compteur = 0;
  readonly liste = signal<Notification[]>([]);

  succes(message: string) { this.afficher('succes', message); }
  erreur(message: string) { this.afficher('erreur', message, 7000); }
  info(message: string) { this.afficher('info', message); }

  fermer(id: number) {
    this.liste.update((l) => l.filter((n) => n.id !== id));
  }

  private afficher(genre: GenreNotification, message: string, duree = 4500) {
    const id = ++this.compteur;
    this.liste.update((l) => [...l.slice(-2), { id, genre, message }]);
    setTimeout(() => this.fermer(id), duree);
  }
}
