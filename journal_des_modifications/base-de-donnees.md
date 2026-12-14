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
- La refonte Angular n'ajoute **aucune migration** : le schéma de la base
  est inchangé.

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

## 2. Position GPS limitée à Conakry

- Zone : latitude 9,40 à 9,80, longitude −13,85 à −13,40 (les 5 communes et
  les îles de Loos). Constantes `CONAKRY_*` dans `signalements/models.py`,
  envoyées à Angular par `/api/referentiel/`.
- Contrainte en base `signalement_gps_dans_conakry` : soit les deux
  coordonnées vides, soit les deux renseignées et dans la zone.
- Dans le formulaire, la carte ne sort pas de Conakry et la géolocalisation
  du téléphone est refusée si elle tombe hors zone.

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

## Limites connues

- Une contrainte « date de résolution ⇔ statut résolu » n'est pas possible en
  base (le statut est dans une autre table) : la règle est appliquée par le
  code de changement de statut.
- Une contrainte d'unicité de l'email en base pourra être ajoutée une fois
  qu'aucun email n'est partagé par deux comptes.
