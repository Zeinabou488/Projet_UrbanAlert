// ==========================================
// RAPPORTS PDF : génération et téléchargement
// ==========================================

import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, Rapport } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone } from '../../partage/icone';
import { DateLonguePipe, TempsRelatifPipe, NomServicePipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-rapports',
  imports: [NomServicePipe, EtatVide, MessageErreur, Icone, DateLonguePipe, TempsRelatifPipe],
  template: `
    <header class="tete-gestion">
      <div>
        <h1>Rapports PDF</h1>
        <p class="texte-2">
          @if (session.service(); as service) {
            Une synthèse imprimable de l'activité du {{ service | service }} : volumes, délais, retards.
          } @else {
            Une synthèse imprimable de l'activité de tout le pays, tous services confondus.
          }
        </p>
      </div>
    </header>

    <section class="generer" aria-label="Générer un rapport">
      @for (t of types; track t.code) {
        <article class="panneau type">
          <span class="type-icone"><ua-icone [nom]="t.icone" [taille]="22" /></span>
          <div>
            <h2>{{ t.titre }}</h2>
            <p class="texte-2 petit">{{ t.texte }}</p>
          </div>
          <button type="button" class="btn btn-encre" (click)="generer(t.code)" [disabled]="!!enCours()">
            @if (enCours() === t.code) { <span class="rouage"></span>Génération… } @else { <ua-icone nom="document" [taille]="18" />Générer }
          </button>
        </article>
      }
    </section>

    <section class="panneau" aria-labelledby="titre-historique">
      <div class="panneau-titre"><h2 id="titre-historique">Rapports générés</h2></div>
      @if (erreur()) {
        <div class="panneau-pad"><ua-erreur [message]="erreur()" (reessayer)="charger()" /></div>
      } @else if (rapports(); as liste) {
        @if (liste.length) {
          <ul class="liste-rapports">
            @for (r of liste; track r.id) {
              <li [class.nouveau]="r.id === dernier()">
                <span class="fichier"><ua-icone nom="document" [taille]="20" /></span>
                <div class="infos">
                  <strong>Rapport {{ r.libelle.toLowerCase() }} · {{ r.service ? r.service.service || r.service.nom : 'tous services' }}</strong>
                  <span class="texte-2 petit">Du {{ r.periode_debut | dateLongue }} au {{ r.periode_fin | dateLongue }}</span>
                  <span class="texte-3 tres-petit">Généré {{ r.date_generation | relatif }}{{ r.genere_par ? ' par ' + r.genere_par : '' }}</span>
                </div>
                @if (r.disponible) {
                  <a class="btn btn-contour btn-sm" [href]="api.urlRapport(r.id)" download><ua-icone nom="telecharger" [taille]="16" />Télécharger</a>
                } @else {
                  <span class="texte-3 petit">Fichier indisponible</span>
                }
              </li>
            }
          </ul>
        } @else {
          <ua-etat-vide icone="document" titre="Aucun rapport pour l'instant" texte="Générez votre premier rapport ci-dessus." />
        }
      } @else {
        <div class="panneau-pad"><div class="squelette" style="height: 140px"></div></div>
      }
    </section>
  `,
  styleUrl: './gestion.scss',
  styles: `
    .generer { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; margin-bottom: 1.25rem; }
    .type { display: flex; align-items: center; gap: 1rem; padding: 1.1rem 1.25rem; }
    .type > div { flex: 1; }
    .type h2 { font-size: var(--t-md); margin-bottom: 0.2rem; }
    .type-icone { display: grid; place-items: center; width: 48px; height: 48px; flex-shrink: 0; border-radius: 14px; background: var(--signal-pale); color: var(--encre); }
    .liste-rapports { list-style: none; margin: 0; padding: 0.35rem; }
    .liste-rapports li { display: flex; align-items: center; gap: 0.9rem; padding: 0.8rem 0.85rem; border-radius: var(--r-s); }
    .liste-rapports li + li { border-top: 1px solid var(--trait); }
    .liste-rapports li.nouveau { background: var(--signal-pale); animation: entree-glisse var(--d-long) var(--ease); }
    .fichier { display: grid; place-items: center; width: 40px; height: 48px; flex-shrink: 0; border-radius: 6px 14px 6px 6px; background: var(--laterite-pale); color: var(--laterite-texte); }
    .infos { flex: 1; display: flex; flex-direction: column; min-width: 0; }
    @media (max-width: 860px) { .generer { grid-template-columns: minmax(0, 1fr); } .type { flex-wrap: wrap; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageRapports {
  protected readonly api = inject(Api);
  protected readonly session = inject(Session);
  private readonly notifications = inject(Notifications);
  protected readonly rapports = signal<Rapport[] | null>(null);
  protected readonly erreur = signal('');
  protected readonly enCours = signal<string | null>(null);
  protected readonly dernier = signal<number | null>(null);

  protected readonly types = [
    { code: 'hebdomadaire', titre: 'Rapport hebdomadaire', texte: 'Les 7 derniers jours : nouveaux signalements, résolutions, urgences.', icone: 'calendrier' },
    { code: 'mensuel', titre: 'Rapport mensuel', texte: 'Les 30 derniers jours, avec la répartition par catégorie, par région et par commune.', icone: 'graphique' },
  ];

  constructor() {
    this.charger();
  }

  protected async charger() {
    this.erreur.set('');
    try {
      this.rapports.set((await firstValueFrom(this.api.rapports())).resultats);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  protected async generer(type: string) {
    this.enCours.set(type);
    try {
      const r = await firstValueFrom(this.api.genererRapport(type));
      this.rapports.update((l) => [r, ...(l ?? [])]);
      this.dernier.set(r.id);
      this.notifications.succes('Rapport généré. Vous pouvez le télécharger.');
    } catch (e) {
      this.notifications.erreur((e as ErreurApi).erreur);
    } finally {
      this.enCours.set(null);
    }
  }
}
