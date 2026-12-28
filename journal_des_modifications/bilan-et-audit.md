# Bilan du projet et audit

État d'UrbanAlert, résultats du pen test, et ce qu'il reste à faire.
Cette fiche est réécrite à chaque nouveau bilan.

- **Pen test :** 14 décembre 2026, branche `refonte-angular`
- **Corrections et nouvelles fonctionnalités :** 15 décembre 2026, même
  branche, fusionnée dans `main` (pull request #3)
- **Méthode :** relecture de tout le backend ; attaques réelles sur un
  serveur de test jetable (port 8002, copie temporaire de la base, supprimée
  ensuite, avec des comptes d'essai créés pour l'occasion) ; revue de
  l'accessibilité et des parcours dans le navigateur, sur ordinateur et
  téléphone.

---

## 1. Ce qui est fait

| Partie | Contenu | Tests |
|---|---|---|
| **Backend Django 6.0.11** | API JSON (45 routes), comptes avec confirmation par email, workflow des statuts en base, GPS limité à la Guinée, pas d'auto-vote, corbeille restaurable, journal des actions, rapports PDF privés, statistiques, **services et délais**, **notifications**, **doublons**, **transparence**, **points, fiabilité, niveaux, badges et classements des citoyens**, données de démonstration, **carte de gestion** | 131 tests, OK |
| **Sécurité** | CSRF, CSP stricte, cookies HttpOnly + SameSite, anti brute-force, anti-spam, photos réencodées sans métadonnées GPS, **toutes les failles du § 3 corrigées** sauf celles qui relèvent de la production | Pen test : 64 points sur 64 résistent ou sont corrigés |
| **Interface Angular 22** | Site public (accueil, liste + carte, détail avant / après, formulaire en 4 étapes, carte plein écran, transparence, notifications, comptes) ; espace de gestion par service (tableau de bord, file, traitement, délais, statistiques, rapports, comptes) ; ordinateur et téléphone | 8 tests, OK |
| **Catégories et services** | 9 catégories, 102 sous-catégories avec délais, un service par catégorie : voir [categories-et-services.md](categories-et-services.md) | Inclus ci-dessus |
| **Données** | Nettoyage, commande `nettoyer_donnees` ; base `alert` migrée le 15 décembre après sauvegarde | — |

La refonte est dans `main` depuis la pull request #3, fusionnée le
15 décembre 2026. Elle a été fusionnée avant la relecture du binôme : une
relecture à deux reste à faire.

## 2. Pen test : ce qui a résisté

| Attaque | Résultat |
|---|---|
| Lire `.env`, `settings.py`, `.git/config` ou les rapports privés par l'URL | Refusé |
| Envoyer une requête sans jeton CSRF | Refusé (403) |
| Deviner un mot de passe | Bloqué après 5 essais, même avec le bon mot de passe |
| Ouvrir l'espace de gestion en visiteur ou citoyen, ou les comptes en agent | Refusé (401 / 403) |
| Agir sur un signalement d'un autre service | Refusé (403, `hors_service`) |
| Se donner un rôle ou un service depuis son profil | Ignoré |
| Forcer le statut, l'auteur, la date, la priorité ou l'urgence d'un signalement | Ignoré |
| XSS dans un titre ou un commentaire | Stocké, mais affiché comme du texte (Angular) |
| Supprimer le commentaire d'un autre, voir ou commenter un signalement rejeté d'un autre | Refusé |
| Photo SVG, HTML déguisé en JPG, polyglotte JPG + script | Refusée ou nettoyée |
| GPS à Paris, `NaN`, position incomplète | Refusé |
| Lien de réinitialisation piégé (en-tête `Host` falsifié) | Refusé |
| Savoir si un email a un compte (mot de passe oublié) | Même réponse dans tous les cas |
| Spam de signalements anonymes | Bloqué au 6e en une heure |
| Compte désactivé encore connecté | Déconnecté aussitôt |
| Jeton de confirmation d'email falsifié | Refusé |

## 3. Pen test : failles trouvées et corrections

| Gravité | Faille | Correction | État |
|---|---|---|---|
| **Moyenne** | Image piégée qui sature la mémoire (PNG de 518 Ko, 13 000 × 13 000 pixels, 1,5 Go de mémoire) | Taille lue **avant** de décoder ; refus au-delà de 40 millions de pixels | ✅ Corrigé, testé |
| **Moyenne** | Changer d'email sans le confirmer | La nouvelle adresse reste « en attente » ; un lien signé (valable 3 jours) est envoyé à cette adresse ; l'ancienne reste active jusqu'au clic | ✅ Corrigé, testé |
| **Moyenne** | N'importe qui choisit priorité élevée + urgence | Le citoyen ne choisit plus rien : priorité de départ fixée par la sous-catégorie, urgence décidée par le service | ✅ Corrigé, testé |
| **Moyenne** | Django en retard (6.0.4) | Passé en 6.0.11 dans `requirements.txt` | ✅ Corrigé |
| Faible | Description sans limite | 3 000 caractères maximum (compteur dans le formulaire) | ✅ Corrigé, testé |
| Faible | Votes en rafale → erreurs serveur | Doublon intercepté, réponse normale ; limite de 30 votes par minute | ✅ Corrigé |
| Faible | « false » en texte compris comme vrai | Booléens lus strictement | ✅ Corrigé, testé |
| Faible | Masquage de commentaire non journalisé | Motif obligatoire, inscrit au journal des actions | ✅ Corrigé, testé |
| Faible | Signalement anonyme démasqué par un commentaire de son auteur | Affiché « l'auteur du signalement » | ✅ Corrigé, testé |
| Faible | Administration Django à `/admin/` | Déplacée à `/console-django/` (réglable par `ADMIN_URL`) | ✅ Corrigé ; double authentification encore à faire |
| Faible | Nom d'utilisateur déjà pris révélé à l'inscription | Acceptable, limité par l'anti-spam | Accepté |
| Production | Anti-spam gardé en mémoire du processus | Réglage `CACHE_URL` : cache en base ou Redis en production | ✅ Prêt, à activer au déploiement |
| Production | `DEBUG=True` dans le `.env` local | À mettre à `False` au déploiement (`check --deploy` le signale) | À faire au déploiement |

## 4. Logique métier

Réglé dans cette série :

- **Le citoyen est prévenu à chaque étape** (site et email, désactivable
  dans le profil), y compris rejet et suppression avec leur motif. Les
  signalements retirés restent visibles par leur auteur dans l'onglet
  « Retirés » de « Mes signalements ».
- **Doublons** : signalements ouverts de la même catégorie à moins de
  100 m proposés avant l'envoi ; un service peut marquer un doublon, ce qui
  reporte l'auteur et les soutiens sur l'original.
- **Chaque signalement appartient à un service**, avec une échéance, un
  statut « en retard » et une alerte quotidienne (`alerter_retards`).
- **La carte ne charge que la zone affichée** et regroupe les points
  au-delà de 300 (sous le zoom 17).
- **Deux agents qui changent le même statut** en même temps : le
  signalement est verrouillé pendant la modification.
- Restes de l'ancien site supprimés (`classe_priorite`,
  `delai_traitement_jours`).
- Les quartiers de Conakry sont ceux des 5 communes historiques (112
  quartiers). Le redécoupage de 2024 n'est connu que par la presse : il sera
  appliqué quand un texte officiel sera publié.

Reste à faire :

- La commune choisie est comparée à la position GPS (lot 11), pas encore le
  quartier.
- Les communes rurales ne sont pas en base (lot 11 : 38 communes urbaines).

## 5. Design et expérience utilisateur

Réglé : le titre de l'accueil n'est plus lu deux fois ; les liens du pied
de page font au moins 28 px de haut ; la page `/signalements` a un titre de
niveau 2 avant ses fiches ; le formulaire ne demande plus la priorité ; en
téléphone, l'en-tête tient dans 375 px (le menu ☰ reprend les liens du
compte). Recherche rapide dans l'en-tête (« / », lot 7). Lot 9
([design.md](design.md)) : photos de démonstration dessinées par type de
problème, périodes rapides et calendrier aux couleurs du site, file
Confort / Compact, mini-carte des dossiers ouverts sur le tableau de bord.

Reste à faire :

- Rien n'est prévu pour un réseau coupé (seul le brouillon est conservé).
- La direction « plateforme nationale » (`maquettes/`, hors git) attend une
  décision.

## 6. Technique et mise en production

- **Relire à deux** la refonte fusionnée dans `main` (voir § 1).
- Aucune configuration de déploiement : serveur WSGI (gunicorn), nginx
  pour les photos et HTTPS, taille maximale des envois, sauvegardes
  automatiques de la base, tâche planifiée pour `alerter_retards`.
- Pas d'intégration continue : rien ne lance les tests à chaque push.
- Tests de l'interface encore légers (52), aucun test de parcours complet.
- Pas de suivi des erreurs en production (Sentry ou équivalent).

## 7. Fonctionnalités

La liste complète des fonctionnalités à ajouter, avec l'état de chaque lot,
est dans [feuille-de-route.md](feuille-de-route.md).

| Priorité | Fonctionnalité | État |
|---|---|---|
| ★★★ | Notifications au citoyen à chaque étape (site et email) | ✅ Fait ; SMS à venir |
| ★★★ | Détection de doublons | ✅ Fait |
| ★★★ | Photo « après » à la résolution (avant / après) | ✅ Fait, obligatoire pour « résolu » |
| ★★★ | Affectation à un service, délai cible, alerte de retard | ✅ Fait |
| ★★ | Transparence par commune et par service | ✅ Fait (page publique) |
| ★★ | Carte : regroupement des points | ✅ Fait ; carte de chaleur faite au lot 8 |
| ★★ | Application installable et envoi hors ligne (PWA) | À faire |
| ★★ | Suivre un signalement dont on n'est pas l'auteur | ✅ Fait (lot 7) |
| ★★ | Export CSV pour les services, double authentification pour l'équipe | Export CSV fait (lot 6 bis) ; double authentification à faire |
| ★ | Signalement par WhatsApp, SMS ou USSD | À faire |
| ★ | Description vocale, langues nationales (pular, malinké, soussou) | À faire |
| ★ | Catégorie suggérée à partir de la photo ou du texte | À faire |
| ★ | Ouverture aux autres régions de Guinée | À faire (maquette « plateforme nationale ») |
