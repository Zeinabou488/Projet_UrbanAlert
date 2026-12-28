// ==========================================
// TRAVAUX ANNONCÉS (lot 8, page publique)
// Travaux, coupures d'eau ou d'électricité, routes fermées, collectes :
// ce que les services ont prévu, où et quand. Visible de tous, sans compte.
// Chaque annonce a son ancre (#annonce-12) pour le lien des alertes de quartier.
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, afterNextRender, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { AnnonceTravaux, ErreurApi } from '../../core/modeles';
import { Carte, CercleCarte } from '../../partage/carte';
import { EtatVide, MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';
import { DateLonguePipe } from '../../partage/outils';

@Component({
  selector: 'ua-page-travaux',
  imports: [DecimalPipe, RouterLink, Carte, EtatVide, MessageErreur, Icone, DateLonguePipe],
  template: `
    <header class="entete-page bandeau-nuit">
      <div class="conteneur tete">
        <h1>Travaux annoncés</h1>
        <p class="texte-2">
          Ce que les services ont prévu dans les 8 régions : chantiers, coupures, routes fermées. Avant de signaler,
          regardez si le problème est déjà connu. Pour être prévenu chez vous, activez les
          <a routerLink="/profil" fragment="alertes">alertes de votre quartier</a>.
        </p>
      </div>
    </header>
    <div class="conteneur page">

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger()" />
      } @else if (annonces(); as liste) {
        @if (services().length > 1) {
          <div class="filtres" role="group" aria-label="Filtrer par service">
            <button type="button" class="puce" [class.active]="!service()" (click)="service.set(null)">Tous les services</button>
            @for (s of services(); track s.id) {
              <button type="button" class="puce" [class.active]="service() === s.id" (click)="service.set(s.id)">
                <ua-icone [nom]="iconeCat(s.icone)" [taille]="14" />{{ s.service || s.nom }}
              </button>
            }
          </div>
        }
        <div class="disposition">
          <ol class="liste">
            @for (a of visibles(); track a.id) {
              <li class="panneau annonce" [id]="'annonce-' + a.id" [style.--c]="a.service.couleur" [class.choisie]="choisie() === a.id"
                (mouseenter)="choisie.set(a.id)" (mouseleave)="choisie.set(null)">
                <div class="haut">
                  <span class="nature"><ua-icone [nom]="iconeCat(a.service.icone)" [taille]="15" />{{ a.nature_libelle }}</span>
                  <span class="etat" [attr.data-etat]="a.etat">{{ a.etat === 'en_cours' ? 'En cours' : 'À venir' }}</span>
                </div>
                <h2>{{ a.titre }}</h2>
                <p class="quand"><ua-icone nom="calendrier" [taille]="15" />Du {{ a.debut | dateLongue: true }} au {{ a.fin | dateLongue: true }}</p>
                <p class="description">{{ a.description }}</p>
                <p class="ou texte-3 petit">
                  <ua-icone nom="repere" [taille]="14" />
                  {{ a.lieu || 'Zone sur la carte' }}@if (a.quartiers.length) {, {{ nomsQuartiers(a) }}}
                  (rayon {{ a.rayon_m | number }} m)
                </p>
                <p class="par texte-3 petit">Annoncé par le {{ a.service.service || a.service.nom }}</p>
              </li>
            } @empty {
              <ua-etat-vide icone="chantier" titre="Aucun travaux annoncé" texte="Aucun service n'a annoncé de travaux pour le moment." />
            }
          </ol>
          <ua-carte class="carte" [cercles]="cercles()" libelle="Zones des travaux annoncés" />
        </div>
      } @else {
        <div class="squelette" style="height: 420px; border-radius: var(--r-l)"></div>
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 3rem; }
    .tete > * { max-width: 68ch; }
    .tete h1 { margin: 0 0 0.4rem; }
    .filtres { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 1rem; }
    .puce { display: inline-flex; align-items: center; gap: 0.3rem; }
    .puce.active { background: var(--encre); color: white; border-color: var(--encre); }
    .disposition { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); gap: 1.25rem; align-items: start; }
    .carte { position: sticky; top: 5.5rem; height: min(72vh, 600px); border-radius: var(--r-l); overflow: hidden; border: 1px solid var(--trait); }
    .liste { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.8rem; }
    .annonce { padding: 1rem 1.1rem; border-left: 5px solid var(--c); transition: box-shadow 0.2s; scroll-margin-top: 6rem; }
    .annonce.choisie, .annonce:target { box-shadow: 0 0 0 2px var(--c); }
    .haut { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; }
    .nature { display: inline-flex; align-items: center; gap: 0.3rem; font-size: var(--t-xs); font-weight: 700; color: var(--c); }
    .etat { font-size: var(--t-xs); font-weight: 700; padding: 0.15rem 0.55rem; border-radius: 999px; }
    .etat[data-etat='en_cours'] { background: var(--signal-pale); }
    .etat[data-etat='a_venir'] { background: color-mix(in srgb, var(--lagune) 12%, white); color: var(--lagune); }
    h2 { font-size: var(--t-md); margin: 0.35rem 0; }
    .quand { display: flex; align-items: center; gap: 0.35rem; font-weight: 600; margin: 0 0 0.4rem; }
    .description { margin: 0 0 0.5rem; color: var(--texte-2); }
    .ou, .par { display: flex; align-items: center; gap: 0.3rem; flex-wrap: wrap; margin: 0.15rem 0; }
    @media (max-width: 900px) {
      .disposition { grid-template-columns: 1fr; }
      .carte { position: relative; top: 0; height: 320px; order: -1; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageTravaux {
  private readonly api = inject(Api);
  protected readonly iconeCat = iconeCategorie;
  protected readonly annonces = signal<AnnonceTravaux[] | null>(null);
  protected readonly erreur = signal('');
  protected readonly service = signal<number | null>(null);
  protected readonly choisie = signal<number | null>(null);

  protected readonly services = computed(() => {
    const vus = new Map<number, AnnonceTravaux['service']>();
    for (const a of this.annonces() ?? []) vus.set(a.service.id, a.service);
    return [...vus.values()];
  });
  protected readonly visibles = computed(() => {
    const s = this.service();
    return (this.annonces() ?? []).filter((a) => !s || a.service.id === s);
  });
  protected readonly cercles = computed<CercleCarte[]>(() =>
    this.visibles().map((a) => ({
      lat: a.latitude, lng: a.longitude, rayon_m: a.rayon_m, couleur: a.service.couleur,
      titre: `${a.nature_libelle} : ${a.titre}`, lien: `/travaux#annonce-${a.id}`, actif: a.etat === 'en_cours' || this.choisie() === a.id,
    })),
  );

  constructor() {
    this.charger();
    afterNextRender(() => this.allerALAncre());
  }

  protected async charger() {
    this.erreur.set('');
    try {
      const { annonces } = await firstValueFrom(this.api.travaux());
      this.annonces.set(annonces);
      setTimeout(() => this.allerALAncre());
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    }
  }

  private allerALAncre() {
    const ancre = location.hash.slice(1);
    if (ancre.startsWith('annonce-')) document.getElementById(ancre)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  protected nomsQuartiers(a: AnnonceTravaux) {
    return a.quartiers.map((q) => q.nom).join(', ');
  }
}
