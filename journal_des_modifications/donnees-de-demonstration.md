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

Résultat de la dernière génération, le 23 décembre 2026 (lot 6 bis), dans
la base `alert` (résumé affiché par la commande ; 617 signalements en base) :

| Service | Signalements | Résolus | En cours | En attente | Rejetés | En retard |
|---|---|---|---|---|---|---|
| Voirie | 82 | 41 | 11 | 21 | 9 | 16 |
| Eau potable | 66 | 39 | 7 | 16 | 4 | 17 |
| Électricité et éclairage | 65 | 37 | 9 | 12 | 7 | 12 |
| Assainissement | 80 | 54 | 7 | 14 | 5 | 17 |
| Propreté urbaine | 75 | 44 | 13 | 12 | 6 | 17 |
| Urbanisme | 68 | 34 | 14 | 13 | 7 | 18 |
| Environnement | 52 | 38 | 3 | 7 | 4 | 8 |
| Santé publique | 65 | 41 | 11 | 8 | 5 | 8 |
| Sécurité publique | 55 | 35 | 8 | 7 | 5 | 10 |
| **Total** | **608** | **363 (60 %)** | **83 (14 %)** | **110 (18 %)** | **52 (9 %)** | **123** |

Avec : 1 455 changements de statut, 976 photos, 1 500 soutiens,
386 commentaires, 6 250 notifications, 974 lignes du journal de
modération (102 des 198 signalements ouverts ont un agent).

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
1 705 mouvements ; `ibrah` (79 résolus) est premier avec 4 030 points. Voir [points-et-niveaux.md](points-et-niveaux.md).

**« Est-ce vraiment réparé ? »** (lot 3) : 694 réponses d'habitants
(420 avec photo), notes de l'auteur, 10 faux « résolus » démasqués
(résolu trop tôt, contesté photo à l'appui, rouvert, puis vraiment
réparé), 4 contestations à trancher sur des résolutions récentes. Depuis
le lot 6, l'administrateur du service tranche celles qu'un agent a
résolues ; l'administrateur général tranche celles que l'administrateur
du service a résolues lui-même. Voir
[reparation-confirmee.md](reparation-confirmee.md).

**Rémunération simulée** (lot 4) : chaque gain de points est daté
« disponible » comme sur le site (à la confirmation de la réparation).
40 citoyens ont un téléphone vérifié (numéros de démonstration `62…` pour
Orange, `66…` pour MTN, tous différents). Mois après mois, les citoyens
qui dépassent 500 points disponibles demandent parfois un paiement,
tranché quelques jours plus tard. Le nombre de demandes varie beaucoup
d'une génération à l'autre ; à la dernière : 2 demandes, **1 payée**
(6 100 GNF simulés) et **1 à traiter** (`ibraay`) sur la page
**Gestion › Paiements** de l'administrateur général. Les réglages du site (valeur du
point, seuil, budget) ne sont pas modifiés. Peu de citoyens atteignent
500 points disponibles : c'est voulu, la plupart des habitants signalent
peu. Voir [remuneration-simulee.md](remuneration-simulee.md).

**Dégâts causés par un tiers et conduites dangereuses** (lot 4 bis) :
53 causes déclarées (trottoir, poteau, lampadaire, panneau, passerelle,
caniveau…), **30 responsables identifiés** (+10 points et remerciement à
l'auteur), **13 dégâts réparés aux frais du responsable**, 7 conduites
dangereuses (Service de la sécurité publique, traitées avec une note, sans
photo « après »), 22 vidéos dont 10 publiées par le service, 38 réponses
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
service). Résultat : 37 places prises, 69 signalements de
mission, **53 validés** (53 bonus disponibles tout de suite), 13 refusés,
3 à valider. Les **codes changent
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
  - photo « après » (image blanche) pour **chaque** signalement résolu, et
    photo « avant » (image unie de la couleur de la catégorie) pour chacun ;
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
  lignes de journal, le dossier des photos et celui des vidéos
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
| `UrbanAlert/api/tests/test_demo.py` | 10 tests : refus hors développement, comptes et mots de passe (administrateurs de service, 2 ou 3 agents par service), prises en charge cohérentes (agents seulement, propositions et refus en attente sur des dossiers libres du bon service, notes datées entre la création et aujourd'hui), cohérence (dates, photo « après » sauf pour une conduite dangereuse, historique, doublons, notifications, fichiers), réponses des habitants, portefeuilles (points disponibles datés, aucun solde négatif, numéros vérifiés uniques), dégâts causés par un tiers (véhicule de chaque conduite dangereuse, suivis cohérents, +10 une seule fois, vidéos privées sauf validées, réponses), missions (envois dans le cercle, du bon type, pendant la mission, par un participant ; bonus des seuls validés ; places et objectif respectés), relance / réinitialisation / suppression (y compris un signalement envoyé à la main par un compte de démonstration), vrais comptes protégés |
| `UrbanAlert/media/signalements/demo/` | Photos générées (hors git, comme tout `media/`) |
