// ==========================================
// ACCÈS À L'API DJANGO (/api/...)
// Les jetons CSRF sont ajoutés automatiquement par HttpClient
// (voir withXsrfConfiguration dans app.config.ts).
// ==========================================

import { HttpClient, HttpErrorResponse, HttpEvent, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, throwError } from 'rxjs';

import {
  Accueil,
  Commentaire,
  DetailGestion,
  DetailPublic,
  ErreurApi,
  Filtres,
  MesSignalements,
  Page,
  PageGestion,
  PageUtilisateurs,
  PointCarte,
  Rapport,
  Referentiel,
  ResumeSignalement,
  Statistiques,
  TableauDeBord,
  Utilisateur,
  UtilisateurGestion,
} from './modeles';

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
  session() { return this.get<{ utilisateur: Utilisateur | null }>('session/'); }
  referentiel() { return this.get<Referentiel>('referentiel/'); }
  accueil() { return this.get<Accueil>('accueil/'); }

  // --- Signalements ---
  signalements(filtres: Filtres) { return this.get<Page<ResumeSignalement>>('signalements/', parametres(filtres)); }
  carte(filtres: Filtres = {}) { return this.get<{ points: PointCarte[] }>('signalements/carte/', parametres(filtres)); }
  signalement(id: number) { return this.get<DetailPublic>(`signalements/${id}/`); }

  /** Envoi avec suivi de progression (photos sur réseau mobile). */
  soumettre(formulaire: FormData): Observable<HttpEvent<{ id: number }>> {
    return this.http
      .post<{ id: number }>('/api/signalements/', formulaire, { reportProgress: true, observe: 'events' })
      .pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }

  voter(id: number) { return this.post<{ a_vote: boolean; nb_votes: number }>(`signalements/${id}/vote/`); }
  commenter(id: number, contenu: string) { return this.post<Commentaire>(`signalements/${id}/commentaires/`, { contenu }); }
  supprimerCommentaire(id: number) {
    return this.http.delete(`/api/commentaires/${id}/`).pipe(catchError((e) => throwError(() => versErreurApi(e))));
  }
  mesSignalements() { return this.get<MesSignalements>('mes-signalements/'); }

  // --- Compte ---
  connexion(username: string, password: string) {
    return this.post<{ utilisateur: Utilisateur }>('compte/connexion/', { username, password });
  }
  deconnexion() { return this.post<{ utilisateur: null }>('compte/deconnexion/'); }
  inscription(formulaire: FormData) { return this.post<{ email: string }>('compte/inscription/', formulaire); }
  activation(uid: string, jeton: string) { return this.post<{ active: boolean }>('compte/activation/', { uid, jeton }); }
  renvoyerActivation(email: string) { return this.post<{ envoye: boolean }>('compte/activation/renvoyer/', { email }); }
  modifierProfil(formulaire: FormData) { return this.post<{ utilisateur: Utilisateur }>('compte/profil/', formulaire); }
  changerMotDePasse(corps: { old_password: string; new_password1: string; new_password2: string }) {
    return this.post<{ utilisateur: Utilisateur }>('compte/mot-de-passe/', corps);
  }
  motDePasseOublie(email: string) { return this.post<{ envoye: boolean }>('compte/mot-de-passe/oublie/', { email }); }
  reinitialiser(corps: { uid: string; jeton: string; new_password1: string; new_password2: string }) {
    return this.post<{ reinitialise: boolean }>('compte/mot-de-passe/reinitialiser/', corps);
  }

  // --- Gestion ---
  tableauDeBord() { return this.get<TableauDeBord>('gestion/tableau-de-bord/'); }
  signalementsGestion(filtres: Filtres) { return this.get<PageGestion>('gestion/signalements/', parametres(filtres)); }
  signalementGestion(id: number) { return this.get<DetailGestion>(`gestion/signalements/${id}/`); }
  changerStatut(id: number, statut: string, note: string) {
    return this.post<DetailGestion>(`gestion/signalements/${id}/statut/`, { statut, note });
  }
  moderer(id: number, action: 'rejet' | 'suppression', motif: string) {
    return this.post<DetailGestion | { supprime: true }>(`gestion/signalements/${id}/moderation/`, { action, motif });
  }
  masquerCommentaire(id: number, masque: boolean) {
    return this.post<Commentaire>(`gestion/commentaires/${id}/masquer/`, { masque });
  }
  statistiques() { return this.get<Statistiques>('gestion/statistiques/'); }
  rapports() { return this.get<{ resultats: Rapport[] }>('gestion/rapports/'); }
  genererRapport(type_rapport: string) { return this.post<Rapport>('gestion/rapports/', { type_rapport }); }
  urlRapport(id: number) { return `/api/gestion/rapports/${id}/pdf/`; }
  utilisateurs(filtres: Record<string, unknown>) { return this.get<PageUtilisateurs>('gestion/utilisateurs/', parametres(filtres)); }
  utilisateur(id: number) { return this.get<UtilisateurGestion>(`gestion/utilisateurs/${id}/`); }
  modifierUtilisateur(id: number, formulaire: FormData) { return this.post<UtilisateurGestion>(`gestion/utilisateurs/${id}/`, formulaire); }
  activerCompte(id: number, actif: boolean) {
    return this.post<UtilisateurGestion>(`gestion/utilisateurs/${id}/activation/`, { actif });
  }
}
