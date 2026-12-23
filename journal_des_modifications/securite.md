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
| Rapports PDF téléchargeables par n'importe qui via `/media/` | Stockés dans `UrbanAlert/prive/`, hors de `/media/`, servis seulement à l'espace de gestion par `/api/gestion/rapports/<id>/pdf/` |
| Migrations non versionnées, `reportlab` absent des dépendances | Migrations dans le dépôt, `requirements.txt` complet |

## 1 bis. Failles du pen test du 14 décembre, corrigées

Le détail (preuves, gravité) est dans [bilan-et-audit.md](bilan-et-audit.md) § 3.

| Faille | Correction | Où |
|---|---|---|
| Image de 13 000 × 13 000 pixels qui sature la mémoire | Dimensions lues avant le décodage, refus au-delà de 40 millions de pixels | `UrbanAlert/images.py` |
| Changer d'email sans le confirmer | Nouvelle adresse « à confirmer », lien signé valable 3 jours, l'ancienne reste active jusque-là | `utilisateurs/services.py`, `/compte/email/<jeton>` |
| Priorité et urgence choisies par n'importe qui | Le citoyen ne les envoie plus ; le serveur les ignore | `signalements/forms.py` |
| Django 6.0.4 | 6.0.11 | `requirements.txt` |
| Description sans limite | 3 000 caractères | `signalements/forms.py` |
| Votes en rafale → erreurs 500 | Doublon intercepté ; 30 votes par minute | `api/vues_publiques.py` |
| `"false"` compris comme vrai | Booléens lus strictement | `api/outils.py` |
| Masquage de commentaire sans trace | Motif obligatoire, journalisé | `moderation/` |
| Auteur anonyme démasqué par son commentaire | « L'auteur du signalement » | `api/serialiseurs.py` |
| Administration à `/admin/` | `/console-django/`, réglable par `ADMIN_URL` | `UrbanAlert/urls.py` |
| Anti-spam en mémoire du processus | `CACHE_URL` pour un cache partagé en production | `settings.py` |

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
  - **Citoyen** : signaler, soutenir, commenter ;
  - **Agent de service** (terrain, lot 6) et **Administrateur de service**,
    tous deux rattachés à une catégorie par `Utilisateur.service` : espace de
    gestion limité à leur service ; ils consultent les autres en lecture
    seule et ne voient pas les coordonnées d'un auteur anonyme. Sans service,
    pas d'accès à la gestion. Ils **ne peuvent pas créer de signalement** :
    le serveur refuse l'envoi (403, code `interdit`) et la garde Angular
    `pasAgent` les renvoie vers la gestion depuis `/signaler` et
    `/mes-signalements`. L'agent n'agit que sur un dossier **libre ou à
    lui** (403 « Ce dossier est pris en charge par … ») et seulement pour
    en cours, résolu, prise en charge et « Je suis sur place » ; tout le
    reste est réservé à l'administrateur du service (403 « Cette action est
    réservée à l'administrateur du service. ») ; délais, statistiques,
    rapports et équipe passent par le niveau d'accès `responsable`. Un
    administrateur de service ne gère que les agents de son service ;
  - **Administrateur général** (ou superutilisateur) : tous les services,
    création et gestion des comptes. Seul un superutilisateur peut nommer un
    administrateur. Un administrateur ne peut ni modifier ni désactiver un
    superutilisateur, ni se désactiver lui-même.
- Le rôle « Modérateur » a été remplacé par « Agent de service » (migration
  `utilisateurs.0004`), puis les comptes de service sont devenus
  « Administrateur de service » (migration `utilisateurs.0009`, lot 6).
- **Mot de passe provisoire** (lot 6) : un compte créé par un administrateur
  (agent, administrateur de service) reçoit un mot de passe fabriqué par le
  serveur (`secrets`, 3 groupes de 4 caractères), montré une seule fois.
  Tant qu'il n'est pas remplacé, toute route de l'API qui demande une
  connexion répond 403 `mot_de_passe_provisoire`, sauf la session, la
  déconnexion et le changement de mot de passe (paramètre `provisoire=True`
  du décorateur `@api`). Le nouveau doit être différent du provisoire.
- **« Je suis sur place »** : la position envoyée est vérifiée par le
  serveur (moins de 200 m du signalement) ; elle n'est pas enregistrée,
  seule la distance figure au journal.
- Toute action hors de son service est refusée par le serveur (403,
  `hors_service`) ; un signalement est verrouillé pendant qu'on change son
  statut, pour que deux agents ne s'écrasent pas.
- Les droits sont vérifiés **côté serveur** sur chaque route de l'API. Les
  gardes Angular (`frontend/src/app/core/gardes.ts`) ne servent qu'au
  confort : rediriger tout de suite au lieu d'afficher une page vide.
- Confirmation de l'email à l'inscription (lien à usage unique, valable 3 jours).
- Mot de passe oublié par email ; la réponse est la même que l'adresse existe
  ou non (on ne révèle pas quels emails sont inscrits).
- Email unique (sans tenir compte des majuscules), téléphone guinéen validé.
- Changement d'adresse email : confirmé par un lien envoyé à la nouvelle
  adresse ; tant qu'il n'est pas cliqué, l'ancienne reste celle du compte.
- **Anonymat** : un signalement « anonyme » d'un utilisateur connecté reste lié
  à son compte, visible seulement par l'administrateur général. L'API
  publique n'envoie jamais l'auteur d'un signalement anonyme, même quand il
  commente son propre signalement (tests dédiés).
- **Sujets sensibles** (ex. cas suspects de maladie contagieuse, racket) :
  jamais publiés ; seuls l'auteur, le service et l'administrateur les voient.

## 5. Limites anti-abus

| Quoi | Limite |
|---|---|
| Connexion | Blocage 15 min après 5 échecs sur un compte, ou 20 depuis une même adresse IP (429) |
| Signalements | 5 par heure sans compte (par IP), 20 par heure avec compte ; champ piège invisible contre les robots |
| Commentaires | 10 par 10 minutes, 1000 caractères maximum |
| Votes (soutiens) | 30 par minute |
| Changement d'adresse email | Limité comme les autres emails |
| Emails (activation, mot de passe oublié) | 5 par heure par IP |

- Code : `UrbanAlert/UrbanAlert/limitation.py`.
- Les limites utilisent le cache de Django, en mémoire par défaut. En
  production avec plusieurs processus, définir `CACHE_URL` dans le `.env`
  (`dbcache://urbanalert_cache` puis `python manage.py createcachetable`, ou
  Redis).
- L'adresse IP est lue dans `REMOTE_ADDR`, jamais dans `X-Forwarded-For`
  (falsifiable). Derrière nginx, faire transmettre la vraie IP.

## 6. Photos

- Vérification côté serveur (`UrbanAlert/UrbanAlert/images.py`) : taille
  maximale (5 Mo par photo de signalement, 2 Mo pour un profil), **40 millions
  de pixels au plus, vérifiés avant de décoder l'image**, vrai fichier
  JPG, PNG ou **WebP** (le WebP est converti en JPG), redimensionnement
  (1600 px / 400 px) et **suppression des métadonnées EXIF**, dont la position
  GPS du téléphone.
- Jusqu'à 4 photos par signalement, et jusqu'à 4 photos « après » envoyées
  par le service à la résolution (mêmes contrôles).
- En plus, Angular réduit les photos dans le navigateur avant l'envoi
  (1600 px, JPEG) : l'envoi est plus rapide sur une connexion mobile. Le
  contrôle serveur reste la vraie protection.

## 7. En-têtes de sécurité

- **Content-Security-Policy** (intégrée à Django 6) :
  - scripts : uniquement ceux servis par le site ;
  - images : le site, les aperçus (`data:`, `blob:`) et les fonds de carte
    `https://tile.openstreetmap.org` et, depuis le lot 7, la photo
    satellite `https://server.arcgisonline.com` (bouton « Satellite ») ;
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

## 9. Journal des actions

Supprimer un signalement effaçait aussi son historique de modération.
Maintenant le journal garde le numéro et le titre du signalement
(`SET_NULL`) et enregistre qui a fait quoi : rejet, suppression, priorité,
transfert, doublon, masquage et affichage d'un commentaire. Le motif est
obligatoire pour le rejet, la suppression, le transfert et le masquage.

## 10. Administration Django

L'administration technique de Django est à `/console-django/` (réglable par
`ADMIN_URL`) pour ne pas être trouvée par les robots qui visent `/admin/`.
Elle n'est pas nécessaire au quotidien : comptes, délais et signalements se
gèrent depuis l'espace **Gestion** du site. Reste à faire en production :
limiter son accès (adresse IP, VPN) et ajouter une double authentification.

## 11. Rémunération simulée (lot 4)

Détail dans [remuneration-simulee.md](remuneration-simulee.md). Aucun argent
réel ni service extérieur, mais les protections sont déjà celles d'un vrai
paiement :

- **Seul l'administrateur général** valide, refuse ou règle les paiements
  (403 pour un agent de service) ; les comptes des
  services n'ont pas de portefeuille.
- **Code du téléphone** : 6 chiffres, valable 10 minutes, 5 essais, un
  nouveau code au plus par minute ; seule une **empreinte** du code est en
  base. Un défaut trouvé par les tests est corrigé : le refus d'un mauvais
  code annulait aussi l'essai compté, donc les essais étaient illimités.
- Le code n'est renvoyé par l'API (« SMS simulé ») que si **`SMS_SIMULES`**
  est vrai, ce qui n'est le cas par défaut qu'avec `DEBUG=True`. En
  production, la vérification répond « pas encore disponible » tant qu'il
  n'y a pas de passerelle SMS.
- **Un numéro vérifié = un seul compte** (contrainte en base) ; changer de
  numéro retire la vérification.
- **Une seule demande en attente** par citoyen et **montant = points ×
  valeur** : contraintes en base. Les demandes sont traitées sous verrou
  (deux validations simultanées ne paient pas deux fois, deux demandes
  simultanées ne réservent pas deux fois les mêmes points).
- Paiement **bloqué** si la fiabilité tombe sous le minimum, si le compte
  est désactivé, si le numéro n'est plus vérifié, si les points ne couvrent
  plus la demande ou si le budget du mois est épuisé. L'alerte « toujours
  le même agent » est affichée sans rien bloquer (Q15).
- Relevé PDF : seulement pour soi, numéro masqué (`620 •• •• 56`).
- Demandes et réglages en lecture seule dans l'administration Django (pas
  de suppression).

## 12. Dégâts causés par un tiers et vidéos (lot 4 bis)

Détail dans [degats-et-conduites.md](degats-et-conduites.md).

- **Plaque, date des faits et récit** ne sont envoyés qu'à l'auteur et au
  service qui traite le signalement : ni le public, ni les agents des
  autres services (lecture seule), ni la page Transparence (des totaux
  seulement). Le dossier PDF qui les contient est réservé au service et à
  l'administration, et porte la mention « à ne pas publier ».
- **Vidéos contrôlées sur le serveur** sans ffmpeg (aucun programme externe
  lancé sur un fichier envoyé) :
  - en-tête MP4, MOV ou 3GP vérifié ;
  - durée lue dans le fichier (60 secondes au plus) ;
  - 45 Mo au plus ;
  - nom aléatoire ;
  - **position GPS, titre, date et modèle du téléphone effacés**.

  Les boîtes de métadonnées (`udta`, `meta`, `uuid`) sont remplies de zéros
  sur place, ce qui laisse la vidéo lisible.
- **Vidéos privées par défaut**, rangées dans `prive/videos/` (hors de
  `/media/`, ignoré par git). Elles sont servies seulement par
  `/api/signalements/<id>/video/`, qui vérifie les droits à chaque morceau
  et répond 404 plutôt que 403 (on ne révèle pas qu'une vidéo existe). Elles
  sont publiques seulement après validation par un agent du service, et
  jamais pour un signalement sensible. Réponses en `nosniff`.
- CSP : `media-src 'self' blob:` pour l'aperçu de la vidéo choisie dans le
  formulaire. Rien d'extérieur n'est autorisé.
- **Suivi, publication d'une vidéo, réponse du service et masquage** :
  réservés au service qui traite le signalement (403 pour un autre
  service) et journalisés. Seul l'administrateur général masque une réponse
  du service, avec un motif. L'identification du responsable, qui paie
  +10 points, ne peut plus être retirée ; elle ne peut être déclarée que si
  l'auteur a indiqué une cause.
- Cause, vidéos et réponses sont en lecture seule dans l'administration
  Django : on agit depuis l'espace de gestion, qui applique les règles.

## 13. Missions et signaleurs certifiés (lot 5)

Détail dans [missions-et-certifies.md](missions-et-certifies.md).

- **Qui fait quoi** : un agent publie, valide et clôture les missions de
  **son service** seulement (403 pour un autre service, 404 pour un numéro
  inconnu) ; l'administrateur général agit sur toutes. **Seul
  l'administrateur général** certifie, refuse ou retire une certification.
  Les comptes des services ne prennent pas de place et ne sont jamais
  certifiés.
- **Pas de points sans contrôle** : le bonus n'est versé qu'après la
  validation d'un agent, une seule fois par signalement, et jamais pour un
  signalement rejeté ou retiré. Au-delà de l'objectif, la validation est
  refusée : le budget d'une mission est borné.
- **Pas de dépassement à deux clics** : places, validations et décisions de
  certification verrouillent la ligne en base (`select_for_update`) ; deux
  agents qui valident en même temps ne dépassent pas l'objectif, deux
  citoyens ne prennent pas la dernière place ensemble.
- **Un envoi pour une mission est vérifié sur le serveur** : place prise,
  mission ouverte, type accepté, repère dans le cercle (distance calculée
  sur le serveur, pas seulement sur la carte).
- **Anonymat** : la liste publique et la fiche d'une mission ne disent
  jamais qui participe. Dans le tableau de suivi, un envoi **anonyme** ne
  montre pas son auteur à l'agent ; seul l'administrateur général le voit,
  comme pour les autres signalements.
- **Attestation PDF** : produite à la demande, pour le citoyen certifié
  seulement (403 sinon), sans adresse ni téléphone.
- **Certification suspendue** dès que la fiabilité repasse sous 95 % : les
  avantages s'arrêtent tout de suite, sans action de l'administration.
- Missions, places, envois et certifications sont en **lecture seule** dans
  l'administration Django : on agit depuis l'espace de gestion, qui applique
  les règles et prévient les citoyens.

## 14. Confort de la file (lot 6 bis)

Détail dans [confort-de-la-file.md](confort-de-la-file.md).

- **Un dossier n'est affecté qu'avec l'accord de l'agent** : l'administrateur
  propose, l'agent accepte. Pendant une proposition, personne d'autre ne
  peut agir sur un dossier libre ; après un refus, les agents ne peuvent
  pas le prendre tant que l'administrateur n'a pas décidé. Le serveur le
  vérifie (`peut_traiter`, `raison_blocage`), pas seulement l'interface.
- **Seuls des agents actifs du service** reçoivent une proposition ;
  l'administrateur du service et l'administrateur général ne prennent plus
  de dossier (403).
- **Notes de l'équipe privées** : jamais dans l'API publique ; dans la
  gestion, `notes: null` pour un autre service ; une note d'un autre service
  répond 404 (on ne confirme pas qu'elle existe). Seul l'auteur la corrige ;
  l'administrateur la supprime et l'auteur en est prévenu. 1 000 caractères,
  200 notes par dossier.
- **Réponses types** : modifiées seulement par l'administrateur du service
  (ou général) ; 404 pour celles d'un autre service ; 30 par usage au plus.
  Les repères sont remplacés dans le navigateur, sans jamais exécuter de
  code : le texte reste du texte.
- **Actions groupées** : 50 dossiers au plus ; chaque dossier passe par les
  mêmes contrôles que l'action seule (un dossier refusé n'arrête pas les
  autres, il est renvoyé dans `echecs` avec sa raison).
- **Export CSV** : seulement ce que le compte voit déjà dans la file,
  5 000 lignes au plus, **sans l'identité ni le contact de l'auteur** ; les
  textes qui commencent par `=`, `+`, `-`, `@` sont neutralisés contre
  l'injection de formules dans un tableur.
- **Feuille de tournée** : 40 arrêts au plus, seulement des dossiers que le
  compte peut consulter ; le QR code mène à la fiche de gestion, qui exige
  d'être connecté avec un compte du service.

## 15. Citoyens et revue des droits (lot 7)

Détail dans [citoyens-et-revue.md](citoyens-et-revue.md).

- **Droits vérifiés par le serveur**, pas seulement cachés dans
  l'interface : « Moi aussi », suivre, alertes de quartier et profil public
  réservés aux habitants (403 code `citoyens`) ; « Je suis sur place »
  réservé aux agents ; « en cours » et « résolu » refusés à
  l'administrateur quand le service a un agent actif ; signalement refusé à
  l'administrateur général.
- **« Non, c'est toujours là »** : position du téléphone exigée à moins de
  200 m, motif obligatoire, simple avis après 2 refus en 90 jours, pause de
  30 jours après 3. Aucun point n'est retiré.
- **Profil public** : jamais les signalements **anonymes** (ni dans la
  liste, ni dans les compteurs), jamais l'email ni le téléphone ; 404 pour
  un compte de service, inactif ou masqué. L'habitant peut masquer son
  profil.
- **Recherche rapide** : seulement les signalements que le compte voit
  déjà (un numéro rejeté ou sensible n'est pas trouvé par un visiteur).
- **Alertes de quartier** : jamais pour un signalement sensible, jamais par
  email, 5 quartiers au plus.
- **Aperçu du lien** (WhatsApp, Facebook) : seulement pour un signalement
  public ; titre et description échappés (pas d'injection de HTML dans la
  page) ; aucune donnée sur l'auteur.
- **Position automatique** : demandée seulement sur téléphone ou si la
  permission est déjà accordée ; elle ne déplace jamais un repère déjà
  placé.

## 16. Administration (lot 8)

Détail dans [administration.md](administration.md).

- **Droits vérifiés par le serveur** : services, barème et réglages pour
  l'administrateur général seulement (403) ; annonces de travaux pour
  l'administrateur **de leur service** (ni agent ni habitant) ; journal et
  résumé pour les administrateurs, celui d'un service **forcé sur son
  service** quel que soit le filtre demandé.
- **Journal** : chaque action d'administration est écrite (comptes,
  agents, délais, services, barème, réglages, paiements, certifications,
  missions, annonces), **jamais un mot de passe** ; l'auteur d'un
  signalement anonyme reste caché, sauf pour l'administrateur général.
  Export CSV aux formules neutralisées, 5 000 lignes au plus.
- **Barème** : montants bornés (0 à 500), jamais rétroactif : un gain déjà
  versé ne change pas.
- **Services** : suppression refusée dès qu'un service a servi ; un type
  qui n'est plus proposé est refusé par le serveur au moment de l'envoi
  (pas seulement caché dans le formulaire).
- **Annonces** : zone dans Conakry, 90 jours au plus, textes bornés ;
  notifications sans email.
- **Carte de chaleur et palmarès** : seulement les signalements publics
  (jamais un sensible ou un rejeté) ; côté gestion, le périmètre du compte.
- **Open311** : lecture seule (POST refusé, 405), aucun nom de compte,
  ni plaque, ni vidéo, ni signalement sensible ou rejeté.
