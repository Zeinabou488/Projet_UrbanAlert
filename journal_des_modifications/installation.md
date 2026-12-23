# Installation, lancement et tests

Tout ce qu'il faut faire après un `git pull` pour avoir le projet qui tourne.

---

## 1. Prérequis

| Outil | Version | Vérifier avec |
|---|---|---|
| Python | 3.12 | `python --version` |
| PostgreSQL | base `alert` | `psql -l` |
| **Node.js** | **22.22 ou plus récent, ou 24.15 ou plus récent** (exigé par Angular 22) | `node --version` |
| ffmpeg (facultatif) | toute version | `ffmpeg -version` |

Node n'était pas nécessaire avant la refonte. Sur le poste d'Ibrahima, Node 24
est installé dans `~/.local/bin` (sans droits administrateur).

ffmpeg ne sert qu'à `generer_demo`, pour fabriquer les vidéos de
démonstration (lot 4 bis) ; sans lui, la démo se fait sans vidéo. Le site
contrôle les vidéos envoyées sans ffmpeg (`sudo apt install ffmpeg` pour
l'avoir).

## 2. Côté Django

```bash
python -m venv env && source env/bin/activate     # si le venv n'existe pas encore
pip install -r requirements.txt
cp UrbanAlert/.env.example UrbanAlert/.env          # une seule fois, puis le remplir
cd UrbanAlert
python manage.py migrate
```

**Après le `git pull` de la refonte des services**, `migrate` applique 8
migrations : nouvelles catégories et sous-catégories (reprise automatique
des anciens signalements), quartiers de Conakry, rôle « Agent de service »
(devenu « Administrateur de service » au lot 6, voir
[roles-et-file.md](roles-et-file.md)),
notifications. Faire d'abord une sauvegarde :

```bash
mkdir -p sauvegardes && pg_dump -Fc -U postgres -f sauvegardes/alert-$(date +%F).dump alert
```

**Après le `git pull` des missions et signaleurs certifiés** (lot 5),
`migrate` applique 5 migrations, dont la nouvelle application `missions`
(voir [missions-et-certifies.md](missions-et-certifies.md)). Rien à
recalculer ; relancer `npm run build` pour les nouvelles pages.

Le dossier `sauvegardes/` est ignoré par git (il contient des données
personnelles). Le dossier `UrbanAlert/prive/` (rapports PDF, vidéos des
signalements) l'est aussi : il est servi seulement par des vues qui vérifient
les droits. Pour revenir en arrière :
`pg_restore --clean -U postgres -d alert sauvegardes/<fichier>.dump`.

Il n'y a plus de fichiers `fixtures` à charger : catégories, sous-catégories,
statuts, rôles et quartiers sont créés par les migrations.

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
(`/api/`), les photos (`/media/`) et l'administration technique de Django
(`/console-django/`, adresse réglable par `ADMIN_URL`). Au quotidien, tout se
gère depuis l'espace **Gestion** du site.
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
recharge la page. Le serveur Angular transmet `/api/`, `/media/`,
`/console-django/` et `/static/` à Django (fichier `frontend/proxy.conf.mjs` ;
si `ADMIN_URL` est changé, lancer `DJANGO_ADMIN=<adresse> npm start`).

Si Django tourne sur un autre port :

```bash
DJANGO_PORT=8001 npm start
```

## 5. Tests

```bash
cd UrbanAlert && python manage.py test               # 189 tests Django
```

```bash
cd frontend && npx ng test --watch=false             # 31 tests Angular
```

- Les tests Django créent puis détruisent une base `test_alert`. Si une
  ancienne base de test traîne, ajouter `--noinput` pour la recréer.
- `npm test` (sans option) lance les tests Angular en mode « surveillance »
  (ils se relancent à chaque modification).

## 6. Commandes utiles

| Commande | Rôle |
|---|---|
| `python manage.py createsuperuser` | Créer le premier compte administrateur (superutilisateur) |
| `python manage.py alerter_retards` | Prévenir les services de leurs nouveaux retards et envoyer le récapitulatif aux administrateurs (à lancer **une fois par jour**) |
| `python manage.py alerter_retards --simulation` | Voir ce qui serait envoyé, sans rien envoyer |
| `python manage.py confirmer_resolutions` | Confirmer les réparations dont les 7 jours de vérification par les habitants sont passés sans contestation, et payer les +3 points (à lancer **une fois par jour**, voir [reparation-confirmee.md](reparation-confirmee.md)) |
| `python manage.py resume_quotidien` | Lot 8 : envoyer le **résumé de la veille** à chaque administrateur de service (son service) et à l'administrateur général (toute la plateforme), dans les notifications ; jamais deux fois le même (à lancer **chaque matin** ; `--simulation` pour voir sans envoyer, `--jour AAAA-MM-JJ` pour un autre jour ; voir [administration.md](administration.md)) |
| `python manage.py changepassword <nom>` | Changer le mot de passe d'un compte |
| `python manage.py nettoyer_donnees` | Simulation du nettoyage des données (voir [base-de-donnees.md](base-de-donnees.md)) |
| `python manage.py nettoyer_donnees --appliquer` | Appliquer ce nettoyage |
| `python manage.py check --deploy` | Vérifier les réglages de production |
| `python manage.py generer_demo` | **Développement seulement :** comptes de test, environ 600 signalements d'août à décembre 2026 et 6 missions (voir [donnees-de-demonstration.md](donnees-de-demonstration.md)) |
| `python manage.py generer_demo --supprimer` | Retirer ces données de démonstration |

Les comptes des agents de service **ne se créent pas en ligne de
commande** : l'administrateur général les crée depuis le site, dans
**Gestion › Comptes › Créer un compte** (ou le lien « Créer son compte » du
tableau de bord). Voir [categories-et-services.md](categories-et-services.md).

### Tâches quotidiennes (production)

Exemple de tâches planifiées (`crontab -e`), tous les jours à 7 h :

```
0 7 * * * cd /chemin/vers/UrbanAlert && ../env/bin/python manage.py alerter_retards
5 7 * * * cd /chemin/vers/UrbanAlert && ../env/bin/python manage.py confirmer_resolutions
10 7 * * * cd /chemin/vers/UrbanAlert && ../env/bin/python manage.py resume_quotidien
```

## 7. Réglages du `.env`

Voir `UrbanAlert/.env.example`. Nouveaux réglages, tous facultatifs en
développement :

| Réglage | Rôle | Par défaut |
|---|---|---|
| `SITE_URL` | Adresse du site dans les liens des emails | `http://localhost:8000` |
| `ADMIN_URL` | Adresse de l'administration Django | `console-django/` |
| `CACHE_URL` | Cache partagé (anti-spam, anti brute-force) ; **obligatoire en production** avec plusieurs processus : `dbcache://urbanalert_cache` puis `python manage.py createcachetable` | Mémoire du processus |
| `SMS_SIMULES` | Rémunération (lot 4) : le code de vérification du téléphone s'affiche à l'écran au lieu d'un SMS. **Jamais en production** : sans passerelle SMS, la vérification y répond « pas encore disponible » | Vrai si `DEBUG=True`, sinon faux |

## 8. Emails en développement

Par défaut, les emails (activation du compte, mot de passe oublié,
confirmation d'une nouvelle adresse, notifications) ne sont pas envoyés :
ils s'affichent dans le terminal de `runserver`. Copier le lien affiché dans
le navigateur. Chaque utilisateur peut couper les emails de notification
dans son profil (les notifications restent visibles sur le site). En
production, définir dans le `.env` :
`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` et les
paramètres SMTP.
