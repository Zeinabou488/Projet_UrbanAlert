# Bilan du projet et audit

État d'UrbanAlert, résultats du pen test, et pistes d'amélioration.
Cette fiche est réécrite à chaque nouveau bilan.

- **Dernier bilan :** 14 décembre 2026, branche `refonte-angular`
- **Méthode :** relecture de tout le backend ; attaques réelles sur un
  serveur de test jetable (port 8002, base temporaire supprimée ensuite,
  aucune donnée réelle touchée) ; revue de l'accessibilité et des parcours
  dans le navigateur.

---

## 1. Ce qui est fait

| Partie | Contenu | Tests |
|---|---|---|
| **Backend Django 6** | API JSON (30 routes), comptes avec confirmation par email, workflow des statuts en base, GPS limité à Conakry, pas d'auto-vote, corbeille restaurable, journal de modération, rapports PDF privés, statistiques | 62 tests, OK |
| **Sécurité** | CSRF, CSP stricte, cookies HttpOnly + SameSite, anti brute-force, anti-spam, photos réencodées sans métadonnées GPS | Pen test : 54 points résistent sur 64 (§ 2) |
| **Interface Angular 22** | Site public (accueil, liste + carte, détail, formulaire en 4 étapes, carte plein écran, comptes) ; espace de gestion (tableau de bord, traitement, statistiques, rapports, utilisateurs) ; animations ; ordinateur et téléphone | 6 tests, OK |
| **Données** | Nettoyage des données existantes, commande `nettoyer_donnees` | — |
| **Maquette** | Direction « plateforme nationale » (`maquettes/`, hors git) | En attente de validation |

⚠️ **Rien de la refonte Angular n'est encore commité** : 97 fichiers
modifiés n'existent que sur un seul ordinateur. Le binôme ne voit pas ce
travail, et une panne de disque le ferait perdre. C'est la première chose
à régler.

## 2. Pen test : ce qui a résisté

| Attaque | Résultat |
|---|---|
| Lire `.env`, `settings.py`, `.git/config` ou les rapports privés par l'URL | Refusé |
| Envoyer une requête sans jeton CSRF | Refusé (403) |
| Deviner un mot de passe | Bloqué après 5 essais, même avec le bon mot de passe |
| Ouvrir l'espace de gestion en visiteur, citoyen ou modérateur (pour les comptes) | Refusé (401 / 403) |
| Se donner un rôle d'administrateur depuis son profil | Ignoré |
| Forcer le statut, l'auteur ou la date d'un signalement | Ignoré |
| XSS dans un titre ou un commentaire | Stocké, mais affiché comme du texte (Angular) |
| Supprimer le commentaire d'un autre, voir ou commenter un signalement rejeté d'un autre | Refusé |
| Photo SVG, HTML déguisé en JPG, polyglotte JPG + script | Refusée ou nettoyée |
| GPS à Paris, `NaN`, position incomplète | Refusé |
| Lien de réinitialisation piégé (en-tête `Host` falsifié) | Refusé |
| Savoir si un email a un compte (mot de passe oublié) | Même réponse dans tous les cas |
| Spam de signalements anonymes | Bloqué au 6e en une heure |
| Compte désactivé encore connecté | Déconnecté aussitôt |

## 3. Pen test : failles trouvées

| Gravité | Faille | Preuve | Correction proposée |
|---|---|---|---|
| **Moyenne** | **Image piégée qui sature la mémoire** | Un PNG de 518 Ko (13 000 × 13 000 pixels) est accepté et fait monter le serveur à **1,5 Go** de mémoire | Refuser au-delà de 40 millions de pixels, avant de décoder l'image |
| **Moyenne** | **Changer d'email sans le confirmer** | `email_verifie` reste vrai après le changement. On peut prendre l'adresse d'un autre, et le lien « mot de passe oublié » part vers la nouvelle adresse | Repasser `email_verifie` à faux et renvoyer un lien, ou garder l'ancienne adresse jusqu'à confirmation |
| **Moyenne** | **N'importe qui choisit priorité élevée + urgence** | Un visiteur anonyme peut envoyer un signalement en tête de l'accueil (« à la une ») et gonfler les urgences du tableau de bord | Le citoyen indique seulement « danger immédiat ? ». Priorité et urgence sont confirmées par un modérateur |
| **Moyenne** | **Django en retard** | 6.0.4 installé alors que la 6.0.11 existe (7 versions de correctifs) | Mettre à jour `requirements.txt` et réinstaller |
| Faible | Description sans limite de longueur | 1 Mo de texte accepté | 3 000 caractères maximum |
| Faible | Votes en rafale → erreurs serveur | 5 erreurs 500 sur 24 votes simultanés (double-clic, réseau lent) | Intercepter le doublon et répondre normalement |
| Faible | « false » envoyé en texte compris comme vrai | Masquer un commentaire ou réactiver un compte avec `"false"` fait l'inverse | Lire les booléens strictement |
| Faible | Masquage de commentaire non journalisé | Aucune trace de qui a masqué quoi | Ajouter l'action au journal de modération |
| Faible | Signalement anonyme démasqué | Si l'auteur commente son propre signalement anonyme, son nom apparaît | Afficher « l'auteur du signalement » |
| Faible | `/admin/` à l'adresse par défaut | Page de connexion exposée aux robots | Adresse non devinable, accès limité, double authentification |
| Faible | Nom d'utilisateur déjà pris révélé à l'inscription | Message « existe déjà » | Acceptable ; à limiter par l'anti-spam |
| Production | Anti-spam gardé en mémoire du processus | Sans effet avec plusieurs processus serveur | Cache partagé (Redis ou base) |
| Production | `DEBUG=True` dans le `.env` local | Pages d'erreur techniques (normal en développement) | Vérifier `DEBUG=False` au déploiement |

## 4. Logique métier

- **Le citoyen n'est jamais prévenu.** Aucun email ni notification quand
  son signalement passe « en cours », « résolu », « rejeté » ou est
  supprimé. Pourtant l'interface promet le suivi.
- Un signalement supprimé disparaît de « Mes signalements » sans
  explication pour son auteur.
- Pas de détection de doublons : dix personnes peuvent signaler le même nid
  de poule.
- Le quartier choisi n'est pas comparé à la position GPS.
- La zone acceptée est un rectangle autour de Conakry : il inclut la mer
  et un bout de Dubréka.
- La carte charge tous les points d'un coup : ce sera lent au-delà de
  quelques milliers de signalements.
- Deux modérateurs qui changent le même statut en même temps ne sont pas
  protégés l'un de l'autre (pas de verrou).
- Pas d'affectation à un service (voirie, eau, électricité, commune), ni
  de délai cible.
- Restes de l'ancien site : `classe_priorite` (classes Bootstrap) et
  `delai_traitement_jours` ne servent plus.

## 5. Design et expérience utilisateur

- **Accessibilité :**
  - Le titre de l'accueil est lu deux fois par les lecteurs d'écran : les
    mots animés ne sont pas masqués.
  - Les liens du pied de page font moins de 24 px de haut (cible tactile).
  - Sur `/signalements`, les titres passent de h1 à h3.
- Le formulaire demande la **priorité** au citoyen : c'est déroutant, et
  ça crée la faille du § 3.
- Rien n'est prévu pour un réseau coupé (seul le brouillon est conservé).
- Pas de recherche rapide dans l'en-tête.
- La direction « plateforme nationale » (bande tricolore, carte vivante de
  la Guinée) attend une décision.

## 6. Technique et mise en production

- **Commiter et pousser la refonte** (voir § 1).
- Aucune configuration de déploiement : serveur WSGI (gunicorn), nginx
  pour les photos et HTTPS, taille maximale des envois, sauvegardes de la
  base.
- Pas d'intégration continue : rien ne lance les tests à chaque push.
- Tests de l'interface trop légers (6), aucun test de parcours complet.
- Pas de suivi des erreurs en production (Sentry ou équivalent).

## 7. Fonctionnalités à ajouter

| Priorité | Fonctionnalité | Intérêt |
|---|---|---|
| ★★★ | Notifications au citoyen (email, puis SMS) à chaque étape | Tient la promesse du suivi |
| ★★★ | Détection de doublons : « déjà signalé à 80 m, le confirmer ? » | Moins de bruit pour les modérateurs |
| ★★★ | Photo « après » à la résolution (avant / après) | Preuve visible, très parlant devant un jury |
| ★★★ | Affectation à un service avec délai cible et alerte de retard | Fait passer de la plainte au traitement |
| ★★ | Tableau de bord public par commune (taux et délais de résolution) | Transparence, comparaison entre communes |
| ★★ | Application installable et envoi hors ligne (PWA) | Réseau instable à Conakry |
| ★★ | Carte : regroupement des points et zones chaudes | Lisible avec beaucoup de signalements |
| ★★ | Suivre un signalement dont on n'est pas l'auteur | Engagement des habitants |
| ★★ | Export CSV pour les services, double authentification pour l'équipe | Travail réel des agents, sécurité |
| ★ | Signalement par WhatsApp, SMS ou USSD | Accessible sans smartphone |
| ★ | Description vocale, langues nationales (pular, malinké, soussou) | Inclusion |
| ★ | Catégorie suggérée à partir de la photo ou du texte | Formulaire plus rapide |
| ★ | Ouverture aux autres régions de Guinée | Cohérent avec la maquette « plateforme nationale » |
