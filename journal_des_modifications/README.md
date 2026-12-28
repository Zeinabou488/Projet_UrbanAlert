# Journal des modifications — UrbanAlert

Ce dossier décrit **l'état actuel du projet et tout ce qui a été modifié**,
pour que chaque membre du binôme sache ce qui a changé, pourquoi, et ce qu'il
doit faire après un `git pull`.

## Règle de ce dossier

- Une fiche **par thème**, jamais par date.
- À chaque série de modifications, les fiches concernées sont **réécrites** :
  elles décrivent les anciennes et les nouvelles modifications ensemble.
  Il n'y a pas de fiches « ce que j'ai fait le 12 » qui s'empilent.
- Les fiches sont modifiées dans le même push que le code.

## Les fiches

| Fiche | Contenu |
|---|---|
| [installation.md](installation.md) | **À lire après un `git pull`.** Prérequis (Python, PostgreSQL, Node), `.env`, migrations, construction de l'interface, lancement, tests |
| [frontend-angular.md](frontend-angular.md) | La nouvelle interface Angular : organisation, design, **animations**, pages, carte, accessibilité, bugs trouvés en test |
| [api.md](api.md) | L'API JSON de Django utilisée par Angular : routes, connexion, erreurs, tests |
| [securite.md](securite.md) | Failles corrigées, rôles, CSRF, CSP, limites anti-spam, photos, production |
| [base-de-donnees.md](base-de-donnees.md) | Règles en base : statuts, GPS en Guinée, votes, priorités, corbeille, **échéances, retards, doublons, les 8 nouvelles migrations**, utilisateur PostgreSQL dédié, commande `nettoyer_donnees` |
| [categories-et-services.md](categories-et-services.md) | **Référence validée :** 9 catégories, 102 sous-catégories avec délais, un service par catégorie, rôles, droits de chacun, création des comptes d'agents, parcours d'un signalement, transparence |
| [bilan-et-audit.md](bilan-et-audit.md) | **Bilan du projet, pen test (toutes les failles corrigées), logique métier, design, fonctionnalités faites et à faire** |
| [donnees-locales.md](donnees-locales.md) | Nettoyage des données, des fichiers et du code (ce qui a été supprimé et pourquoi) |
| [donnees-de-demonstration.md](donnees-de-demonstration.md) | **Commande `generer_demo` :** comptes de test des 9 services (administrateurs et 2 ou 3 agents chacun) et de 52 citoyens, environ 680 signalements d'août à décembre 2026 pour tester les statistiques, avec les réponses des habitants aux réparations, les paiements simulés, les dégâts causés par un tiers (vidéos fabriquées par ffmpeg), 6 missions et (lot 8) 10 annonces de travaux, le journal d'administration et un barème daté |
| [feuille-de-route.md](feuille-de-route.md) | **Fonctionnalités à ajouter**, relues et corrigées par Ibrahima le 19 décembre 2026 : ce qui est validé, retiré ou à confirmer (points, réparation confirmée, rémunération simulée, **dégâts causés par un tiers et conduites dangereuses** (lot 4 bis, décidé et fait le 22 décembre), **missions et signaleurs certifiés** (lot 5, fait le 22 décembre), **rôles administrateur de service / agent** (lot 6 et lot 6 bis, faits les 22 et 23 décembre), **citoyens** (lot 7, fait le 23 décembre), **administration** (lot 8, fait le 23 décembre, Q29 à Q32), **design** (lot 9, fait le 23 décembre), **design national** (lot 10, fait le 24 décembre, fusionné le 28)) ; objectif national ; ordre de travail |
| [reparation-confirmee.md](reparation-confirmee.md) | **Réparation confirmée par les habitants (lot 3) :** « Est-ce vraiment réparé ? » pour l'auteur et les 5 premiers qui ont confirmé, oui avec photo (+3), non avec photo obligatoire (contestation), qui tranche, faux « résolus » (+10), note du service, page Transparence, commande `confirmer_resolutions` |
| [remuneration-simulee.md](remuneration-simulee.md) | **Rémunération simulée (lot 4) :** points en attente ou disponibles, portefeuille, vérification du téléphone (code affiché en local), demandes de paiement (crédit, Orange Money, MTN MoMo, cagnotte de quartier), validation ou refus par l'administrateur général, budget mensuel, alerte « même agent », relevé PDF mensuel, total versé sur la page Transparence. Aucun argent réel |
| [degats-et-conduites.md](degats-et-conduites.md) | **Dégâts causés par un tiers et conduites dangereuses (lot 4 bis) :** « Je sais ce qui a causé ce dégât » (véhicule, plaque visible du service seulement), conduite dangereuse, vidéo de 60 secondes au plus (position GPS effacée, publique après validation de l'agent), suivi « casseur-payeur », signalement décisif (+10 et remerciement), réponse officielle du service, dossier PDF, bloc de la page Transparence |
| [missions-et-certifies.md](missions-et-certifies.md) | **Missions et signaleurs certifiés (lot 5) :** missions publiées par un service sur une zone en cercle (bonus par signalement validé, places, objectif, date limite, ouvertes aux citoyens fiables ou réservées aux certifiés), code de mission, « Signaler pour cette mission », validation par l'agent (bonus disponible tout de suite), tableau de suivi, clôture ; signaleur certifié (Gardien du quartier, fiabilité 95 %, charte, décision de l'administrateur général), points × 1,5, attestation PDF |
| [roles-et-file.md](roles-et-file.md) | **Rôles des services et file de traitement (lot 6, première partie) :** administrateur de service et agents de terrain, droits de chacun (Q18), « Je m'en occupe », un seul agent par dossier, « Confier à… », **« Je suis sur place »** à moins de 200 m (Q19), contestations tranchées par l'administrateur du service (Q4), signaleurs vérifiés en tête de file, **Mon équipe** (identifiant `prenom.nom`, mot de passe provisoire à changer à la première connexion), choix appliqués |
| [confort-de-la-file.md](confort-de-la-file.md) | **Confort de la file (lot 6 bis) :** l'administrateur du service **confie** un dossier, l'agent **accepte ou refuse** (l'administrateur ne prend plus de dossier lui-même) ; cases à cocher et actions groupées ; aperçu à droite ; **notes de l'équipe** (ce que c'est, qui corrige, qui supprime) ; **réponses types** fournies par service et modifiables ; **feuille de tournée** (carte, ordre de passage, PDF avec QR codes) ; export CSV ; photo prise avec l'appareil ; plus de débordement à 1 024 pixels |
| [points-et-niveaux.md](points-et-niveaux.md) | **Points des citoyens :** gagnés à la résolution selon la gravité, jamais retirés ; confirmations des 5 premiers, signalement exemplaire, quartier peu couvert, séries ; fiabilité ; niveaux par problèmes résolus (Habitant → Pilier de la ville) ; badges ; classements par période, commune, quartier et service ; historique pour la future rémunération ; commande `recalculer_points` |
| [administration.md](administration.md) | **Administration (lot 8) :** qui fait quoi ; page **Services** (créer un service, types proposés ou non, sensibles, sans réparation) ; **annonces de travaux** (page publique, carte, encadré dans « Signaler », habitants prévenus) ; **journal complet** (modération, équipe, administration, habitants ; filtres, CSV) et **résumé de la veille** (`resume_quotidien`) ; **barème des points daté**, seulement pour l'avenir ; **carte de chaleur** et **palmarès des quartiers** pour tous ; export **Open311** |
| [design.md](design.md) | **Design (lot 9) :** **scènes dessinées par type de problème** pour les photos de démonstration (le problème, puis la même scène réparée) ; **« Tous les types »** pour un membre d'un service ; **périodes rapides et calendrier** aux couleurs du site dans la file, le journal et les statistiques (qui gagnent une période) ; file **Confort / Compact** ; **mini-carte des dossiers ouverts** sur le tableau de bord |
| [design-national.md](design-national.md) | **Design national (lot 10) :** la page d'accueil de la maquette « plateforme nationale » reprise à l'identique (carte de la Guinée en points, derniers signalements qui défilent, mot qui change sur une plaque jaune, ruban des catégories, chiffres, trajet) ; couleurs du drapeau ; en-tête flottant en pilule ; **bandeau nuit** en tête des pages publiques ; barre de gestion nuit ; la bande rouge, jaune, vert descend au fond du pied de page |
| [regions.md](regions.md) | **Les 8 régions de Guinée (lot 11) :** 38 communes et 707 quartiers, carte de l'accueil où chaque région clignote, signaler partout dans le pays, filtres et chiffres par région, agents prévenus dans leur région |
| [citoyens-et-revue.md](citoyens-et-revue.md) | **Citoyens et revue des droits (lot 7) :** « Moi aussi » pour les habitants, « Je suis sur place » pour les agents, « en cours » et « résolu » par l'agent, l'administrateur général ne signale plus, badge du service sur les commentaires ; « Non, c'est toujours là » encadré (sur place, motif, simple avis, pause) ; **profil public**, **suivre un signalement**, **alertes de quartier**, **recherche rapide** (« / »), **partage WhatsApp et Facebook** avec l'aperçu du lien, **près de moi** (100 m, 500 m, 1 km), **position automatique** ; profil sur deux colonnes ; carte Plan / Satellite sur toute la Guinée ; charge des agents dans « Confier à… » |

## Où en est le projet

| Étape | Branche | État |
|---|---|---|
| Audit : sécurité, bugs, design | `correctifs-critiques` | Fusionné dans `main` (pull request #2) |
| Règles de la base de données | `correctifs-critiques` | Fusionné dans `main` (pull request #2) |
| Nettoyage des données et du code | `main` | Fait (commit `fd48c9e`) |
| Interface refaite en Angular | `refonte-angular` | Fusionné dans `main` (pull request #3) |
| **Services, délais, notifications, doublons, transparence, failles du pen test** | `refonte-angular` | Fusionné dans `main` (pull request #3) ; base `alert` d'Ibrahima migrée. **Après le `git pull` : sauvegarde puis `migrate`** (voir plus bas) |
| Données de démonstration (commande `generer_demo`) | `donnees-demo` | Fusionné dans `main` (pull request #4) ; base `alert` d'Ibrahima remplie. Pour remplir la sienne : `python manage.py generer_demo` |
| Retours d'Ibrahima : agents sans « Signaler », notifications lues à l'ouverture, couleurs des statistiques, tri aligné, lien OpenStreetMap retiré | `retours-agent-et-affichage` | Fusionné dans `main` (pull request #5) ; rien à migrer, relancer `npm run build` après le `git pull` |
| Filtres alignés sur toutes les pages (grille de menus, tri sur la ligne des résultats, zoom de la carte) | `filtres-alignes` | Fusionné dans `main` (pull request #6) ; rien à migrer, relancer `npm run build` après le `git pull` |
| **Carte : les pastilles ne bloquent plus le zoom ; points, niveaux et classement des citoyens** | `carte-accueil-et-points` | Fusionné dans `main` (pull request #7) ; base `alert` d'Ibrahima migrée et points calculés. **Après le `git pull` : `migrate`, `recalculer_points`, `npm run build`** (voir [points-et-niveaux.md](points-et-niveaux.md)) |
| **Carte de gestion** pour les agents et l'administration ; feuille de route des fonctionnalités | `carte-de-gestion` | Fusionné dans `main` (pull request #8) ; décisions d'Ibrahima sur la feuille de route notées (les 19 questions ont depuis reçu leur réponse) ; rien à migrer, relancer `npm run build` après le `git pull` (voir [feuille-de-route.md](feuille-de-route.md)) |
| **Points, deuxième étape** (lot 2) : plus aucune pénalité, fiabilité, confirmations, exemplaire, quartier peu couvert, séries, niveaux par résolus, badges, classements filtrés ; les 19 questions de la feuille de route répondues | `points-acte-2` | Fusionné dans `main` (pull request #9) ; base `alert` d'Ibrahima migrée et recalculée. **Après le `git pull` : `migrate`, `recalculer_points`, `npm run build`** (voir [points-et-niveaux.md](points-et-niveaux.md)) |
| **Réparation confirmée par les habitants** (lot 3) : « Est-ce vraiment réparé ? », contestation d'un faux « résolu » tranchée par un autre membre du service, +3 et +10 points, note du service, faux « résolus » sur la page Transparence | `reparation-confirmee` | Fusionné dans `main` (pull request #10) ; base `alert` d'Ibrahima migrée et démo régénérée. **Après le `git pull` : `migrate`, `npm run build`** ; tâche quotidienne `confirmer_resolutions` (voir [reparation-confirmee.md](reparation-confirmee.md)) |
| **Rémunération simulée** (lot 4) : portefeuille, points en attente ou disponibles, téléphone vérifié, demandes de paiement validées par l'administrateur général, budget mensuel, relevé PDF, argent versé sur la page Transparence | `remuneration-simulee` | Fusionné dans `main` (pull request #11) ; base `alert` d'Ibrahima migrée et démo régénérée. **Après le `git pull` : `migrate`, `npm run build`** (voir [remuneration-simulee.md](remuneration-simulee.md)) |
| **Dégâts causés par un tiers et conduites dangereuses** (lot 4 bis) : « Je sais ce qui a causé ce dégât », vidéo validée par l'agent, suivi « casseur-payeur », réponse du service, signalement décisif (+10), dossier PDF | `degats-et-conduites` | Fusionné dans `main` (pull request #12) ; base `alert` d'Ibrahima migrée et démo régénérée. **Après le `git pull` : `migrate`, `npm run build`** (voir [degats-et-conduites.md](degats-et-conduites.md)) |
| **Missions et signaleurs certifiés** (lot 5) : missions sur une zone en cercle, code de mission, « Signaler pour cette mission », validation par l'agent et bonus disponible tout de suite, tableau de suivi, clôture ; signaleur certifié, points × 1,5, attestation PDF | `missions-et-certifies` | Fusionné dans `main` (pull request #13) ; base `alert` d'Ibrahima migrée et démo régénérée. **Après le `git pull` : `migrate`, `npm run build`** (voir [missions-et-certifies.md](missions-et-certifies.md)) |
| **Rôles des services et file de traitement** (lot 6, première partie) : administrateurs de service et agents de terrain, « Je m'en occupe », « Confier à… », « Je suis sur place » à moins de 200 m, contestations tranchées par l'administrateur du service, signaleurs vérifiés en tête de file, Mon équipe et mot de passe provisoire | `roles-et-file` | Fusionné dans `main` (pull request #14) ; base `alert` d'Ibrahima migrée et démo régénérée (24 agents). **Après le `git pull` : sauvegarde, `migrate`, `npm run build`** (voir [roles-et-file.md](roles-et-file.md)) |
| **Confort de la file** (lot 6 bis) : confier puis accepter ou refuser, actions groupées, aperçu à droite, notes de l'équipe, réponses types, feuille de tournée avec QR codes, export CSV, photo prise avec l'appareil, file sans débordement à 1 024 pixels | `roles-et-file-suite` | Fusionné dans `main` (pull request #15) ; base `alert` d'Ibrahima migrée et démo régénérée. **Après le `git pull` : sauvegarde, `migrate`, `npm run build`** (voir [confort-de-la-file.md](confort-de-la-file.md)) |
| **Citoyens et revue des droits** (lot 7) : revue des droits par rôle, « non » encadré, profil public, suivre un signalement, alertes de quartier, recherche rapide, partage WhatsApp et Facebook avec aperçu du lien, près de moi, position automatique, carte Plan / Satellite, charge des agents, démonstration plus vivante | `citoyens-et-revue` | Fusionné dans `main` (pull request #16) ; base `alert` d'Ibrahima migrée et démo régénérée. **Après le `git pull` : sauvegarde, `migrate`, `npm run build`**, et `generer_demo --reinitialiser` pour la nouvelle démonstration (voir [citoyens-et-revue.md](citoyens-et-revue.md)) |
| **Administration** (lot 8) : page Services (créer un service), annonces de travaux, journal complet et résumé de la veille, barème des points daté, carte de chaleur et palmarès des quartiers, export Open311 | `administration` | Fusionné dans `main` (pull request #17) ; base `alert` d'Ibrahima migrée et démo régénérée. **Après le `git pull` : sauvegarde, `migrate`, `npm run build`**, `generer_demo --reinitialiser` pour la nouvelle démonstration, et chaque matin `resume_quotidien` (voir [administration.md](administration.md)) |
| **Design** (lot 9) : scènes dessinées par type de problème (démonstration), « Tous les types » pour un agent, périodes rapides et calendrier dans la file, le journal et les statistiques, file Confort / Compact, mini-carte des dossiers ouverts | `design` | Fusionné dans `main` (pull request #18) ; base `alert` d'Ibrahima sauvegardée et démo régénérée. **Après le `git pull` : `npm run build`** (rien à migrer), et `generer_demo --reinitialiser` pour les nouvelles images (voir [design.md](design.md)) |
| **Design national** (lot 10) : accueil de la maquette « plateforme nationale » à l'identique, couleurs du drapeau, en-tête flottant, bandeau nuit sur les pages publiques, barre de gestion nuit, bande du drapeau au fond du pied de page | `design-national` | Fusionné dans `main` (pull request #19) le 28 décembre 2026. **Après le `git pull` : `npm run build`** (rien à migrer) (voir [design-national.md](design-national.md)) |
| **Les 8 régions de Guinée** (lot 11) : les régions clignotent sur la carte de l'accueil, signaler partout dans le pays, « Région ou commune » dans les filtres, comparaison des régions, agents prévenus dans leur région, 12 à 18 citoyens de test par région de l'intérieur | `regions` | **À l'essai sur le serveur 8002** (pull request #20), pas encore fusionné. Après la fusion : sauvegarde, `migrate`, `npm run build`, `generer_demo --reinitialiser` sur un poste de développement (voir [regions.md](regions.md)) |
| Proposition « plateforme nationale » | `maquettes/` (hors git) | Objectif national confirmé par Ibrahima le 22 décembre 2026 ; **pas de dossier de présentation pour l'instant**, on travaille d'abord la plateforme |

## Tests automatiques

| Partie | Commande | Résultat |
|---|---|---|
| Django (API, règles métier, sécurité, services, points, réparation confirmée, rémunération simulée, dégâts causés par un tiers, missions et signaleurs certifiés, rôles des services et file de traitement, confort de la file, revue des droits et citoyens, administration, statistiques sur une période, données de démonstration et leurs illustrations, régions) | `cd UrbanAlert && python manage.py test` | 345 tests, OK |
| Angular (gardes de navigation dont premier mot de passe et pages réservées, bloc « Est-ce vraiment réparé ? » dont le simple avis et la pause, portefeuille, paiements, blocs des dégâts, missions, confort de la file, choix d'une période, état des signalements qui défilent sur l'accueil, régions et contour du pays) | `cd frontend && npx ng test --watch=false` | 63 tests, OK |

## En résumé, après le `git pull` de la refonte

```bash
pip install -r requirements.txt
mkdir -p sauvegardes && pg_dump -Fc -U postgres -f sauvegardes/alert-$(date +%F).dump alert
cd UrbanAlert && python manage.py migrate && cd ..
cd frontend && npm install && npm run build && cd ..
cd UrbanAlert && python manage.py runserver
```

Puis ouvrir http://127.0.0.1:8000/. Le détail (dont le mode développement
avec rechargement automatique et l'alerte quotidienne des retards) est dans
[installation.md](installation.md). Les comptes des 9 services se créent
ensuite depuis le site : **Gestion › Tableau de bord › Les services ›
Créer son compte** (administrateur de service) ; chaque administrateur de
service crée ensuite ses agents depuis **Gestion › Mon équipe**.

Pour tester avec une base déjà remplie (poste de développement seulement) :
`python manage.py generer_demo`, voir
[donnees-de-demonstration.md](donnees-de-demonstration.md).
