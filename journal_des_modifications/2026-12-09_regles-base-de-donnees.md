# 2026-12-09 — Règles de la base de données (section 1 de l'audit)

- **Branche :** `correctifs-critiques` (pull request #2)
- **Tests :** 36 → **52 tests**, tous au vert (`python manage.py test`)
- **Fiche précédente :** [Correctifs de l'audit](2026-12-09_correctifs-audit.md)

---

## ⚠️ À faire après le `git pull`

```bash
cd UrbanAlert
python manage.py migrate                 # 3 nouvelles migrations (signalements 0004 à 0006)
python manage.py test                    # doit afficher OK (52 tests)
python manage.py nettoyer_donnees        # simulation : affiche ce qui serait corrigé
```

- La migration `0005` **efface les coordonnées GPS situées hors de Conakry**
  (sur la base de démonstration : le signalement n°8, placé en mer) et
  renomme la priorité « Urgent » en « Élevée ». Elle affiche dans le
  terminal chaque position effacée.
- `nettoyer_donnees` ne modifie rien sans `--appliquer` (voir plus bas).

---

## 1. Workflow des statuts

Avant, n'importe quel changement était possible : le n°2 était passé
résolu → en cours → résolu → **rejeté**, le n°7 « en cours → en cours ».
Les changements autorisés sont maintenant définis à un seul endroit,
`TRANSITIONS_STATUT` dans `signalements/models.py` :

| Statut actuel | Peut passer à |
|---|---|
| En attente | En cours, Résolu, Rejeté |
| En cours | Résolu, Rejeté |
| Résolu | En cours (réouverture, **note obligatoire**) |
| Rejeté | En attente (réexamen, **note obligatoire**) |

- Le **rejet** se fait uniquement depuis la page « Modérer » (motif
  obligatoire, enregistré au journal de modération).
- Les formulaires ne proposent plus que les étapes autorisées ; un
  signalement fermé affiche un bouton « Rouvrir ».
- Le serveur refuse tout autre changement, même envoyé à la main.

**Bugs corrigés au passage :**
- sur la page publique d'un signalement, la liste « Changer le statut »
  des modérateurs était **vide** (la vue ne fournissait pas les statuts) ;
- après un changement rapide de statut dans le tableau de bord, le retour à
  la liste filtrée construisait une adresse invalide (`?` manquant).

## 2. Position GPS limitée à Conakry

- Zone couverte : latitude 9,40 à 9,80, longitude −13,85 à −13,40 (les
  5 communes et les îles de Loos). Constantes `CONAKRY_*` dans
  `signalements/models.py`.
- **Formulaire** : message clair si la position est hors zone ou incomplète.
- **Carte du formulaire** : limitée à Conakry ; un clic hors zone est refusé.
- **Base de données** : contrainte `signalement_gps_dans_conakry` (les deux
  coordonnées vides, ou les deux renseignées et à Conakry).

## 3. Pas de vote pour son propre signalement

6 votes sur 12 en base étaient des « auto-confirmations ». L'auteur ne
peut plus confirmer son propre signalement (le bouton est remplacé par
une explication). Il peut retirer un ancien auto-vote. On ne peut plus
voter pour un signalement rejeté.

## 4. Priorité et urgence : deux notions distinctes

`priorite = 'urgent'` faisait doublon avec `est_urgence`. Désormais :
- **priorité** = importance du problème : Faible / Moyenne / **Élevée**
  (code `eleve`, l'ancien `urgent` est converti par la migration) ;
- **urgence** = danger immédiat pour les personnes (`est_urgence`).

La couleur du badge de priorité est calculée par le modèle
(`classe_priorite`) au lieu d'être recopiée dans 5 gabarits.

## 5. Suivi et corbeille

- Nouveau champ **`date_modification`** (mis à jour automatiquement). Pour
  les signalements existants : date du dernier changement de statut.
- **Suppression douce** : « Supprimer » dans la modération met le
  signalement à la corbeille (`date_suppression`). Il disparaît de tout le
  site (liste, carte, API, statistiques, PDF) mais reste en base.
  - Admin Django → Signalements → filtre « corbeille » + action
    **« Restaurer »**.
  - `Signalement.objects` ignore la corbeille ; `Signalement.tous` la
    contient.
  - Pour compter des signalements à travers une relation (par commune,
    par catégorie), utiliser **`compter_signalements(...)`** et non
    `Count('...__signalements')`, qui compterait aussi la corbeille.

## 6. Base de données

- **Index en double** supprimé : `Index(fields=['quartier'])` répétait
  l'index que PostgreSQL crée déjà pour la clé étrangère.
- **Codes de statut** : plus aucun `'resolu'`, `'rejete'`… écrit en dur dans
  le code Python ; on utilise `STATUT_RESOLU`, `STATUT_REJETE`…
- **Utilisateur PostgreSQL dédié** : script
  `base_de_donnees/utilisateur_dedie.sql`. Il crée `urbanalert` (ni
  superutilisateur, ni création de rôles) et lui confie les tables du
  projet. Le mot de passe est demandé de façon masquée. Le script a été
  testé dans une transaction annulée : il s'exécute sans erreur, et rien
  n'a été créé.
  ```bash
  psql -h localhost -U postgres -d alert -f base_de_donnees/utilisateur_dedie.sql
  ```
  Puis dans `UrbanAlert/.env` : `DB_USER=urbanalert` et le nouveau mot de passe.

## 7. Commande `nettoyer_donnees`

Applique aux données existantes les règles ajoutées après coup.
**Simulation par défaut**, `--appliquer` pour exécuter :

```bash
python manage.py nettoyer_donnees              # affiche seulement
python manage.py nettoyer_donnees --appliquer  # modifie
```

- supprime les votes d'un auteur sur son propre signalement ;
- réduit les photos trop grandes ou trop lourdes (1600 px pour les
  signalements, 400 px pour les profils) et **efface leurs métadonnées**
  (dont la position GPS du téléphone), sans changer leur nom ;
- signale les adresses email partagées par plusieurs comptes (à corriger
  à la main : on ne peut pas deviner quel compte garder).

Sur la base de démonstration, la simulation trouve : 6 auto-votes, la
photo de profil de 5,2 Mo (→ 15 Ko), et un email partagé par 2 comptes.

---

## Tests ajoutés (16)

| Fichier | Ce qui est vérifié |
|---|---|
| `moderation/tests.py` | Progression normale, même statut refusé, réouverture avec note obligatoire, résolu → en attente refusé, rejet refusé hors modération, résolu non rejetable, suppression douce, sélecteur rapide limité aux étapes autorisées, auto-vote refusé (403), vote d'un autre citoyen, retrait d'un ancien auto-vote |
| `signalements/tests.py` | Formulaire refusant une position hors Conakry, contrainte en base (point en mer, coordonnée seule), signalement sans position accepté, corbeille invisible partout (y compris dans les comptages par commune) |

## Points non automatisables

- **Email partagé par 2 comptes** : choisir quel compte garder, puis
  corriger l'email de l'autre (tableau de bord → Utilisateurs → Modifier).
  Ensuite, une contrainte d'unicité en base pourra être ajoutée.
- **Même photo envoyée pour deux signalements** : sans conséquence
  technique, à supprimer à la main si besoin.
- Un `CheckConstraint` « date de résolution ⇔ statut résolu » n'est pas
  possible (le statut est dans une autre table) : la règle est appliquée
  par le code de changement de statut.
