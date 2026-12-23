// ==========================================
// RÉPONSES TYPES DU SERVICE (lot 6 bis)
// Textes tout prêts pour la note de traitement (en cours, résolu), le
// motif de rejet et la réponse officielle. Le site en fournit pour
// chaque service ; l'administrateur du service les modifie, les retire
// ou en ajoute (30 par usage au plus). L'administrateur général choisit
// le service. Repères remplacés à l'insertion : {numero}, {type},
// {quartier}, {commune}, {service}.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, ListeReponsesTypes, ReponseType, UsageReponse } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { ReferentielStore } from '../../core/referentiel';
import { Session } from '../../core/session';
import { Dialogue, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { ReponsesTypesCache } from '../../partage/reponses-types';

interface Brouillon {
  id: number | null;
  usage: UsageReponse;
  titre: string;
  texte: string;
}

const REPERES = ['{numero}', '{type}', '{quartier}', '{commune}', '{service}'];

@Component({
  selector: 'ua-page-reponses-types',
  imports: [FormsModule, Dialogue, MessageErreur, Icone],
  template: `
    <header class="tete-gestion tete">
      <div>
        <h1>Réponses types</h1>
        <p class="texte-2">
          Textes tout prêts, proposés au moment d'écrire une note de traitement, un motif de rejet ou la réponse du service.
          Repères remplacés automatiquement : @for (r of reperes; track r) { <code>{{ r }}</code> }
        </p>
      </div>
      @if (session.administrateur()) {
        <div>
          <label class="lecteur-seul" for="service-reponses">Service</label>
          <select id="service-reponses" class="controle" (change)="choisirService($any($event.target).value)">
            @for (c of referentiel.categories(); track c.id) {
              <option [value]="c.id" [selected]="c.id === service()">{{ c.service || c.nom }}</option>
            }
          </select>
        </div>
      }
    </header>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (liste(); as l) {
      @for (u of l.usages; track u.code) {
        <section class="panneau panneau-pad usage" [attr.aria-labelledby]="'usage-' + u.code">
          <div class="tete-usage">
            <h2 [id]="'usage-' + u.code" class="titre-section"><ua-icone nom="texte-type" [taille]="18" />{{ u.libelle }}</h2>
            @if (l.peut_modifier) {
              <button type="button" class="btn btn-contour btn-sm" (click)="nouvelle(u.code)"><ua-icone nom="plus" [taille]="16" />Ajouter</button>
            }
          </div>
          @if (parUsage()[u.code]?.length) {
            <ul class="reponses">
              @for (r of parUsage()[u.code]; track r.id) {
                <li class="reponse">
                  <div class="corps">
                    <p class="titre">{{ r.titre }} @if (r.fournie) { <span class="fournie" title="Fournie par le site">Fournie</span> }</p>
                    <p class="texte texte-2">{{ r.texte }}</p>
                  </div>
                  @if (l.peut_modifier) {
                    <div class="actions">
                      <button type="button" class="icone-btn" (click)="modifier(r)" [attr.aria-label]="'Modifier « ' + r.titre + ' »'"><ua-icone nom="crayon" [taille]="16" /></button>
                      <button type="button" class="icone-btn danger" (click)="aRetirer.set(r)" [attr.aria-label]="'Retirer « ' + r.titre + ' »'"><ua-icone nom="poubelle" [taille]="16" /></button>
                    </div>
                  }
                </li>
              }
            </ul>
          } @else {
            <p class="texte-3 petit">Aucune réponse type pour cet usage.</p>
          }
        </section>
      }
      @if (!l.peut_modifier) {
        <p class="texte-3 petit">Seul l'administrateur du service peut modifier ces textes.</p>
      }
    } @else {
      <p class="texte-2 chargement"><span class="rouage"></span>Chargement…</p>
    }

    <ua-dialogue [titre]="brouillon()?.id ? 'Modifier la réponse type' : 'Nouvelle réponse type'" [ouvert]="!!brouillon()"
      (ouvertChange)="!$event && fermer()">
      @if (brouillon(); as b) {
        <form class="formulaire" (ngSubmit)="enregistrer()" novalidate>
          <div class="champ">
            <label class="etiquette" for="rt-usage">Usage</label>
            <select id="rt-usage" class="controle" name="usage" [(ngModel)]="b.usage">
              @for (u of liste()?.usages ?? []; track u.code) { <option [value]="u.code">{{ u.libelle }}</option> }
            </select>
          </div>
          <div class="champ">
            <label class="etiquette" for="rt-titre">Titre (dans la liste) *</label>
            <input id="rt-titre" class="controle" maxlength="80" name="titre" [(ngModel)]="b.titre" placeholder="Ex. : Chaussée réparée" />
            @if (champs()['titre']) { <p class="erreur-champ">{{ champs()['titre'] }}</p> }
          </div>
          <div class="champ">
            <label class="etiquette" for="rt-texte">Texte *</label>
            <textarea id="rt-texte" class="controle" rows="5" maxlength="1000" name="texte" [(ngModel)]="b.texte"
              placeholder="Ex. : La chaussée a été réparée à {quartier}. Merci pour votre signalement !"></textarea>
            <p class="aide">10 à 1 000 caractères. Les repères comme {{ '{quartier}' }} sont remplacés à l'insertion.</p>
            @if (champs()['texte']) { <p class="erreur-champ">{{ champs()['texte'] }}</p> }
          </div>
          @if (erreurFormulaire()) { <p class="erreur-champ" role="alert">{{ erreurFormulaire() }}</p> }
          <div class="boutons">
            <button type="button" class="btn btn-fantome" (click)="fermer()">Annuler</button>
            <button type="submit" class="btn btn-encre" [disabled]="envoi()">Enregistrer</button>
          </div>
        </form>
      }
    </ua-dialogue>

    <ua-dialogue titre="Retirer cette réponse type ?" [ouvert]="!!aRetirer()" (ouvertChange)="!$event && aRetirer.set(null)">
      @if (aRetirer(); as r) {
        <p class="texte-2">« {{ r.titre }} » ne sera plus proposée aux membres du service.</p>
        <div class="boutons">
          <button type="button" class="btn btn-fantome" (click)="aRetirer.set(null)">Garder</button>
          <button type="button" class="btn btn-danger" [disabled]="envoi()" (click)="retirer(r)">Retirer</button>
        </div>
      }
    </ua-dialogue>
  `,
  styles: `
    .tete { display: flex; align-items: flex-end; justify-content: space-between; flex-wrap: wrap; gap: 1rem; }
    code { margin-right: 0.3rem; padding: 0 0.3rem; border-radius: var(--r-s); background: var(--surface-2); font-size: var(--t-xs); }
    .usage { margin-bottom: 1rem; }
    .tete-usage { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin-bottom: 0.6rem; }
    .tete-usage h2 { display: flex; align-items: center; gap: 0.45rem; margin: 0; font-size: var(--t-md); }
    .reponses { display: flex; flex-direction: column; margin: 0; padding: 0; list-style: none; }
    .reponse { display: flex; align-items: flex-start; gap: 0.75rem; padding: 0.75rem 0; border-top: 1px solid var(--trait); }
    .corps { flex: 1; min-width: 0; }
    .corps p { margin: 0; }
    .titre { font-weight: 700; }
    .texte { margin-top: 0.2rem !important; font-size: var(--t-sm); white-space: pre-line; overflow-wrap: anywhere; }
    .fournie { margin-left: 0.4rem; padding: 0 0.45rem; border-radius: var(--r-rond); background: var(--surface-2); color: var(--texte-3);
      font-size: var(--t-xs); font-weight: 700; }
    .actions { display: flex; gap: 0.2rem; }
    .icone-btn { display: grid; place-items: center; width: 34px; height: 34px; border: 0; border-radius: var(--r-s); background: none; color: var(--texte-2); }
    .icone-btn:hover { background: var(--surface-2); color: var(--encre); }
    .icone-btn.danger:hover { color: var(--laterite-texte); }
    .formulaire { display: flex; flex-direction: column; gap: 1rem; }
    .boutons { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 1rem; }
    .formulaire .boutons { margin-top: 0; }
    .chargement { display: flex; align-items: center; gap: 0.6rem; }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageReponsesTypes {
  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  private readonly cache = inject(ReponsesTypesCache);
  protected readonly session = inject(Session);
  protected readonly referentiel = inject(ReferentielStore);
  protected readonly reperes = REPERES;

  protected readonly service = signal<number | null>(null);
  protected readonly liste = signal<ListeReponsesTypes | null>(null);
  protected readonly erreur = signal('');
  protected readonly brouillon = signal<Brouillon | null>(null);
  protected readonly aRetirer = signal<ReponseType | null>(null);
  protected readonly envoi = signal(false);
  protected readonly champs = signal<Record<string, string>>({});
  protected readonly erreurFormulaire = signal('');

  protected readonly parUsage = computed(() => {
    const groupes: Partial<Record<UsageReponse, ReponseType[]>> = {};
    for (const r of this.liste()?.reponses ?? []) (groupes[r.usage] ??= []).push(r);
    return groupes;
  });

  constructor() {
    this.service.set(this.session.service()?.id ?? this.referentiel.categories()[0]?.id ?? null);
    void this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    if (this.session.administrateur() && !this.service()) {
      // Référentiel pas encore chargé : premier service
      await this.referentiel.charger().catch(() => null);
      this.service.set(this.referentiel.categories()[0]?.id ?? null);
    }
    try {
      const l = await firstValueFrom(this.api.reponsesTypes(this.session.administrateur() ? this.service() : null));
      this.liste.set(l);
      this.service.set(l.service.id);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  protected choisirService(valeur: string) {
    this.service.set(Number(valeur) || null);
    this.liste.set(null);
    void this.charger();
  }

  protected nouvelle(usage: UsageReponse) {
    this.ouvrir({ id: null, usage, titre: '', texte: '' });
  }

  protected modifier(r: ReponseType) {
    this.ouvrir({ id: r.id, usage: r.usage, titre: r.titre, texte: r.texte });
  }

  private ouvrir(b: Brouillon) {
    this.champs.set({});
    this.erreurFormulaire.set('');
    this.brouillon.set(b);
  }

  protected fermer() {
    if (!this.envoi()) this.brouillon.set(null);
  }

  protected async enregistrer() {
    const b = this.brouillon();
    if (!b || this.envoi()) return;
    this.envoi.set(true);
    this.champs.set({});
    this.erreurFormulaire.set('');
    try {
      const corps = { usage: b.usage, titre: b.titre.trim(), texte: b.texte.trim(), ...(this.service() ? { service: this.service()! } : {}) };
      await firstValueFrom(this.api.enregistrerReponseType(corps, b.id ?? undefined));
      this.notifications.succes(b.id ? 'Réponse type modifiée.' : 'Réponse type ajoutée.');
      this.brouillon.set(null);
      this.apresModification();
    } catch (e) {
      const err = e as ErreurApi;
      const champs: Record<string, string> = {};
      for (const [cle, messages] of Object.entries(err.champs ?? {})) champs[cle] = messages.join(' ');
      this.champs.set(champs);
      this.erreurFormulaire.set(champs['usage'] ?? (Object.keys(champs).length ? '' : err.erreur));
    } finally {
      this.envoi.set(false);
    }
  }

  protected async retirer(r: ReponseType) {
    if (this.envoi()) return;
    this.envoi.set(true);
    try {
      await firstValueFrom(this.api.supprimerReponseType(r.id));
      this.notifications.succes('Réponse type retirée.');
      this.aRetirer.set(null);
      this.apresModification();
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  private apresModification() {
    this.cache.oublier(this.service() ?? undefined);
    void this.charger();
  }
}
