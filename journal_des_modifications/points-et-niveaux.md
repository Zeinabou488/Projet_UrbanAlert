# Points, fiabilité, niveaux et badges des citoyens

Un citoyen dont le signalement est **résolu** gagne des points selon la
gravité du problème. D'autres gestes rapportent aussi : confirmer un
problème parmi les premiers, envoyer un signalement exemplaire, signaler
dans un quartier oublié, revenir chaque semaine. Les points placent le
citoyen dans des **classements** ; son **niveau** dépend du nombre de
problèmes résolus et de sa **fiabilité**. Chaque mouvement est écrit dans un
historique qui sert de base à la rémunération (lot 4) : chaque ligne y est
**en attente** ou **disponible** pour un paiement.

| Étape | Date | Branche | État |
|---|---|---|---|
| Première étape : barème, niveaux par points, classement global | 16 décembre 2026 | `carte-accueil-et-points` | Fusionnée dans `main` (pull request #7) |
| **Deuxième étape** (lot 2 de la [feuille de route](feuille-de-route.md)) : plus aucune pénalité, fiabilité, confirmations, exemplaire, quartier peu couvert, séries, niveaux par résolus, bonus de niveau, badges, classements par période et par zone | 19 et 20 décembre 2026 | `points-acte-2` | Fusionnée dans `main` (pull request #9) |
| **Réparation confirmée** (lot 3) : +3 pour une réparation vérifiée avec photo, +10 pour un faux « résolu » démasqué, badge Vérificateur, avantage Sentinelle. Détail : [reparation-confirmee.md](reparation-confirmee.md) | 20 décembre 2026 | `reparation-confirmee` | Fusionnée dans `main` (pull request #10) |
| **Rémunération simulée** (lot 4) : points en attente ou disponibles, portefeuille, demandes de paiement (crédit, Orange Money, MTN MoMo, cagnotte de quartier), validation par l'administrateur général, relevé PDF. Détail : [remuneration-simulee.md](remuneration-simulee.md) | 21 décembre 2026 | `remuneration-simulee` | Fusionnée dans `main` (pull request #11) |
| **Signalement décisif** (lot 4 bis) : +10 quand le signalement a permis d'identifier le responsable d'un dégât, avec un remerciement du service. Détail : [degats-et-conduites.md](degats-et-conduites.md) | 22 décembre 2026 | `degats-et-conduites` | Fusionnée dans `main` (pull request #12) |
| **Missions et signaleur certifié** (lot 5) : bonus de mission (1 à 50 points par signalement validé par l'agent, disponible tout de suite) ; signaleur certifié (Gardien du quartier, fiabilité 95 %, charte, décision de l'administrateur général) : × 1,5 sur les problèmes résolus, sans cumul avec le quartier peu couvert. Détail : [missions-et-certifies.md](missions-et-certifies.md) | 22 décembre 2026 | `missions-et-certifies` | Fusionnée dans `main` (pull request #13) |

Toutes les règles de la deuxième étape ont été **décidées par Ibrahima** le
19 décembre 2026 (il a pris mes propositions pour les questions Q1, Q2, Q5,
Q7, Q8 et Q9).

## À faire après le `git pull`

```bash
cd UrbanAlert
python manage.py migrate              # 5 migrations de la deuxième étape (voir § 8)
python manage.py recalculer_points    # anciennes pénalités rendues, confirmations, niveaux, badges
cd ../frontend && npm run build
```

`recalculer_points` ne prévient personne et ne compte jamais rien deux fois :
on peut la relancer sans risque. Sur une base de démonstration, relancer
plutôt `generer_demo`, qui recalcule tout et date chaque gain du jour où il
a été mérité (voir [donnees-de-demonstration.md](donnees-de-demonstration.md)).

## 1. Règle générale : on ne retire jamais de points

(Payer des points ne les retire pas non plus : le total, le niveau et le
classement restent les mêmes. Le portefeuille du lot 4 décompte à part ce
qui a déjà été payé.)

- Un **rejet** ne coûte rien. Un **doublon** non plus.
- Un signalement **retiré du site** (faux ou abusif) ne coûte rien non
  plus : seuls les points que **ce signalement** avait rapportés (à son
  auteur et à ceux qui l'avaient confirmé) sont annulés. Remis en ligne
  depuis la corbeille, il les rend.
- L'ancienne pénalité de −25 (première étape) est **rendue** par
  `recalculer_points`, avec une ligne « Fin des pénalités » dans
  l'historique.

## 2. Barème

La priorité est fixée par le service qui traite le problème, jamais par
l'auteur : il ne peut pas gonfler ses points.

| Geste | Points | Quand |
|---|---|---|
| Problème résolu, priorité faible | +10 | À la résolution (photo de fin de travaux exigée) |
| Problème résolu, priorité moyenne | +25 | idem |
| Problème résolu, priorité élevée | +50 | idem |
| Classé « urgence » par le service | +25 | idem |
| **Quartier peu couvert** : le quartier a reçu moins de signalements que la moyenne des quartiers de sa région pendant les 30 jours avant l'envoi | × 1,5 sur les points de résolution (25 → 38) | Calculé une fois, à l'envoi |
| **Signalement exemplaire** (bouton de l'agent : photo nette, position exacte, description utile) | +5 | À la résolution, ou tout de suite s'il est déjà résolu |
| **Confirmer un problème** (« Moi aussi ») : seuls les **5 premiers** citoyens qui l'ont confirmé avant sa résolution | +1 chacun | Quand le problème est résolu |
| **Série** : un problème résolu chaque semaine pendant 4 semaines de suite | +20 | Une fois par bloc de 4 semaines |
| **Nouveau niveau** | +5, +10, +25, +50 | En l'atteignant (§ 3) |
| **Réparation vérifiée** : réponse « oui, c'est réparé » avec une photo prise sur place (lot 3) | +3 | Quand la réparation est confirmée (7 jours sans contestation, ou tous les invités ont dit oui) |
| **Faux « résolu » démasqué** : réponse « non », photo à l'appui, et le service confirme la contestation (lot 3) | +10 | Quand le service confirme |
| **Signalement décisif** : l'auteur a indiqué ce qui a causé le dégât (véhicule, plaque…) et le service confirme que le responsable est identifié (lot 4 bis) | +10, une seule fois, avec un message de remerciement | Quand l'agent coche « Responsable identifié » ; disponible tout de suite (le service a déjà vérifié). Rien n'est versé pour une simple dénonciation |
| **Bonus de mission** : signalement envoyé pour une mission (dans le cercle, du type demandé) et **validé par l'agent** (lot 5) | +1 à +50, fixé par le service pour chaque mission | À la validation, **disponible tout de suite** |
| **Signaleur certifié** (lot 5) : signalement envoyé pendant que son auteur est certifié | × 1,5 sur les points de résolution (25 → 38), **sans cumul** avec le quartier peu couvert | Calculé une fois, à l'envoi |

Autres règles :

- **Une seule fois par signalement.** Rouvert, il garde ses points ;
  résolu à nouveau, il ne rapporte rien de plus. Un changement de priorité
  après la résolution ne change pas le gain.
- Un **soutien ajouté par un doublon** (l'auteur du doublon devient soutien
  de l'original) n'est pas une confirmation : il ne compte pas parmi les 5.
  Un soutien donné **après** la résolution non plus.
- **Seuls les citoyens** gagnent des points : ni les agents des services,
  ni l'administrateur général, ni les superutilisateurs.
- **Un signalement anonyme compte aussi**, sans être révélé.
- Une **notification dans le site** (pas d'email) par personne et par
  événement : « +30 points », « Nouveau niveau : Vigilant » ou « Nouveau
  badge », avec le détail de chaque ligne. Elle mène à `/profil#points`.

## 3. Fiabilité et niveaux

**Fiabilité** = signalements résolus ÷ signalements jugés (résolus +
rejetés + retirés du site ; **les doublons ne comptent pas**), en %.
Affichée à partir de **5 signalements jugés**. Validée à l'essai par
Ibrahima : on la retire si le résultat ne plaît pas.

Le niveau dépend du **nombre de problèmes résolus** (plus des points : un
citoyen ne monte pas en confirmant des signalements), et de la fiabilité
pour les deux derniers :

| Niveau | Problèmes résolus | Fiabilité | Bonus | Avantages |
|---|---|---|---|---|
| Habitant | dès l'inscription | — | — | Points à chaque problème résolu |
| Vigilant | 20 | — | +5 | Niveau affiché à côté du nom |
| Sentinelle | 40 | — | +10 | **Vérifie n'importe quelle réparation**, même sans l'avoir signalée ni confirmée (fait, lot 3) ; signaler un doublon (à faire) |
| Gardien du quartier | 80 | 90 % | +25 | **Coche « signaleur vérifié »** à côté du nom (fait) ; **peut demander la certification** avec une fiabilité de 95 % (fait, lot 5 : missions réservées, × 1,5, attestation, pastille « Certifié ») ; **ses signalements passent en tête de la file des services**, juste après les urgences, sauf s'ils sont anonymes (fait, lot 6, voir [roles-et-file.md](roles-et-file.md)) |
| Pilier de la ville | 150 | 95 % | +50 | Ambassadeur de son quartier ; masquer un commentaire injurieux (à faire). Les missions passent par la certification, ouverte dès Gardien du quartier (décision du 22 décembre) |

Les avantages pas encore construits sont affichés avec la mention
« bientôt ». Un bonus de niveau n'est versé qu'une fois : si la fiabilité
baisse puis remonte, rien n'est versé deux fois. Les points ne baissent
jamais ; le niveau, lui, peut redescendre si la fiabilité passe sous le
seuil.

## 4. Badges

Gagnés une fois pour toutes, jamais retirés.

| Badge | Condition |
|---|---|
| Premier problème résolu | 1 signalement résolu |
| 10 problèmes résolus | 10 signalements résolus |
| Œil de lynx | 10 signalements résolus jugés exemplaires |
| Toutes les communes | un problème résolu dans chacune des communes d'une même région (lot 11) |
| Lève-tôt | un problème signalé avant 7 h, puis résolu |
| Pompier | 5 urgences résolues |
| Fidèle | 12 semaines de suite avec un problème résolu |
| Vérificateur | 20 réparations vérifiées avec une photo (« oui » retenus), lot 3 |

## 5. Classements

Page `/classement`, publique :

- **Période** : depuis le début, ou le mois en cours (remis à zéro chaque
  mois, puisqu'il ne compte que les points gagnés depuis le 1er) ;
- **Zone** : tout le pays, une région (lot 11), une commune, un quartier de cette commune ;
- **Service** : tous, ou un seul (points gagnés sur ses signalements).

Les filtres se combinent. Les bonus de niveau et de série n'ont pas de lieu
ni de service : ils ne comptent que dans le classement de toute la ville.
Ex æquo au même rang. Le classement montre le nom, le niveau, le nombre de
problèmes résolus et les points, **jamais quels signalements**.

## 6. Où le voir dans le site

| Adresse | Contenu |
|---|---|
| `/profil` (section « Mes points », ancre `#points`) | Total, niveau et ce qu'il manque pour le suivant (« Encore 7 problèmes résolus et une fiabilité d'au moins 90 % pour devenir Gardien du quartier, +25 points »), bande « Problèmes résolus / Fiabilité / Série », **badges** (obtenus avec leur date, les autres avec leur progression « 4 / 5 »), barème, historique paginé ; citoyens seulement |
| `/classement` | Filtres période, commune, quartier, service ; les 20 premiers, « Votre place », nombre de citoyens classés et portée (« 32 citoyens classés à Ratoma, en décembre 2026 ») ; barème, niveaux avec leurs conditions et avantages |
| Fiche d'un signalement dans l'espace de gestion | Bloc **« Qualité du signalement »** : bouton « Juger exemplaire » (un tampon qu'on appose). Impossible à retirer une fois le bonus versé ; caché pour un signalement rejeté. L'action entre dans le journal (icône étoile) |
| Partout où un nom apparaît avec son niveau | Coche « signaleur vérifié » à partir de Gardien du quartier |

## 7. Comment c'est construit

- `points/services.py` :
  - constantes `BAREME`, `BONUS_URGENCE`, `POINTS_EXEMPLAIRE`,
    `POINTS_CONFIRMATION`, `CONFIRMATIONS_RECOMPENSEES`, `POINTS_SERIE`,
    `NIVEAUX`, `AVANTAGES`, `BADGES` : les changer suffit, l'API envoie les
    valeurs à l'interface (`regles()`) ;
  - `ajuster(signalement)` : seule porte d'entrée après chaque changement
    d'un signalement (résolution, rejet, retrait, restauration,
    exemplaire). Pour chaque gain (résolution, exemplaire, confirmations),
    compare ce qu'il devrait valoir à ce qui a déjà été compté et écrit la
    différence ; puis `ajuster_utilisateur()` met à jour les statistiques
    du compte, verse les bonus de niveau et de série, attribue les badges.
    L'appeler deux fois ne compte rien deux fois. Les comptes concernés sont
    verrouillés pendant le calcul ;
  - `classement(periode, region, commune, quartier, service)` ;
  - `recalculer_tout()` (commande `recalculer_points`), avec l'option
    `depuis_zero` réservée aux données de démonstration.
- `MouvementPoints` reçoit une **nature** (le gain concerné : résolution,
  confirmation, exemplaire, série, niveau) et de nouveaux motifs
  (`confirmation`, `exemplaire`, `serie`, `niveau`, `correction`). Les
  lignes ne sont jamais modifiées ni effacées.
- Nouveau modèle **`BadgeObtenu`** (un badge par compte au plus).
- `Utilisateur` reçoit `nb_resolus`, `nb_juges` et `niveau`, recopiés à
  chaque calcul pour afficher la fiabilité et le niveau sans tout recompter.
- `Signalement` reçoit `est_exemplaire` et `quartier_peu_couvert` (calculé
  à l'envoi). `Vote` reçoit `par_doublon`.
- `marquer_doublon()` relie le doublon à l'original **avant** de le rejeter
  (il ne compte pas dans la fiabilité) et envoie le message validé :
  « Ce problème avait déjà été signalé (n° …). […] Pensez à regarder la
  carte et la liste des signalements avant d'en envoyer un nouveau. »
- Nouvelle route `POST /api/gestion/signalements/<id>/exemplaire/` et
  nouvelle action du journal `exemplaire`.

## 8. Migrations de la deuxième étape

| Migration | Effet |
|---|---|
| `points/0002_natures_et_badges` | Nature des mouvements, nouveaux motifs, table des badges |
| `utilisateurs/0006_statistiques_et_niveau` | `nb_resolus`, `nb_juges`, `niveau` |
| `signalements/0009_exemplaire_et_quartier_peu_couvert` | `est_exemplaire`, `quartier_peu_couvert` |
| `interactions/0004_vote_par_doublon` | `par_doublon` sur les soutiens |
| `moderation/0005_alter_actionmoderation_type_action` | Action du journal « Signalement jugé exemplaire » |

La base `alert` du poste d'Ibrahima a été migrée et recalculée le
20 décembre 2026 : 1 163 mouvements (325 résolutions, 822 confirmations,
12 séries, 4 bonus de niveau), aucun total négatif, chaque total égal à la
somme de son historique. Premier : `ibrag`, 4 180 points, 93 résolus,
fiabilité 95 %, Gardien du quartier.

## 9. Tests (23, dans `api/tests/test_points.py`)

Barème selon la gravité et l'urgence ; quartier peu couvert (× 1,5) ; une
seule fois même rouvert ; retrait qui annule les gains sans pénalité puis
restauration ; retrait d'un signalement non résolu gratuit mais compté
dans la fiabilité ; anciennes pénalités rendues ; rejet gratuit mais compté
dans la fiabilité ; doublon gratuit et hors fiabilité, soutien marqué « par
doublon », message ; comptes des services exclus ; anonymat ; 5 premiers
qui confirment (soutien par doublon, sixième et soutien tardif exclus ;
rien en double si rouvert ; annulé si retiré) ; exemplaire (refusé au
citoyen, versé à la résolution ou tout de suite, impossible à retirer
ensuite) ; niveaux et fiabilité ; bonus de niveau une seule fois et
badges ; séries de 4 semaines ; « Mes points » ; classement public ;
classement du mois et par commune, quartier, service ; coche « signaleur
vérifié » ; recalcul sans double compte ni notification.

## 10. Pas encore fait

- ~~La rémunération (lot 4)~~ : faite, simulée, voir
  [remuneration-simulee.md](remuneration-simulee.md). Un point lié à un
  signalement devient payable quand les habitants ont confirmé la
  réparation.
- Les avantages marqués « bientôt » (§ 3) arrivent avec les lots 5 et 6 ;
  « signaler un doublon » et « masquer un commentaire » pour les citoyens
  restent à construire. (Le badge Vérificateur et l'avantage Sentinelle
  sont faits avec le lot 3.)
- « Chercher avant de signaler » (près de moi, par quartier) : lot 7.
- Une **conduite dangereuse** (lot 4 bis) n'a pas de réparation à vérifier :
  ses points de résolution sont disponibles dès que le service la traite.
