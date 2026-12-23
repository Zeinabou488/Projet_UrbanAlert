# Réparation confirmée par les habitants (lot 3)

Branche `reparation-confirmee`, fusionnée dans `main` le 20 décembre 2026
(pull request #10). Règles validées par
Ibrahima le 19 décembre 2026 (feuille de route, lot 3, questions Q3 et Q4).
Tout est local : aucun service extérieur.

## Le parcours

1. Le service marque le signalement « résolu », avec sa photo de fin de
   travaux (déjà obligatoire).
2. **L'auteur** et **les 5 premiers habitants qui avaient confirmé le
   problème** reçoivent la notification « « titre » est résolu : est-ce
   vraiment réparé ? ». Elle remplace pour eux le simple « est résolu » ; les
   autres soutiens reçoivent toujours « est résolu ».
3. Pendant **7 jours**, chacun répond **une seule fois**, sur la fiche du
   signalement (bloc « Est-ce vraiment réparé ? ») :
   - **oui** : la photo est facultative ; avec une photo prise sur place,
     **+3 points** une fois la réparation confirmée ;
   - **non** : **photo obligatoire**. Le signalement devient **contesté** et
     revient dans la file du service.
4. Les citoyens de niveau **Sentinelle** ou plus peuvent aussi répondre sur
   n'importe quel signalement résolu, même sans l'avoir signalé ni
   confirmé (avantage du niveau, lot 2).
5. **L'auteur** peut noter la réparation de **1 à 5 étoiles** avec un mot.
   La moyenne est publiée sur la page Transparence.
6. La réparation est **confirmée** :
   - au bout des 7 jours, s'il n'y a pas de contestation en cours ;
   - ou plus tôt, dès que **tous** les habitants invités ont répondu « oui ».

   La confirmation rend les « oui » avec photo payants (+3). Au lot 4, elle
   fera passer les points « en attente » en points « disponibles ».

## La contestation

Quand un habitant répond « non », photo à l'appui :

- les agents du service et l'administrateur général reçoivent « Résolution
  contestée » ;
- le signalement apparaît dans le **tableau de bord** (panneau « Résolutions
  contestées »), sur la **carte de gestion** (puce « Contestés ») et en
  bandeau rouge sur sa fiche ;
- la résolution ne peut pas être confirmée tant que la contestation n'est
  pas tranchée.

**Qui tranche (Q4).** Personne ne juge son propre travail. Depuis le
lot 6, c'est **l'administrateur du service** qui tranche ; s'il avait
lui-même marqué « résolu », c'est **l'administrateur général**. L'agent qui
a marqué « résolu » est prévenu de la contestation mais ne tranche pas (voir
[roles-et-file.md](roles-et-file.md)).

**La décision**, avec un motif obligatoire, envoyé à l'habitant :

| Décision | Effet |
|---|---|
| **Le problème n'est pas réglé** (contestation confirmée) | Le signalement repasse « en cours », avec un nouveau délai. Chaque habitant qui a contesté gagne **+10 points**. Les « oui » de ce tour sont écartés (la réparation n'était pas faite). La page Transparence compte **un faux « résolu »** pour ce service |
| **Le problème est bien réglé** (contestation refusée) | Rien ne change, **aucun point n'est retiré**. La réparation sera confirmée à la fin des 7 jours |

Celui qui a marqué « résolu » peut aussi **repasser le signalement « en
cours »** lui-même : c'est reconnaître l'erreur, donc la contestation est
confirmée de la même façon (+10 pour l'habitant). Une réouverture sans
contestation arrête simplement le tour de vérification.

Chaque nouvelle résolution ouvre un **nouveau tour** : les habitants
peuvent répondre de nouveau. La fiche de gestion montre les réponses du
tour en cours et, repliées, celles des résolutions précédentes.

## Points

| Gain | Points | Quand |
|---|---|---|
| Réparation vérifiée avec une photo | +3 | À la confirmation de la réparation |
| Faux « résolu » démasqué | +10 | Quand le service confirme la contestation |

Comme pour tous les points, **rien n'est jamais retiré**, sauf si le
signalement est retiré du site (faux signalement). Les montants sont dans
`points/services.py` (`POINTS_VERIFICATION`, `POINTS_FAUX_RESOLU`) et
apparaissent dans le barème de « Mes points ».

Nouveau badge **Vérificateur** : vingt réparations vérifiées, photo à
l'appui (« oui » retenus avec photo).

## Page Transparence

- Au-dessus du tableau : nombre de faux « résolus » démasqués et note
  moyenne donnée par les auteurs, avec le nombre d'avis.
- Par service : deux colonnes, **Faux résolus** et **Note** (moyenne et
  nombre d'avis).
- « Comment lire ces chiffres » explique les deux nouvelles mesures.

## Écrans

| Où | Quoi |
|---|---|
| Fiche publique d'un signalement résolu | Bloc « Est-ce vraiment réparé ? » sous les photos après travaux : trois étapes (résolu, vérifié par les habitants, confirmé), décompte oui / non, deux grands boutons Oui / Non, photo prise depuis le téléphone, étoiles pour l'auteur, un mot facultatif. Après la réponse : rappel de ce qu'on a répondu et de ce qui va se passer. Un visiteur est invité à se connecter |
| Fiche de gestion | Bandeau rouge « Résolution contestée » avec le bouton **Trancher** (ou l'explication si c'est vous qui avez résolu) ; section « Vérification par les habitants » : chaque réponse avec sa photo, sa note, son commentaire, son état (en attente, à trancher, retenue, écartée) et la décision |
| Fenêtre « Trancher la contestation » | Photo de fin de travaux et photo de l'habitant côte à côte, commentaire de l'habitant, deux choix expliqués, motif obligatoire |
| Tableau de bord des services | Panneau « Résolutions contestées » en tête |
| Carte de gestion | Puce « Contestés » avec son compteur |
| « Mes points » | Lignes +3 et +10 dans le barème, badge Vérificateur |
| Notifications | Icônes pour « Est-ce vraiment réparé ? » et « Résolution contestée » |

## API

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/signalements/<id>/verification/` | Multipart : `reponse` (`oui` / `non`), `photo` (obligatoire pour `non`, même contrôle que les autres photos), `commentaire` (500 caractères), `note` (1 à 5, auteur seulement). Renvoie le bloc `verification` à jour. 400 avec un message clair si la réponse est impossible |
| POST | `/api/gestion/signalements/<id>/contestation/` | `{"decision": "confirmer" \| "refuser", "motif": "…"}` ; 403 pour celui qui a marqué « résolu » ; renvoie la fiche de gestion |

Le détail public porte un bloc `verification` (`null` si le signalement
n'est pas résolu) : `etat` (`en_cours`, `contestee`, `confirmee`), `fin`,
`oui`, `non`, `ma_reponse`, `peut_repondre`, `invite`, `est_auteur`. La
fiche de gestion porte `verifications` (toutes les réponses, photos
comprises) et `peut_trancher`. Les listes portent `conteste` et `confirme`.

## Commande quotidienne

`python manage.py confirmer_resolutions` confirme les réparations dont les
7 jours sont passés sans contestation (et paie les +3). À lancer une fois
par jour, comme `alerter_retards` (voir [installation.md](installation.md)).
Sans risque si on la relance.

## Base de données (5 migrations)

| Migration | Contenu |
|---|---|
| `interactions/0005_verification` | Table des réponses : signalement, habitant, résolution concernée (`resolution_du`), oui / non, photo, commentaire, note, état (en attente, retenue, écartée), décision (par qui, quand, motif). Une seule réponse par habitant et par résolution |
| `signalements/0010_confirmation_et_contestation` | `date_confirmation` et `conteste` sur le signalement |
| `moderation/0006_action_contestation` | Type « Contestation tranchée » dans le journal de modération |
| `notifications/0003_verification_et_contestation` | Types de notification « vérification » et « contestation » |
| `points/0003_verifications_et_faux_resolus` | Motifs et natures de points « vérification » et « faux résolu » |

Les réponses sont visibles en lecture seule dans l'administration Django
(elles fondent des points).

## Données de démonstration

`generer_demo` crée aussi des réponses d'habitants : surtout des « oui »
(une fois sur deux avec photo), des notes de l'auteur (meilleures pour les
services qui tiennent leurs délais), quelques **faux « résolus »**
démasqués (résolu trop tôt, contesté, rouvert par l'agent, puis vraiment
réparé) et, sur les résolutions récentes, quelques **contestations à
trancher**. Les réparations de plus de 7 jours sont confirmées. Il n'y a
qu'un agent par service dans la démo : les contestations en attente ne
peuvent donc être tranchées que par l'administrateur général (ou par
l'agent en repassant le signalement « en cours »).

## Tests

- `api/tests/test_verifications.py` (12 tests) : invitations, réponse
  impossible avant la résolution ou sans y être invité (sauf Sentinelle),
  une seule réponse, confirmation quand tous disent oui ou au bout de
  7 jours, note réservée à l'auteur et publiée, « non » sans photo refusé,
  contestation dans le tableau de bord et sur la carte, celui qui a résolu
  ne tranche pas, contestation confirmée (+10, rouvert, faux « résolu »
  compté) ou refusée (rien retiré, confirmée ensuite), réouverture qui
  confirme la contestation, pas de confirmation pendant une contestation,
  points annulés si le signalement est retiré, barème et badge.
- `api/tests/test_demo.py` : cohérence des réponses de la démo.
- Angular, `pages/signalements/verification.spec.ts` (4 tests) : « non »
  sans photo n'envoie rien, étoiles réservées à l'auteur, envoi de la
  réponse, rappel après la réponse.

## Après le `git pull`

```bash
cd UrbanAlert && python manage.py migrate && cd ..
cd frontend && npm run build && cd ..
```

Rien à recalculer : les points de vérification n'existent qu'à partir
des nouvelles réponses. Pour la démo : `python manage.py generer_demo
--reinitialiser`.

## Fichiers

- Règles : `UrbanAlert/interactions/verifications.py` (nouveau),
  `interactions/models.py` (`Verification`), `moderation/services.py`
  (`changer_statut`, `trancher_contestation`, `peut_trancher`),
  `points/services.py` (+3, +10, badge, Sentinelle).
- API : `api/vues_publiques.py` (`verifier`, Transparence),
  `api/vues_gestion.py` (`contestation`, tableau de bord, carte),
  `api/serialiseurs.py`, `api/urls.py`.
- Commande : `signalements/management/commands/confirmer_resolutions.py`.
- Interface : `pages/signalements/verification.ts` (nouveau), fiche
  publique, fiche de gestion, tableau de bord, carte de gestion,
  Transparence, « Mes points », notifications.
