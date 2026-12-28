// ==========================================
// PROFIL PUBLIC D'UN HABITANT (lot 7)
// Niveau, fiabilité, badges obtenus et signalements publics non anonymes.
// Un signalement anonyme n'apparaît jamais ici et ne compte pas dans les
// chiffres affichés. L'habitant peut masquer son profil (Mon profil).
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, ProfilCitoyen } from '../../core/modeles';
import { EtatVide, MessageErreur, SqueletteListe } from '../../partage/elements';
import { FicheSignalement } from '../../partage/fiche-signalement';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { Avatar, DateLonguePipe } from '../../partage/outils';

const MOIS_ANNEE = new Intl.DateTimeFormat('fr-FR', { month: 'long', year: 'numeric' });

@Component({
  selector: 'ua-page-profil-public',
  imports: [RouterLink, DecimalPipe, EtatVide, MessageErreur, SqueletteListe, FicheSignalement, Icone, BadgeNiveau, Avatar, DateLonguePipe],
  template: `
    @if (!erreur() && p(); as p) {
      <header class="entete-page bandeau-nuit">
        <div class="conteneur identite-publique">
          <ua-avatar [photo]="p.photo" [initiales]="p.initiales" [taille]="72" />
          <div class="qui">
            <h1>{{ p.username }}</h1>
            <p class="ligne">
              <ua-niveau [niveau]="p.niveau" />
              <span class="texte-3">Habitant depuis {{ depuis() }}</span>
            </p>
          </div>
          @if (p.est_moi) {
            <a routerLink="/profil" fragment="informations" class="btn btn-contour btn-sm"><ua-icone nom="oeil" [taille]="16" />Visibilité de mon profil</a>
          }
        </div>
      </header>
    }
    <div class="conteneur page">
      @if (erreur(); as e) {
        @if (introuvable()) {
          <ua-etat-vide icone="utilisateur" titre="Ce profil n'est pas public"
            texte="Cet habitant a masqué son profil, ou ce nom ne correspond à aucun habitant.">
            <a routerLink="/classement" class="btn btn-contour">Voir le classement</a>
          </ua-etat-vide>
        } @else {
          <ua-erreur [message]="e" (reessayer)="charger(username())" />
        }
      } @else if (p(); as p) {
        <dl class="chiffres-publics">
          <div>
            <dt>Points</dt>
            <dd class="chiffres">{{ p.points | number }}</dd>
          </div>
          <div>
            <dt>Problèmes résolus</dt>
            <dd class="chiffres">{{ p.compteurs.resolus }}</dd>
          </div>
          <div>
            <dt>Encore ouverts</dt>
            <dd class="chiffres">{{ p.compteurs.ouverts }}</dd>
          </div>
          <div>
            <dt>Fiabilité</dt>
            <dd class="chiffres">
              @if (p.fiabilite !== null) { {{ p.fiabilite }} % } @else { <span class="bientot">bientôt</span> }
            </dd>
          </div>
        </dl>
        <p class="note texte-3">
          Signalements publiés sous son nom seulement : les envois anonymes ne sont jamais montrés.
          @if (p.fiabilite === null) { La fiabilité s'affiche après 5 signalements jugés par les services. }
          @else { Fiabilité : part de ses signalements jugés qui étaient fondés. }
        </p>

        <section class="bloc" aria-labelledby="titre-badges">
          <h2 id="titre-badges">Badges <span class="texte-3 compte">{{ p.badges.length }} sur {{ p.badges_total }}</span></h2>
          @if (p.badges.length) {
            <ul class="badges">
              @for (b of p.badges; track b.code) {
                <li><ua-icone nom="medaille" [taille]="18" /><span>{{ b.nom }}</span><time class="texte-3" [attr.datetime]="b.date">{{ b.date | dateLongue }}</time></li>
              }
            </ul>
          } @else {
            <p class="texte-2">Pas encore de badge : le premier arrive avec le premier problème résolu.</p>
          }
        </section>

        <section class="bloc" aria-labelledby="titre-signalements">
          <h2 id="titre-signalements">Ses signalements
            @if (p.compteurs.total > p.signalements.length) { <span class="texte-3 compte">les {{ p.signalements.length }} plus récents sur {{ p.compteurs.total }}</span> }
          </h2>
          @if (p.signalements.length) {
            <ul class="grille">
              @for (s of p.signalements; track s.id) { <li><ua-fiche-signalement [signalement]="s" /></li> }
            </ul>
          } @else {
            <p class="texte-2">Aucun signalement publié sous son nom pour l'instant.</p>
          }
        </section>
      } @else {
        <ua-squelette-liste [nombre]="3" />
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 4rem; }
    .identite-publique {
      display: flex; align-items: center; gap: 1.1rem; flex-wrap: wrap;
      .qui { flex: 1; min-width: 12rem; }
      h1 { font-size: clamp(2rem, 1.4rem + 2.4vw, 3.25rem); overflow-wrap: anywhere; }
      .ligne { display: flex; align-items: center; flex-wrap: wrap; gap: 0.6rem; margin-top: 0.4rem; font-size: var(--t-sm); }
    }
    .chiffres-publics {
      display: grid; grid-template-columns: repeat(4, 1fr); margin-top: 0;
      border-block: 1px solid var(--trait);
      > div { padding: 1rem 1.1rem; }
      > div + div { border-left: 1px solid var(--trait); }
      dt { color: var(--texte-2); font-size: var(--t-sm); font-weight: 600; }
      dd { margin: 0.2rem 0 0; font-size: var(--t-2xl); font-weight: 800; color: var(--encre); letter-spacing: -0.02em; }
      .bientot { font-size: var(--t-base); font-weight: 600; color: var(--texte-3); }
    }
    .note { margin-top: 0.6rem; font-size: var(--t-sm); max-width: 70ch; }
    .bloc { margin-top: 2.25rem; }
    h2 { font-size: var(--t-lg); display: flex; align-items: baseline; gap: 0.6rem; flex-wrap: wrap; margin-bottom: 0.9rem; }
    .compte { font-size: var(--t-sm); font-weight: 600; }
    .badges {
      display: flex; flex-wrap: wrap; gap: 0.5rem; padding: 0; list-style: none;
      li {
        display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.45rem 0.8rem;
        border: 1px solid var(--trait); border-radius: var(--r-rond); background: var(--surface);
        font-size: var(--t-sm); font-weight: 600; color: var(--encre);
      }
      ua-icone { color: var(--signal-fonce); }
      time { font-weight: 500; font-size: var(--t-xs); }
    }
    .grille { display: grid; grid-template-columns: repeat(auto-fill, minmax(20rem, 1fr)); gap: 0.75rem; padding: 0; list-style: none; }
    @media (max-width: 640px) {
      .chiffres-publics { grid-template-columns: 1fr 1fr; > div:nth-child(3) { border-left: 0; } > div:nth-child(n + 3) { border-top: 1px solid var(--trait); } }
      .grille { grid-template-columns: 1fr; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageProfilPublic {
  private readonly api = inject(Api);

  /** Nom d'utilisateur dans l'adresse (/citoyens/:username) */
  readonly username = input.required<string>();

  protected readonly p = signal<ProfilCitoyen | null>(null);
  protected readonly erreur = signal('');
  protected readonly introuvable = signal(false);
  protected readonly depuis = computed(() => {
    const p = this.p();
    return p ? MOIS_ANNEE.format(new Date(p.membre_depuis)) : '';
  });

  constructor() {
    effect(() => {
      const nom = this.username();
      untracked(() => this.charger(nom));
    });
  }

  protected async charger(nom: string) {
    this.p.set(null);
    this.erreur.set('');
    this.introuvable.set(false);
    try {
      const p = await firstValueFrom(this.api.citoyen(nom));
      this.p.set(p);
      document.title = `${p.username} · UrbanAlert`;
    } catch (e) {
      const err = e as ErreurApi;
      this.introuvable.set(err.statut === 404);
      this.erreur.set(err.erreur);
    }
  }
}
