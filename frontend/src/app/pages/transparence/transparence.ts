// ==========================================
// TRANSPARENCE : ce que fait chaque service, ce qui se passe dans
// chaque région et chaque commune (lot 11). Chiffres calculés en direct (signalements rejetés exclus).
// ==========================================

import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, effect, inject, signal, untracked } from '@angular/core';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { Palmares, Transparence } from '../../core/modeles';
import { ReferentielStore } from '../../core/referentiel';
import { MessageErreur } from '../../partage/elements';
import { Icone, iconeCategorie } from '../../partage/icone';

type Periode = '30' | '90' | '365' | '';

@Component({
  selector: 'ua-page-transparence',
  imports: [RouterLink, DecimalPipe, MessageErreur, Icone],
  template: `
    <header class="entete-page bandeau-nuit">
      <div class="conteneur tete">
        <h1>Transparence</h1>
        <p class="chapo">
          Ce que fait chaque service, et ce qui se passe dans chaque région et chaque commune de Guinée.
          Les chiffres sont calculés en direct à partir des signalements des habitants.
        </p>
        <div class="periodes" role="group" aria-label="Période">
          @for (p of periodes; track p.code) {
            <button type="button" class="puce" [attr.aria-pressed]="periode() === p.code" (click)="periode.set(p.code)">{{ p.libelle }}</button>
          }
        </div>
        <div class="periodes" role="group" aria-label="Région">
          <button type="button" class="puce" [attr.aria-pressed]="region() === null" (click)="region.set(null)">Toute la Guinée</button>
          @for (r of referentiel.regions(); track r.id) {
            <button type="button" class="puce" [attr.aria-pressed]="region() === r.id" (click)="region.set(r.id)">{{ r.nom }}</button>
          }
        </div>
      </div>
    </header>
    <div class="conteneur page">

      @if (erreur()) {
        <ua-erreur [message]="erreur()" (reessayer)="charger(periode(), region())" />
      } @else if (d(); as d) {
        <section class="global" aria-label="Vue d'ensemble" [attr.aria-busy]="chargement()">
          <div class="chiffre">
            <strong class="chiffres">{{ d.global.total | number }}</strong>
            <span>problèmes signalés</span>
          </div>
          <div class="chiffre vert">
            <strong class="chiffres">{{ d.global.taux_resolution | number: '1.0-1' }} %</strong>
            <span>résolus ({{ d.global.resolus | number }})</span>
          </div>
          <div class="chiffre">
            <strong class="chiffres">{{ duree(d.global.delai_moyen_jours) }}</strong>
            <span>délai moyen de résolution</span>
          </div>
          <div class="chiffre">
            <strong class="chiffres">{{ d.global.respect_des_delais === null ? '–' : d.global.respect_des_delais + ' %' }}</strong>
            <span>résolus dans les délais promis</span>
          </div>
          <div class="chiffre rouge">
            <strong class="chiffres">{{ d.global.en_retard | number }}</strong>
            <span>en retard aujourd'hui</span>
          </div>
        </section>

        <section class="avis" aria-label="Avis des habitants">
          <p>
            <ua-icone nom="double-coche" [taille]="18" />
            <span>
              <strong class="chiffres">{{ d.global.faux_resolus | number }}</strong>
              {{ d.global.faux_resolus > 1 ? 'faux « résolus » démasqués' : 'faux « résolu » démasqué' }} par les habitants : le service a rouvert le problème après leur photo.
            </span>
          </p>
          @if (d.global.note_moyenne !== null) {
            <p>
              <ua-icone nom="etoile" [taille]="18" class="etoile-pleine" />
              <span>
                Note moyenne donnée par les auteurs à la réparation :
                <strong class="chiffres">{{ d.global.note_moyenne | number: '1.1-1' }} / 5</strong> ({{ d.global.nb_notes | number }} avis).
              </span>
            </p>
          }
        </section>

        <section class="bloc" aria-labelledby="titre-services">
          <h2 id="titre-services">Par service</h2>
          <p class="texte-2 intro">Chaque catégorie de problème est traitée par un service, qui s'engage sur un délai pour chaque type de problème.</p>
          <div class="defilement">
            <table>
              <thead>
                <tr>
                  <th scope="col">Service</th>
                  <th scope="col" class="num">Signalés</th>
                  <th scope="col">Résolus</th>
                  <th scope="col" class="num">Délai moyen</th>
                  <th scope="col" class="num">Dans les délais</th>
                  <th scope="col" class="num">En retard</th>
                  <th scope="col" class="num" title="Résolus puis rouverts après la photo d'un habitant">Faux résolus</th>
                  <th scope="col" class="num" title="Note de 1 à 5 donnée par les auteurs">Note</th>
                </tr>
              </thead>
              <tbody>
                @for (s of d.services; track s.id) {
                  <tr>
                    <th scope="row">
                      <span class="service" [style.--c]="s.couleur">
                        <span class="pastille"><ua-icone [nom]="iconeCat(s.icone)" [taille]="16" /></span>
                        <span><strong>{{ s.nom }}</strong>@if (s.service) {<small>{{ s.service }}</small>}</span>
                      </span>
                    </th>
                    <td class="num chiffres" data-libelle="Signalés">{{ s.total }}</td>
                    <td data-libelle="Résolus">
                      <span class="taux">
                        <span class="piste"><span [style.width.%]="s.taux_resolution"></span></span>
                        <span class="chiffres">{{ s.taux_resolution | number: '1.0-0' }} %</span>
                      </span>
                    </td>
                    <td class="num chiffres" data-libelle="Délai moyen">{{ duree(s.delai_moyen_jours) }}</td>
                    <td class="num chiffres" data-libelle="Dans les délais">{{ s.respect_des_delais === null ? '–' : s.respect_des_delais + ' %' }}</td>
                    <td class="num chiffres" data-libelle="En retard" [class.alerte-retard]="s.en_retard > 0">{{ s.en_retard }}</td>
                    <td class="num chiffres" data-libelle="Faux résolus" [class.alerte-retard]="s.faux_resolus > 0">{{ s.faux_resolus }}</td>
                    <td class="num" data-libelle="Note des habitants">
                      @if (s.note_moyenne !== null) {
                        <span class="note" [attr.aria-label]="(s.note_moyenne | number: '1.1-1') + ' sur 5, ' + s.nb_notes + ' avis'">
                          <ua-icone nom="etoile" [taille]="14" class="etoile-pleine" />
                          <strong class="chiffres">{{ s.note_moyenne | number: '1.1-1' }}</strong>
                          <span class="texte-3">({{ s.nb_notes }})</span>
                        </span>
                      } @else { <span class="texte-3">–</span> }
                    </td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>

        <section class="bloc" aria-labelledby="titre-regions">
          @if (d.region; as r) {
            <h2 id="titre-regions">Communes de la région de {{ r.nom }}</h2>
            <p class="texte-2 intro"><button type="button" class="btn btn-contour btn-sm" (click)="region.set(null)">Comparer les 8 régions</button></p>
          } @else {
            <h2 id="titre-regions">Par région</h2>
            <p class="texte-2 intro">Choisissez une région pour voir ses communes et le travail des services sur place.</p>
          }
          <div class="defilement">
            <table>
              <thead>
                <tr>
                  <th scope="col">{{ d.region ? 'Commune' : 'Région' }}</th>
                  <th scope="col" class="num">Signalés</th>
                  <th scope="col" class="num">En attente</th>
                  <th scope="col" class="num">En cours</th>
                  <th scope="col">Résolus</th>
                  <th scope="col" class="num">En retard</th>
                </tr>
              </thead>
              <tbody>
                @for (c of d.region ? d.communes : d.regions; track c.id) {
                  <tr>
                    <th scope="row">
                      @if (d.region) {
                        <a [routerLink]="['/signalements']" [queryParams]="{ commune: c.id }">{{ c.nom }}</a>
                      } @else {
                        <button type="button" class="lien-region" (click)="region.set(c.id)">{{ c.nom }}</button>
                      }
                    </th>
                    <td class="num chiffres" data-libelle="Signalés">{{ c.total }}</td>
                    <td class="num chiffres" data-libelle="En attente">{{ c.en_attente }}</td>
                    <td class="num chiffres" data-libelle="En cours">{{ c.en_cours }}</td>
                    <td data-libelle="Résolus">
                      <span class="taux">
                        <span class="piste"><span [style.width.%]="c.taux_resolution"></span></span>
                        <span class="chiffres">{{ c.taux_resolution | number: '1.0-0' }} %</span>
                      </span>
                    </td>
                    <td class="num chiffres" data-libelle="En retard" [class.alerte-retard]="c.en_retard > 0">{{ c.en_retard }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        </section>

        <!-- Lot 8 : palmarès des quartiers (ce qui marche, jamais de « pire quartier ») -->
        @if (palmares(); as p) {
          <section class="bloc palmares" aria-labelledby="titre-palmares">
            <h2 id="titre-palmares">Palmarès des quartiers</h2>
            <p class="texte-2 intro">Les quartiers où les habitants se mobilisent le plus, et ceux où les problèmes sont le mieux et le plus vite réparés.</p>
            <div class="podiums">
              <article class="podium">
                <h3><ua-icone nom="utilisateurs" [taille]="18" />Les plus mobilisés</h3>
                <p class="texte-3 petit">Signalements, confirmations et vérifications des habitants</p>
                <ol>
                  @for (q of p.mobilises; track q.id; let i = $index) {
                    <li><span class="rang chiffres">{{ i + 1 }}</span><span class="nom">{{ q.nom }} <small>{{ q.commune }}</small></span>
                      <span class="score chiffres">{{ q.total }}</span></li>
                  } @empty { <li class="texte-3 petit">Pas encore assez de données.</li> }
                </ol>
              </article>
              <article class="podium">
                <h3><ua-icone nom="cercle-coche" [taille]="18" />Les mieux réparés</h3>
                <p class="texte-3 petit">Part des problèmes résolus (au moins {{ p.minimums.mieux_repares }} signalements)</p>
                <ol>
                  @for (q of p.mieux_repares; track q.id; let i = $index) {
                    <li><span class="rang chiffres">{{ i + 1 }}</span><span class="nom">{{ q.nom }} <small>{{ q.commune }}</small></span>
                      <span class="score chiffres">{{ q.taux }} %</span></li>
                  } @empty { <li class="texte-3 petit">Pas encore assez de données.</li> }
                </ol>
              </article>
              <article class="podium">
                <h3><ua-icone nom="chrono" [taille]="18" />Réparés le plus vite</h3>
                <p class="texte-3 petit">Délai médian de réparation (au moins {{ p.minimums.plus_vite }} problèmes résolus)</p>
                <ol>
                  @for (q of p.plus_vite; track q.id; let i = $index) {
                    <li><span class="rang chiffres">{{ i + 1 }}</span><span class="nom">{{ q.nom }} <small>{{ q.commune }}</small></span>
                      <span class="score chiffres">{{ duree(q.jours) }}</span></li>
                  } @empty { <li class="texte-3 petit">Pas encore assez de données.</li> }
                </ol>
              </article>
            </div>
            <p class="petit texte-3">
              Où se concentrent les signalements ? Ouvrez la <a routerLink="/carte">carte</a> et choisissez « Carte de chaleur ».
            </p>
          </section>
        }

        @let g = d.degats;
        <section class="bloc degats" aria-labelledby="titre-degats">
          <h2 id="titre-degats">Dégâts causés par un véhicule</h2>
          <p class="texte-2 intro">
            Quand un habitant sait qui a abîmé un trottoir ou renversé un poteau, le service recherche le responsable,
            qui paie la réparation (principe casseur-payeur). Aucune plaque ni aucun nom n'est publié.
          </p>
          @if (g.declares || g.conduites_dangereuses) {
            <p class="phrase-cle">
              <strong class="chiffres">{{ g.repares | number }}</strong>
              <span>{{ g.repares > 1 ? 'dégâts réparés' : 'dégât réparé' }} aux frais du responsable</span>
            </p>
            <div class="bilan-degats">
              <dl class="totaux-degats">
                <div><dt>Dégâts dont la cause est connue</dt><dd class="chiffres">{{ g.declares | number }}</dd></div>
                <div><dt>Responsables identifiés</dt><dd class="chiffres">{{ g.identifies | number }}</dd></div>
                <div><dt>Véhicules immobilisés</dt><dd class="chiffres">{{ g.immobilises | number }}</dd></div>
                <div><dt>Conduites dangereuses signalées</dt><dd class="chiffres">{{ g.conduites_dangereuses | number }}</dd></div>
              </dl>
              @if (g.vehicules.length) {
                <figure class="par-vehicule">
                  <figcaption>Véhicules en cause</figcaption>
                  <ol>
                    @for (v of g.vehicules; track v.code) {
                      <li [attr.title]="v.nom + ' : ' + v.total">
                        <span class="nom">{{ v.nom }}</span>
                        <span class="barre-fond"><span class="barre" [style.width.%]="(v.total / maxVehicules(g)) * 100"></span></span>
                        <span class="chiffres">{{ v.total | number }}</span>
                      </li>
                    }
                  </ol>
                </figure>
              }
            </div>
          } @else {
            <p class="texte-3">Aucun dégât de ce type signalé sur la période.</p>
          }
        </section>

        @let r = d.remuneration;
        <section class="bloc remuneration" aria-labelledby="titre-remuneration">
          <h2 id="titre-remuneration">Argent versé aux citoyens</h2>
          <p class="texte-2 intro">
            Les points gagnés quand un problème est résolu se changent en crédit, en mobile money ou en don pour un quartier
            (1 point = {{ r.valeur_point }} GNF). <strong class="simule">Paiements simulés : aucun argent réel n'est versé pour l'instant.</strong>
          </p>
          @if (r.total) {
            <div class="bilan">
              <dl class="totaux">
                <div><dt>Versé au total</dt><dd class="chiffres">{{ r.total | number }} <small>GNF</small></dd></div>
                <div><dt>Dont dons aux cagnottes</dt><dd class="chiffres">{{ r.dons | number }} <small>GNF</small></dd></div>
                <div><dt>Citoyens payés</dt><dd class="chiffres">{{ r.citoyens | number }}</dd></div>
              </dl>
              <figure class="mois-verses">
                <figcaption>
                  <span>Montant versé chaque mois, sur un an</span>
                  <span class="legende">
                    <span><i class="paiement" aria-hidden="true"></i>Crédit et mobile money</span>
                    <span><i class="don" aria-hidden="true"></i>Dons aux cagnottes</span>
                  </span>
                </figcaption>
                <ol class="colonnes-mois">
                  @for (m of r.par_mois; track m.mois; let dernier = $last) {
                    <li [attr.aria-label]="m.libelle + ' : ' + (m.total | number) + ' GNF versés, dont ' + (m.dons | number) + ' GNF de dons, ' + m.paiements + ' paiements'"
                      [attr.title]="m.libelle + ' : ' + (m.total | number) + ' GNF (' + m.paiements + ' paiements)'">
                      <span class="pile" [style.height.%]="hauteur(m.total, r)">
                        @if (m.dons) { <span class="don" [style.flex-grow]="m.dons"></span> }
                        @if (m.total - m.dons) { <span class="paiement" [style.flex-grow]="m.total - m.dons"></span> }
                      </span>
                      @if (dernier && m.total) { <span class="valeur chiffres" [style.bottom.%]="hauteur(m.total, r)">{{ m.total | number }}</span> }
                      <span class="mois-court" aria-hidden="true">{{ m.libelle.slice(0, 3) }}</span>
                    </li>
                  }
                </ol>
              </figure>
            </div>
            @if (r.cagnottes.length) {
              <h3 class="sous-titre">Cagnottes de quartier les plus soutenues</h3>
              <ol class="cagnottes">
                @for (c of r.cagnottes; track c.quartier + c.commune) {
                  <li>
                    <ua-icone nom="cagnotte" [taille]="18" />
                    <span><strong>{{ c.quartier }}</strong> <span class="texte-3">{{ c.commune }}</span></span>
                    <span class="chiffres">{{ c.total | number }} GNF</span>
                    <span class="texte-3">{{ c.dons }} don{{ c.dons > 1 ? 's' : '' }}</span>
                  </li>
                }
              </ol>
            }
          } @else {
            <p class="texte-3">Aucun paiement versé pour l'instant.</p>
          }
        </section>

        <section class="methode" aria-labelledby="titre-methode">
          <h2 id="titre-methode">Comment lire ces chiffres</h2>
          <ul>
            <li><strong>Dans les délais</strong> : part des problèmes résolus avant l'échéance fixée à leur réception.</li>
            <li><strong>En retard</strong> : problèmes encore ouverts dont l'échéance est dépassée.</li>
            <li><strong>Faux « résolus »</strong> : problèmes marqués résolus puis rouverts parce qu'un habitant a montré, photo à l'appui, qu'ils ne l'étaient pas.</li>
            <li><strong>Note des habitants</strong> : note de 1 à 5 donnée par l'auteur du signalement quand il vérifie la réparation.</li>
            <li><strong>Argent versé</strong> : demandes de paiement validées par l'administration, toutes périodes confondues. Un citoyen ne peut demander que les points des réparations confirmées par les habitants.</li>
            <li>Les signalements rejetés (doublons, hors sujet) ne sont pas comptés. Les sujets sensibles sont comptés, sans jamais être détaillés.</li>
          </ul>
        </section>
      } @else {
        <div class="squelette" style="height: 120px; border-radius: var(--r-l); margin-bottom: 2rem"></div>
        <div class="squelette" style="height: 420px; border-radius: var(--r-l)"></div>
      }
    </div>
  `,
  styles: `
    .page { padding-block: 2rem 1rem; }
    .tete > * { max-width: 760px; }
    .chapo { margin-top: 0.5rem; font-size: var(--t-md); color: var(--texte-2); }
    .lien-region { padding: 0; border: 0; background: none; color: inherit; font: inherit; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }
    .periodes { display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 1.1rem; }
    .global { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); margin-bottom: 2.5rem;
      border: 1px solid var(--trait); border-radius: var(--r-l); background: var(--surface); overflow: hidden; }
    .global[aria-busy='true'] { opacity: 0.6; }
    .chiffre { display: flex; flex-direction: column; gap: 0.2rem; padding: 1.2rem 1.25rem; border-left: 1px solid var(--trait); }
    .chiffre:first-child { border-left: 0; }
    .chiffre strong { font-size: var(--t-2xl); font-weight: 800; line-height: 1.1; color: var(--encre); }
    .chiffre span { color: var(--texte-2); font-size: var(--t-sm); }
    .chiffre.vert strong { color: var(--mangrove-texte); }
    .chiffre.rouge strong { color: var(--laterite-texte); }
    .avis { display: flex; flex-wrap: wrap; gap: 0.5rem 2rem; margin: -1.25rem 0 2.5rem; color: var(--texte-2); font-size: var(--t-sm); }
    .avis p { display: flex; align-items: flex-start; gap: 0.45rem; max-width: 60ch; }
    .avis ua-icone { flex-shrink: 0; margin-top: 0.1rem; color: var(--mangrove-texte); }
    .avis strong { color: var(--encre); }
    .etoile-pleine { color: var(--ambre-texte) !important; }
    .etoile-pleine ::ng-deep svg { fill: var(--signal); }
    .note { display: inline-flex; align-items: center; gap: 0.25rem; white-space: nowrap; }
    .note ua-icone { flex-shrink: 0; }
    .bloc { margin-bottom: 2.5rem; }
    .podiums { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1rem; margin: 1rem 0 0.75rem; }
    .podium { padding: 1rem 1.1rem; border: 1px solid var(--trait); border-radius: var(--r-l); background: var(--surface); }
    .podium h3 { display: flex; align-items: center; gap: 0.4rem; font-size: var(--t-md); margin: 0; }
    .podium > p { margin: 0.2rem 0 0.7rem; }
    .podium ol { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.4rem; }
    .podium li { display: grid; grid-template-columns: 1.6rem minmax(0, 1fr) auto; gap: 0.5rem; align-items: center; }
    .rang { display: grid; place-items: center; width: 1.6rem; height: 1.6rem; border-radius: 50%; background: var(--surface-2);
      font-size: var(--t-xs); font-weight: 700; }
    .podium li:first-child .rang { background: var(--signal); color: var(--encre); }
    .nom small { display: block; color: var(--texte-3); font-size: var(--t-xs); }
    .podium .score { font-weight: 700; }
    @media (max-width: 900px) { .podiums { grid-template-columns: 1fr; } }
    .phrase-cle { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.2rem 0.7rem; margin-top: 1rem; }
    .phrase-cle strong { font-size: var(--t-3xl); font-weight: 800; line-height: 1; color: var(--mangrove-texte); }
    .phrase-cle span { font-size: var(--t-lg); font-weight: 700; color: var(--texte); }
    .bilan-degats { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.2fr); gap: 1.5rem 2.5rem; margin-top: 1.25rem; }
    .totaux-degats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem 1.5rem; margin: 0; }
    .totaux-degats dt { color: var(--texte-2); font-size: var(--t-sm); font-weight: 650; }
    .totaux-degats dd { margin: 0.1rem 0 0; font-size: var(--t-xl); font-weight: 800; color: var(--encre); line-height: 1.1; }
    .par-vehicule { margin: 0; min-width: 0; }
    .par-vehicule figcaption { font-size: var(--t-sm); color: var(--texte-2); font-weight: 650; margin-bottom: 0.6rem; }
    .par-vehicule ol { display: flex; flex-direction: column; gap: 0.55rem; margin: 0; padding: 0; list-style: none; }
    .par-vehicule li { display: grid; grid-template-columns: minmax(9rem, 14rem) minmax(0, 1fr) 2.5rem; align-items: center; gap: 0.75rem; font-size: var(--t-sm); }
    .par-vehicule .nom { color: var(--texte); }
    .barre-fond { height: 10px; border-radius: 0 4px 4px 0; }
    .barre { display: block; height: 100%; min-width: 4px; border-radius: 0 4px 4px 0; background: var(--encre); }
    .par-vehicule .chiffres { text-align: right; font-weight: 700; color: var(--texte); }
    @media (max-width: 760px) {
      .bilan-degats { grid-template-columns: minmax(0, 1fr); }
      .par-vehicule li { grid-template-columns: minmax(7rem, 1fr) minmax(0, 1fr) 2rem; }
    }
    .simule { color: var(--ambre-texte); font-weight: 700; }
    .bilan { display: grid; grid-template-columns: minmax(12rem, 0.6fr) minmax(0, 2fr); gap: 1.5rem 2.5rem; align-items: end; margin-top: 1.1rem; }
    .totaux { display: flex; flex-direction: column; gap: 0.9rem; margin: 0; }
    .totaux dt { color: var(--texte-2); font-size: var(--t-sm); font-weight: 650; }
    .totaux dd { margin: 0.1rem 0 0; font-size: var(--t-xl); font-weight: 800; color: var(--encre); line-height: 1.1; }
    .totaux small { font-size: var(--t-sm); color: var(--texte-2); font-weight: 650; }
    .mois-verses { margin: 0; min-width: 0; }
    .mois-verses figcaption { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0.4rem 1rem; font-size: var(--t-sm); color: var(--texte-2); font-weight: 650; }
    .legende { display: inline-flex; flex-wrap: wrap; gap: 0.3rem 1rem; font-weight: 500; }
    .legende > span { display: inline-flex; align-items: center; gap: 0.35rem; }
    .legende i { width: 10px; height: 10px; border-radius: 3px; }
    .paiement { background: var(--mangrove); }
    .don { background: repeating-linear-gradient(135deg, var(--lagune) 0 3px, color-mix(in srgb, var(--lagune) 55%, white) 3px 6px); }
    .colonnes-mois { list-style: none; display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 6px; height: 170px;
      margin: 0.8rem 0 0; padding: 0 0 1.4rem; border-bottom: 1px solid var(--trait); position: relative; }
    .colonnes-mois li { position: relative; display: flex; flex-direction: column; justify-content: flex-end; align-items: center; min-width: 0; }
    .pile { display: flex; flex-direction: column; gap: 2px; width: 100%; max-width: 34px; min-height: 0; border-radius: 4px 4px 0 0; overflow: hidden;
      transition: filter var(--d-court) var(--ease); }
    .colonnes-mois li:hover .pile { filter: brightness(1.12); }
    .pile span { min-height: 2px; }
    .valeur { position: absolute; right: 0; transform: translateY(-4px); font-size: var(--t-xs); font-weight: 750; color: var(--encre); white-space: nowrap; }
    .mois-court { position: absolute; bottom: -1.3rem; font-size: var(--t-xs); color: var(--texte-3); }
    .sous-titre { margin-top: 1.6rem; font-size: var(--t-md); }
    .cagnottes { list-style: none; margin: 0.5rem 0 0; padding: 0; max-width: 40rem; }
    .cagnottes li { display: grid; grid-template-columns: auto 1fr auto auto; gap: 0.75rem; align-items: center; padding: 0.55rem 0;
      border-top: 1px solid var(--trait); font-size: var(--t-sm); }
    .cagnottes li:first-child { border-top: 0; }
    .cagnottes ua-icone { color: var(--lagune-texte); }
    @media (max-width: 760px) { .bilan { grid-template-columns: 1fr; } .totaux { flex-direction: row; flex-wrap: wrap; gap: 1rem 2rem; } }
    .bloc h2 { font-size: var(--t-xl); }
    .intro { margin-top: 0.3rem; max-width: 65ch; }
    .defilement { margin-top: 1rem; overflow-x: auto; border: 1px solid var(--trait); border-radius: var(--r-l); background: var(--surface); }
    table { width: 100%; border-collapse: collapse; font-size: var(--t-sm); }
    th, td { padding: 0.8rem 0.75rem; text-align: left; border-top: 1px solid var(--trait); vertical-align: middle; }
    thead th { border-top: 0; background: var(--surface-2); font-size: var(--t-xs); color: var(--texte-2); white-space: nowrap; }
    tbody th { font-weight: 600; }
    tbody th a { color: var(--encre); font-weight: 700; }
    .num { text-align: right; white-space: nowrap; }
    .alerte-retard { color: var(--laterite-texte); font-weight: 800; }
    .service { display: flex; align-items: center; gap: 0.65rem; min-width: 12rem; }
    .service small { display: block; color: var(--texte-3); font-weight: 500; font-size: var(--t-xs); }
    .pastille { display: grid; place-items: center; flex-shrink: 0; width: 32px; height: 32px; border-radius: 9px;
      color: var(--c); background: color-mix(in srgb, var(--c) 14%, white); }
    .taux { display: flex; align-items: center; gap: 0.6rem; min-width: 8rem; }
    .taux .piste { flex: 1; height: 8px; border-radius: 4px; background: var(--surface-2); overflow: hidden; }
    .taux .piste span { display: block; height: 100%; border-radius: 4px; background: var(--mangrove); }
    .taux .chiffres { width: 2.8rem; text-align: right; font-weight: 700; }
    .methode { padding: 1.25rem 1.4rem; border-radius: var(--r-l); background: var(--surface-2); max-width: 820px; }
    .methode h2 { font-size: var(--t-md); }
    .methode ul { margin: 0.6rem 0 0; padding-left: 1.1rem; display: flex; flex-direction: column; gap: 0.35rem; color: var(--texte-2); }
    @media (max-width: 960px) {
      .global { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .chiffre { border-left: 0; border-top: 1px solid var(--trait); }
      .chiffre:nth-child(-n + 2) { border-top: 0; }
      .chiffre:last-child { grid-column: 1 / -1; }
    }
    @media (max-width: 640px) {
      .defilement { border: 0; background: none; overflow: visible; }
      table, tbody, tr, th, td { display: block; }
      thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
      tr { margin-bottom: 0.75rem; border: 1px solid var(--trait); border-radius: var(--r-m); background: var(--surface); }
      tbody th { border-top: 0; }
      td { display: flex; justify-content: space-between; align-items: center; gap: 1rem; padding: 0.55rem 1rem; }
      td::before { content: attr(data-libelle); color: var(--texte-2); font-weight: 600; }
      .taux { min-width: 0; flex: 1; max-width: 12rem; }
    }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PageTransparence {
  /** Hauteur d'une colonne : part du mois le plus versé */
  /** Plus grand nombre de véhicules d'un même type : largeur de référence des barres */
  protected maxVehicules(g: Transparence['degats']) {
    return Math.max(1, ...g.vehicules.map((v) => v.total));
  }

  protected hauteur(total: number, r: Transparence['remuneration']) {
    const max = Math.max(...r.par_mois.map((m) => m.total));
    return max ? Math.max(total ? 2 : 0, (total * 100) / max) : 0;
  }

  private readonly api = inject(Api);
  protected readonly iconeCat = iconeCategorie;
  protected readonly d = signal<Transparence | null>(null);
  protected readonly palmares = signal<Palmares | null>(null);

  /** « 2,5 j », « moins d'1 j » (réglé le jour même), « – » sans résolution */
  protected duree(jours: number | null): string {
    if (jours === null) return '–';
    if (jours < 1) return 'moins d’1 j';
    return `${jours.toLocaleString('fr-FR', { maximumFractionDigits: 1 })} j`;
  }
  protected readonly erreur = signal('');
  protected readonly chargement = signal(false);
  protected readonly periode = signal<Periode>('');
  /** Lot 11 : région regardée (null : tout le pays) */
  protected readonly region = signal<number | null>(null);
  protected readonly referentiel = inject(ReferentielStore);
  private demande = 0;
  protected readonly periodes: { code: Periode; libelle: string }[] = [
    { code: '30', libelle: '30 derniers jours' },
    { code: '90', libelle: '3 derniers mois' },
    { code: '365', libelle: '12 derniers mois' },
    { code: '', libelle: 'Depuis le début' },
  ];

  constructor() {
    this.referentiel.charger().catch(() => undefined);
    effect(() => {
      const periode = this.periode();
      const region = this.region();
      untracked(() => this.charger(periode, region));
    });
  }

  protected async charger(periode: Periode, region: number | null) {
    const numero = ++this.demande;
    this.erreur.set('');
    this.chargement.set(true);
    try {
      const [d, palmares] = await Promise.all([
        firstValueFrom(this.api.transparence(periode, region)),
        firstValueFrom(this.api.palmares(periode, region)).catch(() => null),
      ]);
      if (numero !== this.demande) return;     // une autre région a été choisie entre-temps
      this.d.set(d);
      this.palmares.set(palmares);
    } catch (e) {
      this.erreur.set((e as { erreur: string }).erreur);
    } finally {
      this.chargement.set(false);
    }
  }
}
