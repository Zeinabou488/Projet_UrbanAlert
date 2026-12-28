// ==========================================
// MISSIONS DE LA VILLE (lot 5)
// Un service publie une mission : une zone (cercle sur la carte), les types
// de problèmes recherchés, un bonus par signalement validé, des places et
// une date limite. Le citoyen prend une place, signale dans la zone, et
// gagne le bonus quand l'agent valide son signalement.
// Règles : UrbanAlert/missions/services.py.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, effect, inject, input, signal, untracked } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { EtatMission, ErreurApi, FicheMission, ListeMissions, ResumeMission } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { Carte, CercleCarte } from '../../partage/carte';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';
import { DateLonguePipe, NomServicePipe } from '../../partage/outils';

/** Couleur du badge d'état d'une mission. */
export const TONS_MISSION: Record<EtatMission, string> = {
  ouverte: 'vert', complete: 'bleu', terminee: 'gris', cloturee: 'gris',
};

/** Cercles des missions sur la carte (ouvertes en trait plein). */
export function cerclesMissions(missions: ResumeMission[], lien: (m: ResumeMission) => string): CercleCarte[] {
  return missions.map((m) => ({
    ...m.zone,
    couleur: m.service.couleur,
    titre: `${m.titre} (${m.code})`,
    lien: lien(m),
    actif: m.etat === 'ouverte',
  }));
}

/** Jours restants avant la date limite, en toutes lettres. */
export function delaiRestant(iso: string): string {
  const jours = Math.ceil((new Date(iso).getTime() - Date.now()) / 86_400_000);
  if (jours <= 0) return 'Date limite passée';
  if (jours === 1) return 'Dernier jour';
  return `Encore ${jours} jours`;
}

// ------------------------------------------
// Jauge d'avancement : signalements validés sur l'objectif
// ------------------------------------------

@Component({
  selector: 'ua-jauge-mission',
  template: `
    <div class="jauge" role="progressbar" [attr.aria-valuenow]="validees()" aria-valuemin="0" [attr.aria-valuemax]="objectif()"
      [attr.aria-label]="validees() + ' signalements validés sur ' + objectif()">
      <span [style.width.%]="part()"></span>
    </div>
    <p class="chiffres"><strong>{{ validees() }}</strong> / {{ objectif() }} signalements validés</p>
  `,
  styles: `
    :host { display: block; }
    .jauge { height: 10px; border-radius: 5px; background: var(--surface-2); overflow: hidden; box-shadow: inset 0 0 0 1px var(--trait); }
    .jauge span { display: block; height: 100%; border-radius: inherit; background: var(--couleur, var(--mangrove));
      transition: width 700ms var(--ease); }
    p { margin-top: 0.35rem; font-size: var(--t-sm); color: var(--texte-2); }
    strong { color: var(--encre); font-weight: 800; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class JaugeMission {
  readonly validees = input.required<number>();
  readonly objectif = input.required<number>();
  protected readonly part = computed(() => Math.min(100, Math.round((this.validees() * 100) / Math.max(1, this.objectif()))));
}

// ------------------------------------------
// Liste publique
// ------------------------------------------

@Component({
  selector: 'ua-page-missions',
  imports: [RouterLink, Carte, EtatVide, MessageErreur, Icone, DateLonguePipe, JaugeMission],
  template: `
    <header class="entete-page bandeau-nuit">
      <div class="conteneur tete">
        <div>
          <h1>Missions de la ville</h1>
          <p class="texte-2">Un service a besoin de vos yeux sur une zone précise. Signalez-y les problèmes qu'il recherche :
            chaque signalement validé par l'agent vous rapporte un bonus de points.</p>
        </div>
        @if (session.utilisateur()?.gagne_des_points) {
          <a routerLink="/certification" class="btn btn-contour btn-sm"><ua-icone nom="bouclier-ok" [taille]="16" />Signaleur certifié</a>
        }
      </div>
    </header>
    <div class="conteneur page">

      <ol class="etapes" aria-label="Comment participer">
        <li><span class="num">1</span><span><strong>Prenez une place</strong> sur la fiche de la mission.</span></li>
        <li><span class="num">2</span><span><strong>Signalez dans le cercle</strong> un problème du type recherché.</span></li>
        <li><span class="num">3</span><span><strong>L'agent valide</strong> : le bonus est disponible tout de suite.</span></li>
      </ol>

      <div class="onglets" role="tablist" aria-label="Missions">
        <button type="button" role="tab" [attr.aria-selected]="onglet() === 'ouvertes'" (click)="charger('ouvertes')">
          En cours @if (d(); as d) { <span class="chiffres">{{ d.compteurs.ouvertes }}</span> }
        </button>
        <button type="button" role="tab" [attr.aria-selected]="onglet() === 'terminees'" (click)="charger('terminees')">
          Terminées @if (d(); as d) { <span class="chiffres">{{ d.compteurs.terminees }}</span> }
        </button>
      </div>

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger(onglet())" />
      } @else if (d(); as d) {
        @if (!d.missions.length) {
          <ua-etat-vide icone="cible" [titre]="onglet() === 'ouvertes' ? 'Aucune mission en cours' : 'Aucune mission terminée'"
            texte="Les services publient des missions quand ils ont besoin des habitants sur un quartier. Revenez bientôt." />
        } @else {
          <div class="disposition">
            <ul class="missions" [attr.aria-busy]="chargement()">
              @for (m of d.missions; track m.id) {
                <li class="panneau mission" [style.--couleur]="m.service.couleur">
                  <div class="haut">
                    <span class="service"><ua-icone [nom]="iconeCat(m.service.icone)" [taille]="16" />{{ m.service.service || m.service.nom }}</span>
                    <span class="etat" [attr.data-ton]="tons[m.etat]">{{ m.etat_libelle }}</span>
                  </div>
                  <h2><a [routerLink]="['/missions', m.code]">{{ m.titre }}</a></h2>
                  <p class="extrait">{{ m.extrait }}</p>
                  <ua-jauge-mission [validees]="m.validees" [objectif]="m.objectif" />
                  <dl class="faits">
                    <div><dt>Bonus</dt><dd class="bonus chiffres">+{{ m.bonus }} pts</dd></div>
                    <div><dt>Places</dt><dd class="chiffres">{{ m.places_restantes }} libre{{ m.places_restantes > 1 ? 's' : '' }} sur {{ m.places }}</dd></div>
                    <div><dt>{{ m.etat === 'ouverte' ? delai(m.date_limite) : 'Terminée' }}</dt>
                      <dd>jusqu'au {{ m.date_limite | dateLongue }}</dd></div>
                  </dl>
                  <div class="bas">
                    <span class="code" title="Code à taper dans le formulaire « Signaler »">Code <strong>{{ m.code }}</strong></span>
                    @if (m.reservee_certifies) { <span class="pastille certifies"><ua-icone nom="bouclier-ok" [taille]="14" />Réservée aux certifiés</span> }
                    @if (m.ma_participation) { <span class="pastille moi"><ua-icone nom="coche" [taille]="14" />Vous participez</span> }
                  </div>
                </li>
              }
            </ul>
            <ua-carte class="carte" [cercles]="cercles()" libelle="Zones des missions" />
          </div>
        }
      } @else {
        <div class="squelette" style="height: 320px; border-radius: var(--r-l)"></div>
      }
    </div>
  `,
  styleUrl: './missions.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageMissions {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  protected readonly tons = TONS_MISSION;
  protected readonly iconeCat = iconeCategorie;
  protected readonly delai = delaiRestant;

  protected readonly d = signal<ListeMissions | null>(null);
  protected readonly onglet = signal<'ouvertes' | 'terminees'>('ouvertes');
  protected readonly erreur = signal('');
  protected readonly chargement = signal(false);
  protected readonly cercles = computed(() => cerclesMissions(this.d()?.missions ?? [], (m) => `/missions/${m.code}`));

  constructor() {
    this.charger('ouvertes');
  }

  protected async charger(onglet: 'ouvertes' | 'terminees') {
    this.onglet.set(onglet);
    this.chargement.set(true);
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.missions(onglet)));
    } catch {
      this.erreur.set("Les missions n'ont pas pu être chargées.");
    } finally {
      this.chargement.set(false);
    }
  }
}

// ------------------------------------------
// Fiche d'une mission
// ------------------------------------------

@Component({
  selector: 'ua-page-mission',
  imports: [RouterLink, DecimalPipe, Carte, MessageErreur, Icone, DateLonguePipe, NomServicePipe, JaugeMission],
  template: `
    <header class="entete-page bandeau-nuit entete-mission">
      <div class="conteneur">
        <a routerLink="/missions" class="retour"><ua-icone nom="fleche-gauche" [taille]="16" />Toutes les missions</a>
        @if (!erreur() && d(); as d) {
          <div class="tete-fiche" [style.--couleur]="d.mission.service.couleur">
            <div class="haut">
              <span class="service"><ua-icone [nom]="iconeCat(d.mission.service.icone)" [taille]="16" />{{ d.mission.createur }}</span>
              <span class="etat" [attr.data-ton]="tons[d.mission.etat]">{{ d.mission.etat_libelle }}</span>
              @if (d.mission.reservee_certifies) { <span class="pastille certifies"><ua-icone nom="bouclier-ok" [taille]="14" />Réservée aux signaleurs certifiés</span> }
            </div>
            <h1>{{ d.mission.titre }}</h1>
            <p class="code-grand">Code de la mission <strong class="chiffres">{{ d.mission.code }}</strong></p>
          </div>
        }
      </div>
    </header>

    <div class="conteneur page">
      @if (erreur(); as e) {
        <ua-erreur [message]="e.erreur" [reessayable]="e.statut !== 404" (reessayer)="charger()" />
      } @else if (d(); as d) {
        <div class="grille-fiche">
          <div class="colonne">
            <section class="panneau panneau-pad">
              <h2>La mission</h2>
              <p class="description">{{ d.mission.description }}</p>
              <h3>Problèmes recherchés</h3>
              @if (d.mission.sous_categories.length) {
                <ul class="types">
                  @for (t of d.mission.sous_categories; track t.id) { <li>{{ t.nom }}</li> }
                </ul>
              } @else {
                <p class="texte-2">Tous les problèmes que traite le {{ d.mission.service | service }}.</p>
              }
              @if (d.mission.bilan) {
                <h3>Bilan du service</h3>
                <p class="bilan">{{ d.mission.bilan }}</p>
              }
            </section>

            <section class="panneau carte-fiche" aria-label="Zone de la mission">
              <ua-carte [cercles]="cercle()" [points]="d.signalements" libelle="Zone de la mission" />
              <p class="legende texte-2">
                Cercle de {{ d.mission.zone.rayon_m | number }} m.
                @if (d.signalements.length) { Les repères sont les signalements déjà validés pour la mission. }
              </p>
            </section>
          </div>

          <aside class="colonne">
            <section class="panneau panneau-pad action">
              <p class="gain"><strong class="chiffres">+{{ d.mission.bonus }}</strong> points par signalement validé
                <span class="texte-3">(soit {{ d.mission.bonus * d.regles.valeur_point | number }} GNF simulés)</span></p>
              <ua-jauge-mission [validees]="d.mission.validees" [objectif]="d.mission.objectif" [style.--couleur]="d.mission.service.couleur" />
              <dl class="faits">
                <div><dt>Places</dt><dd class="chiffres">{{ d.mission.places_restantes }} libre{{ d.mission.places_restantes > 1 ? 's' : '' }} sur {{ d.mission.places }}</dd></div>
                <div><dt>Date limite</dt><dd>{{ d.mission.date_limite | dateLongue }}</dd></div>
              </dl>

              @if (d.mission.ma_participation) {
                <p class="participe"><ua-icone nom="cercle-coche" [taille]="18" />Vous avez une place dans cette mission.</p>
                @if (d.mission.etat === 'ouverte') {
                  <a class="btn btn-signal btn-bloc" [routerLink]="['/signaler']" [queryParams]="{ mission: d.mission.code }">
                    <ua-icone nom="repere" [taille]="18" />Signaler pour cette mission
                  </a>
                }
                @if (d.peut_quitter) {
                  <button type="button" class="btn btn-fantome btn-bloc" (click)="participer(false)" [disabled]="envoi()">Libérer ma place</button>
                }
              } @else if (!session.connecte()) {
                <a class="btn btn-encre btn-bloc" routerLink="/connexion" [queryParams]="{ suite: '/missions/' + d.mission.code }">
                  <ua-icone nom="connexion" [taille]="18" />Se connecter pour participer
                </a>
              } @else {
                <button type="button" class="btn btn-encre btn-bloc" (click)="participer(true)" [disabled]="envoi() || !d.peut_participer">
                  <ua-icone nom="main" [taille]="18" />Prendre une place
                </button>
                <ul class="conditions" aria-label="Conditions pour participer">
                  @for (c of d.conditions; track c.code) {
                    <li [class.manque]="!c.rempli"><ua-icone [nom]="c.rempli ? 'coche' : 'croix'" [taille]="16" />{{ c.libelle }}</li>
                  }
                </ul>
                @if (d.mission.reservee_certifies && !estCertifie()) {
                  <a routerLink="/certification" class="lien-discret">Devenir signaleur certifié</a>
                }
              }
            </section>

            @if (d.mes_envois.length) {
              <section class="panneau panneau-pad">
                <h2>Mes signalements pour la mission</h2>
                <ul class="envois">
                  @for (e of d.mes_envois; track e.id) {
                    <li>
                      <a [routerLink]="['/signalements', e.id]">{{ e.titre }}</a>
                      <span class="etat-envoi" [attr.data-etat]="e.etat">
                        {{ e.etat === 'validee' ? '+' + e.bonus + ' points' : e.etat_libelle }}
                      </span>
                      @if (e.motif_refus) { <span class="motif">Motif : {{ e.motif_refus }}</span> }
                    </li>
                  }
                </ul>
              </section>
            }
          </aside>
        </div>
      } @else {
        <div class="squelette" style="height: 320px; border-radius: var(--r-l)"></div>
      }
    </div>
  `,
  styleUrl: './missions.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageMission {
  readonly code = input.required<string>();

  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  private readonly router = inject(Router);
  protected readonly session = inject(Session);
  protected readonly tons = TONS_MISSION;
  protected readonly iconeCat = iconeCategorie;

  protected readonly d = signal<FicheMission | null>(null);
  protected readonly erreur = signal<ErreurApi | null>(null);
  protected readonly envoi = signal(false);
  protected readonly cercle = computed(() => {
    const m = this.d()?.mission;
    return m ? cerclesMissions([m], () => '').map((c) => ({ ...c, lien: undefined })) : [];
  });
  protected readonly estCertifie = computed(() => this.session.utilisateur()?.certification === 'certifie');

  constructor() {
    // Même page, autre mission (lien d'une notification) : on recharge
    effect(() => {
      const code = this.code();
      untracked(() => {
        if (this.d()?.mission.code !== code) this.charger();
      });
    });
  }

  protected async charger() {
    this.erreur.set(null);
    try {
      const d = await firstValueFrom(this.api.mission(this.code()));
      // Code tapé en minuscules ou avec un tiret : adresse rectifiée
      if (d.mission.code !== this.code()) this.router.navigate(['/missions', d.mission.code], { replaceUrl: true });
      this.d.set(d);
    } catch (e) {
      const erreur = e as ErreurApi;
      this.erreur.set(erreur.statut === 404 ? { ...erreur, erreur: 'Aucune mission ne porte ce code. Vérifiez-le auprès du service.' } : erreur);
    }
  }

  protected async participer(participer: boolean) {
    this.envoi.set(true);
    try {
      const d = await firstValueFrom(this.api.participer(this.d()!.mission.code, participer));
      this.d.set(d);
      if (d.message) this.notifications.succes(d.message);
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
