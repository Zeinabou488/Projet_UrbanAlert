# 2026-12-09 — Correctifs de l'audit : sécurité, bugs, design

- **Branche :** `correctifs-critiques` (partie de `main` à jour, commit `32b5003`)
- **Tests :** 0 → **36 tests automatiques**, tous au vert (`python manage.py test`)
- **Origine :** audit complet du projet (code, base de données, sécurité, design)

---

## ⚠️ À faire après le `git pull` (obligatoire)

```bash
pip install -r requirements.txt           # nouvelles dépendances, d'autres retirées
cp UrbanAlert/.env.example UrbanAlert/.env # puis remplir le .env (voir le fichier)
cd UrbanAlert
python manage.py migrate                   # 3 nouvelles migrations
python manage.py test                      # doit afficher OK
```

1. **Créer son `.env`** : le mot de passe de la base et la `SECRET_KEY` ne sont
   plus dans `settings.py`. Sans `.env`, le serveur ne démarre pas. Le fichier
   `.env` ne doit **jamais** être commité (il est dans `.gitignore`).
2. **Changer le mot de passe PostgreSQL** : l'ancien mot de passe et l'ancienne
   `SECRET_KEY` restent visibles dans l'historique Git ; il faut les considérer
   comme publics.
3. **Se déconnecter / reconnecter** : la nouvelle `SECRET_KEY` invalide les
   anciennes sessions.
4. **Déconnexion** : elle se fait maintenant par un bouton (formulaire POST),
   plus par un simple lien.
5. **Comptes existants** : la migration les marque tous « email vérifié », ils
   peuvent se connecter comme avant. Les **nouveaux** comptes doivent cliquer
   sur le lien reçu par email (en développement, l'email s'affiche dans le
   terminal de `runserver`).
6. **Donner un rôle** : tableau de bord → Utilisateurs → Modifier → « Rôle »
   (Citoyen, Modérateur ou Administrateur), ou depuis `/admin/`. Seuls les
   administrateurs et superutilisateurs peuvent le faire.

---

## 1. Failles critiques

| Problème | Correction | Commit |
|---|---|---|
| Faille XSS : un titre `<img src=x onerror=...>` s'exécutait sur la carte et la page détail | Échappement HTML (`echapperHtml()` côté JS, `force_escape|escapejs` côté gabarit, `json_script` pour les graphiques) | `901b56e` |
| `SECRET_KEY` et mot de passe de la base écrits dans le code | Fichier `.env` (django-environ) + modèle `.env.example` ; `DEBUG=False` par défaut | `86d2b0f` |
| Paramètre invalide sur l'API de la carte → erreur 500 avec page de débogage | Réponse 400 propre (`?commune=abc`) | `7aab2a1` |
| Rapports PDF téléchargeables par n'importe qui via `/media/` | Stockés dans `prive/`, hors de `/media/`, servis uniquement par une vue réservée | `7022abc` |
| Migrations non versionnées, `reportlab` absent des dépendances | Migrations ajoutées au dépôt, `requirements.txt` complété | `7e3cfe9` |

## 2. Sécurité — niveau élevé

- **Actions sans protection CSRF** : déconnexion, suppression de commentaire et
  réactivation de compte passaient par un simple lien (GET). Un site piégé
  pouvait les déclencher à l'insu de l'utilisateur. → **POST uniquement**
  (`@require_POST`) + jeton CSRF.
- **Journal de modération effacé** : supprimer un signalement supprimait aussi
  l'historique de modération (CASCADE). → `SET_NULL` + copie du numéro et du
  titre dans le journal (migration `moderation/0003_journal_conserve`). Le
  type d'action n'accepte plus que `rejet` ou `suppression`, et le motif est
  obligatoire.
- **Redirection ouverte** : le paramètre `next` pouvait renvoyer vers un site
  externe (hameçonnage). → vérifié avec `url_has_allowed_host_and_scheme`.
- **Force brute sur la connexion** : → blocage 15 min après 5 échecs pour un
  même compte, ou 20 échecs depuis une même adresse IP (réponse 429).
- **Spam** :
  - signalements : 5 par heure sans compte (par IP), 20 par heure avec compte ;
    champ piège invisible (« honeypot ») qui bloque les robots ;
  - commentaires : 10 par 10 minutes, 1000 caractères maximum ;
  - emails (activation, mot de passe oublié) : 5 par heure par IP.
- **Taille des photos** non vérifiée côté serveur : → vérification réelle
  (5 Mo pour un signalement, 2 Mo pour une photo de profil), contrôle que le
  fichier est un vrai JPG/PNG (Pillow), redimensionnement (1600 px / 400 px)
  et **suppression des métadonnées EXIF** (dont la position GPS du téléphone).

Fichiers utilitaires ajoutés : `UrbanAlert/limitation.py` (limites de débit),
`UrbanAlert/images.py` (contrôle des photos), `utilisateurs/permissions.py`
(décorateurs `moderateur_requis` et `administrateur_requis`).

## 3. Sécurité — niveau moyen

- **Rôles réels** : avant, seul `is_superuser` donnait accès à l'administration.
  Les rôles de la table `Role` (vide jusqu'ici) sont maintenant créés et
  utilisés :
  - **Modérateur** : tableau de bord, signalements, modération, statistiques,
    rapports PDF ;
  - **Administrateur** (ou superutilisateur) : tout cela + gestion des comptes.
    Un administrateur ne peut pas modifier ni désactiver un superutilisateur.
- **Anonymat** : le formulaire explique clairement qu'un signalement
  « anonyme » fait par un utilisateur connecté reste lié à son compte, visible
  seulement par l'équipe de modération.
- **Comptes** :
  - confirmation de l'email à l'inscription (lien valable une seule fois) ;
  - « Mot de passe oublié ? » sur la page de connexion ;
  - email unique (insensible à la casse) ;
  - téléphone guinéen validé (`620000000`, `+224620000000`… ; « abc » refusé).
- **Content-Security-Policy** (fonction intégrée à Django 6) : le navigateur
  n'exécute que les scripts du site portant le *nonce* de la page. Les
  attributs `onclick=` / `onchange=` ont été remplacés par
  `static/js/urbanalert.js` (`data-confirmation`, `data-envoi-auto`).
- **Bibliothèques hébergées localement** (Bootstrap, Font Awesome, Leaflet,
  Chart.js, police Inter) dans `static/vendor/` : plus aucun CDN externe
  (voir `static/vendor/LISEZMOI.md`).
- **Production** (`DEBUG=False`) : redirection HTTPS, cookies sécurisés, HSTS
  (durée réglable dans le `.env`), `STATIC_ROOT` + WhiteNoise pour servir les
  fichiers statiques compressés. `python manage.py check --deploy` ne signale
  plus que les 2 options HSTS volontairement laissées désactivées.

## 4. Bugs fonctionnels

- **Statut initial manquant** : si le statut « en attente » n'existait pas,
  soumettre un signalement plantait. → la migration
  `signalements/0003_statuts_obligatoires` crée les 4 statuts, et la vue
  affiche un message au lieu de planter.
- **Enregistrement partiel** : signalement, historique et photo sont
  maintenant enregistrés ensemble (`transaction.atomic`).
- **Signalements rejetés** visibles publiquement et comptés dans le taux de
  résolution → masqués (liste, détail, carte, API, accueil) et exclus du calcul.
- **Messages d'erreur sans couleur** (`alert-error` n'existe pas dans
  Bootstrap) → `MESSAGE_TAGS` dans `settings.py`.
- **Performance** : la liste faisait 45 requêtes SQL pour 41 signalements.
  → 5 requêtes fixes, quel que soit le nombre de signalements, et **pagination**
  (12 par page côté public, 20 côté administration). Les statistiques et le
  tableau de bord utilisent des agrégations au lieu de boucles de requêtes.
- **Code mort supprimé** : `accueil/templates/accueil/connexion.html` et
  `inscription.html` (doublons), 2 fichiers CSS jamais chargés, le décorateur
  `admin_requis` copié dans 3 fichiers, et les dépendances inutilisées
  (`djangorestframework`, `django-crispy-forms`, `crispy-bootstrap5`,
  `python-dotenv`, `requests` et ses dépendances).

## 5. Design / ergonomie

- **Accueil** : titre raccourci (« Signaler un problème à Conakry, c'est
  facile. »), fautes corrigées (« platforme », « neufs »), taille de police
  fluide : le bouton « Signaler maintenant » est visible sans défiler sur
  téléphone. Classe invalide `opacity-30` corrigée.
- **Carte sur mobile** : le panneau de filtres recouvrait toute la carte ; il
  est maintenant replié dans une barre « Filtres » qu'on déplie au toucher.
- **Bouton « S'inscrire »** : vert plein au lieu d'un contour qui semblait
  désactivé.
- **Filtres de la liste** : les champs de date ne sont plus tronqués
  (2 lignes de filtres sur ordinateur).
- **Badge URGENCE** : affiché seulement si l'urgence est encore ouverte
  (plus sur les signalements résolus ou rejetés). Le bouton d'urgence du
  formulaire est désormais clairement « non » par défaut.
- **Pied de page** : année automatique au lieu de « 2024-2025 ».
- **Accessibilité** : `aria-label` sur les boutons qui n'ont qu'une icône.

---

## Tests ajoutés (36)

| Fichier | Ce qui est vérifié |
|---|---|
| `signalements/tests.py` | XSS, API 400, coordonnées GPS, soumission anonyme + photo réduite, honeypot, faux fichier image, limite anti-spam, rejetés masqués, nombre de requêtes constant + pagination |
| `utilisateurs/tests.py` | Inscription + lien d'activation, email en double, téléphone invalide, blocage après 5 échecs, redirection `next` sûre, déconnexion POST, mot de passe oublié, accès par rôle, protection des superutilisateurs, réactivation POST |
| `moderation/tests.py` | Journal conservé après suppression, type d'action refusé, motif obligatoire, redirections sûres, suppression de commentaire POST, longueur et limite des commentaires |
| `rapports/tests.py` | PDF inaccessibles aux visiteurs et citoyens, accessibles aux administrateurs |

---

## À savoir

- Les limites anti-spam utilisent le cache de Django. Par défaut il est en
  mémoire, propre à chaque processus : en production avec plusieurs
  processus, configurer un cache partagé (Redis ou base de données).
- L'adresse IP est lue dans `REMOTE_ADDR` (jamais dans `X-Forwarded-For`,
  falsifiable). Derrière un proxy (nginx), configurer le proxy pour qu'il
  transmette la vraie IP dans `REMOTE_ADDR` (voir `UrbanAlert/limitation.py`).
- La photo de profil existante (≈ 5 Mo) n'a pas été recompressée ; seules
  les nouvelles photos le sont.

## Reste à faire (non traité dans cette session)

- Interdire de voter pour son propre signalement (7 votes sur 12 en base sont
  des auto-votes).
- Refuser les coordonnées GPS hors de Conakry (le signalement n°8 est en mer).
- Encadrer les changements de statut (ex. : impossible de repasser de
  « résolu » à « en attente » sans motif).
- En base : 1 email utilisé par 2 comptes (à fusionner ou corriger à la main) ;
  l'application se connecte avec le superutilisateur `postgres` (créer un
  utilisateur PostgreSQL dédié avec des droits limités) ; index en double sur
  le champ `quartier`.
