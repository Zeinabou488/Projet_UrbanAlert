# Sécurité

Toutes les failles trouvées pendant l'audit, leur correction, et ce que la
refonte Angular a changé dans la façon de les traiter.

---

## À faire une fois (si ce n'est pas déjà fait)

1. **Créer son `UrbanAlert/.env`** à partir de `UrbanAlert/.env.example` : le
   mot de passe de la base et la `SECRET_KEY` ne sont plus dans le code. Le
   `.env` ne doit **jamais** être commité.
2. **Changer le mot de passe PostgreSQL et la `SECRET_KEY`** : les anciennes
   valeurs restent visibles dans l'historique Git et doivent être
   considérées comme publiques.
3. Pour un compte du site : `python manage.py changepassword <nom>`.

---

## 1. Failles critiques corrigées

| Problème | Correction |
|---|---|
| Faille XSS : un titre `<img src=x onerror=...>` s'exécutait sur la carte et la page détail | Angular échappe tout texte affiché. Les bulles de la carte sont construites élément par élément, **sans `innerHTML`** (`frontend/src/app/partage/carte.ts`). L'API renvoie des données brutes, jamais du HTML. |
| `SECRET_KEY` et mot de passe de la base dans le code | Fichier `.env` (django-environ) ; `DEBUG=False` par défaut |
| Paramètre invalide (`?commune=abc`) → erreur 500 avec page de débogage | Réponse 400 en JSON |
| Rapports PDF téléchargeables par n'importe qui via `/media/` | Stockés dans `UrbanAlert/prive/`, hors de `/media/`, servis seulement aux modérateurs par `/api/gestion/rapports/<id>/pdf/` |
| Migrations non versionnées, `reportlab` absent des dépendances | Migrations dans le dépôt, `requirements.txt` complet |

## 2. Protection des actions (CSRF)

- Avant, déconnexion, suppression de commentaire et réactivation de compte
  passaient par un simple lien : un site piégé pouvait les déclencher.
- Maintenant, toute action passe par l'API en **POST ou DELETE** avec
  l'en-tête `X-CSRFToken` (ajouté automatiquement par Angular).
- Un appel sans jeton est refusé avec une erreur JSON (test
  `test_post_sans_jeton_csrf_refuse_en_json`).
- En développement, `http://localhost:4200` (serveur Angular) est ajouté aux
  origines de confiance, uniquement si `DEBUG=True`.

## 3. Redirection après connexion

- Le paramètre `?suite=` de la page de connexion ne peut renvoyer que vers une
  page du site (`suiteSure()` dans `frontend/src/app/pages/compte/cadre.ts` :
  chemin commençant par `/`, jamais `//` ni `/\`). Un lien piégé vers un site
  externe est ignoré.

## 4. Comptes et rôles

- **Rôles réels** (table `Role`) :
  - **Citoyen** : signaler, confirmer, commenter ;
  - **Modérateur** : en plus, espace de gestion (signalements, statuts,
    modération, statistiques, rapports PDF) ;
  - **Administrateur** (ou superutilisateur) : en plus, gestion des comptes.
    Un administrateur ne peut ni modifier ni désactiver un superutilisateur,
    ni se désactiver lui-même.
- Les droits sont vérifiés **côté serveur** sur chaque route de l'API. Les
  gardes Angular (`frontend/src/app/core/gardes.ts`) ne servent qu'au
  confort : rediriger tout de suite au lieu d'afficher une page vide.
- Confirmation de l'email à l'inscription (lien à usage unique, valable 3 jours).
- Mot de passe oublié par email ; la réponse est la même que l'adresse existe
  ou non (on ne révèle pas quels emails sont inscrits).
- Email unique (sans tenir compte des majuscules), téléphone guinéen validé.
- **Anonymat** : un signalement « anonyme » d'un utilisateur connecté reste lié
  à son compte, visible seulement par la modération. L'API publique n'envoie
  jamais l'auteur d'un signalement anonyme (test dédié).

## 5. Limites anti-abus

| Quoi | Limite |
|---|---|
| Connexion | Blocage 15 min après 5 échecs sur un compte, ou 20 depuis une même adresse IP (429) |
| Signalements | 5 par heure sans compte (par IP), 20 par heure avec compte ; champ piège invisible contre les robots |
| Commentaires | 10 par 10 minutes, 1000 caractères maximum |
| Emails (activation, mot de passe oublié) | 5 par heure par IP |

- Code : `UrbanAlert/UrbanAlert/limitation.py`.
- Les limites utilisent le cache de Django, en mémoire par défaut. En
  production avec plusieurs processus, configurer un cache partagé (Redis ou
  base de données).
- L'adresse IP est lue dans `REMOTE_ADDR`, jamais dans `X-Forwarded-For`
  (falsifiable). Derrière nginx, faire transmettre la vraie IP.

## 6. Photos

- Vérification côté serveur (`UrbanAlert/UrbanAlert/images.py`) : taille
  maximale (5 Mo par photo de signalement, 2 Mo pour un profil), vrai fichier
  JPG, PNG ou **WebP** (le WebP est converti en JPG), redimensionnement
  (1600 px / 400 px) et **suppression des métadonnées EXIF**, dont la position
  GPS du téléphone.
- Jusqu'à 4 photos par signalement.
- En plus, Angular réduit les photos dans le navigateur avant l'envoi
  (1600 px, JPEG) : l'envoi est plus rapide sur une connexion mobile. Le
  contrôle serveur reste la vraie protection.

## 7. En-têtes de sécurité

- **Content-Security-Policy** (intégrée à Django 6) :
  - scripts : uniquement ceux servis par le site ;
  - images : le site, les aperçus (`data:`, `blob:`) et les fonds de carte
    `https://tile.openstreetmap.org` ;
  - aucune connexion vers un autre site, aucun `<object>`, aucun affichage
    dans un cadre d'un autre site.
- Aucune bibliothèque chargée depuis un CDN : Leaflet, Chart.js, les icônes et
  la police sont inclus dans le build d'Angular (`npm`). L'ancien dossier
  `static/vendor/` a été supprimé.
- `SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'` : vers un autre
  site, le navigateur n'envoie que l'origine (`http://site/`), jamais le
  chemin. Indispensable pour OpenStreetMap, qui refuse les tuiles sans
  référent.
- `X-Frame-Options: DENY`.

## 8. Production (`DEBUG=False`)

Redirection HTTPS, cookies sécurisés, HSTS (durée réglable dans le `.env`),
WhiteNoise pour les fichiers statiques et l'interface. `python manage.py
check --deploy` ne signale que les 2 options HSTS volontairement laissées
désactivées.

## 9. Journal de modération

Supprimer un signalement effaçait aussi son historique de modération.
Maintenant le journal garde le numéro et le titre du signalement
(`SET_NULL`), le type d'action est limité à `rejet` ou `suppression`, et le
motif est obligatoire.
