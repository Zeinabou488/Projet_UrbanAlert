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

Résultat de la génération du 16 décembre 2026 dans la base `alert` :

| Service | Signalements | Résolus | En cours | En attente | Rejetés | En retard |
|---|---|---|---|---|---|---|
| Voirie | 57 | 28 | 14 | 11 | 4 | 16 |
| Eau potable | 71 | 40 | 10 | 8 | 13 | 13 |
| Électricité et éclairage | 70 | 45 | 11 | 7 | 7 | 14 |
| Assainissement | 70 | 48 | 8 | 5 | 9 | 13 |
| Propreté urbaine | 61 | 37 | 5 | 11 | 8 | 9 |
| Urbanisme | 53 | 23 | 12 | 13 | 5 | 13 |
| Environnement | 58 | 39 | 5 | 9 | 5 | 9 |
| Santé publique | 64 | 42 | 10 | 5 | 7 | 11 |
| Sécurité publique | 66 | 42 | 11 | 8 | 5 | 13 |
| **Total** | **570** | **344 (60 %)** | **86 (15 %)** | **77 (13 %)** | **63 (11 %)** | **111** |

Avec : 1 390 changements de statut, 914 photos, 1 495 soutiens,
422 commentaires, 3 435 notifications, 167 lignes du journal de modération.

**Points** : la commande attribue aussi leurs points aux citoyens de
démonstration, avec les mêmes règles que le site (résolutions,
confirmations des 5 premiers, séries, bonus de niveau, badges), et date
chaque gain, bonus et badge du jour où il a été mérité. Soutiens ajoutés
par un doublon marqués comme tels. Résultat le 20 décembre 2026 :
1 163 mouvements, 52 citoyens classés ; `ibrag` (93 résolus, fiabilité
95 %) est premier avec 4 180 points, niveau « Gardien du quartier ».
Voir [points-et-niveaux.md](points-et-niveaux.md).
Les numéros vont de 10 à 579 (les signalements n° 1 à 9 d'origine sont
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
  lignes de journal et le dossier des photos. Les vrais comptes et les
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
| `UrbanAlert/api/tests/test_demo.py` | 5 tests : refus hors développement, comptes et mots de passe, cohérence (dates, photo « après », historique, doublons, notifications, fichiers), relance / réinitialisation / suppression, vrais comptes protégés |
| `UrbanAlert/media/signalements/demo/` | Photos générées (hors git, comme tout `media/`) |
