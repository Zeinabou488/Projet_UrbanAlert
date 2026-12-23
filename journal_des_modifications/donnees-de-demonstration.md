# Données de démonstration

> **But :** tester l'application et ses statistiques avec une base remplie
> comme après plusieurs mois d'utilisation, sans saisir les signalements à
> la main. **Uniquement sur un poste de développement** : les mots de passe
> ci-dessous sont publics.

## 1. La commande

```bash
cd UrbanAlert
python manage.py generer_demo                  # crée les données
python manage.py generer_demo --reinitialiser  # les recrée (après une modification)
python manage.py generer_demo --supprimer      # les retire, sans rien recréer
```

- Elle **refuse de tourner si `DEBUG=False`** : impossible de la lancer en
  production par erreur.
- Elle refuse aussi si un **vrai** compte porte déjà l'un des identifiants
  ci-dessous (par exemple un `ibravoir` créé à la main) : elle ne touche
  jamais aux vrais comptes.
- Lancée deux fois de suite, elle s'arrête : il faut choisir
  `--reinitialiser` ou `--supprimer`.
- Options : `--par-service 50` (minimum par service, 50 par défaut) et
  `--graine 2026` (la même graine redonne les mêmes données).
- **Faire une sauvegarde avant** (voir [installation.md](installation.md)) :
  la base `alert` d'Ibrahima a été sauvegardée le 16 décembre 2026 dans
  `sauvegardes/alert-avant-demo-2026-12-16.dump` avant la première génération.

## 2. Les comptes créés

| Compte | Mot de passe | Rôle |
|---|---|---|
| `ibravoir` | `123456789` | Administrateur du Service de la voirie |
| `ibraeaup` | `123456789` | Administrateur du Service de l'eau potable |
| `ibraelec` | `123456789` | Administrateur du Service de l'électricité et de l'éclairage |
| `ibraassa` | `123456789` | Administrateur du Service de l'assainissement |
| `ibraprop` | `123456789` | Administrateur du Service de la propreté urbaine |
| `ibraurba` | `123456789` | Administrateur du Service de l'urbanisme |
| `ibraenvi` | `123456789` | Administrateur du Service de l'environnement |
| `ibrasant` | `123456789` | Administrateur du Service de santé publique |
| `ibrasecu` | `123456789` | Administrateur du Service de la sécurité publique |
| `ibravoir1`, `ibravoir2`… `ibrasecu3` | le même que les administrateurs | **2 ou 3 agents de terrain par service** (lot 6), 24 à la dernière génération |
| `ibraa` à `ibraz`, puis `ibraaa` à `ibraaz` | `1234` | 52 citoyens |

- Identifiant d'un administrateur de service : « ibra » + les 4 premières
  lettres du nom du service, sans accent (« eau potable » → `ibraeaup`).
  Ses agents ajoutent un chiffre (`ibraeaup1`, `ibraeaup2`…) ; ils ont un
  prénom, un nom, un téléphone (`629…`) et un secteur. Depuis le lot 6, les
  agents traitent la plupart des dossiers (certains confiés par
  l'administrateur), indiquent qu'ils sont sur place, et reçoivent les
  notifications qui vont avec. Voir [roles-et-file.md](roles-et-file.md).
- Adresses : `<identifiant>@demo.urbanalert.test` (domaine réservé aux
  tests, aucun email ne part). C'est à cette adresse que la commande
  reconnaît ses comptes.
- Les citoyens se sont « inscrits » à des dates étalées : une douzaine
  avant le 1er août, les autres au fil des mois. Quelques-uns sont très
  actifs, la plupart occasionnels.

## 3. Les signalements créés

Résultat de la dernière génération, le 23 décembre 2026 (lot 9), dans
la base `alert` (résumé affiché par la commande ; 635 signalements en base,
missions comprises). Les nombres bougent un peu d'une génération à
l'autre, car les dates partent d'aujourd'hui :

| Service | Signalements | Résolus | En cours | En attente | Rejetés | En retard |
|---|---|---|---|---|---|---|
| Voirie | 82 | 44 | 11 | 21 | 6 | 17 |
| Eau potable | 70 | 46 | 6 | 13 | 5 | 13 |
| Électricité et éclairage | 83 | 50 | 7 | 16 | 10 | 16 |
| Assainissement | 76 | 52 | 3 | 8 | 13 | 9 |
| Propreté urbaine | 70 | 39 | 13 | 11 | 7 | 20 |
| Urbanisme | 67 | 33 | 15 | 10 | 9 | 9 |
| Environnement | 65 | 42 | 8 | 10 | 5 | 15 |
| Santé publique | 53 | 38 | 4 | 5 | 6 | 7 |
| Sécurité publique | 60 | 43 | 6 | 7 | 4 | 11 |
| **Total** | **626** | **387 (62 %)** | **73 (12 %)** | **101 (16 %)** | **65 (10 %)** | **117** |

Avec : 1 520 changements de statut, 1 002 photos (des scènes dessinées
propres à chaque type de problème depuis le lot 9), 1 631 soutiens,
673 commentaires, 6 803 notifications, 1 076 lignes du journal de
modération.

**Administration** (lot 8) : **10 annonces de travaux**, une ou deux par
service, à partir de modèles réalistes (réfection de chaussée avec route
fermée, coupure d'eau pour une conduite, coupure d'électricité pour un
transformateur, curage des caniveaux, collecte des encombrants, plantation
d'arbres…) : 4 en cours, 3 à venir, 2 terminées et 1 annulée avec son
motif. Elles sont placées de préférence dans des quartiers suivis : à la
dernière génération, **14 habitants** ont reçu la notification. Une
**deuxième version du barème** entre en vigueur cinq semaines avant la fin
(le 18 novembre : vérification 3 → 5, série 20 → 25) ; les gains d'avant
gardent l'ancien barème. **52 lignes d'administration** au journal
(agents ajoutés par l'administrateur du service, délais réglés, missions
publiées et clôturées, annonces publiées et annulées) et le **résumé de la
veille** reçu ce matin par chacun des 9 administrateurs de service. Voir
[administration.md](administration.md).

**Discussions** (lot 7) : sous environ 30 % des signalements, une vraie
conversation à plusieurs voix, adaptée au moment : avant la prise en
charge (des voisins confirment, se renseignent), pendant (un voisin
demande des nouvelles, **l'équipe du service répond** ou demande une
précision à l'auteur), après la résolution (remerciements, conseil du
service). Les comptes de service portent automatiquement le badge de leur
service. Une discussion tient toujours entière dans sa période : jamais
une question de l'équipe sans sa réponse. Résultat : 84 signalements avec
au moins trois personnes dans la discussion, 67 commentaires des équipes
sur 55 dossiers. Les soutiens (« Moi aussi ») restent réservés aux
habitants.

**Confort de la file** (lot 6 bis) : l'administrateur du service propose
les dossiers et l'agent accepte, parfois après le refus d'un collègue
(lignes « a accepté le dossier » et « a refusé le dossier » au journal,
notifications « Dossier proposé », « Dossier accepté », « Dossier
refusé ») ; **8 propositions en attente** de réponse et **5 refus à
réattribuer** (au moins un de chaque est garanti) ; **203 notes de
l'équipe sur 154 dossiers**, écrites par des membres du service entre la
création du dossier et aujourd'hui ; les 153 réponses types fournies viennent
de la migration, pas de la commande. Voir
[confort-de-la-file.md](confort-de-la-file.md).

**Points** : la commande attribue aussi leurs points aux citoyens de
démonstration, avec les mêmes règles que le site (résolutions,
confirmations des 5 premiers, séries, bonus de niveau, badges,
vérifications des réparations, faux « résolus » démasqués, signalements
décisifs), et date chaque gain, bonus et badge du jour où il a été mérité.
Soutiens ajoutés par un doublon marqués comme tels. Résultat :
1 622 mouvements ; `ibrah` (89 résolus) est premier avec 4 531 points,
`ibraat` deuxième avec 2 421 points. Voir [points-et-niveaux.md](points-et-niveaux.md).

**Citoyens** (lot 7) : 59 **alertes de quartier** (le quartier où
l'habitant signale le plus, parfois un ou deux autres), avec les
notifications « Nouveau dans votre quartier » du dernier mois ;
61 **signalements suivis** par des habitants qui n'en sont ni l'auteur ni
un soutien, avec les nouvelles reçues depuis le suivi ; **2 profils
masqués** (jamais parmi les 5 plus actifs). Voir
[citoyens-et-revue.md](citoyens-et-revue.md).

**« Est-ce vraiment réparé ? »** (lot 3) : 621 réponses d'habitants
(la photo d'un « oui » montre la scène réparée, celle d'un « non » la scène
du problème), notes de l'auteur, 8 faux « résolus » démasqués
(résolu trop tôt, contesté photo à l'appui, rouvert, puis vraiment
réparé), 4 contestations à trancher sur des résolutions récentes.
Depuis le lot 7, chaque « non » a son **motif** (rien n'a été fait, à
moitié, revenu, mauvais endroit, avec un texte qui va avec) et sa
**distance** (photo prise à moins de 200 m). **19 contestations refusées**
par l'administrateur du service, motif à l'appui (l'habitant reçoit
« Contestation non retenue »), surtout de trois habitants qui contestent
souvent ; les règles du site sont rejouées dans l'ordre des dates :
**3 simples avis** (après 2 refus en 90 jours), aucun « non » pendant une
pause de 30 jours (après 3 refus). Depuis
le lot 6, l'administrateur du service tranche celles qu'un agent a
résolues ; l'administrateur général tranche celles que l'administrateur
du service a résolues lui-même. Voir
[reparation-confirmee.md](reparation-confirmee.md).

**Rémunération simulée** (lot 4) : chaque gain de points est daté
« disponible » comme sur le site (à la confirmation de la réparation).
44 citoyens ont un téléphone vérifié (numéros de démonstration `62…` pour
Orange, `66…` pour MTN, tous différents). Mois après mois, les citoyens
qui dépassent le seuil de points disponibles demandent parfois un
paiement, tranché quelques jours plus tard.

**Seuil de démonstration (lot 7).** Avec le seuil du site (500 points),
presque aucun habitant de la démonstration ne l'atteignait : les
portefeuilles restaient vides (celui d'`ibraat` n'avait aucune demande).
La commande met donc le seuil à **100 points** (1 000 GNF, une petite
recharge de crédit), **seulement si l'administration n'a jamais modifié
les réglages** ; un administrateur général peut le remettre à 500 dans
**Gestion › Paiements › Réglages**. La valeur du point et le budget ne
changent pas. Résultat : **32 demandes**, 19 payées
(54 700 GNF simulés), 3 refusées, **10 à traiter** sur la page
**Gestion › Paiements**. `ibraat` est désormais un des habitants les plus
actifs (2e du classement, 50 résolus, téléphone vérifié) et demande un
paiement chaque mois où c'est possible. Voir
[remuneration-simulee.md](remuneration-simulee.md).

**Dégâts causés par un tiers et conduites dangereuses** (lot 4 bis) :
66 causes déclarées (trottoir, poteau, lampadaire, panneau, passerelle,
caniveau…), **32 responsables identifiés** (+10 points et remerciement à
l'auteur), **12 dégâts réparés aux frais du responsable**, 22 conduites
dangereuses (Service de la sécurité publique, traitées avec une note, sans
photo « après »), 30 vidéos dont 11 publiées par le service, 43 réponses
du service. Les vidéos (6 secondes, un
rectangle qui traverse l'écran) sont fabriquées par **ffmpeg** s'il est
installé, et rangées dans `prive/videos/demo/` ; sans ffmpeg, la démo se
fait sans vidéo. Voir [degats-et-conduites.md](degats-et-conduites.md).

**Missions** (lot 5) : 6 missions d'août 2026 à janvier 2027 (voirie,
assainissement, électricité, propreté), chacune sur un cercle d'une commune (nids-de-poule de
Ratoma, caniveaux de Matoto, lampadaires de Kaloum, dépôts sauvages de
Matam, trottoirs de Dixinn, fils électriques de Ratoma). Les trois plus
anciennes sont **clôturées avec un bilan**, trois sont **ouvertes**, dont
une **réservée aux signaleurs certifiés** (vide : aucun citoyen de la
démonstration n'a le niveau Gardien du quartier avec une fiabilité de
95 %). Des équipes de 4 à 8 citoyens prennent une place et envoient des
signalements **dans le cercle**, du bon type et pendant la mission ; l'agent
les valide ou les refuse avec un motif (photo floue, déjà réparé, mauvais
type, même endroit qu'un envoi validé, signalement rejeté par le
service). Résultat : 33 places prises, 67 signalements de
mission, **57 validés** (57 bonus disponibles tout de suite), 6 refusés,
4 à valider. Les **codes changent
à chaque génération** : les lire sur la page **Missions**. Voir
[missions-et-certifies.md](missions-et-certifies.md).

Les numéros vont de 10 à 648 (les signalements n° 1 à 9 d'origine sont
conservés tels quels).

### Ce qui les rend réalistes

- **Dates :** du 1er août au jour de la génération (au plus tard le
  31 décembre 2026), de plus en plus nombreux au fil des mois. Envois entre
  6 h et 22 h ; les agents n'agissent qu'entre 8 h et 18 h.
- **Saison des pluies :** deux fois plus de signalements d'assainissement
  et d'environnement en août et septembre.
- **Lieux :** quartiers réels des 5 communes, positions GPS autour de
  repères de chaque commune (Ratoma et Matoto en tête). Titres et
  descriptions composés à partir de la sous-catégorie et du quartier.
- **Traitement :** chaque service a son propre taux de respect des délais
  (entre 55 et 90 %). Les anciens signalements sont surtout résolus, les
  récents en attente ou en cours ; environ un sur cinq n'est jamais mené à
  terme et finit en retard.
- **Les règles du site sont respectées :** même historique, mêmes
  notifications, même journal que si les agents avaient cliqué :
  - photo « avant » pour chacun et photo « après » pour **chaque**
    signalement résolu : depuis le lot 9, une **scène dessinée propre au
    type de problème** (le problème, puis la même scène réparée, mention
    « Illustration »), voir [design.md](design.md) ;
  - échéance = arrivée chez le service + délai de la sous-catégorie ;
  - alertes de retard à 7 h, le lendemain de l'échéance, comme la commande
    `alerter_retards` ;
  - urgences et changements de priorité décidés par le service, et
    journalisés ;
  - environ 5 % envoyés au mauvais service puis **transférés** (nouveau
    délai) ;
  - environ 3 % de **doublons** rattachés à leur signalement d'origine
    (l'auteur du doublon en devient un soutien) ;
  - **rejets** avec motif ; 8 % d'envois anonymes ;
  - soutiens et commentaires des citoyens, jamais sur un signalement rejeté
    ou sensible, jamais l'auteur sur son propre signalement.
- Les notifications de plus de 3 jours sont presque toutes lues ; les plus
  récentes non.

## 4. Retirer ou recréer

- `--supprimer` retire les comptes `@demo.urbanalert.test`, les
  signalements qui ont une photo dans `media/signalements/demo/` **et ceux
  qu'un compte de démonstration a envoyés à la main** en testant le site
  (avant, ils restaient en base sans auteur), les missions publiées par les
  agents de démonstration, leurs
  lignes de journal, leurs annonces de travaux et le barème de
  démonstration (lot 8 : seul le barème d'origine reste), le dossier des photos et celui des vidéos
  (`prive/videos/demo/`). Les vrais comptes et les
  signalements n° 1 à 9 ne sont pas touchés.
- `--reinitialiser` fait la même chose puis recrée tout, dans une seule
  transaction : en cas d'erreur, la base reste comme avant.
- Après suppression, les numéros repartent juste après le dernier
  signalement conservé.

## 5. Fichiers

| Fichier | Rôle |
|---|---|
| `UrbanAlert/signalements/management/commands/generer_demo.py` | La commande |
| `UrbanAlert/signalements/management/commands/_textes_demo.py` | Repères GPS des communes, lieux, textes, motifs, commentaires |
| `UrbanAlert/signalements/management/commands/_illustrations.py` | **Lot 9** : les scènes dessinées (Pillow), un décor par service, un motif par type de problème choisi par son nom, avant et réparé, mention « Illustration » |
| `UrbanAlert/api/tests/test_demo.py` | 13 tests : refus hors développement, comptes et mots de passe (administrateurs de service, 2 ou 3 agents par service), prises en charge cohérentes (agents seulement, propositions et refus en attente sur des dossiers libres du bon service, notes datées entre la création et aujourd'hui), cohérence (dates, photo « après » sauf pour une conduite dangereuse, historique, doublons, notifications, fichiers), réponses des habitants, portefeuilles (points disponibles datés, aucun solde négatif, numéros vérifiés uniques), dégâts causés par un tiers (véhicule de chaque conduite dangereuse, suivis cohérents, +10 une seule fois, vidéos privées sauf validées, réponses), missions (envois dans le cercle, du bon type, pendant la mission, par un participant ; bonus des seuls validés ; places et objectif respectés), relance / réinitialisation / suppression (y compris un signalement envoyé à la main par un compte de démonstration), vrais comptes protégés ; **lot 9** : chaque type du référentiel a sa scène, avant et après sont deux JPEG 640 × 480 différents |
| `UrbanAlert/media/signalements/demo/` | Photos générées (hors git, comme tout `media/`) |
