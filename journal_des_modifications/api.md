# API JSON (Django)

Depuis la refonte, Django ne fabrique plus de pages HTML pour le site : il
répond en JSON sous `/api/`, et l'interface Angular affiche les données.
Seule l'administration Django (`/admin/`) garde ses propres pages.

Code : application `UrbanAlert/api/`.

| Fichier | Rôle |
|---|---|
| `urls.py` | Toutes les routes `/api/...` |
| `vues_publiques.py` | Session, référentiel, accueil, liste, carte, détail, votes, commentaires, « mes signalements » |
| `vues_compte.py` | Connexion, déconnexion, inscription, activation, profil, mots de passe |
| `vues_gestion.py` | Espace modérateur / administrateur |
| `serialiseurs.py` | Transformation des objets Django en dictionnaires JSON |
| `outils.py` | Réponses d'erreur communes, pagination, échec CSRF en JSON |
| `tests/` | 62 tests (voir plus bas) |

La logique métier est sortie des vues pour être réutilisable et testable :

| Fichier | Contenu |
|---|---|
| `signalements/services.py` | Création d'un signalement (photos, historique, limite anti-spam) |
| `moderation/services.py` | Changement de statut (workflow autorisé), rejet / suppression, journal de modération |
| `utilisateurs/services.py` | Jetons d'activation, emails, réinitialisation du mot de passe, blocage après échecs de connexion |

---

## Connexion et CSRF

- Connexion par **session Django** (cookie), comme avant : pas de jeton à
  stocker dans le navigateur.
- Chaque requête qui modifie quelque chose (POST, DELETE) doit
  envoyer l'en-tête `X-CSRFToken` avec la valeur du cookie `csrftoken`.
  Angular le fait automatiquement (`withXsrfConfiguration` dans
  `frontend/src/app/app.config.ts`).
- Un échec CSRF renvoie du JSON (`CSRF_FAILURE_VIEW = 'api.outils.echec_csrf'`)
  au lieu de la page HTML de Django.

## Format des erreurs

Toutes les erreurs ont la même forme :

```json
{ "erreur": "Message lisible", "code": "code_technique", "champs": { "titre": ["Trop court."] } }
```

- `champs` n'apparaît que pour les erreurs de formulaire (code 400) : Angular
  affiche chaque message sous le champ concerné.
- Une adresse `/api/...` inconnue renvoie un 404 en JSON, jamais la page
  d'accueil.
- Exemples de `code` : `formulaire` (champs à corriger), `email_non_verifie`
  (compte pas encore activé), `trop_de_tentatives` et `limite` (429, anti-spam),
  `auteur` (vote sur son propre signalement), `non_connecte`, `interdit`.

## Routes

### Public

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/session/` | Utilisateur connecté (ou `null`) et ses droits |
| GET | `/api/referentiel/` | Catégories, communes et quartiers, statuts, priorités, rôles, zone de Conakry |
| GET | `/api/accueil/` | Chiffres clés et signalements mis en avant |
| GET | `/api/signalements/` | Liste filtrée et paginée (`categorie`, `commune`, `statut`, `urgence`, `recherche`, `tri`, `page`) |
| GET | `/api/signalements/carte/` | Points de la carte (mêmes filtres) |
| GET | `/api/signalements/<id>/` | Détail public |
| POST | `/api/signalements/` | Nouveau signalement (formulaire multipart, jusqu'à 4 photos) |
| POST | `/api/signalements/<id>/vote/` | Confirmer « moi aussi », ou retirer sa confirmation si elle existe déjà |
| POST | `/api/signalements/<id>/commentaires/` | Commenter |
| DELETE | `/api/commentaires/<id>/` | Supprimer son commentaire |
| GET | `/api/mes-signalements/` | Signalements de l'utilisateur connecté |

### Compte

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/compte/connexion/` | Se connecter |
| POST | `/api/compte/deconnexion/` | Se déconnecter |
| POST | `/api/compte/inscription/` | Créer un compte (email d'activation envoyé) |
| POST | `/api/compte/activation/` | Activer le compte avec le lien reçu |
| POST | `/api/compte/activation/renvoyer/` | Renvoyer le lien d'activation |
| GET / POST | `/api/compte/profil/` | Voir / modifier son profil (photo comprise) |
| POST | `/api/compte/mot-de-passe/` | Changer son mot de passe |
| POST | `/api/compte/mot-de-passe/oublie/` | Demander un lien de réinitialisation |
| POST | `/api/compte/mot-de-passe/reinitialiser/` | Choisir un nouveau mot de passe |

### Gestion (modérateurs et administrateurs)

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/gestion/tableau-de-bord/` | Compteurs, urgences ouvertes, derniers signalements, journal |
| GET | `/api/gestion/signalements/` | Liste complète avec filtres (dates, priorité…) |
| GET | `/api/gestion/signalements/<id>/` | Détail avec contact de l'auteur, historique, journal |
| POST | `/api/gestion/signalements/<id>/statut/` | Changer le statut (seulement les étapes autorisées) |
| POST | `/api/gestion/signalements/<id>/moderation/` | Rejeter ou mettre à la corbeille (motif obligatoire) |
| POST | `/api/gestion/commentaires/<id>/masquer/` | Masquer / rétablir un commentaire |
| GET | `/api/gestion/statistiques/` | Statistiques |
| GET / POST | `/api/gestion/rapports/` | Liste / génération d'un rapport PDF |
| GET | `/api/gestion/rapports/<id>/pdf/` | Télécharger un PDF (fichier privé) |
| GET | `/api/gestion/utilisateurs/` | Comptes **(administrateurs seulement)** |
| GET / POST | `/api/gestion/utilisateurs/<id>/` | Voir / modifier un compte et son rôle **(administrateurs)** |
| POST | `/api/gestion/utilisateurs/<id>/activation/` | Activer / désactiver un compte **(administrateurs)** |

## Service de l'interface par Django

- `UrbanAlert/UrbanAlert/spa.py` : toute adresse qui ne commence pas par
  `/api/`, `/admin/`, `/media/` ou `/static/` renvoie `index.html`
  d'Angular (c'est Angular qui choisit la page à afficher).
- WhiteNoise sert les fichiers construits (`WHITENOISE_ROOT = SPA_ROOT`).
  Les fichiers avec empreinte (`main-AB12CD34.js`) sont mis en cache un an
  par le navigateur ; `index.html` n'est jamais mis en cache, donc une
  nouvelle version est prise immédiatement.
- Les fichiers d'Angular (polices, images) sont dans `/ressources/` et non
  `/media/`, pour ne pas se mélanger avec les photos des signalements.

## Tests (62)

| Fichier | Nombre | Ce qui est vérifié |
|---|---|---|
| `api/tests/test_public.py` | 33 | Référentiel, filtres et recherche (400 si filtre invalide), liste à nombre de requêtes constant, carte, rejetés et corbeille invisibles au public (sauf le rejet pour son auteur), auteur anonyme jamais envoyé, commentaires masqués absents, soumission avec photos allégées, 5 photos refusées, honeypot, faux fichier image, limite anti-spam, position hors Conakry refusée, votes (pas d'auto-vote, retrait possible), commentaires (longueur, limite, suppression par l'auteur), CSRF refusé en JSON, 404 JSON pour `/api/` inconnu, pages Angular servies par Django |
| `api/tests/test_gestion.py` | 19 | Accès par rôle (visiteur, citoyen, modérateur, administrateur), superutilisateur protégé, impossible de se désactiver soi-même, désactivation puis réactivation, workflow des statuts (réouverture avec note, rejet seulement par la modération), actions proposées selon le workflow, motif obligatoire, rejet journalisé, corbeille avec journal conservé, PDF stockés hors de `/media/` et refusés aux citoyens |
| `api/tests/test_compte.py` | 10 | Inscription puis activation par le lien, email en double, téléphone invalide, connexion, blocage après 5 échecs, déconnexion en POST uniquement, mot de passe oublié (même réponse pour une adresse inconnue), changement de mot de passe sans déconnexion, profil |

Ces tests remplacent les anciens `tests.py` des applications `signalements`,
`moderation` et `rapports`, qui testaient les pages HTML supprimées.
