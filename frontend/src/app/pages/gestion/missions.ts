// ==========================================
// MISSIONS DU SERVICE (agents et administrateur général, lot 5)
// Liste des missions (l'agent voit celles de son service), publication :
// zone tracée sur la carte (centre + rayon), types recherchés, bonus par
// signalement validé, places, objectif, date limite, ouverte aux citoyens
// fiables ou réservée aux signaleurs certifiés.
// Règles : UrbanAlert/missions/services.py.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, ListeMissionsGestion, Position } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Carte } from '../../partage/carte';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';
import { DateLonguePipe } from '../../partage/outils';
import { JaugeMission, TONS_MISSION, cerclesMissions } from '../missions/missions';

@Component({
  selector: 'ua-page-missions-gestion',
  imports: [RouterLink, Carte, EtatVide, MessageErreur, Icone, DateLonguePipe, JaugeMission],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Missions</h1>
        <p class="texte-2">Demandez l'aide des habitants sur une zone : chaque signalement que vous validez pour la mission
          rapporte le bonus à son auteur.</p>
      </div>
      <div class="actions-tete">
        <a routerLink="/gestion/missions/nouvelle" class="btn btn-signal"><ua-icone nom="plus" [taille]="18" />Publier une mission</a>
      </div>
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      @if (!d.missions.length) {
        <ua-etat-vide icone="cible" titre="Aucune mission publiée"
          texte="Une mission concentre les signalements des habitants sur une zone et des problèmes précis, avant des travaux ou une tournée." />
      } @else {
        <div class="disposition">
          <ul class="liste">
            @for (m of d.missions; track m.id) {
              <li class="panneau ligne" [style.--couleur]="m.service.couleur">
                <div class="titre">
                  <a [routerLink]="['/gestion/missions', m.id]">{{ m.titre }}</a>
                  <span class="texte-3 petit">
                    @if (d.peut_choisir_service) { {{ m.service.service || m.service.nom }} · }
                    code {{ m.code }} · jusqu'au {{ m.date_limite | dateLongue }}
                  </span>
                </div>
                <span class="etat" [attr.data-ton]="tons[m.etat]">{{ m.etat_libelle }}</span>
                <ua-jauge-mission [validees]="m.validees" [objectif]="m.objectif" />
                <span class="chiffres petit">{{ m.participants }}/{{ m.places }} participants</span>
                @if (m.a_valider) {
                  <a class="a-valider" [routerLink]="['/gestion/missions', m.id]">
                    <ua-icone nom="sablier" [taille]="14" />{{ m.a_valider }} à valider
                  </a>
                } @else { <span></span> }
              </li>
            }
          </ul>
          <ua-carte class="carte" [cercles]="cercles()" libelle="Zones des missions" espace="gestion" />
        </div>
      }
    } @else {
      <div class="squelette" style="height: 240px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .disposition { display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(0, 1fr); gap: 1rem; align-items: start; }
    .carte { position: sticky; top: 1rem; height: min(70vh, 560px); border-radius: var(--r-l); overflow: hidden; border: 1px solid var(--trait); }
    .liste { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.6rem; }
    .ligne { position: relative; display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 0.6rem 1rem; align-items: center;
      padding: 0.9rem 1rem 0.9rem 1.25rem; overflow: hidden; }
    .ligne::before { content: ''; position: absolute; inset: 0 auto 0 0; width: 5px; background: var(--couleur); }
    .titre { display: flex; flex-direction: column; gap: 0.15rem; min-width: 0; }
    .titre a { font-weight: 750; color: var(--encre); }
    .petit { font-size: var(--t-xs); }
    .etat { justify-self: end; padding: 0.12rem 0.6rem; border-radius: var(--r-rond); font-size: var(--t-xs); font-weight: 750;
      background: var(--gris-pale); color: var(--gris-texte); }
    .etat[data-ton='vert'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .etat[data-ton='bleu'] { background: var(--lagune-pale); color: var(--lagune-texte); }
    .a-valider { justify-self: end; display: inline-flex; align-items: center; gap: 0.3rem; padding: 0.15rem 0.6rem; border-radius: var(--r-rond);
      background: var(--signal); color: var(--encre); font-size: var(--t-xs); font-weight: 800; text-decoration: none; }
    @media (max-width: 1000px) {
      .disposition { grid-template-columns: 1fr; }
      .carte { position: relative; top: 0; height: 320px; order: -1; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageMissionsGestion {
  private readonly api = inject(Api);
  protected readonly tons = TONS_MISSION;
  protected readonly d = signal<ListeMissionsGestion | null>(null);
  protected readonly erreur = signal('');
  protected readonly cercles = computed(() => cerclesMissions(this.d()?.missions ?? [], (m) => `/gestion/missions/${m.id}`));

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.missionsGestion()));
    } catch {
      this.erreur.set("Les missions n'ont pas pu être chargées.");
    }
  }
}

// ------------------------------------------
// Publier une mission
// ------------------------------------------

function jourIso(decalage: number): string {
  const d = new Date();
  d.setDate(d.getDate() + decalage);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

@Component({
  selector: 'ua-page-nouvelle-mission',
  imports: [FormsModule, RouterLink, DecimalPipe, Carte, Icone, MessageErreur],
  template: `
    <a routerLink="/gestion/missions" class="retour"><ua-icone nom="fleche-gauche" [taille]="16" />Missions</a>
    <header class="tete-gestion">
      <div>
        <h1>Publier une mission</h1>
        <p class="texte-2">Les habitants verront la zone sur la carte et pourront prendre une place.</p>
      </div>
    </header>

    @if (regles(); as r) {
      <form class="formulaire" (ngSubmit)="publier()">
        <section class="panneau panneau-pad bloc">
          <h2>La mission</h2>
          <label class="champ">
            <span class="etiquette">Titre</span>
            <input class="controle" name="titre" maxlength="120" required [(ngModel)]="titre"
              placeholder="Ex. : Recenser les nids-de-poule de Hamdallaye" />
          </label>
          <label class="champ">
            <span class="etiquette">Ce que vous demandez aux habitants</span>
            <textarea class="controle" name="description" rows="4" [maxlength]="r.description_max" [(ngModel)]="description"
              placeholder="Ce qu'il faut signaler, pourquoi, et comment prendre la photo"></textarea>
            <span class="aide">{{ description.length }} / {{ r.description_max }} caractères (20 au moins)</span>
          </label>

          @if (peutChoisirService()) {
            <label class="champ">
              <span class="etiquette">Service qui mène la mission</span>
              <select class="controle" name="categorie" [ngModel]="categorie()" (ngModelChange)="choisirService($event)">
                <option [ngValue]="null">Choisir…</option>
                @for (c of categories(); track c.id) { <option [ngValue]="c.id">{{ c.service || c.nom }}</option> }
              </select>
            </label>
          }

          @if (service(); as s) {
            <fieldset class="types">
              <legend class="etiquette">Problèmes recherchés <span class="texte-3">(aucun coché : tous ceux du service)</span></legend>
              <div class="cases">
                @for (sc of s.sous_categories; track sc.id) {
                  <label class="case" [class.cochee]="types().has(sc.id)">
                    <input type="checkbox" [checked]="types().has(sc.id)" (change)="basculer(sc.id)" />{{ sc.nom }}
                  </label>
                }
              </div>
            </fieldset>
          }
        </section>

        <section class="panneau panneau-pad bloc">
          <h2>La zone</h2>
          <p class="texte-2 petit">Cliquez sur la carte pour placer le centre, puis réglez le rayon.</p>
          <ua-carte class="carte-zone" mode="choix" [position]="centre()" [rayonChoix]="centre() ? rayon() : null"
            (choix)="centre.set($event)" (horsZone)="horsZone()" libelle="Choisir le centre de la zone" />
          <label class="champ">
            <span class="etiquette">Rayon : <strong class="chiffres">{{ rayon() | number }} m</strong></span>
            <input type="range" name="rayon" [min]="r.rayon_min_m" [max]="r.rayon_max_m" step="50"
              [ngModel]="rayon()" (ngModelChange)="rayon.set(+$event)" />
          </label>
        </section>

        <section class="panneau panneau-pad bloc">
          <h2>Places, bonus et durée</h2>
          <div class="grille-champs">
            <label class="champ"><span class="etiquette">Bonus par signalement validé (points)</span>
              <input class="controle chiffres" type="number" name="bonus" [min]="r.bonus_min" [max]="r.bonus_max" [(ngModel)]="bonus" /></label>
            <label class="champ"><span class="etiquette">Places</span>
              <input class="controle chiffres" type="number" name="places" min="1" [max]="r.places_max" [(ngModel)]="places" /></label>
            <label class="champ"><span class="etiquette">Objectif (signalements validés)</span>
              <input class="controle chiffres" type="number" name="objectif" min="1" [max]="r.objectif_max" [(ngModel)]="objectif" /></label>
            <label class="champ"><span class="etiquette">Date limite (à 23 h 59)</span>
              <input class="controle" type="date" name="date_limite" [min]="demain" [max]="jourMax(r.duree_max_jours)" [(ngModel)]="dateLimite" /></label>
          </div>

          <fieldset class="public">
            <legend class="etiquette">Qui peut participer ?</legend>
            <label class="choix" [class.actif]="!reservee">
              <input type="radio" name="reservee" [value]="false" [(ngModel)]="reservee" />
              <span><strong>Les citoyens fiables</strong>
                <small>Fiabilité d'au moins {{ r.fiabilite_missions }} %, ou pas encore mesurée.</small></span>
            </label>
            <label class="choix" [class.actif]="reservee">
              <input type="radio" name="reservee" [value]="true" [(ngModel)]="reservee" />
              <span><strong>Les signaleurs certifiés seulement</strong>
                <small>Pour une zone sensible ou un recensement exigeant.</small></span>
            </label>
          </fieldset>

          <p class="budget" role="status">
            <ua-icone nom="billet" [taille]="18" />
            <span>Au plus <strong class="chiffres">{{ (bonus || 0) * (objectif || 0) | number }} points</strong> de bonus
              (soit {{ (bonus || 0) * (objectif || 0) * r.valeur_point | number }} GNF simulés) si l'objectif est atteint.</span>
          </p>
        </section>

        @if (erreur()) { <ua-erreur [message]="erreur()" [reessayable]="false" /> }
        <div class="envoi">
          <a routerLink="/gestion/missions" class="btn btn-fantome">Annuler</a>
          <button type="submit" class="btn btn-encre" [disabled]="envoi() || !centre()">
            <ua-icone nom="megaphone" [taille]="18" />Publier la mission
          </button>
        </div>
      </form>
    } @else {
      <div class="squelette" style="height: 320px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .retour { display: inline-flex; align-items: center; gap: 0.35rem; margin-bottom: 0.75rem; font-size: var(--t-sm); font-weight: 650;
      color: var(--texte-2); text-decoration: none; }
    .formulaire { display: grid; gap: 1rem; max-width: 860px; }
    .bloc { display: grid; gap: 0.9rem; }
    .bloc h2 { font-size: var(--t-lg); }
    .petit { font-size: var(--t-sm); margin-top: -0.5rem; }
    .aide { font-size: var(--t-xs); color: var(--texte-3); }
    .carte-zone { height: 360px; border-radius: var(--r-m); overflow: hidden; border: 1px solid var(--trait); }
    input[type='range'] { width: 100%; accent-color: var(--encre); }
    fieldset { border: 0; margin: 0; padding: 0; display: grid; gap: 0.5rem; }
    .cases { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .case { display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.35rem 0.7rem; border: 1.5px solid var(--trait);
      border-radius: var(--r-rond); font-size: var(--t-sm); font-weight: 600; cursor: pointer; background: var(--surface); }
    .case.cochee { border-color: var(--encre); background: var(--signal-pale); }
    .case input { accent-color: var(--encre); }
    .grille-champs { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.9rem; }
    .public { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .public legend { grid-column: 1 / -1; margin-bottom: 0.4rem; }
    .choix { display: flex; gap: 0.6rem; align-items: flex-start; padding: 0.75rem 0.9rem; border: 1.5px solid var(--trait);
      border-radius: var(--r-m); cursor: pointer; }
    .choix.actif { border-color: var(--encre); box-shadow: inset 0 0 0 1px var(--encre); }
    .choix input { margin-top: 0.2rem; accent-color: var(--encre); }
    .choix strong { display: block; color: var(--encre); }
    .choix small { color: var(--texte-2); }
    .budget { display: flex; gap: 0.5rem; align-items: flex-start; padding: 0.7rem 0.9rem; border-radius: var(--r-m);
      background: var(--mangrove-pale); color: var(--mangrove-texte); font-size: var(--t-sm); }
    .budget ua-icone { flex-shrink: 0; margin-top: 0.1rem; }
    .envoi { display: flex; justify-content: flex-end; gap: 0.6rem; }
    @media (max-width: 640px) { .grille-champs, .public { grid-template-columns: 1fr; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageNouvelleMission {
  private readonly api = inject(Api);
  private readonly router = inject(Router);
  private readonly notifications = inject(Notifications);
  private readonly session = inject(Session);
  private readonly referentiel = inject(ReferentielStore);

  protected readonly regles = signal<ListeMissionsGestion['regles'] | null>(null);
  protected readonly peutChoisirService = computed(() => this.session.administrateur());
  protected readonly categories = computed(() => this.referentiel.donnees()?.categories ?? []);
  protected readonly categorie = signal<number | null>(null);
  /** Service de l'agent, ou celui que l'administrateur a choisi */
  protected readonly service = computed(() => {
    const id = this.peutChoisirService() ? this.categorie() : this.session.service()?.id;
    return this.categories().find((c) => c.id === id) ?? null;
  });
  protected readonly types = signal(new Set<number>());
  protected readonly centre = signal<Position | null>(null);
  protected readonly rayon = signal(800);
  protected readonly envoi = signal(false);
  protected readonly erreur = signal('');
  protected readonly demain = jourIso(1);

  protected titre = '';
  protected description = '';
  protected bonus = 5;
  protected places = 10;
  protected objectif = 20;
  protected dateLimite = jourIso(30);
  protected reservee = false;

  constructor() {
    firstValueFrom(this.api.missionsGestion()).then(
      (d) => this.regles.set(d.regles),
      () => this.erreur.set("Les règles des missions n'ont pas pu être chargées."),
    );
  }

  protected jourMax(jours: number) {
    return jourIso(jours);
  }

  protected choisirService(id: number | null) {
    this.categorie.set(id);
    this.types.set(new Set());
  }

  protected basculer(id: number) {
    const types = new Set(this.types());
    if (types.has(id)) types.delete(id);
    else types.add(id);
    this.types.set(types);
  }

  protected horsZone() {
    this.notifications.erreur('Placez le centre de la zone dans Conakry.');
  }

  protected async publier() {
    const centre = this.centre();
    if (!centre) return;
    this.envoi.set(true);
    this.erreur.set('');
    try {
      const r = await firstValueFrom(
        this.api.creerMission({
          titre: this.titre.trim(),
          description: this.description.trim(),
          categorie: this.peutChoisirService() ? this.categorie() : null,
          sous_categories: [...this.types()],
          latitude: centre.lat,
          longitude: centre.lng,
          rayon_m: this.rayon(),
          bonus: this.bonus,
          places: this.places,
          objectif: this.objectif,
          date_limite: this.dateLimite,
          reservee_certifies: this.reservee,
        }),
      );
      this.notifications.succes(r.message);
      this.router.navigate(['/gestion/missions', r.id]);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
