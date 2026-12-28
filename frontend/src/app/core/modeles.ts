// ==========================================
// TYPES DES DONNÉES ÉCHANGÉES AVEC L'API DJANGO
// (miroir de UrbanAlert/api/serialiseurs.py)
// ==========================================

export type CodeStatut = 'en_attente' | 'en_cours' | 'resolu' | 'rejete';
export type CodePriorite = 'faible' | 'moyen' | 'eleve';
export type NomRole = 'Citoyen' | 'Agent de service' | 'Administrateur de service' | 'Administrateur';

export interface Statut {
  code: CodeStatut;
  libelle: string;
}

export interface Priorite {
  code: CodePriorite;
  libelle: string;
}

/** Catégorie = un service de la ville (Routes et voirie, Eau potable...). */
export interface Categorie {
  id: number;
  nom: string;
  couleur: string;
  icone: string;
  /** Nom du service qui traite cette catégorie */
  service: string;
}

export interface SousCategorie {
  id: number;
  nom: string;
  description: string;
  /** Délai cible de traitement, en jours */
  delai_jours: number;
  priorite_defaut: CodePriorite;
  /** Jamais publiée (cas de maladie, racket...) */
  sensible: boolean;
  /** Conduite dangereuse (lot 4 bis) : véhicule obligatoire, rien à réparer */
  sans_reparation: boolean;
  /** Lot 8 : faux si l'administration l'a retiré du formulaire */
  active?: boolean;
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
  /** Niveau du citoyen (null s'il n'a pas encore de points, ou anonyme) */
  niveau?: NiveauPublic | null;
  /** Lot 7 : le nom mène à son profil public */
  profil?: boolean;
}

// --- Points et niveaux (citoyens) ---

export type CodeNiveau = 'habitant' | 'vigilant' | 'sentinelle' | 'gardien' | 'pilier';

export interface NiveauPublic {
  code: CodeNiveau;
  nom: string;
  /** Gardien du quartier et au-delà : « signaleur vérifié » */
  verifie?: boolean;
  /** Signaleur certifié (lot 5) : certification validée et fiabilité d'au moins 95 % */
  certifie?: boolean;
}

export interface Niveau extends NiveauPublic {
  /** 1 (Habitant) à 5 (Pilier de la ville) */
  rang: number;
  /** Progression vers le niveau suivant (problèmes résolus), de 0 à 100 */
  progression: number;
  /** seuil et manque : problèmes résolus ; fiabilite : % exigé (null : aucune) */
  suivant: { nom: string; seuil: number; manque: number; fiabilite: number | null } | null;
}

/** Barème : jamais de points retirés (rejet, doublon, retrait ne coûtent rien) */
export interface Bareme {
  faible: number;
  moyen: number;
  eleve: number;
  urgence: number;
  exemplaire: number;
  /** Points de chacun des premiers qui ont confirmé le problème */
  confirmation: number;
  /** Nombre de confirmations récompensées */
  confirmations: number;
  serie: number;
  semaines_serie: number;
  /** Multiplicateur quand le quartier est peu couvert (1,5) */
  quartier_peu_couvert: number;
  /** Réparation vérifiée photo à l'appui, une fois confirmée */
  verification: number;
  /** Faux « résolu » démasqué (contestation confirmée) */
  faux_resolu: number;
  /** Signalement décisif : le responsable du dégât a été identifié (lot 4 bis) */
  decisif: number;
  /** Signaleur certifié : × 1,5 sur la résolution, sans cumul avec un quartier peu couvert (lot 5) */
  certifie: number;
  /** Bonus d'un signalement de mission validé, fixé par le service */
  mission_min: number;
  mission_max: number;
}

export interface RegleNiveau {
  code: CodeNiveau;
  nom: string;
  /** Problèmes résolus exigés */
  resolus: number;
  /** Fiabilité exigée en % (null : aucune) */
  fiabilite: number | null;
  bonus: number;
  avantages: { texte: string; a_venir: boolean }[];
}

export interface Regles {
  bareme: Bareme;
  niveaux: RegleNiveau[];
  /** Signalements jugés à partir desquels la fiabilité est affichée */
  fiabilite_minimum: number;
}

export type MotifPoints =
  | 'resolution' | 'confirmation' | 'exemplaire' | 'serie' | 'niveau' | 'retrait' | 'restauration' | 'correction'
  | 'verification' | 'faux_resolu' | 'decisif';

export interface MouvementPoints {
  id: number;
  date: string;
  points: number;
  motif: MotifPoints;
  nature: 'resolution' | 'confirmation' | 'exemplaire' | 'serie' | 'niveau' | 'verification' | 'faux_resolu' | 'decisif';
  libelle: string;
  /** Numéro du signalement (null s'il a été retiré du site, ou pour un bonus) */
  signalement: number | null;
}

export interface Badge {
  code: string;
  nom: string;
  description: string;
  obtenu: boolean;
  date: string | null;
  valeur: number;
  seuil: number;
}

export interface MesPoints extends Regles {
  gagne_des_points: boolean;
  points: number;
  niveau: Niveau;
  resolus: number;
  /** pourcentage null : moins de fiabilite_minimum signalements jugés */
  fiabilite: { pourcentage: number | null; resolus: number; juges: number };
  /** Semaines de suite avec un problème résolu */
  serie: { en_cours: number; record: number };
  badges: Badge[];
  historique: MouvementPoints[];
  pagination: Pagination;
  /** Lot 7 : points gagnés = disponibles + en attente + demandés + déjà payés */
  portefeuille: (Soldes & { valeur_point: number }) | null;
}

export interface LigneClassement {
  rang: number;
  utilisateur: AuteurPublic;
  points: number;
  resolus: number;
  niveau: Niveau;
  est_moi: boolean;
}

export type PeriodeClassement = 'tout' | 'mois';

export interface FiltresClassement {
  region: number | null;
  commune: number | null;
  quartier: number | null;
  service: number | null;
}

export interface Classement extends Regles {
  classement: LigneClassement[];
  /** Citoyens classés (au-delà des 20 affichés) */
  participants: number;
  moi: { points: number; niveau: Niveau; rang: number | null } | null;
  periode: PeriodeClassement;
  filtres: FiltresClassement;
}

export interface Utilisateur {
  id: number;
  username: string;
  email: string;
  telephone: string;
  /** Numéro confirmé par un code (lot 4) : c'est lui qui reçoit les paiements */
  telephone_verifie: boolean;
  photo: string | null;
  initiales: string;
  role: NomRole;
  est_agent: boolean;
  est_administrateur: boolean;
  est_superutilisateur: boolean;
  /** Service de l'agent (null pour un citoyen ou l'administrateur général) */
  service: Categorie | null;
  date_creation: string;
}

/** Le compte connecté, tel qu'il se voit lui-même. */
export interface UtilisateurSession extends Utilisateur {
  /** Membre d'un service ou administrateur : accès à l'espace de gestion */
  est_gestionnaire: boolean;
  /** Lot 6 : administrateur d'un service */
  est_admin_service: boolean;
  /** Lot 6 : agent ou administrateur d'un service */
  est_membre_service: boolean;
  /** Lot 6 : administrateur d'un service ou administrateur général */
  est_responsable: boolean;
  prenom: string;
  nom: string;
  /** Lot 6 : mot de passe donné par un administrateur, à changer avant tout */
  mot_de_passe_provisoire: boolean;
  /** Nouvelle adresse en attente de confirmation par lien */
  nouvel_email: string;
  recevoir_emails: boolean;
  /** Lot 7 : profil public visible de tous (niveau, badges, signalements non anonymes) */
  profil_public: boolean;
  notifications_non_lues: number;
  /** Citoyen : gagne des points (pas les agents ni l'administration) */
  gagne_des_points: boolean;
  points: number;
  niveau: Niveau;
  /** Lot 5 : état de la certification du citoyen (null : compte d'un service) */
  certification: StatutCertification | null;
}

export interface UtilisateurGestion extends Utilisateur {
  role_id: number | null;
  est_admin_service: boolean;
  prenom: string;
  nom: string;
  quartier: Lieu | null;
  mot_de_passe_provisoire: boolean;
  est_actif: boolean;
  email_verifie: boolean;
  derniere_connexion: string | null;
  nb_signalements: number | null;
}

// --- Référentiel ---

/** Lot 11 : une des 8 régions, à la position de son chef-lieu */
export interface Region extends Lieu {
  lat: number;
  lng: number;
}

/** Région avec ses signalements publics (carte de l'accueil) */
export interface RegionChiffres extends Region {
  nb: number;
  ouverts: number;
}

export interface CommuneReferentiel extends Lieu {
  /** Numéro de sa région */
  region: number;
  lat: number;
  lng: number;
  quartiers: Lieu[];
}

export interface Referentiel {
  regions: Region[];
  /** Rangées par région, Conakry d'abord */
  communes: CommuneReferentiel[];
  categories: (Categorie & { description: string; sous_categories: SousCategorie[] })[];
  statuts: Statut[];
  priorites: Priorite[];
  transitions: Record<CodeStatut, CodeStatut[]>;
  roles: Lieu[];
  zone: { sud_ouest: [number, number]; nord_est: [number, number] };
  photos_max: number;
  description_max: number;
  /** « Je sais ce qui a causé ce dégât » (lot 4 bis) */
  vehicules: CodeNom<CodeVehicule>[];
  video: { duree_max: number; taille_max_mo: number };
}

export interface CodeNom<T extends string = string> {
  code: T;
  nom: string;
}

// --- Dégâts causés par un tiers (lot 4 bis) ---

export type CodeVehicule = 'camion' | 'voiture' | 'minibus' | 'moto' | 'engin' | 'autre';

export interface CauseDegat {
  vehicule: CodeVehicule;
  vehicule_libelle: string;
  responsable_identifie: boolean;
  vehicule_immobilise: boolean;
  reparation_payee: boolean;
  /** Plaque, date, récit : pour l'auteur et le service seulement */
  prive: { plaque: string; date_faits: string | null; recit: string } | null;
  /** Suivi « casseur-payeur » : pour le service seulement */
  suivi: {
    proces_verbal: string;
    montant_prejudice: number | null;
    note: string;
    date_identification: string | null;
    identifie_par: string | null;
    date_suivi: string | null;
    suivi_par: string | null;
  } | null;
}

export interface VideoSignalement {
  url: string;
  type: string;
  duree: number;
  taille: number;
  /** Validée par un agent : visible de tous */
  publique: boolean;
  date_validation: string | null;
}

export interface ReponseService {
  id: number;
  texte: string;
  date: string;
  service: string;
  /** Agent qui a répondu : pour le service seulement */
  auteur: string | null;
  masquee: boolean;
  motif_masquage: string;
}

export interface SuiviDegat {
  responsable_identifie: boolean;
  vehicule_immobilise: boolean;
  reparation_payee: boolean;
  proces_verbal: string;
  montant_prejudice: number | null;
  note: string;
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
  sous_categorie: Lieu & { sensible: boolean; sans_reparation: boolean };
  region: Lieu;
  commune: Lieu;
  quartier: Lieu;
  adresse: string;
  position: Position | null;
  nb_votes: number;
  nb_commentaires: number;
  photo: string | null;
  /** Résolu avec une photo des travaux terminés */
  resolu_avec_photo: boolean;
  anonyme: boolean;
  auteur: AuteurPublic | null;
  /** Date limite de traitement fixée à la réception */
  echeance: string | null;
  en_retard: boolean;
  date_creation: string;
  date_modification: string;
  date_resolution: string | null;
  /** Un habitant conteste la résolution, photo à l'appui (le service tranche) */
  conteste: boolean;
  /** Résolution confirmée par les habitants (7 jours sans contestation) */
  confirme: boolean;
  /** Lot 6 : dernière venue d'une équipe sur place (sans le nom de l'agent) */
  sur_place_le: string | null;
  /** Lot 7 : distance au point de « près de moi », en mètres */
  distance_m?: number;
}

// --- Vérification de la réparation par les habitants (lot 3) ---

export type EtatVerification = 'en_cours' | 'contestee' | 'confirmee';
export type EtatReponse = 'en_attente' | 'retenue' | 'ecartee';

export interface VerificationPublique {
  etat: EtatVerification;
  /** Fin des 7 jours de vérification */
  fin: string;
  confirmee_le: string | null;
  oui: number;
  non: number;
  ma_reponse: {
    reponse: 'oui' | 'non'; date: string; etat: EtatReponse; avec_photo: boolean; note: number | null;
    /** Lot 7 : « non » transmis comme simple avis */
    simple_avis: boolean;
    /** Motif du service quand il a tranché */
    motif_decision: string;
  } | null;
  peut_repondre: boolean;
  /** Lot 7 : ce que deviendrait un « non » (contestation, simple avis ou pause) */
  regle_non: RegleNon | null;
  /** Auteur ou parmi les premiers qui ont confirmé le problème */
  invite: boolean;
  est_auteur: boolean;
  /** Points d'un « oui » avec photo, une fois la réparation confirmée */
  points_photo: number;
}

export interface RegleNon {
  mode: 'contestation' | 'avis' | 'pause';
  /** Fin de la pause */
  jusqu_au: string | null;
  /** Distance maximale du téléphone au signalement */
  rayon_m: number;
  motifs: { code: string; libelle: string }[];
}

export interface ReponseVerification {
  id: number;
  utilisateur: AuteurPublic;
  est_auteur: boolean;
  reponse: 'oui' | 'non';
  photo: string | null;
  commentaire: string;
  note: number | null;
  etat: EtatReponse;
  date: string;
  /** Réponse à la dernière résolution (sinon : tour précédent) */
  tour_actuel: boolean;
  /** Lot 7 : « non » encadré */
  motif_non: string;
  distance_m: number | null;
  simple_avis: boolean;
  historique: { contestations: number; retenues: number; refusees: number } | null;
  decision: { par: string | null; date: string; motif: string } | null;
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
  /** Écrit par l'auteur du signalement */
  de_l_auteur: boolean;
  /** Lot 7 : compte d'un service ou de l'administration (« Service de l'eau · agent ») */
  equipe: string | null;
  contenu: string;
  date: string;
  est_a_moi: boolean;
  masque?: boolean;
}

export interface Photo {
  id: number;
  url: string;
  moment: 'avant' | 'apres';
  date: string;
}

export interface DetailSignalement extends ResumeSignalement {
  description: string;
  est_clos: boolean;
  delai_resolution_jours: number | null;
  delai_cible_jours: number;
  /** Photos envoyées avec le signalement */
  photos: Photo[];
  /** Photos des travaux terminés, ajoutées par le service */
  photos_apres: Photo[];
  doublon_de: { id: number; titre: string } | null;
  /** « Est-ce vraiment réparé ? » (null tant que le problème n'est pas résolu) */
  verification: VerificationPublique | null;
  historique: EtapeHistorique[];
  commentaires: Commentaire[];
  /** Lot 4 bis : cause déclarée, vidéo, réponses officielles du service */
  cause: CauseDegat | null;
  video: VideoSignalement | null;
  reponses_service: ReponseService[];
  /** Lot 5 : mission pour laquelle il a été envoyé (le public : seulement une fois validé) */
  mission: MissionDuSignalement | null;
}

export interface DetailPublic extends DetailSignalement {
  est_auteur: boolean;
  a_vote: boolean;
  peut_voter: boolean;
  peut_gerer: boolean;
  /** Lot 7 : bouton « Suivre » (habitants connectés), null sinon */
  suivi: EtatSuivi | null;
}

// --- Lot 7 : citoyens ---

export interface EtatSuivi {
  suit: boolean;
  /** Suivi d'office : l'auteur, ou un habitant qui a confirmé (« Moi aussi ») */
  automatique: 'auteur' | 'soutien' | null;
}

export interface ResultatRecherche {
  signalements: ResumeSignalement[];
  quartiers: { id: number; nom: string; commune: Lieu; ouverts: number }[];
}

export interface ProfilCitoyen extends AuteurPublic {
  niveau: Niveau;
  certifie: boolean;
  points: number;
  membre_depuis: string;
  /** Part des signalements jugés qui étaient fondés (null avant 5 jugés) */
  fiabilite: number | null;
  /** Signalements publics non anonymes */
  compteurs: { total: number; resolus: number; ouverts: number };
  badges: { code: string; nom: string; date: string }[];
  badges_total: number;
  signalements: ResumeSignalement[];
  est_moi: boolean;
}

export interface AlerteQuartier {
  quartier: Lieu;
  commune: Lieu;
  /** Signalements publics encore ouverts dans ce quartier */
  ouverts: number;
  depuis: string;
}

export interface AlertesQuartier {
  alertes: AlerteQuartier[];
  maximum: number;
}

export interface ActionsPossibles {
  statuts_proposes: Statut[];
  note_obligatoire: boolean;
  rejet_possible: boolean;
  /** Pas encore de photo « après » : à joindre pour passer à « résolu » */
  photo_apres_requise: boolean;
  /** Conduite dangereuse (lot 4 bis) : « résolu » exige une note, pas de photo */
  sans_reparation: boolean;
  modifiable: boolean;
  /** Lot 6 : rejeter, transférer, doublon, priorité… (administrateur du service) */
  administrer: boolean;
  /** Lot 7 : « en cours » et « résolu » reviennent à l'agent (l'administrateur confie) */
  clore_par_agent: boolean;
}

/** Lot 6 : un membre d'un service, tel que ses collègues le voient */
export interface MembreService {
  id: number;
  nom: string;
  username: string;
  initiales: string;
  photo: string | null;
  est_admin_service: boolean;
}

/** Lot 7 : agent à qui confier un dossier, avec sa charge actuelle */
export interface AgentCharge extends MembreService {
  dossiers_ouverts: number;
  en_retard: number;
  /** Dossiers proposés, en attente de sa réponse */
  proposes: number;
  moins_charge: boolean;
  /** Lot 11 : région de son secteur (null : secteur non renseigné) */
  region: string | null;
  /** Pour un dossier : l'agent travaille dans la même région */
  meme_region: boolean;
}

export interface PriseEnCharge extends MembreService {
  depuis: string | null;
}

/** Lot 6 bis : dossier proposé à un agent, qui n'a pas encore répondu */
export interface Proposition extends MembreService {
  par: string | null;
  le: string | null;
}

/** Lot 6 bis : dossier libre refusé par un agent, en attente de la décision de l'administrateur */
export interface RefusDossier extends MembreService {
  le: string | null;
  motif: string;
}

/** Lot 6 bis : petite remarque de l'équipe sur un dossier (jamais publique) */
export interface NoteInterne {
  id: number;
  auteur: MembreService | null;
  texte: string;
  date: string;
  modifiee_le: string | null;
  peut_modifier: boolean;
  peut_supprimer: boolean;
}

export type UsageReponse = 'en_cours' | 'resolu' | 'rejet' | 'reponse';

/** Lot 6 bis : texte tout prêt (note de traitement, motif de rejet, réponse du service) */
export interface ReponseType {
  id: number;
  usage: UsageReponse;
  titre: string;
  texte: string;
  fournie: boolean;
  ordre: number;
}

export interface ListeReponsesTypes {
  service: Categorie;
  peut_modifier: boolean;
  usages: { code: UsageReponse; libelle: string }[];
  reponses: ReponseType[];
}

export type ActionGroupee = 'prendre' | 'rendre' | 'proposer' | 'remettre' | 'accepter' | 'refuser';

export interface ResultatGroupe {
  reussis: number[];
  echecs: { id: number; erreur: string }[];
  message: string;
}

export interface ArretTournee extends SignalementGestion {
  rang: number;
  /** Mètres à vol d'oiseau depuis l'arrêt précédent */
  distance: number | null;
}

export interface Tournee {
  service: string;
  arrets: ArretTournee[];
  distance_totale: number;
  /** Dossiers demandés qui ne relèvent pas de ce compte */
  ignores: number;
  arrets_max: number;
}

/** Lot 6 : fiche d'un membre dans « Mon équipe » */
export interface MembreEquipe extends MembreService {
  prenom: string;
  nom_famille: string;
  role: NomRole;
  est_agent: boolean;
  telephone: string;
  email: string;
  quartier: (Lieu & { commune: string; region: string }) | null;
  est_actif: boolean;
  mot_de_passe_provisoire: boolean;
  derniere_connexion: string | null;
  date_creation: string;
  dossiers_ouverts?: number;
  en_retard?: number;
  resolus_30_jours?: number;
}

export interface Equipe {
  service: Categorie;
  membres: MembreEquipe[];
  peut_choisir_service: boolean;
}

/** Création d'un agent ou nouveau mot de passe : montré une seule fois */
export interface AccesProvisoire {
  membre: MembreEquipe;
  identifiant: string;
  mot_de_passe: string;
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
  /** Jugé exemplaire par le service : +5 points pour l'auteur à la résolution */
  est_exemplaire: boolean;
  /** Réponses des habitants, dernier tour d'abord */
  verifications: ReponseVerification[];
  /** Contestation en cours et ce compte peut la trancher (pas celui qui a résolu) */
  peut_trancher: boolean;
  /** Lot 7 : transformer un simple avis en contestation */
  peut_retenir_avis: boolean;
  /** Ce compte traite ce signalement (sinon : lecture seule) */
  peut_agir: boolean;
  contact: { username: string; email: string; telephone: string } | null;
  actions: ActionsPossibles | null;
  journal: EntreeJournal[];
  /** L'administrateur général masque une réponse du service */
  peut_masquer_reponses: boolean;
  /** Lot 6 : rejeter, transférer, priorité, réponse, suivi… (administrateur du service) */
  peut_administrer: boolean;
  prise_en_charge: PriseEnCharge | null;
  auteur_verifie: boolean;
  /** « Je m'en occupe » */
  peut_prendre: boolean;
  peut_liberer: boolean;
  /** « Je suis sur place » */
  peut_sur_place: boolean;
  /** Agents du service, à qui proposer le dossier (administrateur du service), le moins chargé d'abord */
  membres: AgentCharge[];
  /** Lot 6 bis : proposé à un agent / refusé, et ce que ce compte peut faire */
  proposition: Proposition | null;
  refus: RefusDossier | null;
  peut_proposer: boolean;
  peut_repondre: boolean;
  /** Notes de l'équipe (null : ce compte ne les voit pas) */
  notes: NoteInterne[] | null;
  reponses_types: ReponseType[];
  /** Message à afficher après une action (« Présence enregistrée… ») */
  message?: string;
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
  // --- Carte de gestion seulement ---
  priorite?: CodePriorite;
  en_retard?: boolean;
  echeance?: string | null;
  sous_categorie?: string;
  /** Ce compte peut traiter ce signalement (sinon lecture seule) */
  peut_agir?: boolean;
}

export interface GroupeCarte {
  lat: number;
  lng: number;
  nb: number;
}

export interface Carte {
  points: PointCarte[];
  /** Points proches regroupés (beaucoup de signalements dans la zone) */
  groupes: GroupeCarte[];
  total: number;
  /** Nombre de signalements par catégorie dans la zone */
  par_categorie: Record<string, number>;
}

/** États proposés sur la carte de gestion (par défaut : les ouverts). */
export type EtatCarte = 'ouverts' | 'en_attente' | 'en_cours' | 'retard' | 'urgences' | 'contestes' | 'resolu' | 'rejete' | 'tous';

export interface CarteGestion extends Carte {
  /** Nombre de signalements de chaque état dans la zone affichée */
  compteurs: Record<EtatCarte, number>;
}

export interface ZoneCarte {
  sud: number;
  ouest: number;
  nord: number;
  est: number;
  zoom: number;
}

export interface SignalementProche extends ResumeSignalement {
  distance_m: number;
  a_vote: boolean;
  est_auteur: boolean;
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
  /** Lot 11 : une des 8 régions */
  region?: string | number | null;
  commune?: string | number | null;
  /** Lot 7 : un quartier, et « près de moi » (position + rayon en mètres) */
  quartier?: string | number | null;
  lat?: string | number | null;
  lng?: string | number | null;
  rayon?: string | number | null;
  categorie?: string | number | null;
  statut?: string | null;
  priorite?: string | null;
  urgence?: boolean | null;
  retard?: boolean | null;
  sous_categorie?: string | number | null;
  perimetre?: 'service' | 'tous' | null;
  /** Lot 6 : « miens », « libres » ou le numéro d'un membre du service */
  dossier?: string | null;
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
  /** Lot 11 : les 8 régions, et les derniers signalements de chacune */
  par_region: RegionChiffres[];
  en_direct: ResumeSignalement[];
}

export interface CompteursStatuts {
  total: number;
  en_attente: number;
  en_cours: number;
  resolus: number;
  rejetes: number;
}

export interface MonSignalement extends ResumeSignalement {
  /** Retiré du site par un service */
  supprime: boolean;
  motif_suppression: string;
}

export interface MesSignalements {
  compteurs: CompteursStatuts & { votes_recus: number; supprimes: number };
  resultats: MonSignalement[];
}

/** Indicateurs d'un service ou d'une commune (page Transparence). */
export interface Indicateurs {
  total: number;
  resolus: number;
  en_cours: number;
  en_attente: number;
  en_retard: number;
  taux_resolution: number;
  delai_moyen_jours: number | null;
  /** % des problèmes résolus avant leur échéance */
  respect_des_delais: number | null;
}

/** Avis des habitants (lot 3) : faux « résolus » démasqués et note des auteurs */
export interface AvisHabitants {
  faux_resolus: number;
  note_moyenne: number | null;
  nb_notes: number;
}

export interface Transparence {
  periode: '30' | '90' | '365' | 'tout';
  global: Indicateurs & AvisHabitants;
  /** Lot 11 : région regardée (null : tout le pays), et les 8 à comparer */
  region: Region | null;
  regions: (Region & Indicateurs)[];
  communes: (Lieu & { region: number } & Indicateurs)[];
  services: (Categorie & Indicateurs & AvisHabitants)[];
  /** Paiements (simulés) versés aux citoyens, toutes périodes */
  remuneration: BilanRemuneration;
  /** Dégâts causés par un véhicule et suivi « casseur-payeur » (lot 4 bis) */
  degats: BilanDegats;
}

export interface BilanDegats {
  declares: number;
  identifies: number;
  /** Réparés aux frais du responsable */
  repares: number;
  immobilises: number;
  conduites_dangereuses: number;
  vehicules: (CodeNom<CodeVehicule> & { total: number })[];
}

export interface CompteursGestion extends CompteursStatuts {
  en_retard: number;
  /** Lot 6 : mes dossiers ouverts, dossiers ouverts que personne n'a pris */
  miens?: number;
  libres?: number;
  /** Lot 6 bis : proposés (à moi, ou en attente de réponse), refusés à réattribuer */
  proposes?: number;
  refuses?: number;
}

export interface TableauDeBord {
  /** Service de l'agent (null : administrateur général) */
  service: Categorie | null;
  compteurs: CompteursGestion & {
    aujourd_hui: number;
    urgences: number;
    echeance_7_jours: number;
    taux_resolution: number;
    utilisateurs_actifs: number | null;
    a_traiter: number;
    contestations: number;
  };
  quatorze_jours: { date: string; nb: number }[];
  urgences: SignalementGestion[];
  retards: SignalementGestion[];
  /** Résolutions contestées par un habitant, à trancher */
  contestations: SignalementGestion[];
  derniers: SignalementGestion[];
  par_region: (Region & { nb: number })[];
  par_commune: (Lieu & { region: number; nb: number })[];
  journal: EntreeJournal[];
  /** Administrateur général : les 9 services */
  services?: (Categorie & Indicateurs & { agents: number })[];
  /** Lot 6 : membre d'un service, ses dossiers */
  mes_dossiers?: {
    ouverts: number; en_retard: number; libres: number; proposes: number; refuses: number; liste: SignalementGestion[];
  };
  /** Lot 6 : administrateur de service, son équipe */
  equipe?: MembreEquipe[];
}

export interface SignalementGestion extends ResumeSignalement {
  peut_agir: boolean;
  actions?: ActionsPossibles | null;
  /** Lot 6 */
  prise_en_charge: PriseEnCharge | null;
  auteur_verifie: boolean;
  peut_prendre?: boolean;
  /** Lot 6 bis */
  proposition: Proposition | null;
  refus: RefusDossier | null;
  /** Proposé à ce compte */
  pour_moi: boolean;
  nb_notes: number;
}

export interface SousCategorieDelai extends SousCategorie {
  ouverts: number;
  en_retard: number;
}

export interface Delais {
  peut_changer_sensible: boolean;
  categories: (Categorie & { sous_categories: SousCategorieDelai[] })[];
}

export interface NotificationSite {
  id: number;
  type:
    | 'nouveau' | 'statut' | 'rejet' | 'suppression' | 'transfert' | 'doublon' | 'commentaire' | 'retard' | 'points'
    | 'verification' | 'contestation' | 'paiement' | 'reponse' | 'remerciement' | 'mission' | 'certification'
    | 'attribution' | 'sur_place' | 'note' | 'alerte';
  titre: string;
  message: string;
  lien: string;
  lue: boolean;
  date: string;
}

export interface PageNotifications extends Page<NotificationSite> {
  non_lues: number;
}

export interface PageGestion extends Page<SignalementGestion> {
  compteurs: CompteursGestion;
  /** Lot 6 : membres du service, pour filtrer par agent (administrateur du service) */
  membres: MembreService[];
  /** Lot 6 bis : agents à qui proposer des dossiers (lot 7 : avec leur charge) */
  agents: AgentCharge[];
}

export interface Statistiques {
  service: Categorie | null;
  /** Lot 9 : période demandée (null : depuis le début) */
  periode: { debut: string | null; fin: string | null };
  compteurs: CompteursGestion & {
    taux_resolution: number;
    delai_moyen_jours: number | null;
    respect_des_delais: number | null;
    urgences: number;
  };
  /** Par catégorie (administrateur) ou par sous-catégorie (service) */
  repartition_par: 'categorie' | 'sous_categorie';
  par_categorie: (Categorie & { nb: number })[];
  par_region: (Region & { nb: number; resolus: number; taux_resolution: number; en_retard: number })[];
  par_commune: (Lieu & { region: number; nb: number; resolus: number; taux_resolution: number; en_retard: number })[];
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
  service: Categorie | null;
  genere_par: string | null;
  date_generation: string;
  disponible: boolean;
}

export interface PageUtilisateurs extends Page<UtilisateurGestion> {
  compteurs: { total: number; actifs: number; agents: number; admins_service: number; non_confirmes: number };
}

// --- Erreurs ---

export interface ErreurApi {
  erreur: string;
  code?: string;
  champs?: Record<string, string[]>;
  statut: number;
}

// --- Rémunération simulée (lot 4) ---

export type MoyenPaiement = 'credit' | 'orange_money' | 'mtn_momo' | 'cagnotte';
export type EtatDemande = 'en_attente' | 'payee' | 'refusee' | 'annulee';

export interface ReglagesPublics {
  /** GNF pour 1 point */
  valeur_point: number;
  seuil_points: number;
  fiabilite_minimum: number;
}

export interface Soldes {
  gagnes: number;
  /** Liés à une réparation que les habitants n'ont pas encore confirmée */
  en_attente: number;
  disponibles: number;
  disponibles_gnf: number;
  /** Bloqués par la demande en attente */
  reserves: number;
  payes: number;
  verse_gnf: number;
}

export interface ConditionPaiement {
  code: 'email' | 'telephone' | 'fiabilite' | 'seuil' | 'une_demande';
  rempli: boolean;
  libelle: string;
  detail: string;
}

export interface DemandePaiement {
  id: number;
  date: string;
  points: number;
  valeur_point: number;
  montant: number;
  moyen: MoyenPaiement;
  moyen_libelle: string;
  /** Masqué pour le citoyen (620 •• •• 56), complet pour l'administrateur */
  telephone: string;
  quartier: { id: number; nom: string; commune: string } | null;
  etat: EtatDemande;
  etat_libelle: string;
  date_traitement: string | null;
  motif_refus: string;
  /** Référence de l'opération simulée (SIM-OM-202612-00042) */
  reference: string;
}

export interface Portefeuille {
  simulation: string;
  /** false : agent ou administration (pas de paiement) */
  citoyen: boolean;
  reglages: ReglagesPublics;
  soldes: Soldes;
  conditions: ConditionPaiement[];
  peut_demander: boolean;
  telephone: { numero: string; verifie: boolean; masque: string };
  moyens: { code: MoyenPaiement; libelle: string }[];
  en_cours: DemandePaiement | null;
  budget_epuise: boolean;
  demandes: DemandePaiement[];
  releves: { mois: string; libelle: string }[];
  message?: string;
}

export interface CodeTelephone {
  telephone: string;
  /** SMS simulé : le code est affiché à l'écran en local */
  code_simule: string;
  expire_dans: number;
  message: string;
}

export interface BudgetMois {
  mois: string;
  budget: number;
  verse: number;
  reste: number;
  en_attente: number;
  demandes_en_attente: number;
}

export interface DemandeGestion extends DemandePaiement {
  citoyen: {
    id: number;
    username: string;
    initiales: string;
    photo: string | null;
    niveau: Niveau;
    email_verifie: boolean;
    telephone_verifie: boolean;
    fiabilite: { pourcentage: number | null; resolus: number; juges: number };
    est_actif: boolean;
  };
  traitee_par: string | null;
  soldes?: Soldes;
  /** « Toujours le même agent » (Q15) : signalé, jamais bloquant */
  alertes: { code: string; texte: string; part: number }[];
  /** Ce qui empêche de payer maintenant (budget, fiabilité, numéro…) */
  blocages: string[];
}

export type FiltreDemandes = EtatDemande | 'toutes';

export interface ListePaiements {
  simulation: string;
  etat: FiltreDemandes;
  reglages: ReglagesPublics & { budget_mensuel: number; modifie_par: string | null; date_modification: string | null };
  budget: BudgetMois;
  compteurs: Record<EtatDemande, number>;
  demandes: DemandeGestion[];
  pagination: Pagination;
  message?: string;
}

export interface BilanRemuneration {
  simulation: boolean;
  valeur_point: number;
  total: number;
  dons: number;
  citoyens: number;
  par_mois: { mois: string; libelle: string; total: number; dons: number; paiements: number; citoyens: number }[];
  cagnottes: { quartier: string; commune: string; total: number; dons: number }[];
}

// --- Missions et signaleurs certifiés (lot 5) ---

/** ouverte ; complete : objectif atteint ; terminee : date limite passée ; cloturee : par le service */
export type EtatMission = 'ouverte' | 'complete' | 'terminee' | 'cloturee';
export type EtatContribution = 'a_valider' | 'validee' | 'refusee';
/** suspendue : certifié, mais fiabilité passée sous 95 % (avantages en pause) */
export type StatutCertification = 'aucune' | 'demandee' | 'certifie' | 'suspendue' | 'refusee' | 'retiree';

/** Cercle sur la carte : centre et rayon en mètres. */
export interface ZoneMission {
  lat: number;
  lng: number;
  rayon_m: number;
}

export interface ConditionMission {
  code: string;
  rempli: boolean;
  libelle: string;
}

export interface ReglesMissions {
  fiabilite_missions: number;
  fiabilite_certification: number;
  bonus_min: number;
  bonus_max: number;
  rayon_min_m: number;
  rayon_max_m: number;
  places_max: number;
  objectif_max: number;
  duree_max_jours: number;
  description_max: number;
  /** GNF par point (rémunération simulée) */
  valeur_point: number;
}

export interface ResumeMission {
  id: number;
  /** Code court à taper dans le formulaire « Signaler » */
  code: string;
  titre: string;
  extrait: string;
  service: Categorie;
  zone: ZoneMission;
  /** Types acceptés (vide : tous ceux du service) */
  sous_categories: Lieu[];
  bonus: number;
  places: number;
  participants: number;
  places_restantes: number;
  /** Signalements validés attendus */
  objectif: number;
  validees: number;
  /** 0 à 100 */
  progression: number;
  date_creation: string;
  date_limite: string;
  date_cloture: string | null;
  reservee_certifies: boolean;
  etat: EtatMission;
  etat_libelle: string;
  ma_participation: boolean;
}

export interface ListeMissions {
  etat: 'ouvertes' | 'terminees';
  missions: ResumeMission[];
  compteurs: { ouvertes: number; terminees: number };
  regles: ReglesMissions;
  certification: StatutCertification | null;
}

export interface EnvoiMission {
  id: number;
  titre: string;
  etat: EtatContribution;
  etat_libelle: string;
  bonus: number;
  motif_refus: string;
  date: string;
}

export interface FicheMission {
  mission: ResumeMission & { description: string; bilan: string; createur: string };
  conditions: ConditionMission[];
  peut_participer: boolean;
  /** Possible tant que le citoyen n'a rien envoyé pour la mission */
  peut_quitter: boolean;
  mes_envois: EnvoiMission[];
  /** Signalements validés pour la mission (publics) */
  signalements: PointCarte[];
  regles: ReglesMissions;
  message?: string;
}

/** Mission où le citoyen a une place : proposée dans le formulaire « Signaler ». */
export interface MissionDuCitoyen {
  id: number;
  code: string;
  titre: string;
  bonus: number;
  categorie_id: number;
  service: string;
  sous_categories: number[];
  zone: ZoneMission;
  date_limite: string;
}

export interface MissionDuSignalement {
  code: string;
  titre: string;
  // --- auteur et service ---
  etat?: EtatContribution;
  etat_libelle?: string;
  bonus?: number;
  motif_refus?: string;
  date_decision?: string | null;
  // --- service ---
  id?: number;
  mission_id?: number;
  decidee_par?: string | null;
  objectif?: number;
  validees?: number;
  etat_mission?: EtatMission;
  peut_decider?: boolean;
}

export interface Certification {
  statut: StatutCertification;
  conditions: ConditionMission[];
  peut_demander: boolean;
  charte: string[];
  version_charte: number;
  motivation_max: number;
  fiabilite: number | null;
  fiabilite_minimum: number;
  demande: {
    date: string;
    motivation: string;
    motif: string;
    date_decision: string | null;
    numero: string;
    certifie_le: string | null;
  } | null;
  /** Attestation PDF téléchargeable */
  attestation: boolean;
  message?: string;
}

export interface MissionGestion extends ResumeMission {
  a_valider: number;
}

export interface ListeMissionsGestion {
  missions: MissionGestion[];
  regles: ReglesMissions;
  /** Administrateur général : choisit le service de la mission */
  peut_choisir_service: boolean;
  service: Categorie | null;
}

export interface NouvelleMission {
  titre: string;
  description: string;
  categorie: number | null;
  sous_categories: number[];
  latitude: number;
  longitude: number;
  rayon_m: number;
  bonus: number;
  places: number;
  objectif: number;
  /** AAAA-MM-JJ : la mission se termine ce jour-là à 23 h 59 */
  date_limite: string;
  reservee_certifies: boolean;
}

export interface ParticipantMission extends AuteurPublic {
  inscrit_le: string;
  fiabilite: number | null;
  envoyes: number;
  validees: number;
}

export interface ContributionGestion {
  id: number;
  etat: EtatContribution;
  etat_libelle: string;
  bonus: number;
  date: string;
  date_decision: string | null;
  decidee_par: string | null;
  motif_refus: string;
  signalement: {
    id: number;
    titre: string;
    statut: Statut;
    sous_categorie: string;
    quartier: string;
    commune: string;
    position: Position | null;
    photo: string | null;
    retire: boolean;
    /** null : envoi anonyme (visible de l'administrateur général seulement) */
    auteur: AuteurPublic | null;
  };
}

export interface TableauMission {
  mission: ResumeMission & {
    description: string;
    bilan: string;
    createur: string | null;
    cloturee_par: string | null;
    a_valider: number;
    refusees: number;
  };
  peut_gerer: boolean;
  participants: ParticipantMission[];
  contributions: ContributionGestion[];
  paiement: { points_verses: number; budget_points: number; valeur_point: number; gnf_verses: number; gnf_budget: number };
  message?: string;
}

export type FiltreCertifications = 'demandee' | 'certifie' | 'autres';

export interface CertificationGestion {
  id: number;
  etat: 'demandee' | 'certifie' | 'refusee' | 'retiree';
  etat_libelle: string;
  statut: StatutCertification;
  numero: string;
  motivation: string;
  motif: string;
  date_demande: string;
  date_decision: string | null;
  certifie_le: string | null;
  decidee_par: string | null;
  citoyen: {
    id: number;
    username: string;
    initiales: string;
    photo: string | null;
    niveau: Niveau;
    fiabilite: { pourcentage: number | null; resolus: number; juges: number };
    points: number;
    email_verifie: boolean;
    telephone_verifie: boolean;
    est_actif: boolean;
    date_creation: string;
    rejetes: number;
  };
}

export interface ListeCertifications {
  etat: FiltreCertifications;
  compteurs: Record<FiltreCertifications, number>;
  certifications: CertificationGestion[];
  fiabilite_minimum: number;
  message?: string;
}

// --- Administration (lot 8) ---

export type ChampBareme =
  | 'faible' | 'moyen' | 'eleve' | 'urgence' | 'exemplaire' | 'confirmation'
  | 'verification' | 'faux_resolu' | 'decisif' | 'serie';

export interface VersionBareme {
  id: number;
  valeurs: Record<ChampBareme, number>;
  en_vigueur_le: string;
  motif: string;
  modifie_par: string | null;
}

export interface Bareme {
  champs: { nom: ChampBareme; libelle: string; origine: number }[];
  valeurs: Record<ChampBareme, number>;
  en_vigueur: VersionBareme | null;
  historique: VersionBareme[];
  minimum: number;
  maximum: number;
  fixes: { confirmations: number; semaines_serie: number; certifie: number; quartier_peu_couvert: number };
  message?: string;
}

export interface TypeService extends SousCategorie {
  active: boolean;
  ordre: number;
  signalements: number;
  ouverts: number;
}

export interface ServiceAdmin extends Categorie {
  description: string;
  ordre: number;
  signalements: number;
  ouverts: number;
  agents: number;
  responsables: string[];
  supprimable: boolean;
  types: TypeService[];
}

export interface ListeServices {
  services: ServiceAdmin[];
  icones: string[];
  priorites: Priorite[];
  limites: { types_max: number; nom_max: number; service_max: number };
  message?: string;
  cree?: number;
}

export type NatureTravaux = 'travaux' | 'coupure_eau' | 'coupure_electricite' | 'route_fermee' | 'collecte' | 'autre';
export type EtatAnnonce = 'a_venir' | 'en_cours' | 'terminee' | 'annulee';

export interface AnnonceTravaux {
  id: number;
  nature: NatureTravaux;
  nature_libelle: string;
  titre: string;
  description: string;
  lieu: string;
  latitude: number;
  longitude: number;
  rayon_m: number;
  debut: string;
  fin: string;
  etat: EtatAnnonce;
  service: Categorie;
  quartiers: { id: number; nom: string; commune: string }[];
  sous_categories: Lieu[];
  annulee_le: string | null;
  motif_annulation: string;
  /** Gestion seulement */
  cree_par?: string | null;
  date_creation?: string;
  peut_gerer?: boolean;
}

export interface ListeTravauxGestion {
  actives: AnnonceTravaux[];
  passees: AnnonceTravaux[];
  natures: { code: NatureTravaux; libelle: string }[];
  limites: { rayon_min: number; rayon_max: number; duree_max_jours: number };
  peut_choisir_service: boolean;
  service: Categorie | null;
}

export type FamilleJournal = 'moderation' | 'equipe' | 'administration' | 'habitants';

export interface EvenementJournal {
  famille: FamilleJournal;
  type: string;
  libelle: string;
  texte: string;
  par: string | null;
  signalement: { id: number; titre: string; existe?: boolean } | null;
  cible: string;
  service: Categorie | null;
  date: string;
}

export interface Journal {
  evenements: EvenementJournal[];
  /** Curseur de la page suivante (null : fin du journal) */
  avant: string | null;
  familles: { code: FamilleJournal; libelle: string }[];
  services: Categorie[];
  service: Categorie | null;
}

export interface ResumeJour {
  jour: string;
  nouveaux: number;
  urgences_nouvelles: number;
  prises: { nom: string; n: number }[];
  nb_prises: number;
  en_cours: number;
  resolus: { nom: string; n: number }[];
  nb_resolus: number;
  rejetes: number;
  non: number;
  commentaires: number;
  confirmations: number;
  ouverts: number;
  en_retard: number;
  sans_personne: number;
  urgences: number;
  texte: string;
}

export interface QuartierPalmares {
  id: number;
  nom: string;
  commune: string;
}

export interface Palmares {
  periode: string;
  mobilises: (QuartierPalmares & { signalements: number; confirmations: number; verifications: number; total: number })[];
  mieux_repares: (QuartierPalmares & { total: number; resolus: number; taux: number })[];
  plus_vite: (QuartierPalmares & { resolus: number; jours: number })[];
  minimums: { mieux_repares: number; plus_vite: number };
}

export interface Chaleur {
  points: [number, number, number][];
  total: number;
}
