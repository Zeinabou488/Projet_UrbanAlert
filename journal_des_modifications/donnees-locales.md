# Nettoyage : données, fichiers et code supprimés

Ce qui a été supprimé du projet, et pourquoi. Rien d'utile n'a été perdu :
chaque suppression est justifiée ci-dessous.

---

## 1. Données de la base locale (poste d'Ibrahima)

Ces opérations ne concernent que la base et le dossier `media/` de ce poste
(rien de cela n'est dans Git).

- `nettoyer_donnees --appliquer` :
  - 6 votes d'auteurs sur leur propre signalement supprimés ;
  - photo de profil réduite de 5,2 Mo à 15 Ko (400 px), métadonnées effacées.
- Compte **`ibrahim` supprimé** : il partageait son email avec `ibrazeina`,
  le compte administrateur conservé. Supprimés avec lui : ses 4 votes, son
  commentaire et sa photo de profil. Le signalement n°1 qu'il avait créé est
  conservé, sans auteur.
- Comptes restants : `alpha`, `hass`, `sory`, `ibrazeina` (superutilisateur).

Pendant les tests de la refonte, les essais ont été faits sur une **base
temporaire** (`manage.py testserver`, détruite à l'arrêt) : la vraie base n'a
pas été modifiée. Les deux fichiers créés par ces essais (une photo de test et
un PDF) ont été supprimés après vérification qu'aucune donnée réelle n'y
renvoyait.

## 2. Fichiers inutiles supprimés (hors Git)

- `Photo/` : copies identiques des photos déjà dans `media/signalements/`.
- `UrbanAlert/microsoft.gpg` : clé publique Microsoft, sans rapport avec le
  projet.
- Caches Python (`__pycache__`), recréés automatiquement.

## 3. Code supprimé avant la refonte (commit `fd48c9e`)

- Fichiers squelettes générés par Django et jamais remplis (`admin.py`,
  `models.py`, `tests.py`, `migrations/` vides dans `accueil`,
  `tableau_de_bord`, `localisation`, `interactions`).
- Méthodes jamais appelées dans `signalements/models.py` : `nombre_votes()`,
  `get_commune()`, `est_supprime`, `dans_la_corbeille()`.
- Pendant l'audit : doublons de gabarits de connexion/inscription, 2 fichiers
  CSS jamais chargés, le décorateur `admin_requis` copié dans 3 fichiers, et
  les dépendances inutilisées (`djangorestframework`, `django-crispy-forms`,
  `crispy-bootstrap5`, `python-dotenv`, `requests`).

## 4. Code supprimé par la refonte Angular

L'interface est maintenant entièrement dans `frontend/`. Tout ce qui
fabriquait des pages HTML côté Django a donc été retiré (72 fichiers) :

| Supprimé | Remplacé par |
|---|---|
| Applications `accueil` et `tableau_de_bord` (vues, URLs, gabarits) | Pages Angular `accueil` et `gestion` + `/api/accueil/`, `/api/gestion/...` |
| `views.py`, `urls.py` et `templates/` de `signalements`, `interactions`, `moderation`, `rapports`, `utilisateurs` | Application `api/` (JSON) + pages Angular |
| `templates/base.html` et `templates/partials/` | Coques Angular (`frontend/src/app/coque/`) |
| `static/js/urbanalert.js` | Composants Angular |
| `static/vendor/` (Bootstrap, Font Awesome, Leaflet, Chart.js, police Inter) | Paquets `npm` inclus dans le build (Leaflet, Chart.js, icônes Lucide, police Overpass) |
| `utilisateurs/permissions.py` (décorateurs pour les vues HTML) | Contrôle d'accès du décorateur `api()` dans `api/outils.py` |
| `tests.py` de `signalements`, `moderation`, `rapports` | `api/tests/` (101 tests aujourd'hui) |
| Réglage `MESSAGE_TAGS` (messages Bootstrap) | Notifications Angular |

**Conservé** : les modèles, les migrations, l'administration Django, les
formulaires (validation côté serveur), les gabarits d'emails
(`utilisateurs/templates/utilisateurs/emails/`) et la génération des PDF.

## 5. Supprimé par la refonte des services

| Supprimé | Remplacé par |
|---|---|
| `signalements/fixtures/categories_statuts.json` | Migrations `signalements.0007` et `0008` (9 catégories, 102 sous-catégories, statuts) |
| `localisation/fixtures/communes_quartiers.json` | Migration `localisation.0002_quartiers_conakry` |
| Rôle « Modérateur » | Rôle « Agent de service » rattaché à une catégorie |
| Champ priorité et case « urgence » du formulaire citoyen | Priorité de départ par sous-catégorie, urgence décidée par le service |
| Garde Angular `moderateur` | Garde `gestionnaire` (agent ou administrateur) |

**Signalement N° 9 « ih on obyuin,; »** : texte de test sans sens, conservé
en attendant la décision du binôme (le supprimer depuis la gestion si
personne n'en a besoin).

## Conservé volontairement hors Git

`CLAUDE.md` (consignes de travail), `.claude/` (réglages locaux de l'outil),
`maquettes/` (proposition « plateforme nationale »), `UrbanAlert/.env`
(secrets), `media/` (photos), `prive/` (rapports PDF), `sauvegardes/`
(copies de la base), `UrbanAlert/spa/` (interface construite) et
`frontend/node_modules/`.
