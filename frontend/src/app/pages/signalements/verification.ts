// ==========================================
// « EST-CE VRAIMENT RÉPARÉ ? » (lot 3) : bloc de la fiche d'un signalement
// résolu. Trois étapes visibles (résolu, vérification par les habitants,
// confirmé) ; l'auteur, les premiers qui ont confirmé le problème et les
// citoyens Sentinelle ou plus répondent oui / non. « Non » exige une photo
// prise sur place ; l'auteur note aussi le service (1 à 5 étoiles).
// Règles : UrbanAlert/interactions/verifications.py.
// ==========================================

import { ChangeDetectionStrategy, Component, DestroyRef, computed, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';

import { Api } from '../../core/api';
import { ErreurApi, VerificationPublique } from '../../core/modeles';
import { Notifications } from '../../core/notifications';
import { Session } from '../../core/session';
import { Icone } from '../../partage/icone';
import { DateLonguePipe } from '../../partage/outils';

const LIBELLES_NOTE = ['', 'Très mal', 'Mal', 'Correct', 'Bien', 'Très bien'];

@Component({
  selector: 'ua-verification',
  imports: [FormsModule, RouterLink, Icone, DateLonguePipe],
  template: `
    @let v = verification();
    <section id="verification" class="verification" [attr.data-etat]="v.etat" aria-labelledby="titre-verification">
      <div class="tete">
        <h2 id="titre-verification">Est-ce vraiment réparé ?</h2>
        <p class="decompte">
          <span class="oui"><ua-icone nom="coche" [taille]="14" [epaisseur]="2.6" />{{ v.oui }} oui</span>
          <span class="non"><ua-icone nom="croix" [taille]="14" [epaisseur]="2.6" />{{ v.non }} non</span>
        </p>
      </div>

      <ol class="etapes" aria-label="Étapes de la vérification">
        <li class="faite"><span class="pastille"><ua-icone nom="coche" [taille]="12" [epaisseur]="3" /></span>Résolu par le service</li>
        <li [class.faite]="v.etat === 'confirmee'" [class.active]="v.etat !== 'confirmee'" [class.alerte]="v.etat === 'contestee'">
          <span class="pastille">
            @if (v.etat === 'contestee') { <ua-icone nom="alerte" [taille]="12" [epaisseur]="2.6" /> }
            @else if (v.etat === 'confirmee') { <ua-icone nom="coche" [taille]="12" [epaisseur]="3" /> }
          </span>
          @if (v.etat === 'contestee') { Contesté : le service examine } @else { Vérifié par les habitants }
        </li>
        <li [class.faite]="v.etat === 'confirmee'">
          <span class="pastille">@if (v.etat === 'confirmee') { <ua-icone nom="coche" [taille]="12" [epaisseur]="3" /> }</span>
          Réparation confirmée
        </li>
      </ol>

      <p class="explication">
        @switch (v.etat) {
          @case ('confirmee') { Les habitants ont confirmé la réparation le {{ v.confirmee_le! | dateLongue }}. }
          @case ('contestee') {
            Un habitant répond que le problème est toujours là, photo à l'appui. Le service vérifie : s'il lui donne raison,
            le signalement est rouvert.
          }
          @default {
            Les habitants qui ont signalé ou confirmé ce problème vérifient la réparation jusqu'au {{ v.fin | dateLongue }}.
            Sans contestation, elle sera alors confirmée.
          }
        }
      </p>

      @if (v.ma_reponse; as m) {
        <p class="ma-reponse" [attr.data-reponse]="m.reponse">
          <ua-icone [nom]="m.reponse === 'oui' ? 'cercle-coche' : 'cercle-croix'" [taille]="18" />
          <span>
            Vous avez répondu <strong>« {{ m.reponse }} »</strong> le {{ m.date | dateLongue }}{{ m.avec_photo ? ', photo à l\\'appui' : '' }}.
            {{ suiteReponse() }}
          </span>
        </p>
      } @else if (v.peut_repondre) {
        <div class="choix" role="group" aria-label="Votre réponse">
          <button type="button" class="choix-oui" [attr.aria-pressed]="reponse() === 'oui'" (click)="choisir('oui')">
            <span class="icone-choix"><ua-icone nom="coche" [taille]="20" [epaisseur]="2.6" /></span>
            <span><strong>Oui, c'est réparé</strong><span>Avec une photo : +{{ v.points_photo }} points une fois confirmé</span></span>
          </button>
          <button type="button" class="choix-non" [attr.aria-pressed]="reponse() === 'non'" (click)="choisir('non')"
            [disabled]="v.regle_non?.mode === 'pause'">
            <span class="icone-choix"><ua-icone nom="croix" [taille]="20" [epaisseur]="2.6" /></span>
            <span><strong>Non, c'est toujours là</strong><span>Sur place, photo à l'appui : le service réexamine</span></span>
          </button>
        </div>
        @if (v.regle_non?.mode === 'pause') {
          <p class="regle regle-pause"><ua-icone nom="sablier" [taille]="16" />
            <span>Vos trois dernières contestations ont été refusées par les services : vous pourrez de nouveau répondre
              « non » à partir du {{ v.regle_non!.jusqu_au! | dateLongue }}. Vous pouvez toujours répondre « oui » et signaler.</span></p>
        }

        @if (reponse(); as r) {
          <form class="formulaire" (ngSubmit)="envoyer()" novalidate>
            @if (r === 'non' && v.regle_non; as regle) {
              <fieldset class="motifs">
                <legend>Qu'est-ce qui ne va pas ? *</legend>
                <div class="puces">
                  @for (m of regle.motifs; track m.code) {
                    <label class="puce" [class.choisie]="motif() === m.code">
                      <input type="radio" name="motif" [value]="m.code" [checked]="motif() === m.code" (change)="motif.set(m.code)" />{{ m.libelle }}
                    </label>
                  }
                </div>
              </fieldset>
              <p class="regle"><ua-icone nom="sur-place" [taille]="16" />
                <span>Répondez depuis l'endroit du problème : votre téléphone donne sa position (moins de {{ regle.rayon_m }} m)
                  et la photo est prise maintenant.</span></p>
              @if (regle.mode === 'avis') {
                <p class="regle regle-avis"><ua-icone nom="info" [taille]="16" />
                  <span>Plusieurs de vos contestations ont été refusées : votre réponse sera transmise au service comme un
                    simple avis, sans suspendre la vérification. Le service peut en faire une contestation.</span></p>
              }
            }
            <label class="photo" [class.remplie]="apercu()">
              <input type="file" accept="image/*" capture="environment" (change)="choisirPhoto($event)" />
              @if (apercu(); as a) {
                <img [src]="a" alt="Votre photo" />
                <span class="changer">Changer la photo</span>
              } @else {
                <ua-icone nom="photo" [taille]="22" />
                <span>
                  <strong>{{ r === 'non' ? 'Photo prise aujourd\\'hui *' : 'Ajouter une photo (facultatif)' }}</strong>
                  <span>{{ r === 'non' ? 'Elle montre au service que le problème est toujours là.' : 'Prise sur place : elle vaut ' + v.points_photo + ' points.' }}</span>
                </span>
              }
            </label>

            @if (v.est_auteur) {
              <fieldset class="etoiles">
                <legend>Votre note pour le service <span class="facultatif">(facultatif)</span></legend>
                <div class="rangee" (mouseleave)="survol.set(0)">
                  @for (n of [1, 2, 3, 4, 5]; track n) {
                    <label [class.allumee]="n <= (survol() || note())" (mouseenter)="survol.set(n)">
                      <input type="radio" name="note" [value]="n" [checked]="note() === n" (change)="note.set(n)" />
                      <ua-icone nom="etoile" [taille]="24" [epaisseur]="1.8" />
                      <span class="lecteur">{{ n }} sur 5</span>
                    </label>
                  }
                  <span class="libelle-note">{{ libelleNote() }}</span>
                </div>
              </fieldset>
            }

            <label class="champ-commentaire">
              <span>Un mot <span class="facultatif">(facultatif)</span></span>
              <textarea class="controle" rows="2" maxlength="500" name="commentaire" [(ngModel)]="commentaire"
                [placeholder]="r === 'non' ? 'Ex. : le trou a été rebouché à moitié, il se creuse déjà' : 'Ex. : travail propre, merci'"></textarea>
            </label>

            @if (erreur()) { <p class="erreur-champ" role="alert">{{ erreur() }}</p> }
            <div class="actions">
              <button type="button" class="btn btn-fantome" (click)="annuler()">Annuler</button>
              <button type="submit" class="btn" [class.btn-encre]="r === 'oui'" [class.btn-danger]="r === 'non'" [disabled]="envoi() || localisation()">
                @if (envoi()) { <span class="rouage"></span> }
                @if (localisation()) { Recherche de votre position… }
                @else { {{ r === 'oui' ? 'Confirmer la réparation' : v.regle_non?.mode === 'avis' ? 'Envoyer mon avis' : 'Contester la réparation' }} }
              </button>
            </div>
          </form>
        }
      } @else if (v.etat === 'en_cours' && !session.connecte()) {
        <p class="invitation">
          Vous avez signalé ou confirmé ce problème ?
          <a routerLink="/connexion" [queryParams]="{ suite: '/signalements/' + signalementId() }">Connectez-vous</a> pour répondre.
        </p>
      }
    </section>
  `,
  styles: `
    :host { display: block; margin-bottom: 1.5rem; }
    .verification { scroll-margin-top: calc(var(--entete, 64px) + 1rem); padding: clamp(1.1rem, 0.8rem + 1.2vw, 1.6rem);
      border: 1.5px solid var(--trait); border-radius: var(--r-l); background: var(--surface); }
    .verification[data-etat='contestee'] { border-color: color-mix(in srgb, var(--laterite) 45%, var(--trait)); }
    .verification[data-etat='confirmee'] { border-color: color-mix(in srgb, var(--mangrove) 40%, var(--trait)); }
    .tete { display: flex; align-items: baseline; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; }
    h2 { font-size: var(--t-lg); }
    .decompte { display: flex; gap: 0.75rem; font-size: var(--t-sm); font-weight: 700; }
    .decompte span { display: inline-flex; align-items: center; gap: 0.25rem; }
    .decompte .oui { color: var(--mangrove-texte); }
    .decompte .non { color: var(--laterite-texte); }

    /* Trois étapes reliées par un trait */
    .etapes { list-style: none; display: grid; grid-template-columns: repeat(3, 1fr); margin: 1rem 0 0; padding: 0; }
    .etapes li { position: relative; display: flex; flex-direction: column; align-items: flex-start; gap: 0.4rem;
      padding-right: 0.5rem; color: var(--texte-3); font-size: var(--t-xs); font-weight: 650; }
    .etapes li::before { content: ''; position: absolute; top: 10px; left: 24px; right: 4px; height: 2px; background: var(--trait); }
    .etapes li:last-child::before { display: none; }
    .etapes li.faite::before { background: var(--mangrove); }
    .pastille { position: relative; z-index: 1; display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%;
      border: 2px solid var(--trait-fort); background: var(--surface); color: white; }
    .faite { color: var(--texte-2) !important; }
    .faite .pastille { border-color: var(--mangrove); background: var(--mangrove); }
    .active { color: var(--encre) !important; }
    .active .pastille { border-color: var(--lagune); box-shadow: 0 0 0 4px var(--lagune-pale); }
    .alerte { color: var(--laterite-texte) !important; }
    .alerte .pastille { border-color: var(--laterite); background: var(--laterite); box-shadow: 0 0 0 4px var(--laterite-pale); }

    .explication { margin-top: 0.9rem; color: var(--texte-2); font-size: var(--t-sm); }
    .ma-reponse { display: flex; align-items: flex-start; gap: 0.55rem; margin-top: 0.9rem; padding: 0.75rem 0.9rem;
      border-radius: var(--r-m); background: var(--mangrove-pale); color: var(--texte); font-size: var(--t-sm); }
    .ma-reponse ua-icone { flex-shrink: 0; margin-top: 0.1rem; color: var(--mangrove-texte); }
    .ma-reponse[data-reponse='non'] { background: var(--laterite-pale); }
    .ma-reponse[data-reponse='non'] ua-icone { color: var(--laterite-texte); }

    .choix { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; margin-top: 1rem; }
    .choix button { display: flex; align-items: center; gap: 0.7rem; padding: 0.8rem 0.9rem; border: 1.5px solid var(--trait);
      border-radius: var(--r-m); background: var(--surface); color: var(--texte); text-align: left; font: inherit; cursor: pointer;
      transition: border-color var(--d-court) var(--ease), background-color var(--d-court) var(--ease); }
    .choix button > span:last-child { display: flex; flex-direction: column; gap: 0.1rem; min-width: 0; }
    .choix strong { font-size: var(--t-sm); color: var(--encre); }
    .choix button > span:last-child > span { color: var(--texte-3); font-size: var(--t-xs); }
    .icone-choix { flex-shrink: 0; display: grid; place-items: center; width: 38px; height: 38px; border-radius: 50%; }
    .choix-oui .icone-choix { background: var(--mangrove-pale); color: var(--mangrove-texte); }
    .choix-non .icone-choix { background: var(--laterite-pale); color: var(--laterite-texte); }
    .choix-oui:hover, .choix-oui[aria-pressed='true'] { border-color: var(--mangrove); }
    .choix-non:hover, .choix-non[aria-pressed='true'] { border-color: var(--laterite); }
    .choix-oui[aria-pressed='true'] { background: color-mix(in srgb, var(--mangrove-pale) 55%, var(--surface)); }
    .choix-non[aria-pressed='true'] { background: color-mix(in srgb, var(--laterite-pale) 55%, var(--surface)); }
    .choix-oui[aria-pressed='true'] .icone-choix { background: var(--mangrove); color: white; }
    .choix-non[aria-pressed='true'] .icone-choix { background: var(--laterite); color: white; }

    .formulaire { display: flex; flex-direction: column; gap: 0.9rem; margin-top: 0.9rem; animation: ouvrir var(--d-moyen, 220ms) var(--ease-sortie); }
    @keyframes ouvrir { from { opacity: 0; transform: translateY(-4px); } }
    .photo { position: relative; display: flex; align-items: center; gap: 0.75rem; min-height: 76px; padding: 0.8rem 0.9rem;
      border: 1.5px dashed var(--trait-fort); border-radius: var(--r-m); color: var(--texte-2); cursor: pointer; overflow: hidden; }
    .photo:hover { border-color: var(--encre); }
    .photo:focus-within { outline: 2px solid var(--lagune); outline-offset: 2px; }
    .photo input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
    .photo > span { display: flex; flex-direction: column; gap: 0.1rem; font-size: var(--t-xs); }
    .photo strong { font-size: var(--t-sm); color: var(--encre); }
    .photo.remplie { padding: 0; border-style: solid; }
    .photo img { display: block; width: 100%; max-height: 240px; object-fit: cover; }
    .changer { position: absolute; right: 0.6rem; bottom: 0.6rem; padding: 0.25rem 0.6rem; border-radius: var(--r-rond);
      background: rgba(15, 42, 61, 0.82); color: white; font-size: var(--t-xs); font-weight: 700; }

    .etoiles { margin: 0; padding: 0; border: 0; }
    .etoiles legend, .champ-commentaire > span { margin-bottom: 0.3rem; color: var(--texte-2); font-size: var(--t-xs); font-weight: 700; }
    .facultatif { color: var(--texte-3); font-weight: 500; }
    .rangee { display: flex; align-items: center; gap: 0.1rem; }
    .rangee label { position: relative; padding: 0.15rem; color: var(--trait-fort); cursor: pointer; transition: color var(--d-court) var(--ease), transform var(--d-court) var(--ease); }
    .rangee label:hover { transform: scale(1.08); }
    .rangee label.allumee { color: var(--ambre-texte); }
    .rangee label.allumee ::ng-deep svg { fill: var(--signal); }
    .rangee input { position: absolute; opacity: 0; width: 1px; height: 1px; }
    .rangee label:has(input:focus-visible) { outline: 2px solid var(--lagune); border-radius: 6px; }
    .libelle-note { margin-left: 0.5rem; color: var(--texte-2); font-size: var(--t-sm); font-weight: 650; }
    .lecteur { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
    .champ-commentaire { display: flex; flex-direction: column; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; flex-wrap: wrap; }
    .invitation { margin-top: 0.9rem; color: var(--texte-2); font-size: var(--t-sm); }
    .choix button:disabled { opacity: 0.55; cursor: not-allowed; }
    .regle { display: flex; align-items: flex-start; gap: 0.5rem; margin: 0; padding: 0.65rem 0.8rem; border-radius: var(--r-m);
      background: var(--fond-2, var(--lagune-pale)); color: var(--texte-2); font-size: var(--t-xs); }
    .regle ua-icone { flex-shrink: 0; margin-top: 0.05rem; color: var(--lagune-texte, var(--encre)); }
    .regle-avis, .regle-pause { background: var(--signal-pale); color: var(--texte); }
    .regle-avis ua-icone, .regle-pause ua-icone { color: var(--ambre-texte); }
    .regle-pause { margin-top: 0.75rem; }
    .motifs { margin: 0; padding: 0; border: 0; }
    .motifs legend { margin-bottom: 0.4rem; color: var(--texte-2); font-size: var(--t-xs); font-weight: 700; }
    .puces { display: flex; flex-wrap: wrap; gap: 0.4rem; }
    .puce { position: relative; padding: 0.4rem 0.8rem; border: 1.5px solid var(--trait); border-radius: var(--r-rond);
      font-size: var(--t-sm); font-weight: 600; cursor: pointer; transition: border-color var(--d-court) var(--ease); }
    .puce input { position: absolute; opacity: 0; width: 1px; height: 1px; }
    .puce:hover { border-color: var(--laterite); }
    .puce.choisie { border-color: var(--laterite); background: var(--laterite-pale); color: var(--laterite-texte); }
    .puce:has(input:focus-visible) { outline: 2px solid var(--lagune); outline-offset: 2px; }

    @media (max-width: 560px) {
      .choix { grid-template-columns: 1fr; }
      .etapes li { font-size: 0.7rem; }
    }
    @media (prefers-reduced-motion: reduce) { .formulaire { animation: none; } .rangee label { transition: none; } }
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class BlocVerification {
  readonly signalementId = input.required<number>();
  readonly verification = input.required<VerificationPublique>();
  readonly repondu = output<VerificationPublique>();

  private readonly api = inject(Api);
  private readonly notifications = inject(Notifications);
  protected readonly session = inject(Session);

  protected readonly reponse = signal<'oui' | 'non' | null>(null);
  protected readonly photo = signal<File | null>(null);
  protected readonly apercu = signal<string | null>(null);
  protected readonly note = signal(0);
  protected readonly survol = signal(0);
  protected commentaire = '';
  /** Lot 7 : motif du « non » et recherche de la position du téléphone */
  protected readonly motif = signal('');
  protected readonly localisation = signal(false);
  protected readonly envoi = signal(false);
  protected readonly erreur = signal('');

  protected readonly libelleNote = computed(() => LIBELLES_NOTE[this.survol() || this.note()]);
  protected readonly suiteReponse = computed(() => {
    const v = this.verification();
    const m = v.ma_reponse;
    if (!m) return '';
    if (m.reponse === 'oui') {
      if (m.etat === 'retenue') return m.avec_photo ? `Réparation confirmée : vos ${v.points_photo} points sont gagnés.` : 'Réparation confirmée. Merci.';
      if (m.etat === 'ecartee') return 'Le problème a finalement été rouvert.';
      return m.avec_photo ? `Vos ${v.points_photo} points arrivent quand la réparation est confirmée.` : 'Merci pour votre réponse.';
    }
    if (m.etat === 'retenue') return 'Le service vous a donné raison : le signalement a été rouvert.';
    if (m.etat === 'ecartee') {
      if (!m.motif_decision) return 'La réparation a été confirmée sans suite à votre avis.';
      return `Le service maintient que le problème est réglé : ${m.motif_decision}`;
    }
    if (m.simple_avis) return 'Votre avis est transmis au service, qui peut en faire une contestation.';
    return 'Le service examine votre photo.';
  });

  constructor() {
    inject(DestroyRef).onDestroy(() => this.libererApercu());
  }

  protected choisir(reponse: 'oui' | 'non') {
    this.reponse.set(reponse);
    this.erreur.set('');
  }

  protected annuler() {
    this.reponse.set(null);
    this.photo.set(null);
    this.libererApercu();
    this.note.set(0);
    this.motif.set('');
    this.commentaire = '';
    this.erreur.set('');
  }

  protected choisirPhoto(evenement: Event) {
    const fichier = (evenement.target as HTMLInputElement).files?.[0] ?? null;
    this.libererApercu();
    this.photo.set(fichier);
    this.apercu.set(fichier ? URL.createObjectURL(fichier) : null);
  }

  protected async envoyer() {
    const reponse = this.reponse();
    if (!reponse || this.envoi()) return;
    if (reponse === 'non' && !this.motif()) {
      this.erreur.set("Choisissez ce qui ne va pas.");
      return;
    }
    if (reponse === 'non' && !this.photo()) {
      this.erreur.set("Ajoutez une photo prise aujourd'hui qui montre que le problème est toujours là.");
      return;
    }
    const corps = new FormData();
    corps.append('reponse', reponse);
    if (reponse === 'non') {
      // Lot 7 : il faut être sur place pour contester
      const position = await this.positionDuTelephone();
      if (!position) return;
      corps.append('motif', this.motif());
      corps.append('latitude', String(position.latitude));
      corps.append('longitude', String(position.longitude));
    }
    corps.append('commentaire', this.commentaire.trim());
    if (this.note()) corps.append('note', String(this.note()));
    const photo = this.photo();
    if (photo) corps.append('photo', photo);

    this.envoi.set(true);
    this.erreur.set('');
    try {
      const r = await firstValueFrom(this.api.verifierReparation(this.signalementId(), corps));
      this.notifications.succes(
        reponse === 'oui' ? 'Merci : votre confirmation est enregistrée.'
          : r.verification.ma_reponse?.simple_avis ? 'Avis envoyé au service.' : 'Contestation envoyée : le service va réexaminer.',
      );
      this.annuler();
      this.repondu.emit(r.verification);
    } catch (e) {
      this.erreur.set((e as ErreurApi).erreur);
    } finally {
      this.envoi.set(false);
    }
  }

  /** Position du téléphone (null et message si elle est refusée ou introuvable). */
  private positionDuTelephone(): Promise<GeolocationCoordinates | null> {
    if (!('geolocation' in navigator)) {
      this.erreur.set("Ce navigateur ne donne pas la position : répondez « non » depuis votre téléphone, sur place.");
      return Promise.resolve(null);
    }
    this.localisation.set(true);
    return new Promise((resolve) => {
      navigator.geolocation.getCurrentPosition(
        (p) => { this.localisation.set(false); resolve(p.coords); },
        () => {
          this.localisation.set(false);
          this.erreur.set("Position introuvable : autorisez la localisation de votre téléphone pour répondre « non », sur place.");
          resolve(null);
        },
        { enableHighAccuracy: true, timeout: 15000, maximumAge: 30000 },
      );
    });
  }

  private libererApercu() {
    const a = this.apercu();
    if (a) URL.revokeObjectURL(a);
    this.apercu.set(null);
  }
}
