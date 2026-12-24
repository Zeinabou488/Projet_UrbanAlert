// ==========================================
// TABLEAU DE SUIVI D'UNE MISSION (agents et administrateur général, lot 5)
// Avancement, carte de la zone et des signalements reçus, signalements à
// valider (le bonus est disponible tout de suite) ou à refuser avec un
// motif, participants, points versés, clôture avec un bilan.
// L'auteur d'un envoi anonyme n'est montré qu'à l'administrateur général.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ContributionGestion, ErreurApi, EtatContribution, PointCarte, TableauMission } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { BadgeStatut } from '../../partage/badges';
import { Carte } from '../../partage/carte';
import { Dialogue, EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { BadgeNiveau } from '../../partage/niveau';
import { Avatar, DateLonguePipe, TempsRelatifPipe } from '../../partage/outils';
import { JaugeMission, TONS_MISSION, cerclesMissions } from '../missions/missions';

/** Couleur des repères : à valider (jaune), validé (vert), refusé (latérite). */
const COULEURS_ETAT: Record<EtatContribution, string> = { a_valider: '#fcd116', validee: '#009460', refusee: '#ce1126' };

const ONGLETS: { code: EtatContribution; libelle: string }[] = [
  { code: 'a_valider', libelle: 'À valider' },
  { code: 'validee', libelle: 'Validés' },
  { code: 'refusee', libelle: 'Refusés' },
];

@Component({
  selector: 'ua-page-mission-gestion',
  imports: [
    FormsModule, RouterLink, DecimalPipe, Carte, Dialogue, EtatVide, MessageErreur, Icone, BadgeStatut, BadgeNiveau,
    Avatar, DateLonguePipe, TempsRelatifPipe, JaugeMission,
  ],
  template: `
    <a routerLink="/gestion/missions" class="retour"><ua-icone nom="fleche-gauche" [taille]="16" />Missions</a>

    @if (erreur(); as e) {
      <ua-erreur [message]="e" (reessayer)="charger()" />
    } @else if (d(); as d) {
      <header class="tete-gestion">
        <div>
          <h1>{{ d.mission.titre }}</h1>
          <p class="texte-2">
            <span class="etat" [attr.data-ton]="tons[d.mission.etat]">{{ d.mission.etat_libelle }}</span>
            {{ d.mission.service.service || d.mission.service.nom }} · code <strong class="chiffres">{{ d.mission.code }}</strong>
            · jusqu'au {{ d.mission.date_limite | dateLongue }}
            @if (d.mission.reservee_certifies) { · réservée aux signaleurs certifiés }
          </p>
        </div>
        <div class="actions-tete">
          <a class="btn btn-contour btn-sm" [routerLink]="['/missions', d.mission.code]"><ua-icone nom="oeil" [taille]="16" />Page publique</a>
          @if (d.peut_gerer && !d.mission.date_cloture) {
            <button type="button" class="btn btn-encre btn-sm" (click)="clotureOuverte.set(true)"><ua-icone nom="drapeau" [taille]="16" />Clôturer</button>
          }
        </div>
      </header>

      @if (!d.peut_gerer) {
        <p class="lecture-seule"><ua-icone nom="cadenas" [taille]="16" />Mission d'un autre service : lecture seule.</p>
      }

      <section class="indicateurs suivi" aria-label="Avancement">
        <div class="indicateur vert">
          <span class="libelle"><ua-icone nom="cercle-coche" [taille]="17" />Validés</span>
          <strong class="chiffres">{{ d.mission.validees }}<small> / {{ d.mission.objectif }}</small></strong>
          <ua-jauge-mission class="jauge-indicateur" [validees]="d.mission.validees" [objectif]="d.mission.objectif" />
        </div>
        <div class="indicateur" [class.accent]="d.mission.a_valider > 0">
          <span class="libelle"><ua-icone nom="sablier" [taille]="17" />À valider</span>
          <strong class="chiffres">{{ d.mission.a_valider }}</strong>
          <span class="detail">{{ d.mission.refusees }} refusé{{ d.mission.refusees > 1 ? 's' : '' }}</span>
        </div>
        <div class="indicateur bleu">
          <span class="libelle"><ua-icone nom="utilisateurs" [taille]="17" />Participants</span>
          <strong class="chiffres">{{ d.mission.participants }}<small> / {{ d.mission.places }}</small></strong>
          <span class="detail">places prises</span>
        </div>
        <div class="indicateur">
          <span class="libelle"><ua-icone nom="billet" [taille]="17" />Bonus versés</span>
          <strong class="chiffres">{{ d.paiement.points_verses | number }}<small> pts</small></strong>
          <span class="detail">{{ d.paiement.gnf_verses | number }} GNF simulés, sur {{ d.paiement.gnf_budget | number }} prévus</span>
        </div>
      </section>

      <div class="disposition">
        <section class="panneau envois" aria-labelledby="titre-envois">
          <div class="panneau-pad entete-envois">
            <h2 id="titre-envois">Signalements reçus</h2>
            <div class="onglets" role="tablist" aria-label="Filtrer les signalements">
              @for (o of onglets; track o.code) {
                <button type="button" role="tab" [attr.aria-selected]="onglet() === o.code" (click)="onglet.set(o.code)">
                  {{ o.libelle }} <span class="chiffres">{{ compte()[o.code] }}</span>
                </button>
              }
            </div>
          </div>
          @if (!visibles().length) {
            <ua-etat-vide icone="boite" [titre]="onglet() === 'a_valider' ? 'Rien à valider' : 'Aucun signalement'"
              texte="Les participants envoient leurs signalements avec le code de la mission, dans la zone." />
          } @else {
            <ul class="liste-envois">
              @for (c of visibles(); track c.id) {
                <li [attr.data-etat]="c.etat">
                  @if (c.signalement.photo) {
                    <img class="vignette" [src]="c.signalement.photo" alt="" loading="lazy" />
                  } @else {
                    <span class="vignette vide"><ua-icone nom="image" [taille]="20" /></span>
                  }
                  <div class="infos">
                    <a [routerLink]="['/gestion/signalements', c.signalement.id]">n° {{ c.signalement.id }} · {{ c.signalement.titre }}</a>
                    <span class="texte-3 petit">{{ c.signalement.sous_categorie }} · {{ c.signalement.quartier }} · {{ c.date | relatif }}</span>
                    <span class="qui petit">
                      @if (c.signalement.auteur; as a) {
                        <ua-avatar [photo]="a.photo" [initiales]="a.initiales" [taille]="22" />{{ a.username }}
                        @if (a.niveau) { <ua-niveau [niveau]="a.niveau" [compact]="true" /> }
                      } @else { <ua-icone nom="oeil-barre" [taille]="14" />Envoi anonyme }
                    </span>
                    @if (c.motif_refus) { <span class="motif petit">Motif : {{ c.motif_refus }}</span> }
                  </div>
                  <div class="decision">
                    <ua-statut [statut]="c.signalement.statut" />
                    @if (c.signalement.retire) { <span class="retire petit">Retiré</span> }
                    @if (c.etat === 'a_valider' && d.peut_gerer) {
                      <div class="boutons">
                        <button type="button" class="btn btn-contour btn-sm" (click)="ouvrirRefus(c)" [disabled]="envoi()">Refuser</button>
                        <button type="button" class="btn btn-succes btn-sm" (click)="valider(c)" [disabled]="envoi()">
                          <ua-icone nom="coche" [taille]="16" />Valider (+{{ c.bonus }})
                        </button>
                      </div>
                    } @else if (c.etat !== 'a_valider') {
                      <span class="texte-3 petit">{{ c.etat === 'validee' ? '+' + c.bonus + ' pts, ' : '' }}par {{ c.decidee_par }}, {{ c.date_decision | dateLongue }}</span>
                    }
                  </div>
                </li>
              }
            </ul>
          }
        </section>

        <div class="colonne">
          <section class="panneau carte-mission" aria-label="Zone et signalements">
            <ua-carte [cercles]="cercle()" [points]="points()" espace="gestion" libelle="Zone de la mission" />
            <p class="legende">
              <span><i style="background: #fcd116"></i>À valider</span>
              <span><i style="background: #009460"></i>Validé</span>
              <span><i style="background: #ce1126"></i>Refusé</span>
            </p>
          </section>

          <section class="panneau panneau-pad">
            <h2>Participants</h2>
            @if (!d.participants.length) {
              <p class="texte-2">Personne n'a encore pris de place.</p>
            } @else {
              <ul class="participants">
                @for (p of d.participants; track p.username) {
                  <li>
                    <ua-avatar [photo]="p.photo" [initiales]="p.initiales" [taille]="32" />
                    <div>
                      <strong>{{ p.username }}</strong>
                      <span class="texte-3 petit">inscrit {{ p.inscrit_le | relatif }} · fiabilité {{ p.fiabilite === null ? 'non mesurée' : p.fiabilite + ' %' }}</span>
                    </div>
                    <span class="chiffres score" title="Signalements validés / envoyés (hors envois anonymes)">{{ p.validees }}/{{ p.envoyes }}</span>
                  </li>
                }
              </ul>
            }
          </section>

          <section class="panneau panneau-pad">
            <h2>La mission</h2>
            <p class="description">{{ d.mission.description }}</p>
            <p class="texte-3 petit">Publiée le {{ d.mission.date_creation | dateLongue }}@if (d.mission.createur) { par {{ d.mission.createur }}}.
              Zone de {{ d.mission.zone.rayon_m | number }} m de rayon.
              Types : {{ d.mission.sous_categories.length ? noms(d.mission.sous_categories) : 'tous ceux du service' }}.</p>
            @if (d.mission.date_cloture) {
              <p class="bilan">Clôturée le {{ d.mission.date_cloture | dateLongue }}@if (d.mission.cloturee_par) { par {{ d.mission.cloturee_par }}}.
                @if (d.mission.bilan) { Bilan : {{ d.mission.bilan }} }</p>
            }
          </section>
        </div>
      </div>

      <ua-dialogue titre="Refuser le signalement pour la mission" [(ouvert)]="refusOuvert">
        @if (enRefus(); as c) {
          <p>« {{ c.signalement.titre }} » ne rapportera pas le bonus. Le signalement reste traité normalement par le service.</p>
          <label class="champ">
            <span class="etiquette">Motif, envoyé à l'auteur</span>
            <textarea class="controle" rows="3" maxlength="500" [ngModel]="motif()" (ngModelChange)="motif.set($event)"
              placeholder="Ex. : photo prise hors de la zone"></textarea>
          </label>
          <div class="actions-dialogue">
            <button type="button" class="btn btn-fantome" (click)="refusOuvert.set(false)">Revenir</button>
            <button type="button" class="btn btn-danger" [disabled]="envoi() || motif().trim().length < 5" (click)="refuser(c)">Refuser</button>
          </div>
        }
      </ua-dialogue>

      <ua-dialogue titre="Clôturer la mission" [(ouvert)]="clotureOuverte">
        <p>Plus aucun signalement ne pourra être envoyé pour la mission. Ceux qui attendent restent à valider.
          @switch (d.mission.participants) {
            @case (0) { }
            @case (1) { Le participant est prévenu. }
            @default { Les {{ d.mission.participants }} participants sont prévenus. }
          }</p>
        <label class="champ">
          <span class="etiquette">Bilan pour les participants <span class="texte-3">(facultatif)</span></span>
          <textarea class="controle" rows="3" maxlength="1500" [ngModel]="bilan()" (ngModelChange)="bilan.set($event)"
            placeholder="Ex. : les trous recensés seront rebouchés en janvier. Merci à tous."></textarea>
        </label>
        <div class="actions-dialogue">
          <button type="button" class="btn btn-fantome" (click)="clotureOuverte.set(false)">Revenir</button>
          <button type="button" class="btn btn-encre" [disabled]="envoi()" (click)="cloturer()">Clôturer</button>
        </div>
      </ua-dialogue>
    } @else {
      <div class="squelette" style="height: 320px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .retour { display: inline-flex; align-items: center; gap: 0.35rem; margin-bottom: 0.75rem; font-size: var(--t-sm); font-weight: 650;
      color: var(--texte-2); text-decoration: none; }
    .tete-gestion p { display: flex; flex-wrap: wrap; align-items: center; gap: 0.35rem; margin-top: 0.35rem; }
    .etat { padding: 0.12rem 0.6rem; border-radius: var(--r-rond); font-size: var(--t-xs); font-weight: 750; background: var(--gris-pale); color: var(--gris-texte); }
    .etat[data-ton='vert'] { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .etat[data-ton='bleu'] { background: var(--lagune-pale); color: var(--lagune-texte); }
    .lecture-seule { display: flex; align-items: center; gap: 0.4rem; margin-bottom: 1rem; color: var(--texte-2); font-size: var(--t-sm); }
    .suivi { grid-template-columns: repeat(4, minmax(0, 1fr)); margin-bottom: 1rem; }
    .suivi strong small { font-size: 1rem; font-weight: 700; color: var(--texte-3); }
    .jauge-indicateur ::ng-deep p { display: none; }
    .jauge-indicateur { margin-top: 0.35rem; }
    .disposition { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 1rem; align-items: start; }
    .colonne { display: grid; gap: 1rem; min-width: 0; }
    h2 { font-size: var(--t-lg); }
    .entete-envois { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.6rem; padding-bottom: 0.6rem; }
    .onglets { display: flex; flex-wrap: wrap; gap: 0.35rem; }
    .onglets button { display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.35rem 0.75rem; border-radius: var(--r-rond);
      border: 1.5px solid var(--trait); background: var(--surface); font-weight: 650; font-size: var(--t-sm); }
    .onglets button[aria-selected='true'] { border-color: var(--encre); background: var(--encre); color: white; }
    .onglets span { font-size: var(--t-xs); opacity: 0.8; }
    .liste-envois { list-style: none; margin: 0; padding: 0; }
    .liste-envois li { display: grid; grid-template-columns: 56px minmax(0, 1fr) auto; gap: 0.8rem; align-items: start;
      padding: 0.8rem 1.1rem; border-top: 1px solid var(--trait); }
    .vignette { width: 56px; height: 56px; border-radius: var(--r-s); object-fit: cover; background: var(--surface-2); }
    .vignette.vide { display: grid; place-items: center; color: var(--texte-3); }
    .infos { display: flex; flex-direction: column; gap: 0.2rem; min-width: 0; }
    .infos a { font-weight: 700; color: var(--encre); }
    .qui { display: inline-flex; align-items: center; gap: 0.35rem; color: var(--texte-2); font-weight: 600; }
    .petit { font-size: var(--t-xs); }
    .motif { color: var(--laterite-texte); }
    .decision { display: flex; flex-direction: column; align-items: flex-end; gap: 0.4rem; text-align: right; max-width: 15rem; }
    .boutons { display: flex; gap: 0.4rem; flex-wrap: wrap; justify-content: flex-end; }
    .retire { color: var(--laterite-texte); font-weight: 700; }
    .carte-mission { overflow: hidden; }
    .carte-mission ua-carte { height: 320px; }
    .legende { display: flex; flex-wrap: wrap; gap: 0.9rem; padding: 0.55rem 1rem; border-top: 1px solid var(--trait); font-size: var(--t-xs); color: var(--texte-2); }
    .legende span { display: inline-flex; align-items: center; gap: 0.35rem; }
    .legende i { width: 10px; height: 10px; border-radius: 50%; box-shadow: 0 0 0 2px var(--surface), 0 0 0 3px var(--trait-fort); }
    .participants { list-style: none; margin: 0.7rem 0 0; padding: 0; display: grid; gap: 0.55rem; }
    .participants li { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0.6rem; align-items: center; }
    .participants div { display: flex; flex-direction: column; min-width: 0; }
    .participants strong { color: var(--encre); }
    .score { font-weight: 800; color: var(--mangrove-texte); }
    .description { white-space: pre-line; margin: 0.6rem 0; line-height: 1.5; }
    .bilan { margin-top: 0.6rem; padding: 0.6rem 0.8rem; border-radius: var(--r-m); background: var(--mangrove-pale); color: var(--mangrove-texte); font-size: var(--t-sm); }
    .actions-dialogue { display: flex; justify-content: flex-end; gap: 0.6rem; flex-wrap: wrap; margin-top: 0.4rem; }
    @media (max-width: 1100px) { .disposition { grid-template-columns: 1fr; } }
    @media (max-width: 760px) { .suivi { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
    @media (max-width: 560px) {
      .liste-envois li { grid-template-columns: 48px minmax(0, 1fr); }
      .decision { grid-column: 1 / -1; align-items: flex-start; text-align: left; max-width: none; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageMissionGestion {
  readonly id = input.required<string>();

  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly tons = TONS_MISSION;
  protected readonly onglets = ONGLETS;

  protected readonly d = signal<TableauMission | null>(null);
  protected readonly erreur = signal('');
  protected readonly envoi = signal(false);
  protected readonly onglet = signal<EtatContribution>('a_valider');
  protected readonly refusOuvert = signal(false);
  protected readonly enRefus = signal<ContributionGestion | null>(null);
  protected readonly motif = signal('');
  protected readonly clotureOuverte = signal(false);
  protected readonly bilan = signal('');

  protected readonly compte = computed(() => {
    const compte: Record<EtatContribution, number> = { a_valider: 0, validee: 0, refusee: 0 };
    for (const c of this.d()?.contributions ?? []) compte[c.etat]++;
    return compte;
  });
  protected readonly visibles = computed(() => (this.d()?.contributions ?? []).filter((c) => c.etat === this.onglet()));
  protected readonly cercle = computed(() => {
    const m = this.d()?.mission;
    return m ? cerclesMissions([m], () => '').map((c) => ({ ...c, lien: undefined, actif: true })) : [];
  });
  protected readonly points = computed<PointCarte[]>(() =>
    (this.d()?.contributions ?? [])
      .filter((c) => c.signalement.position)
      .map((c) => ({
        id: c.signalement.id,
        titre: c.signalement.titre,
        statut: c.signalement.statut.code,
        urgence: false,
        categorie_id: this.d()!.mission.service.id,
        couleur: COULEURS_ETAT[c.etat],
        commune: c.signalement.commune,
        quartier: c.signalement.quartier,
        nb_votes: 0,
        date_creation: c.date,
        lat: c.signalement.position!.lat,
        lng: c.signalement.position!.lng,
        sous_categorie: c.signalement.sous_categorie,
        peut_agir: this.d()!.peut_gerer,
      })),
  );

  constructor() {
    effect(() => {
      this.id();
      untracked(() => this.charger());
    });
  }

  protected noms(liste: { nom: string }[]) {
    return liste.map((x) => x.nom).join(', ');
  }

  protected async charger() {
    this.erreur.set('');
    try {
      const d = await firstValueFrom(this.api.tableauMission(+this.id()));
      this.d.set(d);
      // Rien à valider : on montre directement ceux qui sont validés
      if (!d.mission.a_valider && this.onglet() === 'a_valider' && d.contributions.length) this.onglet.set('validee');
    } catch (e) {
      const erreur = e as ErreurApi;
      this.erreur.set(erreur.statut === 404 ? 'Cette mission n’existe pas.' : "Le tableau de la mission n'a pas pu être chargé.");
    }
  }

  private async decider(c: ContributionGestion, decision: 'valider' | 'refuser', motif = '') {
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.deciderContribution(c.id, decision, motif));
      this.notifications.succes(r.message);
      const onglet = this.onglet();
      await this.charger();
      this.onglet.set(onglet);
      return true;
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
      return false;
    } finally {
      this.envoi.set(false);
    }
  }

  protected valider(c: ContributionGestion) {
    this.decider(c, 'valider');
  }

  protected ouvrirRefus(c: ContributionGestion) {
    this.enRefus.set(c);
    this.motif.set('');
    this.refusOuvert.set(true);
  }

  protected async refuser(c: ContributionGestion) {
    if (await this.decider(c, 'refuser', this.motif().trim())) this.refusOuvert.set(false);
  }

  protected async cloturer() {
    this.envoi.set(true);
    try {
      const d = await firstValueFrom(this.api.cloturerMission(this.d()!.mission.id, this.bilan().trim()));
      this.d.set(d);
      if (d.message) this.notifications.succes(d.message);
      this.clotureOuverte.set(false);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
