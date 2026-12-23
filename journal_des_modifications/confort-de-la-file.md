# Confort de la file de traitement (lot 6 bis)

Branche `roles-et-file-suite`, partie de `main` après la pull request #14,
fusionnée dans `main` le 23 décembre 2026 (pull request #15).
Suite du lot 6 ([roles-et-file.md](roles-et-file.md)). Contenu prévu par la
feuille de route : aperçu à droite de la liste, sélection multiple, feuille
de tournée, notes internes, réponses types, export CSV, photo prise avec
l'appareil, et la file qui débordait à 1 024 pixels.

## Décisions d'Ibrahima (23 décembre 2026)

| Question | Réponse |
|---|---|
| L'administrateur du service garde-t-il « Je m'en occupe » ? | **Non.** Il **confie** un dossier à un de ses agents. Si l'agent **accepte**, le dossier lui est affecté ; s'il **refuse**, il ne lui est pas affecté et l'administrateur est **informé**, puis il le propose à un autre agent ou le **remet dans la liste d'attente** |
| Actions groupées | Prendre (agent) et confier (administrateur) sur plusieurs dossiers cochés |
| Réponses types | **Fournies par le site pour chaque service**, puis l'administrateur du service en ajoute, les modifie ou les retire pour son service |
| Notes internes | L'**auteur** d'une note la modifie ou la supprime. L'**administrateur** du service peut la **supprimer** (pas la modifier), **sans motif** ; l'auteur reçoit une notification |
| Feuille de tournée | **Les deux** : une page avec la carte, et un PDF avec un QR code par arrêt |

## Ce qu'est une note interne

Une note interne est une **petite remarque de l'équipe sur un dossier**,
qui n'est **jamais visible du public ni de l'auteur du signalement**. Elle
sert à passer une information pratique entre collègues, par exemple :

- « Il faut une échelle de 4 m. »
- « Le gardien ouvre le portail après 10 h. »
- « Vanne d'arrêt derrière la pharmacie : prévoir la clé de 32. »
- « Matériel commandé, livraison prévue en fin de semaine. »

Elle se voit dans la fiche (bloc **Notes de l'équipe**) et dans l'aperçu de
la file ; la file indique le nombre de notes d'un dossier.

## Confier un dossier : proposition, puis acceptation

| Étape | Règle |
|---|---|
| L'administrateur confie | « Confier à un agent… » **propose** le dossier à un **agent** de son service (les administrateurs ne sont plus dans la liste). L'agent reçoit « Dossier proposé : … » |
| En attente de réponse | Le dossier est marqué « Proposé à … ». **Personne d'autre ne peut le prendre.** S'il était déjà à un agent A, il **reste à A** tant que le nouvel agent n'a pas accepté |
| L'agent accepte | Le dossier lui est affecté (« Mes dossiers »). L'administrateur reçoit « Dossier accepté » ; l'ancien agent éventuel reçoit « Dossier retiré » |
| L'agent refuse | Motif **facultatif** (300 caractères). Le dossier **n'est pas affecté**. L'administrateur (et les autres administrateurs du service) reçoivent « Dossier refusé ». Un dossier libre refusé **attend la décision de l'administrateur** : les agents ne peuvent pas le prendre tant qu'il n'est pas proposé à quelqu'un d'autre ou remis dans la file. Un dossier qui était déjà à A reste à A, sans marque de refus |
| Remettre dans la file | L'administrateur retire le dossier, annule une proposition ou classe un refus : le dossier redevient libre. L'agent concerné reçoit « Dossier retiré » ou « Proposition annulée » |
| Fin automatique | Proposition et refus s'effacent quand le dossier est résolu, rejeté, marqué doublon ou transféré à un autre service, et quand l'agent est désactivé |
| Journal | « Proposé à … par … », « … a accepté le dossier », « … a refusé le dossier : motif » |

L'administrateur général confie aussi, depuis la fiche, aux agents du
service concerné. Ni lui ni l'administrateur du service n'ont plus « Je
m'en occupe » ni « Je le reprends ».

## La file de traitement

| Élément | Ce qui change |
|---|---|
| Pastilles | En plus de « Tous les dossiers », « Mes dossiers » (agent, ou administrateur qui garde d'anciens dossiers) et « Non pris en charge » : **« Proposés à moi »** (agent) ou **« Proposés »** (administrateur), et **« Refusés »** (administrateur). Elles passent en jaune quand il y a quelque chose à faire |
| Ligne | Sous le statut : qui a le dossier, **« À accepter »**, **« Proposé à … »** ou **« Refusé par … »** ; nombre de notes de l'équipe |
| Cases à cocher | Une case par ligne et « tout cocher » pour la page. Les cases se vident quand on change de filtre ou de page |
| Barre d'actions | Collée en bas de l'écran : agent → **Je m'en occupe**, **Accepter**, **Refuser** (motif facultatif), **Rendre** ; administrateur → **Confier à…**, **Remettre dans la file** ; tout le monde → **Feuille de tournée**, **Export CSV**. 50 dossiers au plus par action ; le serveur vérifie chaque dossier, ceux qui échouent restent cochés avec la raison. **Une seule notification** pour tout le groupe (« 4 dossiers proposés », « 3 dossiers refusés par … ») |
| Aperçu à droite | Écran d'au moins 1 280 pixels : un clic sur une ligne (ou le bouton « Aperçu ») affiche le dossier à droite : photo, description, prise en charge, accepter / refuser, « Je m'en occupe », boutons de traitement, 3 dernières notes, lien vers la fiche complète. Sur un écran plus petit, le clic ouvre la fiche |
| Largeur | Les colonnes secondaires (Signalé, Confirmations, Priorité, puis Échéance) se masquent **selon la place réelle du tableau** (barre latérale, aperçu). **Plus de défilement horizontal à 1 024 pixels** (vérifié : 669 pixels de contenu pour 669 visibles) |
| Export | « Exporter (CSV) » au-dessus du tableau : toute la file avec les filtres affichés (5 000 lignes au plus) ; ou seulement les dossiers cochés |

## Notes de l'équipe

| Règle | Détail |
|---|---|
| Qui les voit | Les membres du service du dossier et l'administrateur général. Un autre service, qui consulte en lecture seule, ne les voit pas |
| Qui écrit | Tout membre du service (agent ou administrateur) et l'administrateur général ; 1 000 caractères, 200 notes par dossier au plus |
| Corriger | L'auteur seulement (mention « modifiée ») |
| Supprimer | L'auteur ; l'administrateur du service (ou général) peut supprimer celle d'un autre **sans motif**, et l'auteur reçoit « Note retirée : n° … » avec le début de la note |

## Réponses types

| Règle | Détail |
|---|---|
| À quoi elles servent | Une liste « Réponses types… » au-dessus du texte : note « en cours », note « résolu », motif de rejet ou de suppression, **réponse officielle du service** |
| Fournies par le site | 17 par service (4 « en cours », 3 « résolu » + 1 propre au service, 5 rejets, 4 réponses), soit 153 en tout, créées par une migration. Exemples propres au service : « Chaussée réparée » (voirie), « Fuite réparée » (eau), « Éclairage rétabli », « Caniveau curé », « Dépôt enlevé » |
| Repères | `{numero}`, `{type}`, `{quartier}`, `{commune}`, `{service}`, remplacés à l'insertion. Exemple : « Une intervention est programmée à {quartier} » devient « … à Kaloum Centre » |
| Qui les modifie | L'administrateur du service, pour son service, depuis **Gestion › Réponses types** (ajouter, modifier, retirer ; 30 par usage au plus ; titre de 80 caractères, texte de 10 à 1 000). L'administrateur général choisit le service. Les agents s'en servent sans les modifier |

## Feuille de tournée

1. Dans la file, cocher les dossiers à visiter (40 au plus), puis
   « Feuille de tournée ».
2. Le site range les arrêts dans un **ordre de passage** : le plus proche
   d'abord, puis l'ordre est amélioré pour éviter les allers-retours.
   **Distances à vol d'oiseau** : pas d'itinéraire routier (retiré par la
   feuille de route). Les dossiers sans position GPS vont à la fin.
3. La page montre la **carte avec les arrêts numérotés** reliés par un
   trait, la liste des arrêts (distance depuis l'arrêt précédent, statut,
   urgence, agent), un bouton **Imprimer** (la carte et les boutons
   disparaissent à l'impression, des cases « Fait / Pas fait / Remarque »
   apparaissent) et **« PDF avec QR codes »**.
4. Le PDF (A4) a, pour chaque arrêt, un numéro, les détails, les cases à
   cocher et un **QR code qui ouvre la fiche du dossier** : sur place,
   l'agent le scanne et appuie sur « Je suis sur place ».
5. Seuls les dossiers que le compte peut consulter dans la gestion
   entrent dans la tournée ; les autres sont comptés à part (« 2 dossiers
   choisis ne relèvent pas de votre service »).

## Photo prise avec l'appareil

Sur un téléphone ou une tablette, chaque dépôt de photos (photo des travaux
terminés, signalement d'un habitant) propose deux cases : **« Prendre une
photo »** (ouvre directement l'appareil, caméra arrière) et **« Choisir dans
la galerie »**. Sur un ordinateur, rien ne change.

## Export CSV

- Séparateur « ; » et encodage UTF-8 avec BOM : s'ouvre directement dans
  Excel ou LibreOffice avec les accents.
- Colonnes : numéro, titre, service, catégorie, type, statut, priorité,
  urgence, commune, quartier, adresse, latitude, longitude, dates (signalé,
  échéance, sur place, résolu), retard, agent, proposé à, confirmations,
  commentaires, contestation, lien de la fiche.
- **Ni l'identité ni le contact de l'auteur.**
- Les textes qui commencent par `=`, `+`, `-` ou `@` sont neutralisés (une
  apostrophe devant) : un titre piégé ne peut pas lancer une formule dans
  le tableur.
- Ouvert à tous les membres d'un service et à l'administrateur général,
  sur ce qu'ils peuvent déjà voir dans la file.

## Tableau de bord

Le bloc « Mes dossiers » de l'agent affiche aussi « N proposés à vous ». Pour
l'administrateur du service, il devient **« Répartition des dossiers »** :
dossiers sans personne, propositions en attente de réponse, refus à
réattribuer.

## API (nouvelles adresses)

| Adresse | Rôle |
|---|---|
| `POST /api/gestion/signalements/<id>/proposition/` | L'agent répond : `{decision: "accepter" \| "refuser", motif}` |
| `POST /api/gestion/signalements/<id>/prise-en-charge/` | Inchangée pour l'agent (`"moi"`, `null`) ; pour l'administrateur, `{membre: 12}` **propose** désormais le dossier, `null` le remet dans la file |
| `POST /api/gestion/signalements/<id>/notes/` | Ajouter une note (réponse : la liste des notes) |
| `POST` / `DELETE /api/gestion/notes/<id>/` | Corriger (auteur) / supprimer (auteur ou administrateur) |
| `GET` / `POST /api/gestion/reponses-types/` | Lire les réponses du service (`?service=` pour l'administrateur général) / en ajouter |
| `POST` / `DELETE /api/gestion/reponses-types/<id>/` | Modifier / retirer (administrateur) |
| `POST /api/gestion/signalements/groupe/` | `{action: prendre \| rendre \| proposer \| remettre \| accepter \| refuser, ids, membre, motif}` → `{reussis, echecs, message}` |
| `GET /api/gestion/signalements/export/` | CSV : `?ids=` ou les filtres de la file |
| `GET /api/gestion/tournee/?ids=` | Arrêts dans l'ordre, distances, distance totale |
| `GET /api/gestion/tournee/pdf/?ids=` | Feuille de tournée en PDF avec QR codes |

## Base de données (4 migrations)

| Migration | Contenu |
|---|---|
| `signalements` 0015 | Sur le signalement : proposé à, proposé par, proposé le ; refusé par, refusé le, motif du refus |
| `moderation` 0010 | Tables des notes internes et des réponses types |
| `moderation` 0011 | Les 153 réponses types fournies |
| `notifications` 0008 | Nouveau type de notification « Note interne retirée » |

**Après le `git pull` : sauvegarde, `migrate`, `npm run build`.** La base
`alert` d'Ibrahima est migrée (sauvegarde prise avant :
`sauvegardes/alert-avant-lot6bis-2026-12-23.dump`) et la démonstration
régénérée.

## Données de démonstration

`generer_demo` crée maintenant aussi des propositions et des refus (au
moins une proposition en attente et un refus à réattribuer), des
acceptations après un premier refus, et des notes internes sur environ
30 % des dossiers. Régénérée le 23 décembre 2026 : 617 signalements,
102 des 198 dossiers ouverts pris en charge, **8 propositions en attente,
5 refus à réattribuer, 203 notes sur 154 dossiers**, 153 réponses types.

## Tests

- Django : 26 nouveaux tests (`api/tests/test_file.py` : proposition,
  acceptation, refus, annulation, notes, réponses types, actions groupées,
  export, tournée) ; les tests du lot 6 et de la démonstration sont mis à
  jour. **250 tests, OK.**
- Angular : 8 nouveaux tests (`pages/gestion/file.spec.ts` : repères des
  réponses types, distances, accepter / refuser, confier sans « Je m'en
  occupe », notes). **45 tests, OK.**
- Vérifié dans le navigateur (comptes de démonstration, sur
  `localhost`) : l'administrateur de l'eau potable coche un dossier et le
  confie ; l'agente le voit dans « Proposés à moi » et sur son tableau de
  bord, l'accepte depuis la fiche, ajoute une note, insère une réponse type
  (repères remplacés) ; l'administrateur supprime la note et l'agente reçoit
  « Note retirée » ; feuille de tournée (carte, ordre, distances), PDF et
  CSV téléchargés ; aperçu à droite à 1 440 pixels ; plus de débordement à
  1 024 pixels ; barre d'actions sur téléphone.

## Fichiers

- Nouveaux, serveur : `moderation/notes.py` (notes et réponses types),
  `moderation/tournee.py` (ordre de passage, PDF), `api/vues_file.py`
  (notes, réponses types, actions groupées, export, tournée),
  `api/tests/test_file.py`, les 4 migrations.
- Modifiés, serveur : `moderation/prise_en_charge.py` (proposer, répondre),
  `moderation/services.py` (qui peut agir pendant une proposition),
  `utilisateurs/models.py` (`peut_traiter`), `signalements/models.py`,
  `moderation/models.py`, `notifications/models.py`, `api/vues_gestion.py`,
  `api/serialiseurs.py`, `api/urls.py`, `generer_demo`.
- Nouveaux, Angular : `pages/gestion/apercu.ts`, `barre-selection.ts`,
  `notes.ts`, `proposition.ts`, `tournee.ts`, `reponses-types.ts`,
  `file.spec.ts`, `partage/reponses-types.ts`.
- Modifiés, Angular : la file (`signalements.*`), la fiche
  (`signalement.*`), `traitement.ts`, `tableau-de-bord.html`,
  `partage/depot-photos.ts`, `partage/icone.ts`, `partage/cloche.ts`,
  `partage/carte.ts`, `core/api.ts`, `core/modeles.ts`, les routes et le
  menu de gestion.

## Choix faits pendant le lot

1. L'export CSV est ouvert à tous les membres d'un service (pas seulement
   l'administrateur), sans identité ni contact de l'auteur.
2. Le QR code d'un arrêt ouvre la **fiche** du dossier (où se trouve « Je
   suis sur place »), pas un itinéraire.
3. Après un refus sur un dossier libre, les agents ne peuvent pas le
   prendre tant que l'administrateur n'a pas décidé.
4. Un dossier déjà pris par A et proposé à B reste à A jusqu'à
   l'acceptation de B.
5. Les cases cochées ne survivent pas à un changement de page ou de filtre.
