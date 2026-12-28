// ==========================================
// ACCÈS À L'API DJANGO (/api/...)
// Les jetons CSRF sont ajoutés automatiquement par HttpClient
// (voir withXsrfConfiguration dans app.config.ts).
// ==========================================

import { HttpClient, HttpErrorResponse, HttpEvent, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, throwError } from 'rxjs';

import {
  AnnonceTravaux,
  Bareme,
  Chaleur,
  Journal,
  ListeServices,
  ListeTravauxGestion,
  Palmares,
  ResumeJour,
  AlertesQuartier,
  EtatSuivi,
  ProfilCitoyen,
  ResultatRecherche,
  AccesProvisoire,
  ActionGroupee,
  ListeReponsesTypes,
  NoteInterne,
  ReponseType,
  ResultatGroupe,
  Tournee,
  Accueil,
  Carte,
  Certification,
  FicheMission,
  FiltreCertifications,
  ListeCertifications,
  ListeMissions,
  ListeMissionsGestion,
  MissionDuCitoyen,
  NouvelleMission,
  TableauMission,
  CarteGestion,
  Classement,
  FiltresClassement,
  PeriodeClassement,
  Commentaire,
  Delais,
  DetailGestion,
  DetailPublic,
  ErreurApi,
  Filtres,
  CodeTelephone,
  FiltreDemandes,
  MesPoints,
  MoyenPaiement,
  ListePaiements,
  Portefeuille,
  MesSignalements,
  Page,
  PageGestion,
  PageNotifications,
  PageUtilisateurs,
  Rapport,
  Referentiel,
  ResumeSignalement,
  SignalementProche,
  SousCategorie,
  Statistiques,
  SuiviDegat,
  TableauDeBord,
  Transparence,
  UtilisateurGestion,
  UtilisateurSession,
  VerificationPublique,
  ZoneCarte,
  Equipe,
  MembreEquipe,
} from './modeles';

/** Réponse à un nouveau signalement. */
export interface SignalementEnvoye {
  id: number;
  /** false : sous-catégorie sensible, transmise au service sans être publiée */
  publie: boolean;
  service: string;
  echeance: string | null;
}

/** Normalise toute erreur HTTP au format {erreur, code, champs, statut}. */
export function versErreurApi(e: unknown): ErreurApi {
  if (e instanceof HttpErrorResponse) {
    const corps = typeof e.error === 'object' && e.error ? e.error : {};
    if (e.status === 0) {
      return { erreur: 'Connexion au serveur impossible. Vérifiez votre réseau puis réessayez.', code: 'reseau', statut: 0 };
    }
    return {
      erreur: corps.erreur ?? 'Une erreur inattendue est survenue. Réessayez dans un instant.',
      code: corps.code,
      champs: corps.champs,
      statut: e.status,
    };
  }
  return { erreur: 'Une erreur inattendue est survenue.', statut: -1 };
}

function parametres(filtres: Filtres | Record<string, unknown>): HttpParams {
  let p = new HttpParams();
  for (const [cle, valeur] of Object.entries(filtres)) {
    if (valeur === null || valeur === undefined || valeur === '' || valeur === false) continue;
    p = p.set(cle, valeur === true ? '1' : String(valeur));
  }
  return p;
}

@Injectable({ providedIn: 'root' })
export class Api {
  private readonly http = inject(HttpClient);

  private get<T>(url: string, params?: HttpParams): Observable<T> {
    return this.http.get<T>(`/api/${url}`, { params }).pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }

  private post<T>(url: string, corps: unknown = {}): Observable<T> {
    return this.http.post<T>(`/api/${url}`, corps).pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }

  // --- Session et référentiels ---
  session() { return this.get<{ utilisateur: UtilisateurSession | null }>('session/'); }
  referentiel() { return this.get<Referentiel>('referentiel/'); }
  accueil() { return this.get<Accueil>('accueil/'); }

  // --- Signalements ---
  signalements(filtres: Filtres) { return this.get<Page<ResumeSignalement>>('signalements/', parametres(filtres)); }
  carte(filtres: Filtres = {}, zone?: ZoneCarte, categories?: number[] | null) {
    return this.get<Carte>(
      'signalements/carte/',
      parametres({ ...filtres, ...zone, categories: categories ? categories.join(',') || '0' : null }),
    );
  }
  /** Signalements ouverts à moins de 100 m (doublons possibles). */
  proches(lat: number, lng: number, categorie?: number | null) {
    return this.get<{ resultats: SignalementProche[] }>('signalements/proches/', parametres({ lat, lng, categorie }));
  }
  transparence(periode = '', region: number | null = null) {
    return this.get<Transparence>('transparence/', parametres({ periode, region }));
  }
  /** Citoyens qui ont fait résoudre le plus de problèmes. */
  classement(periode: PeriodeClassement = 'tout', filtres: Partial<FiltresClassement> = {}) {
    return this.get<Classement>('classement/', parametres({ periode, ...filtres }));
  }
  signalement(id: number) { return this.get<DetailPublic>(`signalements/${id}/`); }

  /** Envoi avec suivi de progression (photos sur réseau mobile). */
  soumettre(formulaire: FormData): Observable<HttpEvent<SignalementEnvoye>> {
    return this.http
      .post<SignalementEnvoye>('/api/signalements/', formulaire, { reportProgress: true, observe: 'events' })
      .pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }

  voter(id: number) { return this.post<{ a_vote: boolean; nb_votes: number }>(`signalements/${id}/vote/`); }
  commenter(id: number, contenu: string) { return this.post<Commentaire>(`signalements/${id}/commentaires/`, { contenu }); }
  supprimerCommentaire(id: number) {
    return this.http.delete(`/api/commentaires/${id}/`).pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }
  mesSignalements() { return this.get<MesSignalements>('mes-signalements/'); }

  // --- Lot 7 : citoyens ---
  /** Suivre (true) ou ne plus suivre (false) un signalement. */
  suivre(id: number, oui: boolean) {
    const url = `/api/signalements/${id}/suivi/`;
    return (oui ? this.http.post<{ suivi: EtatSuivi }>(url, {}) : this.http.delete<{ suivi: EtatSuivi }>(url))
      .pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }
  mesSuivis(page = 1) { return this.get<Page<ResumeSignalement>>('compte/suivis/', parametres({ page })); }
  recherche(q: string) { return this.get<ResultatRecherche>('recherche/', parametres({ q })); }
  citoyen(username: string) { return this.get<ProfilCitoyen>(`citoyens/${encodeURIComponent(username)}/`); }
  alertes() { return this.get<AlertesQuartier>('compte/alertes/'); }
  ajouterAlerte(quartier: number) { return this.post<AlertesQuartier>('compte/alertes/', { quartier }); }
  retirerAlerte(quartier: number) {
    return this.http.delete<AlertesQuartier>(`/api/compte/alertes/${quartier}/`).pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }

  // --- Compte ---
  connexion(username: string, password: string) {
    return this.post<{ utilisateur: UtilisateurSession }>('compte/connexion/', { username, password });
  }
  deconnexion() { return this.post<{ utilisateur: null }>('compte/deconnexion/'); }
  inscription(formulaire: FormData) { return this.post<{ email: string }>('compte/inscription/', formulaire); }
  activation(uid: string, jeton: string) { return this.post<{ active: boolean }>('compte/activation/', { uid, jeton }); }
  renvoyerActivation(email: string) { return this.post<{ envoye: boolean }>('compte/activation/renvoyer/', { email }); }
  modifierProfil(formulaire: FormData) {
    return this.post<{ utilisateur: UtilisateurSession; email_a_confirmer: string }>('compte/profil/', formulaire);
  }
  confirmerEmail(jeton: string) { return this.post<{ confirme: boolean }>('compte/email/confirmer/', { jeton }); }
  changerMotDePasse(corps: { old_password: string; new_password1: string; new_password2: string }) {
    return this.post<{ utilisateur: UtilisateurSession }>('compte/mot-de-passe/', corps);
  }
  motDePasseOublie(email: string) { return this.post<{ envoye: boolean }>('compte/mot-de-passe/oublie/', { email }); }
  reinitialiser(corps: { uid: string; jeton: string; new_password1: string; new_password2: string }) {
    return this.post<{ reinitialise: boolean }>('compte/mot-de-passe/reinitialiser/', corps);
  }

  // --- Notifications du site (la cloche) ---
  notifications(page = 1, nonLues = false) {
    return this.get<PageNotifications>('notifications/', parametres({ page, non_lues: nonLues }));
  }
  /** Une notification devient lue quand on l'ouvre (pas de « tout marquer comme lu »). */
  notificationOuverte(id: number) { return this.post<{ non_lues: number }>(`notifications/${id}/ouverte/`, {}); }
  /** Total, niveau et historique de mes points (citoyen). */
  /** « Est-ce vraiment réparé ? » : reponse (oui / non), photo, commentaire, note (auteur) */
  verifierReparation(id: number, corps: FormData) {
    return this.post<{ verification: VerificationPublique }>(`signalements/${id}/verification/`, corps);
  }
  mesPoints(page = 1) { return this.get<MesPoints>('compte/points/', parametres({ page })); }

  // --- Portefeuille (rémunération simulée, lot 4) ---
  portefeuille() { return this.get<Portefeuille>('portefeuille/'); }
  /** SMS simulé : la réponse contient le code, affiché à l'écran en local. */
  envoyerCodeTelephone(telephone: string) { return this.post<CodeTelephone>('portefeuille/telephone/code/', { telephone }); }
  verifierTelephone(code: string) { return this.post<Portefeuille>('portefeuille/telephone/verifier/', { code }); }
  demanderPaiement(points: number, moyen: MoyenPaiement, quartier: number | null) {
    return this.post<Portefeuille>('portefeuille/demandes/', { points, moyen, quartier });
  }
  annulerDemande(id: number) { return this.post<Portefeuille>(`portefeuille/demandes/${id}/annulation/`); }
  urlReleve(mois: string) { return `/api/portefeuille/releve/?mois=${encodeURIComponent(mois)}`; }

  // --- Missions et signaleurs certifiés (lot 5) ---
  missions(etat: 'ouvertes' | 'terminees' = 'ouvertes') { return this.get<ListeMissions>('missions/', parametres({ etat })); }
  mission(code: string) { return this.get<FicheMission>(`missions/${encodeURIComponent(code)}/`); }
  participer(code: string, participer: boolean) {
    return this.post<FicheMission>(`missions/${encodeURIComponent(code)}/participation/`, { participer });
  }
  /** Missions où j'ai une place (formulaire « Signaler ») */
  mesMissions() { return this.get<{ missions: MissionDuCitoyen[] }>('missions/miennes/'); }
  certification() { return this.get<Certification>('certification/'); }
  demanderCertification(charte: boolean, motivation: string) {
    return this.post<Certification>('certification/', { charte, motivation });
  }
  urlAttestation() { return '/api/certification/attestation/'; }
  missionsGestion() { return this.get<ListeMissionsGestion>('gestion/missions/'); }
  creerMission(mission: NouvelleMission) { return this.post<{ id: number; code: string; message: string }>('gestion/missions/', mission); }
  tableauMission(id: number) { return this.get<TableauMission>(`gestion/missions/${id}/`); }
  cloturerMission(id: number, bilan: string) { return this.post<TableauMission>(`gestion/missions/${id}/cloture/`, { bilan }); }
  deciderContribution(id: number, decision: 'valider' | 'refuser', motif = '') {
    return this.post<{ id: number; etat: string; message: string }>(`gestion/contributions/${id}/`, { decision, motif });
  }
  certifications(etat: FiltreCertifications = 'demandee') {
    return this.get<ListeCertifications>('gestion/certifications/', parametres({ etat }));
  }
  /** La liste renvoyée reste celle de l'onglet affiché. */
  deciderCertification(id: number, decision: 'certifier' | 'refuser' | 'retirer', motif: string, etat: FiltreCertifications) {
    return this.post<ListeCertifications>(`gestion/certifications/${id}/?${parametres({ etat })}`, { decision, motif });
  }

  // --- Gestion ---
  tableauDeBord() { return this.get<TableauDeBord>('gestion/tableau-de-bord/'); }
  signalementsGestion(filtres: Filtres) { return this.get<PageGestion>('gestion/signalements/', parametres(filtres)); }
  /** Carte de travail : signalements du service (ou de tous) dans la zone affichée. */
  carteGestion(filtres: Record<string, unknown>, zone?: ZoneCarte, categories?: number[] | null) {
    return this.get<CarteGestion>(
      'gestion/carte/',
      parametres({ ...filtres, ...zone, categories: categories ? categories.join(',') || '0' : null }),
    );
  }
  signalementGestion(id: number) { return this.get<DetailGestion>(`gestion/signalements/${id}/`); }
  /** Nouveau statut ; « résolu » part avec les photos des travaux terminés. */
  changerStatut(id: number, statut: string, note: string, photos: File[] = []) {
    const corps = new FormData();
    corps.append('statut', statut);
    corps.append('note', note);
    for (const photo of photos) corps.append('photos', photo);
    return this.post<DetailGestion>(`gestion/signalements/${id}/statut/`, corps);
  }
  changerPriorite(id: number, priorite: string, urgence: boolean) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/priorite/`, { priorite, urgence });
  }
  retenirAvis(id: number, verification: number) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/avis/${verification}/`, {});
  }
  trancherContestation(id: number, decision: 'confirmer' | 'refuser', motif: string) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/contestation/`, { decision, motif });
  }
  marquerExemplaire(id: number, exemplaire: boolean) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/exemplaire/`, { exemplaire });
  }

  // --- Lot 4 bis : dégâts causés par un tiers ---
  /** Suivi « casseur-payeur » ; l'identification rapporte +10 à l'auteur */
  enregistrerSuivi(id: number, suivi: SuiviDegat) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/suivi/`, suivi);
  }
  /** La vidéo devient visible de tous (ou redevient privée) */
  publierVideo(id: number, publique: boolean) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/video/`, { publique });
  }
  repondreService(id: number, texte: string) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/reponses/`, { texte });
  }
  masquerReponse(reponse: number, masquee: boolean, motif: string) {
    return this.post<DetailGestion>(`gestion/reponses/${reponse}/masquage/`, { masquee, motif });
  }
  urlDossier(id: number) { return `/api/gestion/signalements/${id}/dossier/`; }

  // --- Lot 6 : prise en charge, « Je suis sur place », équipe ---
  /** membre : 'moi' (« Je m'en occupe »), null (libérer) ou un membre du service */
  priseEnCharge(id: number, membre: 'moi' | number | null) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/prise-en-charge/`, { membre });
  }
  surPlace(id: number, latitude: number, longitude: number) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/sur-place/`, { latitude, longitude });
  }
  // --- Lot 6 bis : proposition, notes, réponses types, actions groupées, export, tournée ---
  repondreProposition(id: number, decision: 'accepter' | 'refuser', motif = '') {
    return this.post<DetailGestion>(`gestion/signalements/${id}/proposition/`, { decision, motif });
  }
  ajouterNote(id: number, texte: string) {
    return this.post<{ notes: NoteInterne[] }>(`gestion/signalements/${id}/notes/`, { texte });
  }
  modifierNote(note: number, texte: string) { return this.post<{ notes: NoteInterne[] }>(`gestion/notes/${note}/`, { texte }); }
  supprimerNote(note: number) {
    return this.http.delete<{ notes: NoteInterne[] }>(`/api/gestion/notes/${note}/`)
      .pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }
  reponsesTypes(service?: number | null) {
    return this.get<ListeReponsesTypes>('gestion/reponses-types/', parametres({ service }));
  }
  enregistrerReponseType(corps: { usage: string; titre: string; texte: string; service?: number }, id?: number) {
    return this.post<{ reponse: ReponseType }>(id ? `gestion/reponses-types/${id}/` : 'gestion/reponses-types/', corps);
  }
  supprimerReponseType(id: number) {
    return this.http.delete<{ supprime: boolean }>(`/api/gestion/reponses-types/${id}/`)
      .pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }
  actionGroupee(action: ActionGroupee, ids: number[], extra: { membre?: number; motif?: string } = {}) {
    return this.post<ResultatGroupe>('gestion/signalements/groupe/', { action, ids, ...extra });
  }
  /** Export CSV : les dossiers choisis, sinon la file avec ses filtres */
  urlExport(filtres: Filtres, ids: number[] = []) {
    const p = ids.length ? parametres({ ids: ids.join(',') }) : parametres({ ...filtres, page: null });
    return `/api/gestion/signalements/export/?${p.toString()}`;
  }
  tournee(ids: number[]) { return this.get<Tournee>('gestion/tournee/', parametres({ ids: ids.join(',') })); }
  urlTourneePdf(ids: number[]) { return `/api/gestion/tournee/pdf/?ids=${ids.join(',')}`; }

  equipe(service?: number | null) { return this.get<Equipe>('gestion/equipe/', parametres({ service })); }
  /** Champs : first_name, last_name, telephone, email, quartier, photo_profil (et service pour l'administrateur général) */
  creerAgent(corps: FormData) { return this.post<AccesProvisoire>('gestion/equipe/', corps); }
  modifierAgent(id: number, corps: FormData) { return this.post<MembreEquipe>(`gestion/equipe/${id}/`, corps); }
  activerAgent(id: number, actif: boolean) {
    return this.post<{ membre: MembreEquipe; dossiers_liberes: number }>(`gestion/equipe/${id}/activation/`, { actif });
  }
  nouveauMotDePasse(id: number) { return this.post<AccesProvisoire>(`gestion/equipe/${id}/mot-de-passe/`, {}); }
  transferer(id: number, sous_categorie: number, motif: string) {
    return this.post<DetailGestion | { transfere: true }>(`gestion/signalements/${id}/transfert/`, { sous_categorie, motif });
  }
  marquerDoublon(id: number, original: number) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/doublon/`, { original });
  }
  moderer(id: number, action: 'rejet' | 'suppression', motif: string) {
    return this.post<DetailGestion | { supprime: true }>(`gestion/signalements/${id}/moderation/`, { action, motif });
  }
  masquerCommentaire(id: number, masque: boolean, motif = '') {
    return this.post<Commentaire>(`gestion/commentaires/${id}/masquer/`, { masque, motif });
  }
  delais() { return this.get<Delais>('gestion/delais/'); }
  changerDelai(id: number, corps: { delai_jours: number; priorite_defaut: string; sensible?: boolean }) {
    return this.post<SousCategorie>(`gestion/delais/${id}/`, corps);
  }
  /** Lot 9 : sur une période (jours de création compris) */
  statistiques(periode: { date_debut?: string | null; date_fin?: string | null } = {}) {
    return this.get<Statistiques>('gestion/statistiques/', parametres(periode));
  }
  rapports() { return this.get<{ resultats: Rapport[] }>('gestion/rapports/'); }
  genererRapport(type_rapport: string) { return this.post<Rapport>('gestion/rapports/', { type_rapport }); }
  urlRapport(id: number) { return `/api/gestion/rapports/${id}/pdf/`; }
  utilisateurs(filtres: Record<string, unknown>) { return this.get<PageUtilisateurs>('gestion/utilisateurs/', parametres(filtres)); }
  utilisateur(id: number) { return this.get<UtilisateurGestion>(`gestion/utilisateurs/${id}/`); }
  creerCompte(corps: Record<string, unknown>) { return this.post<UtilisateurGestion>('gestion/utilisateurs/', corps); }
  modifierUtilisateur(id: number, formulaire: FormData) { return this.post<UtilisateurGestion>(`gestion/utilisateurs/${id}/`, formulaire); }
  paiements(etat: FiltreDemandes = 'en_attente', page = 1) {
    return this.get<ListePaiements>('gestion/paiements/', parametres({ etat, page }));
  }
  /** Les filtres de la liste restent ceux de la page affichée. */
  deciderPaiement(id: number, decision: 'valider' | 'refuser', motif: string, etat: FiltreDemandes, page: number) {
    return this.post<ListePaiements>(`gestion/paiements/${id}/?${parametres({ etat, page })}`, { decision, motif });
  }
  reglerPaiements(reglages: Record<string, number>, etat: FiltreDemandes, page: number) {
    return this.post<ListePaiements>(`gestion/paiements/reglages/?${parametres({ etat, page })}`, reglages);
  }
  activerCompte(id: number, actif: boolean) {
    return this.post<UtilisateurGestion>(`gestion/utilisateurs/${id}/activation/`, { actif });
  }

  // --- Lot 8 : administration ---
  bareme() { return this.get<Bareme>('gestion/points/bareme/'); }
  changerBareme(corps: Record<string, number | string>) { return this.post<Bareme>('gestion/points/bareme/', corps); }
  services() { return this.get<ListeServices>('gestion/services/'); }
  creerService(corps: Record<string, unknown>) { return this.post<ListeServices>('gestion/services/', corps); }
  modifierService(id: number, corps: Record<string, unknown>) { return this.post<ListeServices>(`gestion/services/${id}/`, corps); }
  supprimerService(id: number) { return this.post<ListeServices>(`gestion/services/${id}/suppression/`, {}); }
  ajouterType(service: number, corps: Record<string, unknown>) {
    return this.post<ListeServices>(`gestion/services/${service}/types/`, corps);
  }
  modifierType(id: number, corps: Record<string, unknown>) { return this.post<ListeServices>(`gestion/types/${id}/`, corps); }
  travaux(service?: number) { return this.get<{ annonces: AnnonceTravaux[] }>('travaux/', parametres({ service })); }
  travauxAuPoint(lat: number, lng: number, sous_categorie?: number | null) {
    return this.get<{ annonces: AnnonceTravaux[] }>('travaux/au-point/', parametres({ lat, lng, sous_categorie }));
  }
  travauxGestion() { return this.get<ListeTravauxGestion>('gestion/travaux/'); }
  publierAnnonce(corps: Record<string, unknown>) {
    return this.post<{ annonce: AnnonceTravaux; message: string }>('gestion/travaux/', corps);
  }
  modifierAnnonce(id: number, corps: Record<string, unknown>) {
    return this.post<{ annonce: AnnonceTravaux; message: string }>(`gestion/travaux/${id}/`, corps);
  }
  annulerAnnonce(id: number, motif: string) {
    return this.post<{ annonce: AnnonceTravaux; message: string }>(`gestion/travaux/${id}/annulation/`, { motif });
  }
  journal(filtres: Record<string, unknown>) { return this.get<Journal>('gestion/journal/', parametres(filtres)); }
  urlExportJournal(filtres: Record<string, unknown>) { return `/api/gestion/journal/export/?${parametres(filtres)}`; }
  resumeDuJour(filtres: Record<string, unknown>) { return this.get<ResumeJour>('gestion/journal/resume/', parametres(filtres)); }
  palmares(periode = '', region: number | null = null) {
    return this.get<Palmares>('transparence/quartiers/', parametres({ periode, region }));
  }
  chaleur(filtres: Record<string, unknown>) { return this.get<Chaleur>('carte/chaleur/', parametres(filtres)); }
  chaleurGestion(filtres: Record<string, unknown>) { return this.get<Chaleur>('gestion/carte/chaleur/', parametres(filtres)); }
}
