# Installation, lancement et tests

Tout ce qu'il faut faire après un `git pull` pour avoir le projet qui tourne.

---

## 1. Prérequis

| Outil | Version | Vérifier avec |
|---|---|---|
| Python | 3.12 | `python --version` |
| PostgreSQL | base `alert` | `psql -l` |
| **Node.js** | **22.22 ou plus récent, ou 24.15 ou plus récent** (exigé par Angular 22) | `node --version` |

Node n'était pas nécessaire avant la refonte. Sur le poste d'Ibrahima, Node 24
est installé dans `~/.local/bin` (sans droits administrateur).

## 2. Côté Django

```bash
python -m venv env && source env/bin/activate     # si le venv n'existe pas encore
pip install -r requirements.txt
cp UrbanAlert/.env.example UrbanAlert/.env          # une seule fois, puis le remplir
cd UrbanAlert
python manage.py migrate
```

- Le fichier `UrbanAlert/.env` contient le mot de passe de la base et la
  `SECRET_KEY`. Il ne doit **jamais** être commité (il est dans `.gitignore`).
- Sans `.env`, le serveur ne démarre pas.
- Base de données plus sûre (facultatif) : voir « Utilisateur PostgreSQL
  dédié » dans [base-de-donnees.md](base-de-donnees.md).

## 3. Côté interface (Angular)

```bash
cd frontend
npm install          # une fois, puis à chaque changement de package.json
npm run build        # construit l'interface dans UrbanAlert/spa/
```

- `UrbanAlert/spa/` est **généré** : il est dans `.gitignore`, chacun le
  reconstruit avec `npm run build`.
- Si on oublie cette étape, la page d'accueil de Django l'indique
  (« l'interface n'est pas encore construite »).

## 4. Lancer le site

### Mode simple : tout sur Django

```bash
cd UrbanAlert
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000/. Django sert l'interface construite, l'API
(`/api/`), les photos (`/media/`) et l'administration (`/admin/`).
Après une modification du code Angular, relancer `npm run build`.

### Mode développement : rechargement automatique

Deux terminaux :

```bash
cd UrbanAlert && python manage.py runserver            # terminal 1 (port 8000)
```

```bash
cd frontend && npm start                               # terminal 2 (port 4200)
```

Ouvrir http://localhost:4200/. Chaque modification d'un fichier Angular
recharge la page. Le serveur Angular transmet `/api/`, `/media/`, `/admin/`
et `/static/` à Django (fichier `frontend/proxy.conf.mjs`).

Si Django tourne sur un autre port :

```bash
DJANGO_PORT=8001 npm start
```

## 5. Tests

```bash
cd UrbanAlert && python manage.py test               # 62 tests Django
```

```bash
cd frontend && npx ng test --watch=false             # 6 tests Angular
```

- Les tests Django créent puis détruisent une base `test_alert`. Si une
  ancienne base de test traîne, ajouter `--noinput` pour la recréer.
- `npm test` (sans option) lance les tests Angular en mode « surveillance »
  (ils se relancent à chaque modification).

## 6. Commandes utiles

| Commande | Rôle |
|---|---|
| `python manage.py createsuperuser` | Créer un compte administrateur |
| `python manage.py changepassword <nom>` | Changer le mot de passe d'un compte |
| `python manage.py nettoyer_donnees` | Simulation du nettoyage des données (voir [base-de-donnees.md](base-de-donnees.md)) |
| `python manage.py nettoyer_donnees --appliquer` | Appliquer ce nettoyage |
| `python manage.py check --deploy` | Vérifier les réglages de production |

## 7. Emails en développement

Par défaut, les emails (activation du compte, mot de passe oublié) ne sont
pas envoyés : ils s'affichent dans le terminal de `runserver`. Copier le
lien affiché dans le navigateur. En production, définir dans le `.env` :
`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` et les
paramètres SMTP.
