// ==========================================
// ANNONCES DE TRAVAUX : GESTION (lot 8)
// L'administrateur d'un service annonce des travaux, une coupure, une
// route fermée… sur une zone et une période ; l'administration le fait
// pour le service choisi. Les habitants abonnés aux quartiers choisis
// sont prévenus ; la carte publique et « Signaler » les montrent.
// Une annonce ne s'efface pas : elle s'annule avec un motif.
// ==========================================

import { DecimalPipe, NgTemplateOutlet } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { AnnonceTravaux, ErreurApi, ListeTravauxGestion, NatureTravaux, Position } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Carte, CercleCarte } from '../../partage/carte';
import { Dialogue, EtatVide, MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';
import { DateLonguePipe } from '../../partage/outils';

const LIBELLES_ETAT: Record<string, string> = {
  a_venir: 'À venir', en_cours: 'En cours', terminee: 'Terminée', annulee: 'Annulée',
};

/** AAAA-MM-JJTHH:MM, heure locale, pour un champ datetime-local */
function local(date: Date): string {
  const d = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return d.toISOString().slice(0, 16);
}

interface Brouillon {
  categorie: number | null;
  nature: NatureTravaux;
  titre: string;
  description: string;
  lieu: string;
  debut: string;
  fin: string;
  commune: number | null;
  quartiers: number[];
  sous_categories: number[];
}

@Component({
  selector: 'ua-page-travaux-gestion',
  imports: [FormsModule, DecimalPipe, NgTemplateOutlet, Carte, Dialogue, EtatVide, MessageErreur, Icone, DateLonguePipe],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Annonces de travaux</h1>
        <p class="texte-2">
          Prévenez les habitants avant qu'ils ne signalent : travaux, coupures, routes fermées. Les abonnés
          aux quartiers choisis reçoivent l'annonce, et « Signaler » la montre à l'endroit concerné.
        </p>
      </div>
      <div class="actions-tete">
        <button type="button" class="btn btn-encre" (click)="nouvelle()" [disabled]="!d()"><ua-icone nom="plus" [taille]="18" />Nouvelle annonce</button>
      </div>
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      <div class="disposition">
        <div>
          <h2 class="sous-titre">En cours et à venir</h2>
          @for (a of d.actives; track a.id) {
            <ng-container [ngTemplateOutlet]="ligne" [ngTemplateOutletContext]="{ $implicit: a }" />
          } @empty {
            <ua-etat-vide icone="chantier" titre="Aucune annonce en cours" texte="Publiez la prochaine coupure ou le prochain chantier : les habitants vous signaleront moins un problème déjà connu." />
          }
          @if (d.passees.length) {
            <h2 class="sous-titre">Terminées et annulées</h2>
            @for (a of d.passees; track a.id) {
              <ng-container [ngTemplateOutlet]="ligne" [ngTemplateOutletContext]="{ $implicit: a }" />
            }
          }
        </div>
        <ua-carte class="carte" [cercles]="cercles()" libelle="Zones des travaux annoncés" espace="gestion" />
      </div>

      <ng-template #ligne let-a>
        <article class="panneau annonce" [style.--c]="a.service.couleur" [class.finie]="a.etat === 'terminee' || a.etat === 'annulee'">
          <div class="haut">
            <span class="pastille"><ua-icone [nom]="iconeCat(a.service.icone)" [taille]="16" /></span>
            <div class="titres">
              <span class="nature">{{ a.nature_libelle }}</span>
              <h3>{{ a.titre }}</h3>
            </div>
            <span class="etat" [attr.data-etat]="a.etat">{{ libelleEtat(a.etat) }}</span>
          </div>
          <p class="periode petit"><ua-icone nom="calendrier" [taille]="14" />du {{ a.debut | dateLongue: true }} au {{ a.fin | dateLongue: true }}</p>
          <p class="petit texte-2">{{ a.description }}</p>
          <p class="petit texte-3">
            {{ a.service.service || a.service.nom }}@if (a.lieu) {, {{ a.lieu }}}, rayon {{ a.rayon_m | number }} m
            @if (a.quartiers.length) { · prévient {{ nomsQuartiers(a) }} }
          </p>
          @if (a.etat === 'annulee') { <p class="petit motif">Annulée : {{ a.motif_annulation }}</p> }
          @if (a.peut_gerer && (a.etat === 'en_cours' || a.etat === 'a_venir')) {
            <div class="actions">
              <button type="button" class="btn btn-sm btn-contour" (click)="modifier(a)"><ua-icone nom="crayon" [taille]="15" />Modifier</button>
              <button type="button" class="btn btn-sm btn-fantome" (click)="aAnnuler.set(a); motif = ''"><ua-icone nom="annuler" [taille]="15" />Annuler l'annonce</button>
            </div>
          }
        </article>
      </ng-template>

      <ua-dialogue [titre]="enEdition() ? 'Modifier l’annonce' : 'Nouvelle annonce'" [large]="true" [(ouvert)]="formulaire">
        <form class="formulaire" (ngSubmit)="enregistrer()">
          @if (d.peut_choisir_service && !enEdition()) {
            <label class="champ"><span class="etiquette">Service *</span>
              <select class="controle" name="categorie" [(ngModel)]="b.categorie" (ngModelChange)="b.sous_categories = []" required>
                <option [ngValue]="null">Choisir…</option>
                @for (c of referentiel.categories(); track c.id) { <option [ngValue]="c.id">{{ c.service || c.nom }}</option> }
              </select></label>
          }
          <label class="champ"><span class="etiquette">Nature *</span>
            <select class="controle" name="nature" [(ngModel)]="b.nature">
              @for (n of d.natures; track n.code) { <option [value]="n.code">{{ n.libelle }}</option> }
            </select></label>
          <label class="champ large"><span class="etiquette">Titre *</span>
            <input class="controle" name="titre" maxlength="120" [(ngModel)]="b.titre" placeholder="Ex. : Coupure d'eau à Kipé pour remplacer une conduite" required /></label>
          <label class="champ large"><span class="etiquette">Ce qui change pour les habitants *</span>
            <textarea class="controle" name="description" rows="3" maxlength="1000" [(ngModel)]="b.description"
              placeholder="Rues touchées, déviation, horaires, que faire en attendant…"></textarea></label>
          <label class="champ"><span class="etiquette">Début *</span>
            <input class="controle" type="datetime-local" name="debut" [(ngModel)]="b.debut" required /></label>
          <label class="champ"><span class="etiquette">Fin *</span>
            <input class="controle" type="datetime-local" name="fin" [(ngModel)]="b.fin" required /></label>
          <label class="champ large"><span class="etiquette">Repère lisible</span>
            <input class="controle" name="lieu" maxlength="200" [(ngModel)]="b.lieu" placeholder="Ex. : du carrefour Bambeto au marché" /></label>

          <div class="large zone">
            <p class="texte-2 petit">Cliquez sur la carte pour placer le centre de la zone, puis réglez le rayon.</p>
            <ua-carte class="carte-zone" mode="choix" [position]="centre()" [rayonChoix]="centre() ? rayon() : null"
              [cadrer]="cadre()" (choix)="centre.set($event)" (horsZone)="horsZone()" libelle="Choisir la zone des travaux" />
            <label class="champ"><span class="etiquette">Rayon : <strong class="chiffres">{{ rayon() | number }} m</strong></span>
              <input type="range" name="rayon" [min]="d.limites.rayon_min" [max]="d.limites.rayon_max" step="50"
                [ngModel]="rayon()" (ngModelChange)="rayon.set(+$event)" /></label>
          </div>

          <fieldset class="large quartiers">
            <legend class="etiquette">Quartiers à prévenir <span class="texte-3">(habitants abonnés aux alertes)</span></legend>
            <select class="controle" name="commune" [(ngModel)]="b.commune" aria-label="Commune">
              <option [ngValue]="null">Choisir une commune…</option>
              @for (r of referentiel.communesParRegion(); track r.id) {
                <optgroup [label]="r.nom">
                  @for (c of r.communes; track c.id) { <option [ngValue]="c.id">{{ c.nom }}</option> }
                </optgroup>
              }
            </select>
            <div class="puces">
              @for (q of referentiel.quartiers(b.commune); track q.id) {
                <label class="puce-case"><input type="checkbox" [checked]="b.quartiers.includes(q.id)" (change)="basculer(b.quartiers, q.id)" /><span>{{ q.nom }}</span></label>
              }
            </div>
            @if (b.quartiers.length) { <p class="aide">{{ b.quartiers.length }} quartier(s) choisi(s) : {{ nomsChoisis() }}</p> }
          </fieldset>

          @if (typesDuService().length) {
            <fieldset class="large">
              <legend class="etiquette">Types de problèmes concernés <span class="texte-3">(aucun : tous ceux du service)</span></legend>
              <div class="puces">
                @for (t of typesDuService(); track t.id) {
                  <label class="puce-case"><input type="checkbox" [checked]="b.sous_categories.includes(t.id)" (change)="basculer(b.sous_categories, t.id)" /><span>{{ t.nom }}</span></label>
                }
              </div>
            </fieldset>
          }

          <div class="actions-dialogue large">
            <button type="button" class="btn btn-fantome" (click)="formulaire.set(false)">Fermer</button>
            <button type="submit" class="btn btn-encre" [disabled]="envoi()">
              @if (envoi()) { <span class="rouage"></span> } {{ enEdition() ? 'Enregistrer' : 'Publier l’annonce' }}
            </button>
          </div>
        </form>
      </ua-dialogue>

      <ua-dialogue titre="Annuler l'annonce ?" [ouvert]="!!aAnnuler()" (ouvertChange)="!$event && aAnnuler.set(null)">
        @if (aAnnuler(); as a) {
          <form class="annulation" (ngSubmit)="annuler(a)">
            <p>« {{ a.titre }} » disparaîtra de la carte. Les habitants déjà prévenus recevront votre motif.</p>
            <label class="champ"><span class="etiquette">Motif *</span>
              <input class="controle" name="motif" maxlength="300" [(ngModel)]="motif" placeholder="Ex. : travaux reportés au mois prochain" required /></label>
            <div class="actions-dialogue">
              <button type="button" class="btn btn-fantome" (click)="aAnnuler.set(null)">Garder</button>
              <button type="submit" class="btn btn-danger" [disabled]="envoi() || motif.trim().length < 5">Annuler l'annonce</button>
            </div>
          </form>
        }
      </ua-dialogue>
    } @else {
      <div class="squelette" style="height: 420px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .disposition { display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); gap: 1rem; align-items: start; }
    .carte { position: sticky; top: 1rem; height: min(70vh, 560px); border-radius: var(--r-l); overflow: hidden; border: 1px solid var(--trait); }
    .sous-titre { font-size: var(--t-md); margin: 0 0 0.6rem; }
    .sous-titre:not(:first-child) { margin-top: 1.5rem; }
    .annonce { padding: 0.9rem 1rem; margin-bottom: 0.75rem; border-left: 5px solid var(--c); }
    .annonce.finie { opacity: 0.7; }
    .haut { display: flex; align-items: center; gap: 0.6rem; }
    .titres { flex: 1; min-width: 0; }
    .titres h3 { font-size: var(--t-base); margin: 0; }
    .nature { font-size: var(--t-xs); color: var(--texte-3); font-weight: 600; }
    .pastille { display: grid; place-items: center; width: 32px; height: 32px; border-radius: 9px; flex-shrink: 0;
      color: var(--c); background: color-mix(in srgb, var(--c) 14%, white); }
    .etat { font-size: var(--t-xs); font-weight: 700; padding: 0.15rem 0.55rem; border-radius: 999px; background: var(--surface-2); white-space: nowrap; }
    .etat[data-etat='en_cours'] { background: var(--signal-pale); color: var(--texte); }
    .etat[data-etat='a_venir'] { background: color-mix(in srgb, var(--lagune) 12%, white); color: var(--lagune); }
    .etat[data-etat='annulee'] { color: var(--laterite-texte); }
    .periode { display: flex; align-items: center; gap: 0.35rem; margin: 0.5rem 0 0.25rem; font-weight: 600; }
    .annonce p { margin: 0.25rem 0; }
    .motif { color: var(--laterite-texte); }
    .actions { display: flex; gap: 0.5rem; margin-top: 0.6rem; }
    .formulaire { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.8rem; }
    .large { grid-column: 1 / -1; }
    .zone { display: grid; gap: 0.5rem; }
    .carte-zone { height: 280px; border-radius: var(--r-m); overflow: hidden; border: 1px solid var(--trait); }
    fieldset { border: 0; padding: 0; margin: 0; display: grid; gap: 0.5rem; }
    .puces { display: flex; flex-wrap: wrap; gap: 0.35rem; max-height: 9.5rem; overflow-y: auto; }
    .puce-case { display: inline-flex; align-items: center; gap: 0.3rem; padding: 0.25rem 0.6rem; border: 1px solid var(--trait);
      border-radius: 999px; font-size: var(--t-sm); cursor: pointer; }
    .puce-case:has(input:checked) { border-color: var(--encre); background: var(--encre); color: white; }
    .puce-case input { accent-color: var(--signal); }
    .annulation { display: grid; gap: 0.8rem; }
    @media (max-width: 960px) {
      .disposition { grid-template-columns: 1fr; }
      .carte { position: relative; top: 0; height: 300px; order: -1; }
      .formulaire { grid-template-columns: 1fr; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageTravauxGestion {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly session = inject(Session);
  protected readonly iconeCat = iconeCategorie;
  protected readonly d = signal<ListeTravauxGestion | null>(null);
  protected readonly erreur = signal('');
  protected readonly formulaire = signal(false);
  protected readonly enEdition = signal<AnnonceTravaux | null>(null);
  protected readonly aAnnuler = signal<AnnonceTravaux | null>(null);
  protected readonly envoi = signal(false);
  protected readonly centre = signal<Position | null>(null);
  protected readonly rayon = signal(400);
  protected readonly cadre = signal<{ lat: number; lng: number; rayon_m: number } | null>(null);
  protected motif = '';
  protected b: Brouillon = this.vide();

  protected readonly cercles = computed<CercleCarte[]>(() =>
    (this.d()?.actives ?? []).map((a) => ({
      lat: a.latitude, lng: a.longitude, rayon_m: a.rayon_m, couleur: a.service.couleur,
      titre: `${a.nature_libelle} : ${a.titre}`, actif: a.etat === 'en_cours',
    })),
  );

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.d.set(await firstValueFrom(this.api.travauxGestion()));
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  private vide(): Brouillon {
    const maintenant = new Date();
    maintenant.setMinutes(0, 0, 0);
    const demain = new Date(maintenant.getTime() + 24 * 3600 * 1000);
    return {
      categorie: null, nature: 'travaux', titre: '', description: '', lieu: '',
      debut: local(maintenant), fin: local(demain), commune: null, quartiers: [], sous_categories: [],
    };
  }

  protected libelleEtat(etat: string) {
    return LIBELLES_ETAT[etat] ?? etat;
  }

  protected nomsQuartiers(a: AnnonceTravaux) {
    const noms = a.quartiers.map((q) => q.nom);
    return noms.length > 3 ? `${noms.slice(0, 3).join(', ')} et ${noms.length - 3} autre(s)` : noms.join(', ');
  }

  protected nomsChoisis() {
    const noms = new Map<number, string>();
    for (const c of this.referentiel.communes()) for (const q of c.quartiers) noms.set(q.id, q.nom);
    return this.b.quartiers.map((id) => noms.get(id) ?? '?').join(', ');
  }

  protected typesDuService() {
    const id = this.enEdition()?.service.id ?? this.b.categorie ?? this.session.service()?.id;
    return (this.referentiel.categorie(id)?.sous_categories ?? []).filter((t) => t.active !== false);
  }

  protected basculer(liste: number[], id: number) {
    const i = liste.indexOf(id);
    if (i >= 0) liste.splice(i, 1);
    else liste.push(id);
  }

  protected horsZone() {
    this.notifications.erreur('Placez le centre de la zone en Guinée.');
  }

  protected nouvelle() {
    this.enEdition.set(null);
    this.b = this.vide();
    this.centre.set(null);
    this.cadre.set(null);
    this.rayon.set(400);
    this.formulaire.set(true);
  }

  protected modifier(a: AnnonceTravaux) {
    this.enEdition.set(a);
    this.b = {
      categorie: a.service.id, nature: a.nature, titre: a.titre, description: a.description, lieu: a.lieu,
      debut: local(new Date(a.debut)), fin: local(new Date(a.fin)), commune: null,
      quartiers: a.quartiers.map((q) => q.id), sous_categories: a.sous_categories.map((t) => t.id),
    };
    this.centre.set({ lat: a.latitude, lng: a.longitude });
    this.rayon.set(a.rayon_m);
    this.cadre.set({ lat: a.latitude, lng: a.longitude, rayon_m: a.rayon_m });
    this.formulaire.set(true);
  }

  protected async enregistrer() {
    const centre = this.centre();
    if (!centre) {
      this.notifications.erreur('Placez le centre de la zone sur la carte.');
      return;
    }
    const corps = {
      categorie: this.b.categorie, nature: this.b.nature, titre: this.b.titre, description: this.b.description,
      lieu: this.b.lieu, debut: this.b.debut, fin: this.b.fin, latitude: centre.lat.toFixed(6), longitude: centre.lng.toFixed(6),
      rayon_m: this.rayon(), quartiers: this.b.quartiers, sous_categories: this.b.sous_categories,
    };
    this.envoi.set(true);
    try {
      const edition = this.enEdition();
      const r = await firstValueFrom(edition ? this.api.modifierAnnonce(edition.id, corps) : this.api.publierAnnonce(corps));
      this.notifications.succes(r.message);
      this.formulaire.set(false);
      await this.charger();
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  protected async annuler(a: AnnonceTravaux) {
    this.envoi.set(true);
    try {
      const r = await firstValueFrom(this.api.annulerAnnonce(a.id, this.motif));
      this.notifications.succes(r.message);
      this.aAnnuler.set(null);
      await this.charger();
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }
}
