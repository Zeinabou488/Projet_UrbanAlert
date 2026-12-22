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
| `ibravoir` | `123456789` | Agent du Service de la voirie |
| `ibraeaup` | `123456789` | Agent du Service de l'eau potable |
| `ibraelec` | `123456789` | Agent du Service de l'électricité et de l'éclairage |
| `ibraassa` | `123456789` | Agent du Service de l'assainissement |
| `ibraprop` | `123456789` | Agent du Service de la propreté urbaine |
| `ibraurba` | `123456789` | Agent du Service de l'urbanisme |
| `ibraenvi` | `123456789` | Agent du Service de l'environnement |
| `ibrasant` | `123456789` | Agent du Service de santé publique |
| `ibrasecu` | `123456789` | Agent du Service de la sécurité publique |
| `ibraa` à `ibraz`, puis `ibraaa` à `ibraaz` | `1234` | 52 citoyens |

- Identifiant d'un agent : « ibra » + les 4 premières lettres du nom du
  service, sans accent (« eau potable » → `ibraeaup`).
- Adresses : `<identifiant>@demo.urbanalert.test` (domaine réservé aux
  tests, aucun email ne part). C'est à cette adresse que la commande
  reconnaît ses comptes.
- Les citoyens se sont « inscrits » à des dates étalées : une douzaine
  avant le 1er août, les autres au fil des mois. Quelques-uns sont très
  actifs, la plupart occasionnels.

## 3. Les signalements créés

Résultat de la dernière génération, le 22 décembre 2026, dans la base
`alert` :

| Service | Signalements | Résolus | En cours | En attente | Rejetés | En retard |
|---|---|---|---|---|---|---|
| Voirie | 57 | 26 | 7 | 17 | 7 | 14 |
| Eau potable | 74 | 44 | 6 | 17 | 7 | 16 |
| Électricité et éclairage | 59 | 43 | 4 | 8 | 4 | 9 |
| Assainissement | 74 | 48 | 7 | 14 | 5 | 19 |
| Propreté urbaine | 64 | 40 | 8 | 12 | 4 | 16 |
| Urbanisme | 52 | 33 | 7 | 9 | 3 | 9 |
| Environnement | 62 | 41 | 6 | 6 | 9 | 11 |
| Santé publique | 73 | 45 | 10 | 11 | 7 | 13 |
| Sécurité publique | 58 | 41 | 2 | 6 | 9 | 7 |
| **Total** | **573** | **361 (63 %)** | **57 (10 %)** | **100 (17 %)** | **55 (10 %)** | **114** |

Avec : 1 412 changements de statut, 941 photos, 1 485 soutiens,
379 commentaires, environ 3 600 notifications, 246 lignes du journal de
modération.

**Points** : la commande attribue aussi leurs points aux citoyens de
démonstration, avec les mêmes règles que le site (résolutions,
confirmations des 5 premiers, séries, bonus de niveau, badges,
vérifications des réparations, faux « résolus » démasqués, signalements
décisifs), et date chaque gain, bonus et badge du jour où il a été mérité.
Soutiens ajoutés par un doublon marqués comme tels. Résultat :
1 494 mouvements, 52 citoyens classés ; `ibrag` (75 résolus) est premier
avec 3 572 points. Voir [points-et-niveaux.md](points-et-niveaux.md).

**« Est-ce vraiment réparé ? »** (lot 3) : 627 réponses d'habitants
(364 avec photo), 178 notes de l'auteur, 17 faux « résolus » démasqués
(résolu trop tôt, contesté photo à l'appui, rouvert par l'agent, puis
vraiment réparé), 3 contestations à trancher sur des résolutions
récentes ; 343 réparations confirmées. Seul l'administrateur général peut
trancher ces contestations dans la démo (un seul agent par service, et
c'est lui qui a marqué « résolu »). Voir
[reparation-confirmee.md](reparation-confirmee.md).

**Rémunération simulée** (lot 4) : chaque gain de points est daté
« disponible » comme sur le site (à la confirmation de la réparation) :
1 435 lignes disponibles, 59 encore en attente. 39 citoyens ont un
téléphone vérifié (numéros de démonstration `62…` pour Orange, `66…` pour
MTN, tous différents). Mois après mois, les citoyens qui dépassent
500 points disponibles demandent parfois un paiement, tranché quelques
jours plus tard. Résultat : 8 demandes, dont **5 payées** (37 200 GNF
simulés, en MTN MoMo, crédit et don à une cagnotte), **1 refusée** avec
motif et **2 à traiter** (`ibraj`, `ibraae`) sur la page **Gestion ›
Paiements** de l'administrateur général. Les réglages du site (valeur du
point, seuil, budget) ne sont pas modifiés. Peu de citoyens atteignent
500 points disponibles : c'est voulu, la plupart des habitants signalent
peu. Voir [remuneration-simulee.md](remuneration-simulee.md).

**Dégâts causés par un tiers et conduites dangereuses** (lot 4 bis) :
35 dégâts dont l'habitant a vu le véhicule (trottoir, poteau, lampadaire,
panneau, passerelle, caniveau…), **13 responsables identifiés** (+10
points et remerciement à l'auteur), **10 dégâts réparés aux frais du
responsable**, 13 conduites dangereuses (Service de la sécurité publique,
traitées avec une note, sans photo « après »), 15 vidéos dont 6 publiées
par le service, 33 réponses du service. Les vidéos (6 secondes, un
rectangle qui traverse l'écran) sont fabriquées par **ffmpeg** s'il est
installé, et rangées dans `prive/videos/demo/` ; sans ffmpeg, la démo se
fait sans vidéo. Voir [degats-et-conduites.md](degats-et-conduites.md).

Les numéros vont de 10 à 582 (les signalements n° 1 à 9 d'origine sont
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
  signalements qui ont une photo dans `media/signalements/demo/`, leurs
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
| `UrbanAlert/api/tests/test_demo.py` | 8 tests : refus hors développement, comptes et mots de passe, cohérence (dates, photo « après » sauf pour une conduite dangereuse, historique, doublons, notifications, fichiers), réponses des habitants, portefeuilles (points disponibles datés, aucun solde négatif, numéros vérifiés uniques), dégâts causés par un tiers (véhicule de chaque conduite dangereuse, suivis cohérents, +10 une seule fois, vidéos privées sauf validées, réponses), relance / réinitialisation / suppression, vrais comptes protégés |
| `UrbanAlert/media/signalements/demo/` | Photos générées (hors git, comme tout `media/`) |
