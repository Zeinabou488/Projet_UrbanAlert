# Feuille de route : fonctionnalités à ajouter

Analyse du 19 décembre 2026, **relue et corrigée par Ibrahima le même
jour**. Cette fiche dit ce qui est **validé**, ce qui est **retiré** et ce
qui est **fait**. Les 19 questions ouvertes ont reçu leur réponse le
19 décembre : Ibrahima a pris **toutes mes propositions** (§ « Questions
répondues »). Tout reste **local** : aucun
hébergement, service payant ni argent réel. L'audit de sécurité est mis de
côté pour l'instant.

Elle est réécrite à chaque décision et à chaque lot terminé.

**Objectif (précisé par Ibrahima le 22 décembre 2026).** UrbanAlert est
né comme un projet scolaire ; Ibrahima veut maintenant le porter **au
niveau national**. Les autorités guinéennes promettent leur propre
plateforme de signalement pour 2027 (sans doute « AG Clic » de l'AGEROUTE,
limitée aux routes). Pour l'instant **on travaille la plateforme** : pas de
dossier de présentation, pour personne, tant que l'outil n'est pas sûr.

## Ordre de travail validé

Lots 1 à 10 (faits), lot 11 (à l'essai).

| Lot | Contenu | État |
|---|---|---|
| 1 | Carte de gestion | ✅ Fusionné dans `main` (pull request #8) |
| 2 | Points, deuxième étape : fiabilité, nouveaux gains, niveaux, badges, classements | ✅ Fusionné dans `main` (pull request #9) |
| 3 | Réparation confirmée par les habitants, contestation d'un faux « résolu » | ✅ Fusionné dans `main` (pull request #10) |
| 4 | Rémunération simulée | ✅ Fusionné dans `main` (pull request #11) |
| 4 bis | Dégâts causés par un tiers et conduites dangereuses : « Je sais ce qui a causé ce dégât », vidéo, suivi « casseur-payeur », réponse du service, signalement décisif, dossier PDF | ✅ Fusionné dans `main` (pull request #12), le 22 décembre 2026. Détail : [degats-et-conduites.md](degats-et-conduites.md) |
| 5 | Missions et signaleurs certifiés : missions sur une zone en cercle, code de mission, validation par l'agent, bonus disponible tout de suite, tableau de suivi ; signaleur certifié, × 1,5, attestation PDF | ✅ Fusionné dans `main` (pull request #13), le 22 décembre 2026. Détail : [missions-et-certifies.md](missions-et-certifies.md) |
| 6 | Rôles (administrateur de service, agent) et file de travail : « Je m'en occupe », un seul agent par dossier, « Confier à… », « Je suis sur place » à moins de 200 m, contestations tranchées par l'administrateur du service, signaleurs vérifiés en tête de file, Mon équipe et mot de passe provisoire | ✅ Fusionné dans `main` (pull request #14), le 23 décembre 2026. Détail : [roles-et-file.md](roles-et-file.md) |
| 6 bis | Confort de la file : aperçu à droite de la liste, sélection multiple, feuille de tournée, notes internes, réponses types, export CSV, photo prise avec l'appareil ; l'administrateur du service confie, l'agent accepte ou refuse | ✅ Fusionné dans `main` (pull request #15), le 23 décembre 2026. Détail : [confort-de-la-file.md](confort-de-la-file.md) |
| 7 | Citoyens : profil public, alerte de quartier, suivi, recherche, partage, recherche près de soi, position automatique ; revue des droits par rôle et « non » encadré | ✅ Fusionné dans `main` (pull request #16), le 23 décembre 2026. Détail : [citoyens-et-revue.md](citoyens-et-revue.md) |
| 8 | Administration : page Services (créer un service, types proposés ou non), annonces de travaux, journal complet et résumé de la veille, barème des points daté, carte de chaleur et palmarès des quartiers, export Open311 | ✅ Fusionné dans `main` (pull request #17), le 23 décembre 2026. Détail : [administration.md](administration.md) |
| 9 | Design : illustrations dessinées par type de problème, « Tous les types » pour un agent, périodes rapides et calendrier, file Confort / Compact, mini-carte des dossiers ouverts | ✅ Fusionné dans `main` (pull request #18), le 23 décembre 2026. Détail : [design.md](design.md) |
| 10 | Design national : accueil de la maquette « plateforme nationale » à l'identique, couleurs du drapeau, en-tête flottant, bandeau nuit sur toutes les pages publiques, barre de gestion nuit, bande du drapeau au fond du pied de page | ✅ Fusionné dans `main` (pull request #19), le 28 décembre 2026. Détail : [design-national.md](design-national.md) |
| 11 | Les 8 régions de Guinée : carte de l'accueil où chaque région clignote, signaler dans tout le pays, filtres et chiffres par région, agents par région, données de test dans chaque région | À l'essai sur le serveur 8002 (pull request #20), le 28 décembre 2026. Détail : [regions.md](regions.md) |

## Règle générale sur les points (décidée par Ibrahima)

- **On ne retire jamais de points** : un rejet ne coûte rien, il fait
  seulement disparaître le signalement du site.
- Les nouveaux gains sont **baissés** : 10 devient 5, 5 devient 3, 3 et 2
  deviennent 1.

## Lot 1 : carte de gestion ✅

Fusionnée dans `main` (pull request #8). Détail dans
[frontend-angular.md](frontend-angular.md) § 6.

## Lot 2 : points, deuxième étape ✅

Fusionné dans `main` (pull request #9) : détail complet dans
[points-et-niveaux.md](points-et-niveaux.md). Colonne « État » : ✅ fait,
⏳ dépend d'un autre lot.

| N° | Décision | État |
|---|---|---|
| 2 | **Fiabilité en %** à côté du niveau : résolus ÷ (résolus + rejetés + retirés), affichée à partir de 5 signalements jugés. Validée **à l'essai** : on la retire si le résultat ne plaît pas | ✅ |
| 3 | **Confirmer un problème** (« Moi aussi je l'ai vu ») : seuls les **5 premiers** à confirmer gagnent des points, quand le problème est résolu. Pas de limite par jour. Montant : Q2 | ✅ 1 point (Q2) |
| 4 | **Doublon** : ne rapporte rien et ne coûte rien. Le doublon est retiré du site public et relié à l'original ; l'auteur reçoit un seul message : « déjà signalé, pensez à regarder la carte avant de signaler » (Q9). L'auteur d'un doublon ne compte pas parmi les 5 premiers qui confirment | ✅ message (Q9) ; hors fiabilité |
| 4 bis | **Chercher avant de signaler** : filtrer les signalements en attente ou en cours par quartier et « près de moi » (Q10) | ✅ lot 7 |
| 5 | ~~Points quand d'autres signalent le même problème après soi~~ : **retiré** | — |
| 6 | **Vérifier une réparation** (répondre « oui, c'est réparé » avec une photo prise sur place, lot 3) : 3 points (Q3) | ✅ lot 3 |
| 7 | **Démasquer un faux « résolu »** : **10 points** si la contestation est confirmée (méthode au lot 3, Q4) | ✅ lot 3 |
| 8 | **Signalement exemplaire** (bouton de l'agent) : **5 points** | ✅ |
| 9 | **Quartier peu couvert** (moins de signalements que la moyenne de la ville sur 30 jours) : points × 1,5 | ✅ |
| 10 | **Série** : un signalement résolu chaque semaine pendant 4 semaines de suite : **20 points** | ✅ |
| 11 | **Rejet** : ne coûte **rien** | ✅ (et retrait : 0, Q5) |
| 12 | ~~Vigilant : 5 photos au lieu de 3~~ : **retiré** | — |
| 13 | **Sentinelle** : sa vérification d'une réparation compte ; il peut signaler un doublon | ✅ vérifie n'importe quelle réparation (lot 3) ; « signaler un doublon » à faire |
| 14 | **Gardien du quartier**, fiable à 90 % : badge « signaleur vérifié », ses signalements passent en tête de la file | ✅ coche « signaleur vérifié » ; ✅ tête de file (lot 6, juste après les urgences, pas pour un envoi anonyme) |
| 15 | **Pilier de la ville**, fiable à 95 % : ambassadeur de quartier (masque un commentaire injurieux, l'agent tranche), accès aux missions payées | ✅ titre d'ambassadeur ; ✅ missions (lot 5) : les missions réservées passent par la **certification**, ouverte dès **Gardien du quartier** (décision du 22 décembre) ; ⏳ masquer un commentaire |
| — | **Seuils baissés** : Vigilant 25 points, Sentinelle 100, Gardien 250, Pilier : Q6. **Nombre de signalements résolus exigé** par niveau (20 pour Vigilant) : Q7. **Bonus à chaque passage de niveau** : Q8 | ✅ niveaux par résolus seulement (Q7) : 20, 40, 80, 150 ; bonus (Q8) |
| 16 | **Badges** : premier problème résolu, 10 problèmes résolus, œil de lynx (10 exemplaires), toutes les communes, lève-tôt (avant 7 h), pompier (5 urgences résolues), fidèle (12 semaines), vérificateur (20 réparations vérifiées) | ✅ 8 badges (Vérificateur avec le lot 3) |
| 17-19 | **Classements** : du mois (remis à zéro), de tous les temps, par commune, par quartier, par service | ✅ |

## Lot 3 : réparation confirmée par les habitants ✅

Fusionné dans `main` le 20 décembre 2026 (pull request #10). Détail complet dans
[reparation-confirmee.md](reparation-confirmee.md). Ce qui était décidé :

1. Le service marque « résolu » avec sa photo.
2. L'auteur et les 5 premiers qui ont confirmé reçoivent : « Est-ce
   vraiment réparé ? Oui / Non ».
3. **Oui avec une photo** : vérification (point 6 du lot 2).
4. **Non** : **une nouvelle photo est obligatoire**, qui montre que le
   problème est toujours là. Le signalement passe « contesté » et revient
   dans la file du service. Quelqu'un tranche (Q4) :
   - contestation **confirmée** : le signalement est rouvert, le citoyen
     gagne 10 points, la page Transparence compte un « faux résolu » pour ce
     service ;
   - contestation **refusée** (photo d'un autre endroit, travaux bien
     faits) : rien ne change, aucun point retiré.
5. **Oui**, ou **7 jours** sans réponse : la résolution est confirmée et
   les points deviennent disponibles pour un paiement (fait au lot 4).
6. L'auteur note le service de 1 à 5 étoiles avec un mot ; moyenne sur la
   page Transparence.

Précisions apportées en le construisant :

- **Qui tranche (Q4)** : depuis le lot 6, **l'administrateur du
  service** ; s'il avait lui-même marqué « résolu », l'administrateur
  général. Celui qui a marqué « résolu » ne tranche jamais son propre
  travail (au lot 3, en attendant ce rôle, c'était un autre agent du
  service).
- Celui qui a marqué « résolu » peut **repasser le signalement « en
  cours »** : cela confirme la contestation (+10 pour l'habitant).
- La réparation est aussi confirmée **avant** les 7 jours si **tous** les
  habitants invités ont répondu « oui ».
- Les citoyens **Sentinelle** ou plus peuvent répondre sur n'importe quel
  signalement résolu (avantage du lot 2).
- Une commande quotidienne, `confirmer_resolutions`, confirme les
  réparations échues.

## Lot 4 : rémunération (simulée en local) ✅

Fusionné dans `main` le 21 décembre 2026 (pull request #11). Détail complet dans
[remuneration-simulee.md](remuneration-simulee.md). Ce qui était décidé
(avec les réponses Q12 à Q15) :

| Élément | Décision |
|---|---|
| Portefeuille | Points **en attente** (résolution pas encore confirmée) et points **disponibles** |
| Valeur | 1 point = 10 GNF, réglable par l'administrateur |
| Seuil | À partir de 500 points disponibles (5 000 GNF) |
| Fréquence | **À tout moment** dès que le seuil est atteint |
| Moyens | Crédit téléphonique, don à une cagnotte de quartier, Orange Money et MTN MoMo (Q12, simulés) |
| Validation | Chaque demande validée ou refusée avec motif, par l'administrateur principal (Q14) ; relevé PDF mensuel pour chaque citoyen |
| Budget | Enveloppe mensuelle réglable ; épuisée, les demandes attendent le mois suivant |
| Fraude | Un seul compte par numéro de téléphone ; demandes bloquées si la fiabilité baisse ; **pas de plafond de points par jour** ; alerte « toujours le même agent » pour l'administrateur, sans rien bloquer (Q15) |
| Conditions | Email confirmé, téléphone vérifié (code affiché en local), fiabilité ≥ 80 % (Q13) |
| Transparence | Total versé chaque mois affiché sur la page Transparence |

Précisions apportées en le construisant :

- Une seule demande **en attente** à la fois ; le citoyen peut l'annuler
  avant la décision.
- Les points d'un signalement deviennent disponibles à la **confirmation
  de la réparation** (lot 3) ; une fois disponibles, ils le restent.
- La fiabilité ne bloque pas tant qu'elle n'est pas mesurée (moins de
  5 signalements jugés).
- Alerte « toujours le même agent » : au moins 5 problèmes résolus, dont
  au moins 75 % marqués « résolu » par le même compte.
- Le code du téléphone n'est affiché qu'en développement (`SMS_SIMULES`) ;
  en production, il faudra une passerelle SMS.
- Les réglages (valeur du point, seuil, budget, fiabilité minimum) sont
  modifiables sur la page Paiements et, depuis le lot 8, sur la page
  Réglages des points avec le barème.

## Lot 4 bis : dégâts causés par un tiers et conduites dangereuses

Décidé par Ibrahima le 22 décembre 2026 (questions Q20 à Q28) et **fait le
même jour** (branche `degats-et-conduites`, fusionnée dans `main`, pull request #12) : le
fonctionnement détaillé est dans [degats-et-conduites.md](degats-et-conduites.md).
Point de départ : une vidéo partagée sur Facebook montrait un camion qui roulait
sur un trottoir pour éviter un bouchon et l'abîmait ; les autorités ont
remercié les citoyens et promis une plateforme de signalement pour 2027.
La loi sur la protection du patrimoine routier national (adoptée en 2016)
compte les trottoirs dans ce patrimoine et pose le principe
« casseur-payeur ». L'AGEROUTE fait déjà immobiliser des camions qui
abîment la chaussée (Yimbaya, juin 2025).

| Élément | Décision |
|---|---|
| **« Je sais ce qui a causé ce dégât »** (Q20) | Case du formulaire, **pour tous les services** : un camion peut abîmer un trottoir, renverser un poteau, casser une conduite, déraper et percuter les boutiques au bord de la route. Le citoyen précise le type de véhicule, la **plaque** (s'il l'a), la date et l'heure, et ce qu'il a vu. La plaque est une indication, pas une accusation : **seul le service la voit**, jamais le public ; c'est l'agent qui vérifie |
| **Conduites dangereuses** (Q21) | Nouveau type de signalement : une **mauvaise conduite dans la circulation** (rouler sur le trottoir, à contresens, refus de priorité dangereux…), avec une vidéo du véhicule. Même règle de confidentialité pour la plaque |
| **Vidéo** (Q22) | **60 secondes au plus** (30 conseillées), **45 Mo au plus**, contrôlée comme les photos (vrai fichier vidéo, format accepté). **Visible d'abord par le service et l'administration seulement** ; elle ne devient publique **qu'après validation par l'agent** |
| **Suivi « casseur-payeur »** (Q23) | L'agent note ce qui a été fait : responsable identifié, véhicule immobilisé, procès-verbal, montant du préjudice, réparation payée par le responsable. **Le site ne donne aucune amende** : il garde seulement la trace. Page Transparence : « N dégâts réparés aux frais du responsable » |
| **Réponse du service** (Q24) | Bloc « Réponse du service » **visible de tous** sur la fiche du signalement : l'équivalent du communiqué publié sur Facebook, mais à côté du problème. L'auteur et ceux qui ont confirmé sont prévenus |
| **Signalement décisif** (Q25) | **+10 points** quand le signalement a permis d'identifier le responsable, comme pour un faux « résolu » démasqué, avec un **message de remerciement** du service. Versés **seulement une fois l'identification confirmée par l'agent** (contre les dénonciations hasardeuses) |
| **Dossier PDF** (Q26) | Dossier d'un signalement (photos, position, dates, historique, suivi) que le service peut transmettre à l'AGEROUTE ou à la police. Le format standard Open311 viendra plus tard (lot 8) |

Choix faits en attendant la confirmation d'Ibrahima (appliqués dans le lot,
faciles à changer) :

- la réponse du service est publiée **directement par l'agent**,
  enregistrée dans le journal, et l'administrateur général peut la
  masquer (comme un commentaire) ;
- les conduites dangereuses vont au **Service de la sécurité publique** ;
- le **partage WhatsApp et Facebook** (bouton « Partager », aperçu du lien
  avec photo, titre, quartier et statut) : **fait au lot 7**.

## Lot 5 : missions et signaleurs certifiés ✅

**Fait le 22 décembre 2026** (branche `missions-et-certifies`, fusionnée dans `main`, pull request #13) : le
fonctionnement détaillé est dans [missions-et-certifies.md](missions-et-certifies.md).

- **Missions** publiées par un service ou l'administrateur : zone sur la
  carte (**un cercle** : centre et rayon), types acceptés, bonus par
  signalement validé, nombre de places, **objectif** (qui borne le budget),
  date limite. Rattachement d'un signalement à une mission (Q16) : bouton,
  proposition dans la zone et code court, les trois sont faits.
- **Signaleur certifié** : fiabilité ≥ 95 %, charte acceptée, validation par
  l'administrateur général. Missions réservées, barème × 1,5 sans cumul
  (Q17), attestation d'engagement citoyen en PDF, pastille « Certifié ».
- Pas de formulaires personnalisables pour l'instant (idée retirée par
  Ibrahima).
- Tableau de suivi des missions : progression, carte, validation et refus
  avec motif, clôture avec bilan, paiement (points et GNF simulés).

Trois choix faits par Ibrahima au début du lot (22 décembre 2026) :

| Question | Réponse |
|---|---|
| Qui peut participer à une mission ? | **Le service choisit** pour chaque mission : les citoyens fiables (fiabilité ≥ 80 % ou pas encore mesurée) ou les signaleurs certifiés seulement |
| À partir de quel niveau peut-on être certifié ? | **Gardien du quartier** (80 problèmes résolus), et non plus Pilier de la ville |
| Quand le bonus de mission est-il gagné ? | Quand **l'agent valide** le signalement pour la mission ; il est disponible tout de suite |

## Lot 6 : rôles et file de travail

Découpé en deux parties par Ibrahima au début du lot (22 décembre 2026),
avec trois autres choix : accès des agents par **mot de passe provisoire**,
**un seul agent** par dossier, **agents de démonstration** créés par
`generer_demo`. Détail : [roles-et-file.md](roles-et-file.md).

**Première partie (faite, fusionnée par la pull request #14)** :

- ✅ **Quatre comptes** : administrateur principal, **administrateur de
  service**, **agent**, citoyen. Les comptes de service actuels (`ibra*`)
  sont devenus administrateurs de service (migration). Partage des droits
  appliqué : Q18.
- ✅ L'administrateur de service **crée les agents** de son service depuis
  **Mon équipe** : photo, nom, prénom, quartier, téléphone, email (pas
  d'affiliation) ; identifiant et mot de passe provisoire fabriqués par le
  site, à changer à la première connexion.
- ✅ L'administrateur principal voit toutes les personnes et filtre par
  rôle, service, etc. (page Comptes, et « Équipes » par service).
- ✅ **« Je m'en occupe »** : un agent prend un signalement ; filtres
  « Mes dossiers », « Non pris en charge » et « Dossiers d'un agent… » ;
  l'administrateur du service peut **confier** un dossier.
- ✅ **« Je suis sur place »** : position vérifiée à 200 m, l'auteur est
  prévenu, le signalement passe « en cours » (Q19). **Pas d'itinéraire**
  (retiré).
- ✅ Contestations tranchées par l'administrateur du service (Q4) ;
  signaleurs vérifiés en tête de file (point 14 du lot 2).

**Lot 6 bis (fait, fusionné par la pull request #15 le 23 décembre 2026)** : aperçu à droite de la liste,
sélection multiple, feuille de tournée (page avec carte et PDF avec QR
codes), notes internes, réponses types (fournies par service, modifiables
par l'administrateur du service), export CSV, photo prise avec l'appareil ;
la file ne déborde plus à 1 024 pixels. **Règle changée par Ibrahima** :
l'administrateur du service **ne prend plus de dossier** (« Je m'en
occupe » retiré) ; il le **confie** à un agent, qui **accepte** (le
dossier lui est affecté) ou **refuse** (l'administrateur est informé et le
propose à un autre agent ou le remet dans la file). Détail :
[confort-de-la-file.md](confort-de-la-file.md).

## Lot 7 : citoyens ✅

Fusionné dans `main` (pull request #16) : détail complet dans
[citoyens-et-revue.md](citoyens-et-revue.md).

- ✅ Profil public (niveau, fiabilité, badges, résolus hors anonymes, que
  l'habitant peut masquer), alerte de quartier (5 quartiers au plus),
  suivre n'importe quel signalement, recherche rapide (« / » ou Ctrl+K),
  partage WhatsApp et Facebook avec l'aperçu du lien (Q27).
- ✅ **Recherche près de soi** avant de signaler : 100 m, 500 m, 1 km,
  filtre par quartier, « en attente ou en cours » (Q10).
- ✅ **Position automatique** du téléphone dans le formulaire, la carte
  reste pour corriger (Q11).
- ✅ Retours d'Ibrahima du 23 décembre : revue des droits par rôle
  (« Moi aussi » pour les habitants, « Je suis sur place » pour les
  agents, « en cours » et « résolu » par l'agent, l'administrateur général
  ne signale plus, badge du service sur les commentaires), « Non, c'est
  toujours là » encadré (sur place, motif, simple avis, pause), profil sur
  deux colonnes, points et portefeuille distingués, carte Plan / Satellite
  limitée à la Guinée, charge des agents dans « Confier à… », données de
  démonstration plus vivantes.
- Plus tard : description vocale, langues nationales, application hors
  réseau.

## Lot 8 : administration ✅

Fait le 23 décembre 2026 avec les réponses Q29 à Q32 ; détail dans
[administration.md](administration.md).

Page Services (nom, couleur, icône, sous-catégories, sensibilité),
**annonces de travaux** des services (carte publique, proposées avant
l'envoi), carte de chaleur et palmarès des quartiers, administrateur de
service qui **reçoit tout ce qui concerne son service**, journal complet
filtrable, réglages des points (barème, valeur, budget, paiements),
**export au format standard Open311** (Q26), pour échanger les
signalements avec d'autres outils comme « AG Clic » de l'AGEROUTE.

## Lot 9 : design ✅

Fait le 23 décembre 2026 ; détail dans [design.md](design.md). Ibrahima a
pris les quatre propositions :

- **illustrations** : une scène dessinée par type de problème, « avant »
  le problème, « après » la même scène réparée (données de démonstration) ;
- **lignes de la file** : bouton Confort / Compact gardé par le navigateur ;
- **mini-carte** du tableau de bord : les dossiers ouverts du service (toute
  la ville pour l'administrateur général), un clic ouvre le dossier ou la
  carte de gestion ;
- **périodes** : périodes rapides et calendrier aux couleurs du site dans
  la file, le journal et les statistiques (qui gagnent une période).

En plus : « Tous les types » pour un membre d'un service dans la file.

## Lot 10 : design national ✅

Demandé le 24 décembre 2026 ; détail dans [design-national.md](design-national.md).
Ibrahima a préféré le design de la maquette « plateforme nationale » :

- **la page d'accueil reprise à l'identique** avec ses animations (carte de
  la Guinée en points, derniers signalements qui défilent sur Conakry) ;
- **toutes les autres pages** dans le même esprit, publiques et de gestion ;
- **la bande rouge, jaune, vert** du haut du site descend au fond du pied de
  page.

Essayé sur un serveur à part (port 8002), puis validé par Ibrahima le
28 décembre 2026. **Le serveur d'essai reste** : les modifications y passent
d'abord, puis vont sur le serveur de base quand elles sont validées.

## Lot 11 : les 8 régions de Guinée

Demandé le 28 décembre 2026 ; détail dans [regions.md](regions.md). À
l'essai sur le serveur 8002, en attente de la validation d'Ibrahima.

- **la carte de l'accueil** : les 8 régions clignotent, chacune ouvre sa
  carte ;
- **signaler partout en Guinée** : 38 communes urbaines, 707 quartiers ;
- **filtrer et comparer par région** : liste, cartes, transparence,
  classement, tableau de bord, statistiques, rapport PDF ;
- **agents prévenus dans leur région**, et proposés en premier ;
- **données de test** : 12 à 18 citoyens par région de l'intérieur.

À décider ensuite : un agent doit-il voir les dossiers des autres régions ?
Faut-il ajouter les communes rurales ?

## Questions répondues (19 décembre 2026)

Ibrahima a répondu « Oui, tes propositions » : chaque question a pour
réponse la proposition ci-dessous.

| N° | Question | Réponse | Appliquée |
|---|---|---|---|
| Q1 | Le barème des résolutions (10 / 25 / 50, +25 urgence) baisse-t-il aussi ? | Non, on le garde : c'est le gain principal | ✅ lot 2 |
| Q2 | Confirmer un problème : 2 points ou 1 point ? | 1 point | ✅ lot 2 |
| Q3 | Vérifier une réparation avec photo : 3 points ? | Oui | Lot 3 |
| Q4 | Qui tranche une contestation de « résolu » ? | L'administrateur du service, ou l'administrateur principal si c'est l'administrateur du service qui avait marqué « résolu » | Lot 3, appliqué complètement au lot 6 |
| Q5 | Retrait pour faux ou abus : passer de −25 à 0 ? | Oui : seuls les points gagnés par ce signalement sont annulés | ✅ lot 2 (anciennes pénalités rendues) |
| Q6 | Seuil du niveau Pilier ? | 500 points ; **sans objet** depuis Q7 (niveaux par résolus) | — |
| Q7 | Niveaux : points et résolus, ou résolus seulement ? | Résolus seulement : 20, 40, 80, 150, avec la fiabilité pour Gardien (90 %) et Pilier (95 %) | ✅ lot 2 |
| Q8 | Bonus à chaque passage de niveau ? | Vigilant +5, Sentinelle +10, Gardien +25, Pilier +50 | ✅ lot 2 |
| Q9 | Doublon : un seul message « déjà signalé, regardez la carte avant » ? | Oui | ✅ lot 2 |
| Q10 | « Près de moi » : rayons 100 m, 500 m, 1 km ? | Oui | ✅ Lot 7 |
| Q11 | Position demandée automatiquement à l'ouverture du formulaire sur téléphone ? | Oui, la carte reste pour corriger | ✅ Lot 7 |
| Q12 | Orange Money et MTN MoMo en plus du crédit et de la cagnotte ? | Oui (simulés) | Lot 4 |
| Q13 | Conditions de paiement : email confirmé, téléphone vérifié (code affiché en local), fiabilité ≥ 80 % ? | Oui | Lot 4 |
| Q14 | Qui valide les paiements ? | L'administrateur principal | Lot 4 |
| Q15 | Alerte « toujours le même agent » pour l'administrateur, sans rien bloquer ? | Oui | Lot 4 |
| Q16 | Rattacher un signalement à une mission : bouton « Signaler pour cette mission » + proposition automatique dans la zone + code court de mission ? | Oui | Lot 5 |
| Q17 | Signaleur certifié : barème × 1,5, sans cumul avec le quartier peu couvert ? | Oui | Lot 5 |
| Q18 | Droits : agent (prendre, traiter, résoudre, sur place, notes) ; administrateur de service (en plus : agents, rejets, retraits, transferts, doublons, délais, stats, rapports, missions, annonces, contestations) ; administrateur principal (tout, plus services, points, paiements, comptes) ? | Oui | Lot 6 |
| Q19 | « Je suis sur place » : position vérifiée (200 m) et l'auteur prévenu « une équipe est sur place » ? | Oui | Lot 6 |

## Questions répondues (22 décembre 2026)

Après la recherche sur l'affaire du camion et le trottoir : Ibrahima a
répondu à chaque proposition.

| N° | Question | Réponse | Appliquée |
|---|---|---|---|
| Q20 | Une case « Je sais ce qui a causé ce dégât » (véhicule, plaque, date, heure) pour tous les services ? | Oui : un camion peut abîmer un trottoir, renverser un poteau, déraper et percuter des boutiques ; la plaque reste visible du service seulement | Lot 4 bis |
| Q21 | Signaler aussi les mauvaises conduites dans la circulation ? | Oui, avec une vidéo du véhicule (idée d'Ibrahima) | Lot 4 bis |
| Q22 | Vidéo : durée, poids, visibilité ? | 30 secondes conseillées, **60 secondes au plus**, **45 Mo au plus**, contrôlée comme les photos ; visible par le service et l'administration, publique seulement **après validation de l'agent** | Lot 4 bis |
| Q23 | Suivi « casseur-payeur » (responsable, immobilisation, procès-verbal, préjudice, réparation payée), sans amende donnée par le site ? | Oui, avec le total sur la page Transparence | Lot 4 bis |
| Q24 | Réponse officielle du service, visible de tous sur la fiche ? | Oui | Lot 4 bis |
| Q25 | +10 points pour un signalement qui a permis d'identifier le responsable, versés après confirmation de l'agent ? | Oui, avec un message de remerciement | Lot 4 bis |
| Q26 | Dossier PDF d'un signalement à transmettre ; Open311 plus tard ? | Oui | Lot 4 bis (PDF), lot 8 (Open311) |
| Q27 | Partage WhatsApp et Facebook avec un bel aperçu du lien ? | Oui, au lot 7 comme prévu | ✅ Lot 7 |
| Q28 | But du projet ? | Passer d'un projet scolaire à une plateforme nationale ; **pas de dossier de présentation pour l'instant**, on travaille d'abord l'outil | — |

## Questions répondues (23 décembre 2026, lot 8)

| N° | Question | Réponse | Appliquée |
|---|---|---|---|
| Q29 | Page Services : modifier seulement les services existants, ou aussi en créer ? | **Aussi créer un service** (l'administrateur général) | ✅ Lot 8 |
| Q30 | Un nouveau barème des points vaut-il pour les points déjà gagnés ? | **Seulement pour l'avenir** : chaque gain garde le barème du jour où il est gagné | ✅ Lot 8 |
| Q31 | Que reçoit l'administrateur d'un service ? | **Tout ce qui concerne son service** : le fil complet (quel agent a pris quel signalement, etc.) et un résumé | ✅ Lot 8 (journal et résumé de la veille) |
| Q32 | Carte de chaleur et palmarès des quartiers : pour qui ? | **Pour tout le monde** : habitants, agents, administrateurs de service, administrateur général | ✅ Lot 8 |
