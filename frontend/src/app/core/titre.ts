import { Injectable, inject } from '@angular/core';
import { Title } from '@angular/platform-browser';
import { RouterStateSnapshot, TitleStrategy } from '@angular/router';

/** Titre de l'onglet : « Page · UrbanAlert ». */
@Injectable()
export class TitreUrbanAlert extends TitleStrategy {
  private readonly titre = inject(Title);

  override updateTitle(etat: RouterStateSnapshot): void {
    const page = this.buildTitle(etat);
    this.titre.setTitle(page ? `${page} · UrbanAlert` : 'UrbanAlert — Signalez les problèmes urbains à Conakry');
  }
}
