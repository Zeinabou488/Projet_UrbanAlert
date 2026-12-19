# Points et niveaux des citoyens

Un citoyen dont le signalement est **résolu** gagne des points selon la
gravité du problème. Les points font monter son **niveau** et le placent dans
un **classement public**. Ils serviront de base à une future rémunération :
chaque gain et chaque perte est enregistré dans un historique qui n'est
jamais modifié.

Règles choisies par Ibrahima le 16 décembre 2026 (branche
`carte-accueil-et-points`, fusionnée dans `main` par la pull request #7).

## À faire après le `git pull`

```bash
cd UrbanAlert
python manage.py migrate              # 3 migrations (voir plus bas)
python manage.py recalculer_points    # points des signalements déjà résolus
cd ../frontend && npm run build
```

`recalculer_points` ne prévient personne et ne compte jamais rien deux fois :
on peut la relancer sans risque. Sur une base de démonstration, la commande
`generer_demo` attribue déjà les points (voir
[donnees-de-demonstration.md](donnees-de-demonstration.md)).

## 1. Quand gagne-t-on des points ?

**À la résolution, et seulement là.** Le service doit joindre une photo de fin
de travaux pour passer un signalement à « résolu » : seul un problème réel et
traité rapporte. Un signalement simplement envoyé, pris en charge ou soutenu
ne rapporte rien.

## 2. Barème

La priorité est fixée par le service qui traite le problème, jamais par
l'auteur : il ne peut pas gonfler ses points.

| Cas | Points |
|---|---|
| Problème résolu, priorité faible | +10 |
| Problème résolu, priorité moyenne | +25 |
| Problème résolu, priorité élevée | +50 |
| Bonus si le service l'a classé « urgence » | +25 |
| Signalement retiré du site (faux ou abusif) | −25, et les points déjà gagnés pour ce signalement sont annulés |
| Signalement remis en ligne depuis la corbeille | la pénalité est annulée, les points gagnés sont rendus |
| Rejet (hors sujet, hors compétence) ou doublon | 0 : ni gain, ni perte |

Autres règles :

- **Une seule fois par signalement.** Rouvert, il garde ses points ; résolu à
  nouveau, il ne rapporte rien de plus.
- **Seuls les citoyens** gagnent des points. Les agents des services ne
  peuvent pas signaler ; l'administrateur général et les superutilisateurs ne
  gagnent rien, même avec un signalement à leur nom.
- **Un signalement anonyme compte aussi.** Le classement montre le nom, le
  niveau et le total, jamais quels signalements : l'anonymat est préservé.
  Sur la fiche d'un signalement anonyme, aucun niveau n'est affiché.
- Le citoyen reçoit une **notification dans le site** (pas d'email) :
  « +75 points : merci pour votre signalement », avec son nouveau niveau.
  Elle mène à `/profil#points`.

## 3. Niveaux

| Niveau | À partir de |
|---|---|
| Habitant | l'inscription |
| Vigilant | 50 points |
| Sentinelle | 200 points |
| Gardien du quartier | 500 points |
| Pilier de la ville | 1 000 points |

Le niveau s'affiche :

- sur le profil, avec une barre de progression vers le niveau suivant
  (« Encore 235 points pour devenir « Pilier de la ville » ») ;
- à côté du nom de l'auteur sur la fiche d'un signalement, et à côté du nom
  dans les commentaires (dès que la personne a des points) ;
- dans le classement.

Les seuils et le barème sont dans `UrbanAlert/points/services.py`
(`BAREME`, `BONUS_URGENCE`, `PENALITE_RETRAIT`, `NIVEAUX`) : les changer suffit,
l'API envoie les valeurs à l'interface.

## 4. Où le voir dans le site

| Adresse | Contenu |
|---|---|
| `/profil` (section « Mes points », ancre `#points`) | Total, niveau, progression, nombre de problèmes résolus, barème, historique paginé (chaque ligne mène au signalement) ; citoyens seulement |
| `/classement` | Les 20 premiers (rang, niveau, problèmes résolus, points), « Votre place » pour le citoyen connecté, barème et niveaux ; public. Ex æquo au même rang |
| Menu du compte | « Mes points » avec le total |
| Menu principal et pied de page | Lien « Classement » |

## 5. Comment c'est construit

- Nouvelle application Django **`points`** :
  - modèle `MouvementPoints` : compte, signalement, motif (`resolution`,
    `retrait`, `restauration`), points (positifs ou négatifs), libellé, date.
    Visible dans l'administration Django en **lecture seule** (ni ajout, ni
    modification, ni suppression) : c'est la preuve pour une rémunération ;
  - `points/services.py` : `ajuster(signalement)` compare ce que le
    signalement devrait rapporter à ce qui a déjà été compté et écrit la
    différence. C'est la seule porte d'entrée : l'appeler deux fois ne compte
    rien deux fois. Le compte est verrouillé pendant le calcul ;
  - commande `recalculer_points`.
- Champ **`Utilisateur.points`** : le total, recopié à chaque mouvement pour
  l'afficher et trier le classement sans tout recompter.
- Nouveau type de notification **`points`**.
- Branchements : `changer_statut()` (résolution) et `moderer()` (retrait) dans
  `moderation/services.py`, action « Restaurer » de la corbeille dans
  l'administration Django.

### Migrations

| Migration | Effet |
|---|---|
| `points/0001_initial` | Table de l'historique des points |
| `utilisateurs/0005_utilisateur_points` | Champ `points` (0 par défaut) |
| `notifications/0002_alter_notification_type` | Type de notification `points` |

La base `alert` du poste d'Ibrahima a été migrée et recalculée le
16 décembre 2026 : 325 gains de points, 44 citoyens classés (le premier,
`ibrag`, a 2 955 points et 93 problèmes résolus).

## 6. Tests (11, dans `api/tests/test_points.py`)

Barème selon la gravité et l'urgence, notification et session mises à jour,
une seule fois même rouvert puis résolu, retrait (−25 et gain annulé) puis
restauration depuis l'administration, rejet sans effet, comptes des services
exclus, anonyme compté sans être révélé, historique (et refusé sans
connexion), classement (ordre, rang, « vous », pas de liste des
signalements), niveaux, recalcul sans double compte ni notification.

## 7. Pas encore fait

- **La rémunération elle-même** : rien n'est payé par le site. L'historique
  est prêt ; il reste à décider comment convertir les points (taux, seuil
  minimal, mode de paiement, validation par l'administrateur).
- Pas de points pour les soutiens « Moi aussi » ni pour les commentaires.
- Le classement est global (pas par commune ni par mois).
