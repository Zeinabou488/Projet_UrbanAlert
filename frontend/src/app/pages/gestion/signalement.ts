// ==========================================
// TRAITER UN SIGNALEMENT (fiche de gestion)
// ==========================================

import { ChangeDetectionStrategy, Component, effect, inject, input, signal, untracked } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Commentaire, DetailGestion, ErreurApi } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie } from '../../partage/badges';
import { Carte } from '../../partage/carte';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { Avatar, DateLonguePipe, TempsRelatifPipe } from '../../partage/outils';
import { Traitement } from './traitement';

@Component({
  selector: 'ua-page-gestion-signalement',
  imports: [
    RouterLink, BadgeStatut, BadgeUrgence, JaugePriorite, PuceCategorie, Carte, EtatVide, MessageErreur, Icone, Avatar,
    DateLonguePipe, TempsRelatifPipe, Traitement,
  ],
  templateUrl: './signalement.html',
  styleUrls: ['./gestion.scss', './signalement.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageGestionSignalement {
  readonly id = input.required<string>();

  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);

  protected readonly s = signal<DetailGestion | null>(null);
  protected readonly erreur = signal<ErreurApi | null>(null);
  protected readonly photo = signal(0);
  protected readonly masquage = signal<number | null>(null);

  constructor() {
    effect(() => {
      const id = Number(this.id());
      untracked(() => this.charger(id));
    });
  }

  protected async charger(id = Number(this.id())) {
    this.erreur.set(null);
    try {
      const s = await firstValueFrom(this.api.signalementGestion(id));
      this.s.set(s);
      document.title = `N° ${s.id} ${s.titre} · UrbanAlert`;
    } catch (e) {
      this.erreur.set(e as ErreurApi);
    }
  }

  protected miseAJour(s: DetailGestion) {
    this.s.set(s);
  }

  protected async apresSuppression() {
    await this.router.navigate(['/gestion/signalements']);
  }

  protected async basculerCommentaire(c: Commentaire) {
    this.masquage.set(c.id);
    try {
      const r = await firstValueFrom(this.api.masquerCommentaire(c.id, !c.masque));
      this.s.update((s) => (s ? { ...s, commentaires: s.commentaires.map((x) => (x.id === c.id ? { ...x, masque: r.masque } : x)) } : s));
      this.notifications.succes(r.masque ? 'Commentaire masqué au public.' : 'Commentaire de nouveau visible.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.masquage.set(null);
    }
  }
}
