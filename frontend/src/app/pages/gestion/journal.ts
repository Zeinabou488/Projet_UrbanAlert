// ==========================================
// JOURNAL COMPLET ET FIL D'ACTIVITÉ (lot 8)
// L'administrateur d'un service voit tout ce qui concerne son service :
// qui a pris quel signalement, les statuts, les notes, les réponses, les
// habitants (nouveaux signalements, commentaires, confirmations,
// vérifications) et ce que l'administration a changé pour lui.
// L'administrateur général voit toute la plateforme (filtre par service).
// En haut : le résumé de la veille. Export CSV des lignes filtrées.
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, EvenementJournal, FamilleJournal, Journal, ResumeJour } from '../../core/modeles';
import { Session } from '../../core/session';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';
import { DateLonguePipe, PlurielPipe } from '../../partage/outils';
import { ChoixPeriode, Periode } from '../../partage/periode';

const ICONES: Record<string, string> = {
  nouveau: 'megaphone', commentaire: 'bulle', confirmation: 'main', verification: 'verifie', note: 'note',
  statut: 'actualiser', resolu: 'cercle-coche', prise_en_charge: 'prendre', sur_place: 'sur-place', reponse: 'reponse',
  mission: 'cible', rejet: 'cercle-croix', suppression: 'poubelle', restauration: 'rouvrir', invalidation: 'interdit',
  priorite: 'alerte', transfert: 'transfert', doublon: 'doublon', masquage: 'oeil-barre', affichage: 'oeil',
  exemplaire: 'etoile', contestation: 'balance', service: 'institution', sous_categorie: 'liste', delai: 'echeance',
  bareme: 'medaille', reglages: 'reglages', compte: 'utilisateur', paiement: 'billet', certification: 'bouclier-ok',
  mission_gestion: 'cible', annonce: 'chantier', video: 'video', reponse_masquee: 'oeil-barre', suivi: 'activite',
};

interface Filtres {
  famille: FamilleJournal | '';
  service: string;
  compte: string;
  numero: string;
  du: string;
  au: string;
}

const JOUR = new Intl.DateTimeFormat('fr-FR', { weekday: 'long', day: 'numeric', month: 'long' });
const HEURE = new Intl.DateTimeFormat('fr-FR', { hour: '2-digit', minute: '2-digit' });

@Component({
  selector: 'ua-page-journal',
  imports: [FormsModule, RouterLink, MessageErreur, EtatVide, Icone, DateLonguePipe, PlurielPipe, ChoixPeriode],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Journal</h1>
        <p class="texte-2">
          @if (session.administrateur()) {
            Tout ce qui se passe sur la plateforme, du plus récent au plus ancien.
          } @else {
            Tout ce qui concerne votre service : votre équipe, les habitants et l'administration.
          }
        </p>
      </div>
      <div class="actions-tete">
        <a class="btn btn-contour" [href]="urlExport()" download><ua-icone nom="tableur" [taille]="18" />Exporter en CSV</a>
      </div>
    </header>

    @if (resume(); as r) {
      <section class="panneau panneau-pad resume" aria-labelledby="titre-resume">
        <div class="resume-tete">
          <h2 id="titre-resume">{{ r.jour === hier ? 'Hier' : (r.jour | dateLongue) }}{{ service() ? ' dans votre service' : ' sur la plateforme' }}</h2>
          <button type="button" class="btn btn-sm btn-fantome" (click)="voirLeJour(r.jour)">Voir le détail</button>
        </div>
        <dl class="chiffres-resume">
          <div><dt>Nouveaux</dt><dd class="chiffres">{{ r.nouveaux }}</dd></div>
          <div><dt>Pris en charge</dt><dd class="chiffres">{{ r.nb_prises }}</dd></div>
          <div><dt>Résolus</dt><dd class="chiffres">{{ r.nb_resolus }}</dd></div>
          <div><dt>Rejetés</dt><dd class="chiffres">{{ r.rejetes }}</dd></div>
          <div><dt>« Non » d'habitants</dt><dd class="chiffres">{{ r.non }}</dd></div>
          <div><dt>Commentaires</dt><dd class="chiffres">{{ r.commentaires }}</dd></div>
        </dl>
        @if (r.prises.length || r.resolus.length) {
          <p class="petit equipe">
            @if (r.prises.length) { <span><strong>Pris en charge :</strong> {{ noms(r.prises) }}</span> }
            @if (r.resolus.length) { <span><strong>Résolus :</strong> {{ noms(r.resolus) }}</span> }
          </p>
        }
        <p class="petit maintenant">
          <ua-icone nom="horloge" [taille]="14" />
          <!-- Un seul bloc de texte : dans la ligne flexible, chaque virgule isolée prendrait un espace avant elle -->
          <span>Maintenant : {{ r.ouverts | pluriel: 'dossier ouvert' : 'dossiers ouverts' }},
          <span [class.alerte]="r.en_retard">{{ r.en_retard }} en retard</span>,
          <span [class.alerte]="r.sans_personne">{{ r.sans_personne }} sans personne</span>@if (r.urgences) {, <span class="alerte">{{ r.urgences | pluriel: 'urgence ouverte' : 'urgences ouvertes' }}</span>}</span>
        </p>
      </section>
    }

    <form class="filtres panneau panneau-pad" (ngSubmit)="appliquer()" role="search" aria-label="Filtrer le journal">
      <div class="familles" role="group" aria-label="Famille">
        <button type="button" class="puce" [class.active]="!f().famille" (click)="choisirFamille('')">Tout</button>
        @for (x of familles(); track x.code) {
          <button type="button" class="puce" [class.active]="f().famille === x.code" [attr.data-famille]="x.code" (click)="choisirFamille(x.code)">{{ x.libelle }}</button>
        }
      </div>
      <div class="champs">
        @if (j()?.services?.length) {
          <label class="champ"><span class="etiquette">Service</span>
            <select class="controle controle-sm" name="service" [ngModel]="f().service" (ngModelChange)="maj('service', $event)">
              <option value="">Tous</option>
              @for (s of j()!.services; track s.id) { <option [value]="s.id">{{ s.service || s.nom }}</option> }
            </select></label>
        }
        <label class="champ"><span class="etiquette">Compte</span>
          <input class="controle controle-sm" name="compte" [ngModel]="f().compte" (ngModelChange)="maj('compte', $event)" placeholder="Identifiant" /></label>
        <label class="champ"><span class="etiquette">N° de signalement</span>
          <input class="controle controle-sm" name="numero" inputmode="numeric" [ngModel]="f().numero" (ngModelChange)="maj('numero', $event)" /></label>
        <div class="champ"><span class="etiquette" aria-hidden="true">Période</span>
          <ua-periode etiquette="Période du journal" [debut]="f().du" [fin]="f().au" (changer)="choisirPeriode($event)" /></div>
        <div class="boutons">
          <button type="submit" class="btn btn-sm btn-encre">Filtrer</button>
          @if (filtre()) { <button type="button" class="btn btn-sm btn-fantome" (click)="effacer()">Effacer</button> }
        </div>
      </div>
    </form>

    @if (erreur()) {
      <ua-erreur [message]="erreur()" (reessayer)="charger()" />
    } @else if (j()) {
      @for (jour of parJour(); track jour.cle) {
        <section class="jour" [attr.aria-label]="jour.titre">
          <h2 class="titre-jour">{{ jour.titre }}</h2>
          <ol class="fil">
            @for (e of jour.evenements; track $index) {
              <li class="evenement" [attr.data-famille]="e.famille">
                <span class="icone-evt" aria-hidden="true"><ua-icone [nom]="icone(e)" [taille]="16" /></span>
                <div class="corps">
                  <p class="ligne-1">
                    <strong>{{ e.libelle }}</strong>
                    @if (e.par) { <span class="texte-2"> par {{ e.par }}</span> }
                    @if (e.signalement; as s) {
                      @if (s.existe !== false) {
                        <a [routerLink]="['/gestion/signalements', s.id]" class="lien-signalement">n° {{ s.id }} · {{ s.titre }}</a>
                      } @else {
                        <span class="texte-3">n° {{ s.id }} · {{ s.titre }} (supprimé)</span>
                      }
                    } @else if (e.cible) {
                      <span class="cible">{{ e.cible }}</span>
                    }
                  </p>
                  @if (e.texte) { <p class="texte petit">{{ e.texte }}</p> }
                </div>
                <div class="meta">
                  <time class="texte-3 petit" [attr.datetime]="e.date">{{ heure(e.date) }}</time>
                  @if (session.administrateur() && e.service; as s) {
                    <span class="service-evt" [style.--c]="s.couleur" [title]="s.service || s.nom"><ua-icone [nom]="iconeCat(s.icone)" [taille]="13" /></span>
                  }
                </div>
              </li>
            }
          </ol>
        </section>
      } @empty {
        <ua-etat-vide icone="document" titre="Rien dans le journal" texte="Aucune ligne ne correspond à ces filtres." />
      }
      @if (avant()) {
        <div class="suite">
          <button type="button" class="btn btn-contour" [disabled]="chargement()" (click)="plus()">
            @if (chargement()) { <span class="rouage"></span> } Voir les plus anciens
          </button>
        </div>
      }
    } @else {
      <div class="squelette" style="height: 420px; border-radius: var(--r-l)"></div>
    }
  `,
  styleUrl: './gestion.scss',
  styles: `
    .resume { margin-bottom: 1rem; }
    .resume-tete { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
    .resume-tete h2 { font-size: var(--t-md); margin: 0; }
    .chiffres-resume { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 0.5rem; margin: 0.8rem 0; }
    .chiffres-resume dt { font-size: var(--t-xs); color: var(--texte-3); }
    .chiffres-resume dd { margin: 0; font-size: var(--t-lg); font-weight: 700; }
    .equipe { display: flex; flex-wrap: wrap; gap: 0.25rem 1.25rem; margin: 0 0 0.4rem; }
    .maintenant { display: flex; align-items: center; flex-wrap: wrap; gap: 0.3rem; margin: 0; color: var(--texte-2); }
    .alerte { color: var(--laterite-texte); font-weight: 700; }
    .filtres { display: grid; gap: 0.75rem; margin-bottom: 1.25rem; }
    .familles { display: flex; flex-wrap: wrap; gap: 0.35rem; }
    .puce.active { background: var(--encre); color: white; border-color: var(--encre); }
    .champs { display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: end; }
    .champs .champ { min-width: 9rem; }
    .boutons { display: flex; gap: 0.4rem; }
    .jour { margin-bottom: 1.25rem; }
    .titre-jour { font-size: var(--t-sm); color: var(--texte-2); text-transform: none; margin: 0 0 0.4rem; font-weight: 700; }
    .titre-jour::first-letter { text-transform: uppercase; }
    .fil { list-style: none; margin: 0; padding: 0; background: var(--surface); border: 1px solid var(--trait); border-radius: var(--r-l); overflow: hidden; }
    .evenement { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 0.75rem; padding: 0.65rem 0.9rem; align-items: start; }
    .evenement + .evenement { border-top: 1px solid var(--trait); }
    .icone-evt { display: grid; place-items: center; width: 30px; height: 30px; border-radius: 50%; background: var(--surface-2); color: var(--texte-2); }
    [data-famille='equipe'] .icone-evt { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    [data-famille='moderation'] .icone-evt { background: color-mix(in srgb, var(--laterite) 12%, white); color: var(--laterite-texte); }
    [data-famille='administration'] .icone-evt { background: color-mix(in srgb, var(--lagune) 12%, white); color: var(--lagune); }
    [data-famille='habitants'] .icone-evt { background: var(--signal-pale); color: var(--texte); }
    .corps p { margin: 0; }
    .ligne-1 { display: flex; flex-wrap: wrap; gap: 0 0.35rem; align-items: baseline; }
    .lien-signalement, .cible { min-width: 0; overflow-wrap: anywhere; }
    .texte { color: var(--texte-2); margin-top: 0.15rem !important; overflow-wrap: anywhere; }
    .meta { display: flex; align-items: center; gap: 0.4rem; white-space: nowrap; }
    .service-evt { display: grid; place-items: center; width: 22px; height: 22px; border-radius: 6px; color: var(--c);
      background: color-mix(in srgb, var(--c) 14%, white); }
    .suite { display: flex; justify-content: center; margin: 1rem 0 2rem; }
    @media (max-width: 900px) { .chiffres-resume { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageJournal {
  private readonly api = inject(Api);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  protected readonly session = inject(Session);
  protected readonly iconeCat = iconeCategorie;
  protected readonly j = signal<Journal | null>(null);
  protected readonly evenements = signal<EvenementJournal[]>([]);
  protected readonly avant = signal<string | null>(null);
  protected readonly resume = signal<ResumeJour | null>(null);
  protected readonly erreur = signal('');
  protected readonly chargement = signal(false);
  protected readonly f = signal<Filtres>({ famille: '', service: '', compte: '', numero: '', du: '', au: '' });
  protected readonly service = computed(() => this.session.service());
  protected readonly familles = computed(() => this.j()?.familles ?? []);
  protected readonly hier = (() => {
    const d = new Date(Date.now() - 86400000);
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  })();
  protected readonly filtre = computed(() => Object.values(this.f()).some((v) => !!v));
  protected readonly urlExport = computed(() => this.api.urlExportJournal(this.parametres()));

  protected readonly parJour = computed(() => {
    const groupes: { cle: string; titre: string; evenements: EvenementJournal[] }[] = [];
    for (const e of this.evenements()) {
      const date = new Date(e.date);
      const cle = date.toDateString();
      let groupe = groupes.at(-1);
      if (!groupe || groupe.cle !== cle) {
        groupe = { cle, titre: JOUR.format(date), evenements: [] };
        groupes.push(groupe);
      }
      groupe.evenements.push(e);
    }
    return groupes;
  });

  constructor() {
    const q = this.route.snapshot.queryParamMap;
    this.f.update((f) => ({
      ...f,
      famille: (q.get('famille') as FamilleJournal) ?? '', service: q.get('service') ?? '', compte: q.get('compte') ?? '',
      numero: q.get('numero') ?? '', du: q.get('du') ?? '', au: q.get('au') ?? '',
    }));
    this.charger();
    this.chargerResume();
  }

  private parametres(): Record<string, string> {
    return { ...this.f() };
  }

  protected maj(cle: keyof Filtres, valeur: string) {
    this.f.update((f) => ({ ...f, [cle]: valeur ?? '' }));
  }

  protected choisirFamille(famille: FamilleJournal | '') {
    this.maj('famille', famille);
    this.appliquer();
  }

  /** Lot 9 : une période rapide ou choisie au calendrier s'applique tout de suite */
  protected choisirPeriode(p: Periode) {
    this.f.update((f) => ({ ...f, du: p.debut ?? '', au: p.fin ?? '' }));
    this.appliquer();
  }

  protected appliquer() {
    const params = Object.fromEntries(Object.entries(this.parametres()).filter(([, v]) => !!v));
    this.router.navigate([], { queryParams: params, replaceUrl: true });
    this.charger();
    if (this.session.administrateur()) this.chargerResume();
  }

  protected effacer() {
    this.f.set({ famille: '', service: '', compte: '', numero: '', du: '', au: '' });
    this.appliquer();
  }

  protected voirLeJour(jour: string) {
    this.f.update((f) => ({ ...f, du: jour, au: jour }));
    this.appliquer();
  }

  protected async charger() {
    this.erreur.set('');
    this.chargement.set(true);
    try {
      const j = await firstValueFrom(this.api.journal(this.parametres()));
      this.j.set(j);
      this.evenements.set(j.evenements);
      this.avant.set(j.avant);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    } finally {
      this.chargement.set(false);
    }
  }

  protected async plus() {
    const avant = this.avant();
    if (!avant) return;
    this.chargement.set(true);
    try {
      const j = await firstValueFrom(this.api.journal({ ...this.parametres(), avant }));
      this.evenements.update((l) => [...l, ...j.evenements]);
      this.avant.set(j.avant);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    } finally {
      this.chargement.set(false);
    }
  }

  private async chargerResume() {
    try {
      this.resume.set(await firstValueFrom(this.api.resumeDuJour({ service: this.f().service })));
    } catch {
      this.resume.set(null);
    }
  }

  protected noms(personnes: { nom: string; n: number }[]) {
    return personnes.map((p) => `${p.nom} (${p.n})`).join(', ');
  }

  protected icone(e: EvenementJournal) {
    return ICONES[e.type] ?? 'activite';
  }

  protected heure(iso: string) {
    return HEURE.format(new Date(iso));
  }
}
