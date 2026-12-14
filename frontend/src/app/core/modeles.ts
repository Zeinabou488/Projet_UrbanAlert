// ==========================================
// TYPES DES DONNÉES ÉCHANGÉES AVEC L'API DJANGO
// (miroir de UrbanAlert/api/serialiseurs.py)
// ==========================================

export type CodeStatut = 'en_attente' | 'en_cours' | 'resolu' | 'rejete';
export type CodePriorite = 'faible' | 'moyen' | 'eleve';
export type NomRole = 'Citoyen' | 'Modérateur' | 'Administrateur';

export interface Statut {
  code: CodeStatut;
  libelle: string;
}

export interface Priorite {
  code: CodePriorite;
  libelle: string;
}

export interface Categorie {
  id: number;
  nom: string;
  couleur: string;
  icone: string;
}

export interface Lieu {
  id: number;
  nom: string;
}

export interface Position {
  lat: number;
  lng: number;
}

export interface AuteurPublic {
  username: string;
  initiales: string;
  photo: string | null;
}

export interface Utilisateur {
  id: number;
  username: string;
  email: string;
  telephone: string;
  photo: string | null;
  initiales: string;
  role: NomRole;
  est_moderateur: boolean;
  est_administrateur: boolean;
  est_superutilisateur: boolean;
  date_creation: string;
}

export interface UtilisateurGestion extends Utilisateur {
  role_id: number | null;
  est_actif: boolean;
  email_verifie: boolean;
  derniere_connexion: string | null;
  nb_signalements: number | null;
}

// --- Référentiel ---

export interface Referentiel {
  communes: (Lieu & { quartiers: Lieu[] })[];
  categories: (Categorie & { description: string; sous_categories: Lieu[] })[];
  statuts: Statut[];
  priorites: Priorite[];
  transitions: Record<CodeStatut, CodeStatut[]>;
  roles: Lieu[];
  zone: { sud_ouest: [number, number]; nord_est: [number, number] };
  photos_max: number;
}

// --- Signalements ---

export interface ResumeSignalement {
  id: number;
  titre: string;
  extrait: string;
  statut: Statut;
  priorite: Priorite;
  urgence: boolean;
  categorie: Categorie;
  sous_categorie: Lieu;
  commune: Lieu;
  quartier: Lieu;
  adresse: string;
  position: Position | null;
  nb_votes: number;
  nb_commentaires: number;
  photo: string | null;
  anonyme: boolean;
  auteur: AuteurPublic | null;
  date_creation: string;
  date_modification: string;
}

export interface EtapeHistorique {
  id: number;
  date: string;
  ancien: Statut | null;
  nouveau: Statut;
  note: string;
  par: string | null;
}

export interface Commentaire {
  id: number;
  auteur: AuteurPublic;
  contenu: string;
  date: string;
  est_a_moi: boolean;
  masque?: boolean;
}

export interface DetailSignalement extends ResumeSignalement {
  description: string;
  est_clos: boolean;
  date_resolution: string | null;
  delai_resolution_jours: number | null;
  photos: { id: number; url: string }[];
  historique: EtapeHistorique[];
  commentaires: Commentaire[];
}

export interface DetailPublic extends DetailSignalement {
  est_auteur: boolean;
  a_vote: boolean;
  peut_voter: boolean;
  peut_gerer: boolean;
}

export interface ActionsPossibles {
  statuts_proposes: Statut[];
  note_obligatoire: boolean;
  rejet_possible: boolean;
}

export interface EntreeJournal {
  id: number;
  type: string;
  libelle: string;
  signalement_id: number | null;
  signalement_numero: number | null;
  signalement_titre: string;
  motif: string;
  par: string | null;
  date: string;
}

export interface DetailGestion extends DetailSignalement {
  contact: { username: string; email: string; telephone: string } | null;
  actions: ActionsPossibles;
  journal: EntreeJournal[];
}

export interface PointCarte {
  id: number;
  titre: string;
  statut: CodeStatut;
  urgence: boolean;
  categorie_id: number;
  couleur: string;
  commune: string;
  quartier: string;
  nb_votes: number;
  date_creation: string;
  lat: number;
  lng: number;
}

export interface Pagination {
  page: number;
  pages: number;
  total: number;
  par_page: number;
}

export interface Page<T> {
  resultats: T[];
  pagination: Pagination;
}

export interface Filtres {
  commune?: string | number | null;
  categorie?: string | number | null;
  statut?: string | null;
  priorite?: string | null;
  urgence?: boolean | null;
  date_debut?: string | null;
  date_fin?: string | null;
  recherche?: string | null;
  tri?: string | null;
  page?: number | null;
}

// --- Écrans ---

export interface Accueil {
  chiffres: {
    total: number;
    resolus: number;
    en_cours: number;
    urgences: number;
    quartiers: number;
    taux_resolution: number;
    ce_mois: number;
  };
  a_la_une: ResumeSignalement[];
  derniers_resolus: ResumeSignalement[];
  par_categorie: (Categorie & { nb: number })[];
}

export interface CompteursStatuts {
  total: number;
  en_attente: number;
  en_cours: number;
  resolus: number;
  rejetes: number;
}

export interface MesSignalements {
  compteurs: CompteursStatuts & { votes_recus: number };
  resultats: ResumeSignalement[];
}

export interface TableauDeBord {
  compteurs: CompteursStatuts & {
    aujourd_hui: number;
    urgences: number;
    taux_resolution: number;
    utilisateurs_actifs: number;
    a_traiter: number;
  };
  quatorze_jours: { date: string; nb: number }[];
  urgences: ResumeSignalement[];
  derniers: ResumeSignalement[];
  par_commune: (Lieu & { nb: number })[];
  journal: EntreeJournal[];
}

export interface SignalementGestion extends ResumeSignalement {
  actions: ActionsPossibles;
}

export interface PageGestion extends Page<SignalementGestion> {
  compteurs: CompteursStatuts;
}

export interface Statistiques {
  compteurs: CompteursStatuts & {
    taux_resolution: number;
    delai_moyen_jours: number | null;
    urgences: number;
  };
  par_categorie: (Categorie & { nb: number })[];
  par_commune: (Lieu & { nb: number; resolus: number; taux_resolution: number })[];
  par_priorite: (Priorite & { nb: number })[];
  mensuel: { mois: string; libelle: string; nb: number; resolus: number }[];
  plus_confirmes: ResumeSignalement[];
}

export interface Rapport {
  id: number;
  type: 'hebdomadaire' | 'mensuel';
  libelle: string;
  periode_debut: string;
  periode_fin: string;
  genere_par: string | null;
  date_generation: string;
  disponible: boolean;
}

export interface PageUtilisateurs extends Page<UtilisateurGestion> {
  compteurs: { total: number; actifs: number; non_confirmes: number };
}

// --- Erreurs ---

export interface ErreurApi {
  erreur: string;
  code?: string;
  champs?: Record<string, string[]>;
  statut: number;
}
