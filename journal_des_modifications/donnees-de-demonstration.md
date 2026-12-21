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

Résultat de la dernière génération, le 21 décembre 2026, dans la base
`alert` :

| Service | Signalements | Résolus | En cours | En attente | Rejetés | En retard |
|---|---|---|---|---|---|---|
| Voirie | 57 | 29 | 13 | 11 | 4 | 16 |
| Eau potable | 55 | 34 | 5 | 10 | 6 | 8 |
| Électricité et éclairage | 60 | 37 | 10 | 7 | 6 | 13 |
| Assainissement | 70 | 44 | 8 | 12 | 6 | 19 |
| Propreté urbaine | 58 | 30 | 9 | 11 | 8 | 14 |
| Urbanisme | 71 | 33 | 19 | 15 | 4 | 19 |
| Environnement | 63 | 43 | 4 | 10 | 6 | 10 |
| Santé publique | 58 | 43 | 4 | 8 | 3 | 10 |
| Sécurité publique | 65 | 50 | 4 | 8 | 3 | 8 |
| **Total** | **557** | **343 (62 %)** | **76 (14 %)** | **92 (17 %)** | **46 (8 %)** | **117** |

Avec : 1 354 changements de statut, 908 photos, 1 394 soutiens,
361 commentaires, environ 3 300 notifications, 159 lignes du journal de
modération.

**Points** : la commande attribue aussi leurs points aux citoyens de
démonstration, avec les mêmes règles que le site (résolutions,
confirmations des 5 premiers, séries, bonus de niveau, badges,
vérifications des réparations, faux « résolus » démasqués), et date
chaque gain, bonus et badge du jour où il a été mérité. Soutiens ajoutés
par un doublon marqués comme tels. Résultat : 1 439 mouvements,
52 citoyens classés ; `ibrag` (102 résolus) est premier avec 5 094 points,
niveau « Gardien du quartier ». Voir [points-et-niveaux.md](points-et-niveaux.md).

**« Est-ce vraiment réparé ? »** (lot 3) : 642 réponses d'habitants
(343 avec photo), 191 notes de l'auteur, 8 faux « résolus » démasqués
(résolu trop tôt, contesté photo à l'appui, rouvert par l'agent, puis
vraiment réparé), 1 contestation à trancher sur une résolution
récente ; 330 réparations confirmées. Seul l'administrateur général peut
trancher ces contestations dans la démo (un seul agent par service, et
c'est lui qui a marqué « résolu »). Voir
[reparation-confirmee.md](reparation-confirmee.md).

**Rémunération simulée** (lot 4) : chaque gain de points est daté
« disponible » comme sur le site (à la confirmation de la réparation) :
1 395 lignes disponibles, 44 encore en attente. 41 citoyens ont un
téléphone vérifié (numéros de démonstration `62…` pour Orange, `66…` pour
MTN, tous différents). Mois après mois, les citoyens qui dépassent
500 points disponibles demandent parfois un paiement, tranché quelques
jours plus tard. Résultat : 7 demandes, dont **3 payées** (47 200 GNF
simulés, en MTN MoMo et Orange Money), **1 refusée** avec motif et
**3 à traiter** (`ibraj`, `ibrag`, `ibraan`) sur la page **Gestion ›
Paiements** de l'administrateur général. Les réglages du site (valeur du
point, seuil, budget) ne sont pas modifiés. Peu de citoyens atteignent
500 points disponibles : c'est voulu, la plupart des habitants signalent
peu. Voir [remuneration-simulee.md](remuneration-simulee.md).

Depuis, les essais dans le navigateur ont ajouté une demande de don à la
cagnotte de Kipé (`ibraae`, en attente) et un téléphone vérifié
(`ibraat`).

Les numéros vont de 10 à 566 (les signalements n° 1 à 9 d'origine sont
conservés tels quels).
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
| `UrbanAlert/api/tests/test_demo.py` | 7 tests : refus hors développement, comptes et mots de passe, cohérence (dates, photo « après », historique, doublons, notifications, fichiers), réponses des habitants, portefeuilles (points disponibles datés, aucun solde négatif, numéros vérifiés uniques), relance / réinitialisation / suppression, vrais comptes protégés |
| `UrbanAlert/media/signalements/demo/` | Photos générées (hors git, comme tout `media/`) |
