# Feuille de route : fonctionnalités à ajouter

Analyse demandée par Ibrahima le 19 décembre 2026, après avoir constaté
qu'un agent de service connecté **ne voit nulle part la carte de ses
signalements**. Elle liste les fonctionnalités qui rendraient UrbanAlert
plus complet et plus logique, **en commençant par les points et la
notoriété**. Tout reste **local** : aucun hébergement, service payant ou
compte externe. Les mots de passe, les limites de connexion et l'audit de
sécurité sont volontairement laissés de côté pour l'instant.

Cette fiche est réécrite à chaque lot terminé : la colonne « État » dit où
en est chaque proposition. Les chiffres (points, seuils) sont des
**propositions** à valider avant de coder.

## D'où viennent ces idées

- Parcours du site avec un agent (`ibravoir`, voirie) et un citoyen.
- Les plateformes de signalement citoyen connues : FixMyStreet
  (Royaume-Uni), SeeClickFix (États-Unis), « Dans ma rue » (Paris),
  Ushahidi (Kenya), le standard ouvert Open311. Toutes ont une carte de
  travail pour les services, un suivi public et une confirmation de la
  réparation par les habitants.
- Les systèmes de réputation qui marchent : des privilèges qui se
  débloquent avec la confiance (forums d'entraide), des missions ciblées
  (cartographie humanitaire), des récompenses en crédit téléphonique
  (programmes de collecte de données en Afrique de l'Ouest).
- La réalité de Conakry : réseau mobile irrégulier, Android d'entrée de
  gamme, Orange Money et MTN MoMo, langues nationales, beaucoup de jeunes
  qui cherchent un revenu.

## Vue d'ensemble

| Lot | Contenu | Taille | État |
|---|---|---|---|
| **1** | **Carte de gestion** pour les agents et l'administration | Moyenne | ✅ Fait (branche `carte-de-gestion`) |
| **2** | **Points, acte 2** : fiabilité, points pour vérifier, privilèges par niveau, badges, classements par quartier et par mois | Moyenne | À faire |
| **3** | **Confirmation de la réparation** par les habitants, réouverture, avis sur le service | Moyenne | À faire |
| **4** | **Rémunération** : portefeuille, points en attente puis disponibles, demandes de paiement validées par l'administrateur (simulées en local) | Moyenne | À décider |
| **5** | **Missions** et **signaleurs certifiés** : faire du signalement un vrai travail | Grande | À faire |
| 6 | File de travail des agents : « je m'en occupe », aperçu, actions groupées, notes internes, réponses types, export CSV, feuille de tournée | Grande | À faire |
| 7 | Citoyens : profil public, alerte de quartier, suivi, recherche rapide, partage | Moyenne | À faire |
| 8 | Administration : services modifiables, annonces de travaux, carte de chaleur, chef de service, journal complet | Moyenne | À faire |
| 9 | Design : vraies images de démonstration, filtres de l'agent, périodes rapides, listes plus denses | Moyenne | À faire |

## Lot 2 : points, acte 2 (notoriété)

Aujourd'hui, seul l'auteur d'un signalement résolu gagne des points. La
notoriété se résume au total. Proposition : **deux mesures** et des
**privilèges**.

### Deux mesures plutôt qu'une

| Mesure | Ce qu'elle dit | Calcul |
|---|---|---|
| **Points** | Combien la personne a apporté | Comme aujourd'hui, plus les gains ci-dessous |
| **Fiabilité** (en %) | Peut-on lui faire confiance ? | Signalements résolus ÷ (résolus + rejetés + retirés), à partir de 5 signalements jugés |

La fiabilité s'affiche à côté du niveau (« Sentinelle · fiable à 94 % »).
Elle est indispensable avant de payer qui que ce soit : 1 000 points avec
40 % de fiabilité ne valent pas 1 000 points avec 98 %.

### Nouveaux gains proposés

| Action | Points | Condition |
|---|---|---|
| Confirmer un problème (« Moi aussi je l'ai vu ») | +2 | Seulement quand ce problème est résolu ; 10 par jour au plus |
| Signaler un problème déjà signalé (doublon) | +3 | Quand l'original est résolu : il a vu un vrai problème |
| Être l'auteur d'un problème signalé en doublon par d'autres | +5 par doublon, 5 au plus | Mesure l'importance du problème |
| Vérifier une réparation (« oui, c'est réparé », avec photo) | +5 | Lot 3 |
| Signaler un faux « résolu » qui se confirme | +15 | Lot 3 : le service rouvre et répare vraiment |
| Signalement jugé **exemplaire** par l'agent (photo nette, position exacte, description utile) | +10 | Bouton dans la fiche de traitement |
| Signalement dans un **quartier peu couvert** | ×1,5 | Quartiers sous la moyenne de la ville sur 30 jours |
| Série : au moins un signalement résolu par semaine, 4 semaines de suite | +20 | Récompense la régularité |

Pertes proposées en plus du retrait (−25) : **rejet** −5 si la fiabilité
tombe sous 70 % (le premier rejet ne coûte rien : on apprend).

### Privilèges débloqués par niveau

| Niveau | Privilège |
|---|---|
| Vigilant (50) | 5 photos par signalement au lieu de 3 |
| Sentinelle (200) | Sa vérification d'une réparation compte (lot 3) ; peut proposer un doublon |
| Gardien du quartier (500), fiable à 90 % | Badge « signaleur vérifié » : ses signalements arrivent en tête de la file du service |
| Pilier de la ville (1 000), fiable à 95 % | **Ambassadeur de quartier** : masque un commentaire injurieux dans ses quartiers (l'agent tranche), candidate aux missions payées (lot 5) |

### Badges

« Premier problème résolu », « 10 problèmes résolus », « Œil de lynx »
(10 signalements exemplaires), « Toutes les communes », « Lève-tôt »
(signalé avant 7 h), « Pompier » (5 urgences résolues), « Fidèle » (série de
12 semaines), « Vérificateur » (20 réparations vérifiées). Affichés sur le
profil public (lot 7) et notifiés.

### Classements

- Par **mois** (remis à zéro chaque mois : un nouveau venu a sa chance) et
  depuis toujours.
- Par **commune** et par **quartier** : « Gardien de Matoto en décembre ».
- Par **service** : qui fait le plus résoudre de problèmes d'eau ?

## Lot 3 : la réparation confirmée par les habitants

C'est la fonctionnalité la plus importante de FixMyStreet, et elle manque.

1. Le service marque « résolu » avec sa photo.
2. L'auteur et ceux qui ont confirmé le problème reçoivent : « Est-ce
   vraiment réparé ? Oui / Non ».
3. **Non**, avec une photo : le signalement est **rouvert**, le service est
   prévenu, la transparence compte un « faux résolu ».
4. **Oui**, ou 7 jours sans réponse : la résolution est **confirmée**, les
   points deviennent définitifs (lot 4).
5. L'auteur peut noter le service (1 à 5 étoiles et un mot). La moyenne
   s'affiche sur la page Transparence.

## Lot 4 : rémunération

Il faut **tes décisions** avant de coder : valeur du point, seuil minimum,
fréquence, plafond mensuel. En local, tout est **simulé** : aucun argent ne
bouge, aucun numéro n'est contacté.

| Élément | Proposition |
|---|---|
| Portefeuille | Points **en attente** (résolution non confirmée, 7 jours) et points **disponibles** |
| Valeur | Par exemple 1 point = 10 GNF, fixée par l'administrateur, modifiable |
| Seuil | Retrait possible à partir de 500 points disponibles |
| Conditions | Compte avec email confirmé, numéro de téléphone vérifié, fiabilité ≥ 80 % |
| Moyens | Orange Money, MTN MoMo, **crédit téléphonique** (souvent plus simple à verser), ou don à une **cagnotte de quartier** |
| Validation | L'administrateur valide ou refuse chaque demande, avec motif ; un relevé PDF mensuel par citoyen |
| Budget | Enveloppe mensuelle : quand elle est épuisée, les demandes attendent le mois suivant |
| Anti-fraude | Un compte par numéro ; pas plus de N points par jour ; alerte si un citoyen voit presque toujours ses signalements résolus par le même agent ; demandes bloquées si la fiabilité baisse |
| Transparence | Total versé par mois sur la page Transparence |

## Lot 5 : missions et signaleurs certifiés

Pour ceux qui veulent **en faire leur travail**, comme tu le décrivais.

- **Missions** publiées par un service ou l'administrateur : « Recenser
  les lampadaires en panne à Kaloum avant vendredi », zone dessinée sur la
  carte, catégories acceptées, points par signalement validé (bonus), nombre
  de places.
- **Signaleur certifié** : candidature depuis le profil (niveau Pilier,
  fiabilité ≥ 95 %), courte charte à accepter, validation par
  l'administrateur. Accès aux missions, barème plus élevé, attestation
  d'engagement citoyen en PDF (utile pour un CV).
- Tableau des missions : progression, carte des signalements reçus, clôture
  et paiement des points de la mission.

## Lot 6 : file de travail des agents

| Constat | Proposition |
|---|---|
| Tous les agents d'un service voient la même file sans savoir qui s'occupe de quoi | « Je m'en occupe », filtre « Mes dossiers », nom de l'agent sur la ligne |
| Il faut ouvrir chaque fiche puis revenir | Aperçu à droite de la liste, avec les actions |
| Traitement un par un | Sélection multiple : passer en cours, transférer, imprimer une **feuille de tournée** d'un quartier |
| Échanges entre agents hors du site | **Notes internes**, jamais visibles du public |
| Mêmes messages réécrits | **Réponses types** par service |
| Pas de sortie des données | **Export CSV** de la liste filtrée |
| Rien n'aide sur le terrain | **Itinéraire** vers le signalement, « je suis sur place », photo prise avec l'appareil |

## Lot 7 : citoyens

- **Profil public** `/citoyens/<nom>` : niveau, fiabilité, badges,
  problèmes résolus (sans ceux faits en anonyme).
- **Alerte de quartier** : être prévenu des nouveaux signalements d'un
  quartier choisi.
- **Suivre** n'importe quel signalement (aujourd'hui seulement ceux qu'on a
  confirmés).
- **Recherche rapide** dans l'en-tête (numéro, quartier, mot).
- **Partage** WhatsApp avec l'aperçu du signalement.
- Plus tard : description vocale, langues nationales, application
  installable qui fonctionne sans réseau.

## Lot 8 : administration

- Page **Services** : nom, couleur, icône, sous-catégories, sensibilité
  (aujourd'hui seulement dans la console Django).
- **Annonces de travaux** : « coupure d'eau prévue à Matoto le 20 »,
  affichées sur la carte publique et proposées avant l'envoi d'un
  signalement (moins de doublons).
- **Carte de chaleur** et palmarès des quartiers sur une période.
- Rôle **chef de service** : valide les rejets et les retraits de son
  service, reçoit les retards.
- **Journal** complet, filtrable par agent, service, action et période.
- Réglages des points (lots 2 à 5) : barème, valeur, budget, demandes de
  paiement.

## Lot 9 : design

| Constat | Proposition |
|---|---|
| Les photos de démonstration sont des aplats de couleur : les listes et les fiches paraissent vides | Illustrations de démonstration par type de problème, générées par `generer_demo` |
| Un agent voit « Toutes les catégories » alors qu'il n'en traite qu'une | Pour lui : « Tous les types » (ses sous-catégories) |
| Dates en « jj/mm/aaaa » du navigateur | Périodes rapides (7 jours, 30 jours, ce mois) et calendrier aux couleurs du site |
| Lignes hautes dans la file de traitement : 5 signalements par écran | Lignes compactes, aperçu à droite (lot 6) |
| Tableau de bord sans vue géographique | Lien vers la carte de gestion (lot 1), puis mini-carte |

## Ce qui est fait dans le lot 1

Voir la section « Carte de gestion » de
[frontend-angular.md](frontend-angular.md) et la route
`/api/gestion/carte/` dans [api.md](api.md).
