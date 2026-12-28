# Base de données : règles métier

Les règles sont appliquées **par la base ou par le serveur**, pas seulement
par l'interface : même une requête envoyée à la main est refusée.

---

## À faire après le `git pull`

```bash
cd UrbanAlert
python manage.py migrate
python manage.py nettoyer_donnees        # simulation : affiche ce qui serait corrigé
```

- La migration `signalements/0005` **efface les coordonnées GPS situées hors
  de Conakry** (elle affiche chaque position effacée) et renomme la priorité
  « Urgent » en « Élevée ».
- La refonte des services ajoute **8 migrations** (détail au § 9). Faire une
  sauvegarde avant `migrate` : voir [installation.md](installation.md) § 2.
  La base `alert` du poste d'Ibrahima a été migrée le 15 décembre 2026.
- Les **points des citoyens** ajoutent 3 migrations (première étape :
  `points/0001`, `utilisateurs/0005`, `notifications/0002`), puis 5 pour la
  deuxième étape (`points/0002`, `utilisateurs/0006`, `signalements/0009`,
  `interactions/0004`, `moderation/0005`). Après `migrate`, lancer
  `python manage.py recalculer_points`. Détail dans
  [points-et-niveaux.md](points-et-niveaux.md).
- Les **dégâts causés par un tiers et les conduites dangereuses** (lot 4 bis)
  ajoutent 5 migrations : `signalements/0011` (tables `CauseDegat`,
  `VideoSignalement`, `ReponseService`, champ `sans_reparation`),
  `signalements/0012` (sous-catégorie « Conduite dangereuse »),
  `points/0005`, `notifications/0005`, `moderation/0007`. Contrainte en
  base : une réparation ne peut être payée que par un responsable
  identifié. Rien à recalculer. Détail dans
  [degats-et-conduites.md](degats-et-conduites.md).
- Les **missions et signaleurs certifiés** (lot 5) ajoutent 5 migrations :
  `missions/0001` (nouvelle application : tables `Mission`, `Participation`,
  `ContributionMission`, `Certification`), `signalements/0013`
  (`auteur_certifie` : l'état de l'auteur à l'envoi, pour le × 1,5),
  `points/0006` (bonus de mission), `notifications/0006` (mission,
  certification), `moderation/0008` (action « mission » du journal).
  Contraintes en base : rayon de 100 m à 5 km, bonus de 1 à 50, au moins
  une place et un objectif d'au moins 1, **une place par citoyen et par
  mission**, **une mission au plus par signalement**, **une certification
  par citoyen**, numéro d'attestation unique. Rien à recalculer. Détail dans
  [missions-et-certifies.md](missions-et-certifies.md).
- Les **rôles des services et la file de traitement** (lot 6) ajoutent
  5 migrations : `utilisateurs/0008` (secteur de l'agent, mot de passe
  provisoire), `utilisateurs/0009` (rôle « Administrateur de service » ;
  **les comptes « Agent de service » existants le reçoivent**),
  `signalements/0014` (`pris_en_charge_par`, `pris_en_charge_le`,
  `sur_place_le`), `moderation/0009` (actions prise en charge et sur
  place), `notifications/0007` (dossier attribué, équipe sur place). Les
  deux migrations `utilisateurs` sont séparées : dans une seule, PostgreSQL
  refusait de créer l'index après la mise à jour des comptes (« pending
  trigger events »). La base `alert` d'Ibrahima a été migrée le 22 décembre
  2026. Détail dans [roles-et-file.md](roles-et-file.md).
- Le **confort de la file** (lot 6 bis) ajoute 4 migrations :
  `signalements/0015` (proposé à, par, le ; refusé par, le, motif du
  refus), `moderation/0010` (tables `NoteInterne` et `ReponseType`),
  `moderation/0011` (les 153 réponses types fournies, 17 par service),
  `notifications/0008` (type « Note interne retirée »). Une note est
  supprimée avec son dossier ; une réponse type, avec sa catégorie. La base
  `alert` d'Ibrahima a été migrée le 23 décembre 2026 (sauvegarde
  `sauvegardes/alert-avant-lot6bis-2026-12-23.dump`). Détail dans
  [confort-de-la-file.md](confort-de-la-file.md).
- **Citoyens et revue des droits** (lot 7) ajoutent 4 migrations, toutes
  des ajouts : `interactions/0006` (« non » encadré : `motif_non`,
  `distance_m`, `simple_avis` sur `Verification`), `interactions/0007`
  (tables `Suivi` et `AlerteQuartier`, un seul suivi par habitant et par
  signalement, une seule alerte par habitant et par quartier),
  `notifications/0009` (type « Alerte de quartier »), `utilisateurs/0010`
  (`profil_public`, vrai par défaut). Un suivi ou une alerte est supprimé
  avec son habitant, son signalement ou son quartier. La base `alert`
  d'Ibrahima a été migrée le 23 décembre 2026 (sauvegardes
  `sauvegardes/alert-avant-lot7-2026-12-23.dump` puis
  `sauvegardes/alert-avant-demo-lot7-2026-12-23.dump` avant la nouvelle
  démonstration). Détail dans [citoyens-et-revue.md](citoyens-et-revue.md).
- **Administration** (lot 8) ajoute la nouvelle application `travaux`
  (dans `INSTALLED_APPS`) et 5 migrations, toutes des ajouts :
  `points/0007` (table `BaremePoints` : les dix montants et leur date
  d'entrée en vigueur ; crée le barème d'origine, daté du 1er janvier 2000),
  `moderation/0012` (journal : `categorie` et `cible`, nouveaux types
  d'action d'administration, date indexée ; chaque ligne existante est
  rattachée au service de son signalement), `signalements/0016`
  (`active` sur les types de problèmes, vrai par défaut),
  `notifications/0010` (types « Travaux annoncés » et « Résumé du jour »),
  `travaux/0001` (table `AnnonceTravaux` : fin après le début, rayon de
  50 m à 3 km). Une annonce est protégée par son service (`PROTECT`) ; une
  ligne du journal garde sa trace si le service disparaît (`SET_NULL`). La
  base `alert` d'Ibrahima a été migrée le 23 décembre 2026 (sauvegardes
  `sauvegardes/alert-avant-lot8-2026-12-23.dump` puis
  `sauvegardes/alert-avant-demo-lot8-2026-12-23.dump` avant la nouvelle
  démonstration). Détail dans [administration.md](administration.md).
- **Les 8 régions** (lot 11) ajoutent 4 migrations : `localisation/0003`
  (table `Region`, région et centre de chaque commune, facultatifs),
  `localisation/0004` (les 8 régions, 33 nouvelles communes urbaines, leurs
  quartiers), `localisation/0005` (région et centre obligatoires),
  `signalements/0017` (la contrainte GPS passe de Conakry à la Guinée). Une
  région est protégée par ses communes (`PROTECT`). La base d'essai
  `alert_essai` est migrée ; la base `alert` d'Ibrahima le sera après sa
  validation (sauvegarde déjà faite :
  `sauvegardes/alert-avant-regions-2026-12-28.dump`). Détail dans
  [regions.md](regions.md).

---

## 1. Workflow des statuts

Les changements autorisés sont définis à un seul endroit,
`TRANSITIONS_STATUT` dans `signalements/models.py`, et appliqués par
`moderation/services.py` :

| Statut actuel | Peut passer à |
|---|---|
| En attente | En cours, Résolu, Rejeté |
| En cours | Résolu, Rejeté |
| Résolu | En cours (réouverture, **note obligatoire**) |
| Rejeté | En attente (réexamen, **note obligatoire**) |

- Avant, n'importe quel changement était possible (le n°2 était passé
  résolu → en cours → résolu → rejeté).
- Le **rejet** passe uniquement par la modération (motif obligatoire,
  enregistré au journal de modération).
- L'API envoie, pour chaque signalement, la liste des actions possibles ;
  le menu « Traiter » de l'interface n'affiche que celles-là.

## 2. Position GPS limitée à la Guinée

- Jusqu'au lot 10, la zone était un rectangle autour de Conakry. Depuis le
  lot 11, c'est tout le pays.
- Contrainte en base `signalement_gps_en_guinee` : soit les deux coordonnées
  vides, soit les deux renseignées et dans le rectangle qui contient le pays
  (latitude 7,15 à 12,75, longitude −15,15 à −7,60).
- Le serveur contrôle en plus le **vrai contour** (`localisation/zones.py`),
  avec 5 km de marge, et refuse un repère à plus de 100 km de la commune
  choisie. La page fait le même contrôle avant l'envoi, y compris pour la
  position du téléphone.

## 3. Pas de vote pour son propre signalement

6 votes sur 12 en base étaient des « auto-confirmations ». L'auteur ne peut
plus confirmer son propre signalement (l'interface affiche « Vous êtes
l'auteur de ce signalement »). Il peut retirer un ancien auto-vote. On ne
peut pas voter pour un signalement rejeté.

## 4. Priorité et urgence : deux notions distinctes

- **Priorité** = importance du problème : Faible / Moyenne / **Élevée**
  (code `eleve` ; l'ancien `urgent` est converti par la migration).
- **Urgence** = danger immédiat pour les personnes (`est_urgence`).
- Le badge « Urgence » n'est affiché que si le signalement est encore ouvert.
- **Ni l'une ni l'autre n'est choisie par le citoyen** : la priorité de
  départ vient de la sous-catégorie (`priorite_defaut`), puis le service les
  ajuste. La migration `0008` a remis à « non urgent » les 7 signalements
  dont l'auteur avait coché l'urgence.

## 5. Suivi et corbeille

- Champ **`date_modification`**, mis à jour automatiquement.
- **Suppression douce** : « Supprimer » (menu « Traiter ») met le
  signalement à la corbeille (`date_suppression`). Il disparaît de tout le
  site (liste, carte, API, statistiques, PDF) mais reste en base.
  - Restaurer : administration Django → Signalements → filtre « corbeille »
    → action **« Restaurer »**.
  - `Signalement.objects` ignore la corbeille ; `Signalement.tous` la
    contient.
  - Pour compter des signalements à travers une relation (par commune, par
    catégorie), utiliser **`compter_signalements(...)`** et non
    `Count('...__signalements')`, qui compterait aussi la corbeille.

## 6. Autres corrections

- **Index en double** supprimé (`Index(fields=['quartier'])` répétait l'index
  de la clé étrangère).
- Plus aucun code de statut écrit en dur (`'resolu'`…) : on utilise
  `STATUT_RESOLU`, `STATUT_REJETE`…
- Les 4 statuts sont créés par la migration `signalements/0003` : soumettre
  un signalement ne plante plus si la table était vide.
- Signalement, historique et photos sont enregistrés ensemble
  (`transaction.atomic`) : jamais de signalement à moitié créé.

## 7. Utilisateur PostgreSQL dédié (facultatif, conseillé)

Le script `base_de_donnees/utilisateur_dedie.sql` crée un utilisateur
`urbanalert` (ni superutilisateur, ni création de rôles) et lui confie les
tables du projet. Le mot de passe est demandé de façon masquée.

```bash
psql -h localhost -U postgres -d alert -f base_de_donnees/utilisateur_dedie.sql
```

Puis dans `UrbanAlert/.env` : `DB_USER=urbanalert` et le nouveau mot de passe.
Le script a été testé dans une transaction annulée : il ne crée rien tant
qu'on ne le lance pas soi-même.

## 8. Commande `nettoyer_donnees`

Applique aux données existantes les règles ajoutées après coup.
**Simulation par défaut**, `--appliquer` pour exécuter :

```bash
python manage.py nettoyer_donnees              # affiche seulement
python manage.py nettoyer_donnees --appliquer  # modifie
```

- supprime les votes d'un auteur sur son propre signalement ;
- réduit les photos trop grandes ou trop lourdes (1600 px pour les
  signalements, 400 px pour les profils) et efface leurs métadonnées, sans
  changer leur nom ;
- signale les adresses email partagées par plusieurs comptes (à corriger à la
  main : on ne peut pas deviner quel compte garder).

Chaque membre du binôme doit la lancer sur **sa** base (les données ne sont
pas dans Git). Ce qui a été fait sur le poste d'Ibrahima est dans
[donnees-locales.md](donnees-locales.md).

## 9. Services, délais, doublons, notifications (refonte des services)

| Migration | Ce qu'elle fait |
|---|---|
| `signalements.0007_services_delais_doublons` | Catégorie : `service`, `ordre`. Sous-catégorie : `delai_jours`, `priorite_defaut`, `sensible`, `ordre`. Signalement : `date_echeance` (indexée), `doublon_de`, `retard_signale`, index sur la position (carte par zone). Photo : `moment` (`avant` / `apres`) et `ajoutee_par` |
| `signalements.0008_nomenclature_services` | Les 9 catégories et 102 sous-catégories (voir [categories-et-services.md](categories-et-services.md)), reprise des anciens signalements, calcul des échéances, urgences remises à zéro |
| `localisation.0002_quartiers_conakry` | Les 112 quartiers des 5 communes de Conakry (remplace le fichier `fixtures` supprimé) |
| `utilisateurs.0003_agents_de_service` | Compte : `service` (catégorie de l'agent), `nouvel_email` (en attente de confirmation), `recevoir_emails` |
| `utilisateurs.0004_role_agent_de_service` | Le rôle « Modérateur » devient « Agent de service » |
| `notifications.0001_initial` | Nouvelle table des notifications du site (destinataire, type, signalement, lue ou non) |
| `rapports.0004_rapportpdf_categorie` | Un rapport PDF peut être limité à un service |
| `moderation.0004` | Nouveaux types d'action au journal : priorité, transfert, doublon, masquage, affichage |

Règles associées :

- **Échéance** = date de création + `delai_jours` de la sous-catégorie, fixée
  à la création. Changer un délai ne touche pas les échéances existantes ;
  un transfert en recalcule une nouvelle.
- **« En retard »** = ouvert (en attente ou en cours) et échéance dépassée.
  `retard_signale` évite de prévenir deux fois le service.
- **Résolu** exige au moins une photo `apres`.
- **Doublon** : rejeté, relié à l'original par `doublon_de` ; ses soutiens
  et son auteur sont reportés sur l'original (sans voter pour son propre
  signalement).
- Les fichiers `fixtures` (`categories_statuts.json`,
  `communes_quartiers.json`) sont supprimés : tout est créé par les
  migrations, y compris dans la base de test.

## Limites connues

- Une contrainte « date de résolution ⇔ statut résolu » n'est pas possible en
  base (le statut est dans une autre table) : la règle est appliquée par le
  code de changement de statut.
- Une contrainte d'unicité de l'email en base pourra être ajoutée une fois
  qu'aucun email n'est partagé par deux comptes.
- La commune est comparée à la position GPS (100 km au plus), le quartier ne
  l'est pas.
- Seules les communes urbaines sont en base, pas encore les communes rurales.
- Le redécoupage de Conakry annoncé en 2024 n'est pas appliqué : il n'est
  connu que par la presse, pas par un texte officiel publié.
