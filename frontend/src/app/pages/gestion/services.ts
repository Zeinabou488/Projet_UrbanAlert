// ==========================================
// SERVICES (lot 8, administrateur général)
// Les services de la ville et leurs types de problèmes : nom, couleur,
// icône ; créer un service (choix d'Ibrahima : l'administration peut en
// ajouter un) ; ajouter, renommer ou retirer un type. Un type retiré n'est
// plus proposé dans « Signaler », mais ses signalements restent. Un service
// ne se supprime que s'il n'a jamais servi.
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CodePriorite, ErreurApi, ListeServices, ServiceAdmin, TypeService } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Dialogue, MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';
import { PlurielPipe } from '../../partage/outils';

interface BrouillonType {
  nom: string;
  delai_jours: number;
  priorite_defaut: CodePriorite;
  sensible: boolean;
  sans_reparation: boolean;
  active: boolean;
}

interface BrouillonService {
  nom: string;
  service: string;
  description: string;
  couleur: string;
  icone: string;
}

const NOUVEAU_TYPE = (): BrouillonType => ({
  nom: '', delai_jours: 7, priorite_defaut: 'moyen', sensible: false, sans_reparation: false, active: true,
});

@Component({
  selector: 'ua-page-services',
  imports: [FormsModule, RouterLink, MessageErreur, Icone, Dialogue, PlurielPipe],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Services</h1>
        <p class="texte-2">
          Les services de la ville, leur couleur sur la carte et les types de problèmes que les habitants peuvent signaler.
        </p>
      </div>
      <div class="actions-tete">
        <button type="button" class="btn btn-encre" (click)="ouvrirCreation()" [disabled]="!d()">
          <ua-icone nom="plus" [taille]="18" />Nouveau service
        </button>
      </div>
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (d(); as d) {
      <div class="services">
        @for (s of d.services; track s.id) {
          <article class="panneau service" [style.--c]="s.couleur" [id]="'service-' + s.id" [class.ouvert]="ouvert() === s.id">
            <header class="entete">
              <span class="pastille"><ua-icone [nom]="iconeCat(s.icone)" [taille]="20" /></span>
              <div class="noms">
                <h2>{{ s.nom }}</h2>
                <span class="texte-3 petit">{{ s.service }}</span>
              </div>
              <button type="button" class="btn btn-sm btn-contour" (click)="basculer(s)" [attr.aria-expanded]="ouvert() === s.id">
                {{ ouvert() === s.id ? 'Fermer' : 'Gérer' }}
              </button>
            </header>
            <dl class="chiffres-service">
              <div><dt>Signalements</dt><dd class="chiffres">{{ s.signalements }}</dd></div>
              <div><dt>Ouverts</dt><dd class="chiffres">{{ s.ouverts }}</dd></div>
              <div><dt>Agents</dt><dd class="chiffres">{{ s.agents }}</dd></div>
              <div><dt>Types proposés</dt><dd class="chiffres">{{ actifs(s) }}/{{ s.types.length }}</dd></div>
            </dl>
            <p class="responsable petit">
              @if (s.responsables.length) {
                <ua-icone nom="utilisateur" [taille]="14" />Administrateur : {{ s.responsables.join(', ') }}
              } @else {
                <ua-icone nom="alerte" [taille]="14" />Pas encore d'administrateur :
                <a routerLink="/gestion/utilisateurs">créer son compte</a>
              }
            </p>

            @if (ouvert() === s.id) {
              <form class="identite" (ngSubmit)="enregistrerService(s)">
                <label class="champ"><span class="etiquette">Nom affiché aux habitants</span>
                  <input class="controle" name="nom" [maxlength]="d.limites.nom_max" [(ngModel)]="edition.nom" required /></label>
                <label class="champ"><span class="etiquette">Nom du service</span>
                  <input class="controle" name="service" [maxlength]="d.limites.service_max" [(ngModel)]="edition.service" required /></label>
                <label class="champ large"><span class="etiquette">Description</span>
                  <input class="controle" name="description" maxlength="500" [(ngModel)]="edition.description" /></label>
                <label class="champ couleur"><span class="etiquette">Couleur</span>
                  <input type="color" name="couleur" [(ngModel)]="edition.couleur" /></label>
                <fieldset class="champ large icones">
                  <legend class="etiquette">Icône</legend>
                  @for (i of d.icones; track i) {
                    <button type="button" class="icone-choix" [class.choisie]="edition.icone === i" [attr.aria-pressed]="edition.icone === i"
                      [attr.aria-label]="i" (click)="edition.icone = i"><ua-icone [nom]="i" [taille]="18" /></button>
                  }
                </fieldset>
                <div class="actions large">
                  @if (s.supprimable) {
                    <button type="button" class="btn btn-fantome danger" (click)="aSupprimer.set(s)">Supprimer ce service</button>
                  }
                  <button type="submit" class="btn btn-encre" [disabled]="envoi()">Enregistrer le service</button>
                </div>
              </form>

              <h3>Types de problèmes</h3>
              <div class="defilement">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">Type</th><th scope="col">Délai</th><th scope="col">Priorité</th>
                      <th scope="col">Options</th><th scope="col" class="num">Signalements</th>
                      <th scope="col"><span class="lecteur-seul">Enregistrer</span></th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (t of s.types; track t.id) {
                      @let r = types()[t.id];
                      <tr [class.retire]="!r.active" [class.modifiee]="typeModifie(t)">
                        <th scope="row">
                          <label class="lecteur-seul" [for]="'nom-' + t.id">Nom du type</label>
                          <input [id]="'nom-' + t.id" class="controle controle-sm" [ngModel]="r.nom" (ngModelChange)="reglerType(t.id, { nom: $event })" />
                        </th>
                        <td>
                          <label class="lecteur-seul" [for]="'delai-' + t.id">Délai en jours</label>
                          <span class="jours"><input [id]="'delai-' + t.id" type="number" min="1" max="365" class="controle controle-sm" [ngModel]="r.delai_jours"
                            (ngModelChange)="reglerType(t.id, { delai_jours: +$event })" /> j</span>
                        </td>
                        <td>
                          <label class="lecteur-seul" [for]="'prio-' + t.id">Priorité de départ</label>
                          <select [id]="'prio-' + t.id" class="controle controle-sm" [ngModel]="r.priorite_defaut" (ngModelChange)="reglerType(t.id, { priorite_defaut: $event })">
                            @for (p of d.priorites; track p.code) { <option [value]="p.code">{{ p.libelle }}</option> }
                          </select>
                        </td>
                        <td class="options">
                          <label class="case"><input type="checkbox" [checked]="r.active" (change)="reglerType(t.id, { active: $any($event.target).checked })" /><span>Proposé</span></label>
                          <label class="case"><input type="checkbox" [checked]="r.sensible" (change)="reglerType(t.id, { sensible: $any($event.target).checked })" /><span>Sensible</span></label>
                          <label class="case"><input type="checkbox" [checked]="r.sans_reparation" (change)="reglerType(t.id, { sans_reparation: $any($event.target).checked })" /><span>Sans réparation</span></label>
                        </td>
                        <td class="num chiffres">{{ t.signalements }} @if (t.ouverts) { <span class="texte-3 tres-petit">dont {{ t.ouverts }} ouverts</span> }</td>
                        <td class="num">
                          <button type="button" class="btn btn-sm btn-encre" [disabled]="!typeModifie(t) || envoi()" (click)="enregistrerType(t)">Enregistrer</button>
                        </td>
                      </tr>
                    }
                  </tbody>
                </table>
              </div>
              <form class="ajout" (ngSubmit)="ajouterType(s)">
                <label class="champ"><span class="etiquette">Nouveau type de problème</span>
                  <input class="controle" name="nouveau-nom" maxlength="100" [(ngModel)]="nouveauType.nom" placeholder="Ex. : Dos-d'âne sauvage" /></label>
                <label class="champ"><span class="etiquette">Délai (jours)</span>
                  <input class="controle" name="nouveau-delai" type="number" min="1" max="365" [(ngModel)]="nouveauType.delai_jours" /></label>
                <label class="champ"><span class="etiquette">Priorité</span>
                  <select class="controle" name="nouveau-prio" [(ngModel)]="nouveauType.priorite_defaut">
                    @for (p of d.priorites; track p.code) { <option [value]="p.code">{{ p.libelle }}</option> }
                  </select></label>
                <button type="submit" class="btn btn-contour" [disabled]="envoi() || nouveauType.nom.trim().length < 3"><ua-icone nom="plus" [taille]="16" />Ajouter</button>
              </form>
            }
          </article>
        }
      </div>

      <ua-dialogue titre="Nouveau service" [(ouvert)]="creation">
        <form class="creation" (ngSubmit)="creer()">
          <label class="champ"><span class="etiquette">Nom affiché aux habitants</span>
            <input class="controle" name="c-nom" maxlength="100" [(ngModel)]="nouveau.nom" placeholder="Ex. : Transports publics" required /></label>
          <label class="champ"><span class="etiquette">Nom du service</span>
            <input class="controle" name="c-service" maxlength="120" [(ngModel)]="nouveau.service" placeholder="Ex. : Service des transports" required /></label>
          <label class="champ large"><span class="etiquette">Description</span>
            <input class="controle" name="c-description" maxlength="500" [(ngModel)]="nouveau.description" /></label>
          <label class="champ couleur"><span class="etiquette">Couleur sur la carte</span>
            <input type="color" name="c-couleur" [(ngModel)]="nouveau.couleur" /></label>
          <fieldset class="champ large icones">
            <legend class="etiquette">Icône</legend>
            @for (i of d.icones; track i) {
              <button type="button" class="icone-choix" [class.choisie]="nouveau.icone === i" [attr.aria-pressed]="nouveau.icone === i"
                [attr.aria-label]="i" (click)="nouveau.icone = i"><ua-icone [nom]="i" [taille]="18" /></button>
            }
          </fieldset>
          <fieldset class="large types-nouveaux">
            <legend class="etiquette">Types de problèmes <span class="texte-3">(« Autre » est ajouté tout seul)</span></legend>
            @for (t of nouveauxTypes(); track $index; let i = $index) {
              <div class="type-ligne">
                <input class="controle" [name]="'t-nom-' + i" maxlength="100" [(ngModel)]="t.nom" placeholder="Nom du type" [attr.aria-label]="'Nom du type ' + (i + 1)" />
                <input class="controle" [name]="'t-delai-' + i" type="number" min="1" max="365" [(ngModel)]="t.delai_jours" [attr.aria-label]="'Délai en jours du type ' + (i + 1)" />
                <select class="controle" [name]="'t-prio-' + i" [(ngModel)]="t.priorite_defaut" [attr.aria-label]="'Priorité du type ' + (i + 1)">
                  @for (p of d.priorites; track p.code) { <option [value]="p.code">{{ p.libelle }}</option> }
                </select>
                <button type="button" class="btn btn-icone btn-fantome" (click)="retirerLigne(i)" [disabled]="nouveauxTypes().length === 1" aria-label="Retirer ce type">
                  <ua-icone nom="croix" [taille]="16" />
                </button>
              </div>
            }
            <button type="button" class="btn btn-sm btn-fantome" (click)="ajouterLigne()" [disabled]="nouveauxTypes().length >= d.limites.types_max - 1">
              <ua-icone nom="plus" [taille]="16" />Un autre type
            </button>
          </fieldset>
          <div class="actions-dialogue large">
            <button type="button" class="btn btn-fantome" (click)="creation.set(false)">Annuler</button>
            <button type="submit" class="btn btn-encre" [disabled]="envoi()">Créer le service</button>
          </div>
        </form>
      </ua-dialogue>

      <ua-dialogue titre="Supprimer ce service ?" [ouvert]="!!aSupprimer()" (ouvertChange)="!$event && aSupprimer.set(null)">
        @if (aSupprimer(); as s) {
          <p>« {{ s.nom }} » n'a jamais servi : il disparaîtra avec ses {{ s.types.length | pluriel: 'type' }} de problèmes.</p>
          <div class="actions-dialogue">
            <button type="button" class="btn btn-fantome" (click)="aSupprimer.set(null)">Garder</button>
            <button type="button" class="btn btn-danger" [disabled]="envoi()" (click)="supprimer(s)">Supprimer</button>
          </div>
        }
      </ua-dialogue>
    } @else {
      <div class="squelette" style="height: 520px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .services { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 22rem), 1fr)); gap: 1rem; align-items: start; }
    .service { padding: 1rem 1.1rem; border-top: 4px solid var(--c); }
    .service.ouvert { grid-column: 1 / -1; }
    .entete { display: flex; align-items: center; gap: 0.75rem; }
    .noms { flex: 1; min-width: 0; }
    .noms h2 { font-size: var(--t-md); margin: 0; }
    .pastille { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 12px; flex-shrink: 0;
      color: var(--c); background: color-mix(in srgb, var(--c) 14%, white); }
    .chiffres-service { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.5rem; margin: 0.9rem 0 0.5rem; }
    .chiffres-service dt { font-size: var(--t-xs); color: var(--texte-3); }
    .chiffres-service dd { margin: 0; font-size: var(--t-lg); font-weight: 700; }
    .responsable { display: flex; align-items: center; gap: 0.35rem; color: var(--texte-2); margin: 0; }
    .identite, .creation { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.8rem; margin-top: 1rem;
      padding-top: 1rem; border-top: 1px solid var(--trait); }
    .large { grid-column: 1 / -1; }
    .couleur input { width: 4rem; height: 2.4rem; padding: 0; border: 1px solid var(--trait); border-radius: 8px; background: none; }
    .icones { display: flex; flex-wrap: wrap; gap: 0.35rem; border: 0; padding: 0; margin: 0; }
    .icones legend { margin-bottom: 0.35rem; }
    .icone-choix { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 10px; cursor: pointer;
      border: 1px solid var(--trait); background: var(--surface); color: var(--texte-2); }
    .icone-choix.choisie { border-color: var(--encre); background: var(--encre); color: white; }
    .icone-choix:focus-visible { outline: 3px solid var(--signal); outline-offset: 2px; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .danger { color: var(--laterite-texte); margin-right: auto; }
    h3 { font-size: var(--t-base); margin: 1.25rem 0 0.5rem; }
    .defilement { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: var(--t-sm); }
    th, td { padding: 0.45rem 0.6rem; text-align: left; border-top: 1px solid var(--trait); vertical-align: middle; }
    thead th { background: var(--surface-2); font-size: var(--t-xs); color: var(--texte-2); white-space: nowrap; }
    tbody th { font-weight: 500; min-width: 14rem; }
    tbody th input { width: 100%; }
    tr.modifiee { background: var(--signal-pale); }
    tr.retire { opacity: 0.6; }
    .jours { display: inline-flex; align-items: center; gap: 0.3rem; white-space: nowrap; }
    .jours input { width: 4.5rem; }
    .options { display: flex; flex-wrap: wrap; gap: 0.25rem 0.8rem; }
    .num { text-align: right; white-space: nowrap; }
    .num .tres-petit { display: block; }
    .ajout { display: grid; grid-template-columns: minmax(0, 2fr) 7rem 9rem auto; gap: 0.6rem; align-items: end; margin-top: 0.9rem; }
    .types-nouveaux { border: 0; padding: 0; margin: 0; display: grid; gap: 0.45rem; }
    .type-ligne { display: grid; grid-template-columns: minmax(0, 1fr) 5.5rem 8.5rem auto; gap: 0.45rem; align-items: center; }
    .types-nouveaux > .btn { justify-self: start; }
    @media (max-width: 720px) {
      .identite, .creation, .ajout { grid-template-columns: 1fr; }
      .chiffres-service { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageServices {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  private readonly referentiel = inject(ReferentielStore);
  protected readonly iconeCat = iconeCategorie;
  protected readonly d = signal<ListeServices | null>(null);
  protected readonly erreur = signal('');
  protected readonly ouvert = signal<number | null>(null);
  protected readonly types = signal<Record<number, BrouillonType>>({});
  protected readonly envoi = signal(false);
  protected readonly creation = signal(false);
  protected readonly aSupprimer = signal<ServiceAdmin | null>(null);
  protected readonly nouveauxTypes = signal<BrouillonType[]>([NOUVEAU_TYPE()]);
  protected edition: BrouillonService = { nom: '', service: '', description: '', couleur: '#0f2a3d', icone: 'alerte' };
  protected nouveau: BrouillonService = { nom: '', service: '', description: '', couleur: '#2a7ab0', icone: 'chantier' };
  protected nouveauType = NOUVEAU_TYPE();

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.appliquer(await firstValueFrom(this.api.services()));
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  private appliquer(d: ListeServices) {
    const types: Record<number, BrouillonType> = {};
    for (const s of d.services) {
      for (const t of s.types) {
        types[t.id] = {
          nom: t.nom, delai_jours: t.delai_jours, priorite_defaut: t.priorite_defaut,
          sensible: t.sensible, sans_reparation: t.sans_reparation, active: t.active,
        };
      }
    }
    this.types.set(types);
    this.d.set(d);
  }

  protected actifs(s: ServiceAdmin) {
    return s.types.filter((t) => t.active).length;
  }

  protected basculer(s: ServiceAdmin) {
    if (this.ouvert() === s.id) {
      this.ouvert.set(null);
      return;
    }
    this.edition = { nom: s.nom, service: s.service, description: s.description, couleur: s.couleur, icone: s.icone };
    this.nouveauType = NOUVEAU_TYPE();
    this.ouvert.set(s.id);
  }

  protected reglerType(id: number, modif: Partial<BrouillonType>) {
    this.types.update((t) => ({ ...t, [id]: { ...t[id], ...modif } }));
  }

  protected typeModifie(t: TypeService): boolean {
    const r = this.types()[t.id];
    return !!r && (
      r.nom !== t.nom || r.delai_jours !== t.delai_jours || r.priorite_defaut !== t.priorite_defaut
      || r.sensible !== t.sensible || r.sans_reparation !== t.sans_reparation || r.active !== t.active
    );
  }

  /** Appel, nouvelle liste, message ; le référentiel (formulaires, filtres) est rechargé. */
  private async executer(appel: () => Promise<ListeServices>): Promise<boolean> {
    this.envoi.set(true);
    try {
      const d = await appel();
      this.appliquer(d);
      if (d.message) this.notifications.succes(d.message);
      this.referentiel.recharger();
      return true;
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
      return false;
    } finally {
      this.envoi.set(false);
    }
  }

  protected enregistrerService(s: ServiceAdmin) {
    const modif: Record<string, string> = {};
    for (const cle of ['nom', 'service', 'description', 'couleur', 'icone'] as const) {
      if (this.edition[cle] !== s[cle]) modif[cle] = this.edition[cle];
    }
    if (!Object.keys(modif).length) {
      this.notifications.info('Rien n’a changé.');
      return;
    }
    this.executer(() => firstValueFrom(this.api.modifierService(s.id, modif)));
  }

  protected enregistrerType(t: TypeService) {
    const r = this.types()[t.id];
    const modif: Record<string, unknown> = {};
    for (const cle of Object.keys(r) as (keyof BrouillonType)[]) {
      if (r[cle] !== t[cle]) modif[cle] = r[cle];
    }
    this.executer(() => firstValueFrom(this.api.modifierType(t.id, modif)));
  }

  protected async ajouterType(s: ServiceAdmin) {
    const ok = await this.executer(() => firstValueFrom(this.api.ajouterType(s.id, { ...this.nouveauType })));
    if (ok) this.nouveauType = NOUVEAU_TYPE();
  }

  protected ouvrirCreation() {
    this.nouveau = { nom: '', service: '', description: '', couleur: '#2a7ab0', icone: 'chantier' };
    this.nouveauxTypes.set([NOUVEAU_TYPE()]);
    this.creation.set(true);
  }

  protected ajouterLigne() {
    this.nouveauxTypes.update((l) => [...l, NOUVEAU_TYPE()]);
  }

  protected retirerLigne(i: number) {
    this.nouveauxTypes.update((l) => l.filter((_, j) => j !== i));
  }

  protected async creer() {
    const types = this.nouveauxTypes()
      .filter((t) => t.nom.trim())
      .map((t) => ({ nom: t.nom, delai_jours: t.delai_jours, priorite_defaut: t.priorite_defaut }));
    const ok = await this.executer(() => firstValueFrom(this.api.creerService({ ...this.nouveau, types })));
    if (ok) {
      this.creation.set(false);
      const cree = this.d()?.services.find((s) => s.nom === this.nouveau.nom.trim());
      if (cree) {
        this.basculer(cree);
        setTimeout(() => document.getElementById(`service-${cree.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' }));
      }
    }
  }

  protected async supprimer(s: ServiceAdmin) {
    const ok = await this.executer(() => firstValueFrom(this.api.supprimerService(s.id)));
    if (ok) {
      this.aSupprimer.set(null);
      this.ouvert.set(null);
    }
  }
}
