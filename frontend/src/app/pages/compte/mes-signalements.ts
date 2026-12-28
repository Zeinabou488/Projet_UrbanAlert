// ==========================================
// MES SIGNALEMENTS : suivi personnel
// ==========================================

import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { CodeStatut, MesSignalements } from '../../core/modeles';
import { TempsRelatifPipe } from '../../partage/outils';
import { Session } from '../../core/session';
import { EtatVide, MessageErreur, SqueletteListe } from '../../partage/elements';
import { FicheSignalement } from '../../partage/fiche-signalement';
import { Icone } from '../../partage/icone';

@Component({
  selector: 'ua-page-mes-signalements',
  imports: [RouterLink, EtatVide, MessageErreur, SqueletteListe, FicheSignalement, Icone, TempsRelatifPipe],
  template: `
    <header class="entete-page bandeau-nuit">
      <div class="conteneur tete">
        <div>
          <h1>Mes signalements</h1>
          <p class="texte-2">Suivez l'avancement de tout ce que vous avez signalé.</p>
        </div>
        <a routerLink="/signaler" class="btn btn-signal"><ua-icone nom="plus" [taille]="18" [epaisseur]="2.6" />Nouveau signalement</a>
      </div>
    </header>
    <div class="conteneur page">

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger()" />
      } @else if (donnees(); as d) {
        <div class="onglets" role="tablist" aria-label="Filtrer par statut">
          @for (o of onglets; track o.code) {
            @if (o.code !== 'retires' || d.compteurs.supprimes) {
              <button type="button" role="tab" [attr.aria-selected]="filtre() === o.code" (click)="filtre.set(o.code)" [attr.data-statut]="o.code">
                <span>{{ o.libelle }}</span>
                <strong class="chiffres">{{ compte(o.code) }}</strong>
              </button>
            }
          }
          <div class="votes" title="Confirmations reçues de la part d'autres habitants">
            <ua-icone nom="main" [taille]="18" />
            <strong class="chiffres">{{ d.compteurs.votes_recus }}</strong>
            <span>confirmation{{ d.compteurs.votes_recus > 1 ? 's' : '' }} reçue{{ d.compteurs.votes_recus > 1 ? 's' : '' }}</span>
          </div>
        </div>

        @if (!d.resultats.length) {
          <ua-etat-vide icone="megaphone" titre="Vous n'avez encore rien signalé" texte="Un nid-de-poule, une coupure d'eau, un dépôt d'ordures ? Votre premier signalement prend deux minutes.">
            <a routerLink="/signaler" class="btn btn-signal">Signaler un problème</a>
          </ua-etat-vide>
        } @else if (!visibles().length) {
          <ua-etat-vide icone="boite" titre="Aucun signalement dans cette catégorie" />
        } @else {
          <ul class="liste">
            @for (s of visibles(); track s.id) {
              <li class="entree-liste" [style.--i]="$index">
                @if (s.supprime) {
                  <article class="retire">
                    <div class="retire-tete">
                      <ua-icone nom="poubelle" [taille]="18" />
                      <strong>Retiré du site par le service</strong>
                    </div>
                    <h2>{{ s.titre }}</h2>
                    <p class="motif"><span>Motif :</span> {{ s.motif_suppression || 'non précisé' }}</p>
                    <p class="meta-retire">{{ s.categorie.service || s.categorie.nom }} · {{ s.quartier.nom }}, {{ s.commune.nom }} · envoyé {{ s.date_creation | relatif }}</p>
                  </article>
                } @else {
                  <ua-fiche-signalement [signalement]="s" />
                  @if (s.anonyme) { <span class="mention-anonyme"><ua-icone nom="oeil-barre" [taille]="14" />Publié anonymement</span> }
                  @if (s.sous_categorie.sensible) { <span class="mention-anonyme"><ua-icone nom="cadenas" [taille]="14" />Transmis au service, non publié</span> }
                }
              </li>
            }
          </ul>
        }
      } @else {
        <ua-squelette-liste [nombre]="4" />
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 1rem; }
    .tete { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
    .tete p { margin-top: 0.35rem; }
    .onglets { display: flex; flex-wrap: wrap; align-items: stretch; gap: 0.5rem; margin-bottom: 1.25rem; }
    .onglets button { display: flex; flex-direction: column; align-items: flex-start; gap: 0.1rem; min-width: 7.5rem; padding: 0.7rem 0.95rem 0.6rem;
      border: 1.5px solid var(--trait); border-radius: var(--r-m); background: var(--surface); text-align: left;
      transition: border-color var(--d-court) var(--ease), background-color var(--d-court) var(--ease); }
    .onglets button span { font-size: var(--t-sm); font-weight: 600; color: var(--texte-2); }
    .onglets button strong { font-size: var(--t-xl); font-weight: 800; line-height: 1.1; }
    .onglets button:hover { border-color: var(--trait-fort); }
    .onglets button[aria-selected='true'] { border-color: var(--encre); box-shadow: inset 0 -3px 0 var(--signal); }
    .onglets [data-statut='en_attente'] strong { color: var(--ambre-texte); }
    .onglets [data-statut='en_cours'] strong { color: var(--lagune-texte); }
    .onglets [data-statut='resolu'] strong { color: var(--mangrove-texte); }
    .votes { display: flex; align-items: center; gap: 0.45rem; margin-left: auto; padding: 0 0.5rem; color: var(--texte-2); font-size: var(--t-sm); }
    .votes strong { font-size: var(--t-lg); color: var(--encre); }
    .liste { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.85rem; }
    .liste li { display: flex; flex-direction: column; gap: 0.3rem; }
    .retire { padding: 1rem 1.1rem; border: 1px dashed var(--trait-fort); border-radius: var(--r-m); background: var(--surface-2); }
    .retire-tete { display: flex; align-items: center; gap: 0.45rem; color: var(--laterite-texte); font-size: var(--t-sm); }
    .retire h2 { margin: 0.45rem 0 0.35rem; font-size: var(--t-md); }
    .motif { color: var(--texte); } .motif span { font-weight: 700; }
    .meta-retire { margin-top: 0.35rem; color: var(--texte-3); font-size: var(--t-xs); }
    .mention-anonyme { display: inline-flex; align-items: center; gap: 0.3rem; padding-left: 0.5rem; font-size: var(--t-xs); color: var(--texte-3); }
    @media (max-width: 860px) { .liste { grid-template-columns: minmax(0, 1fr); } .votes { margin-left: 0; width: 100%; padding: 0.25rem 0; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageMesSignalements {
  private readonly api = inject(Api);
  protected readonly session = inject(Session);
  protected readonly donnees = signal<MesSignalements | null>(null);
  protected readonly erreur = signal('');
  protected readonly filtre = signal<Onglet>('tous');

  protected readonly onglets: { code: Onglet; libelle: string }[] = [
    { code: 'tous', libelle: 'Tous' },
    { code: 'en_attente', libelle: 'En attente' },
    { code: 'en_cours', libelle: 'En cours' },
    { code: 'resolu', libelle: 'Résolus' },
    { code: 'rejete', libelle: 'Rejetés' },
    { code: 'retires', libelle: 'Retirés' },
  ];

  protected readonly visibles = computed(() => {
    const f = this.filtre();
    const liste = this.donnees()?.resultats ?? [];
    if (f === 'retires') return liste.filter((s) => s.supprime);
    const actifs = liste.filter((s) => !s.supprime);
    return f === 'tous' ? actifs : actifs.filter((s) => s.statut.code === f);
  });

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.donnees.set(await firstValueFrom(this.api.mesSignalements()));
    } catch (e) {
      this.erreur.set((e as { erreur: string }).erreur);
    }
  }

  protected compte(code: Onglet): number {
    const c = this.donnees()?.compteurs;
    if (!c) return 0;
    return {
      tous: c.total, en_attente: c.en_attente, en_cours: c.en_cours, resolu: c.resolus, rejete: c.rejetes, retires: c.supprimes,
    }[code];
  }
}

type Onglet = CodeStatut | 'tous' | 'retires';
