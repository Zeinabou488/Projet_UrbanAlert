# Design (lot 9)

Fait le 23 décembre 2026 sur la branche `design`, fusionné dans `main` le même jour (pull request #18). Ibrahima a choisi les
quatre propositions :

| Question | Réponse |
|---|---|
| Illustrations | **Une scène dessinée par type de problème** : la photo « avant » montre le problème, la photo « après » montre la même scène réparée |
| Lignes de la file | **Bouton Confort / Compact**, le choix est gardé par le navigateur |
| Mini-carte | **Dossiers ouverts** du service (toute la ville pour l'administrateur général), urgences et retards visibles ; un clic ouvre la carte de gestion |
| Périodes | **File, journal et statistiques** : les statistiques gagnent aussi une période |

Rien à migrer. Après le `git pull` : `npm run build`, puis
`generer_demo --reinitialiser` pour avoir les nouvelles images (poste de
développement seulement).

## 1. Illustrations par type de problème (données de démonstration)

Avant, les photos de démonstration étaient des images unies : la couleur
pâle du service pour « avant », du blanc pour « après ». Une liste de
signalements ressemblait à une palette de couleurs.

Maintenant, chaque type de problème a **sa scène dessinée** (fichier
`UrbanAlert/signalements/management/commands/_illustrations.py`, avec
Pillow, sans image téléchargée) :

- **un décor par service** : rue goudronnée et maisons pour les routes,
  coupe du sol avec la conduite pour l'eau, poteaux et fils pour
  l'électricité, quartier en terre avec son caniveau pour l'assainissement
  et les déchets, collines ou mer pour l'environnement, centre de santé,
  rue de nuit pour la sécurité ;
- **un motif par type** : nid-de-poule, conduite éclatée qui inonde la rue,
  lampadaire éteint la nuit, caniveau bouché par les sacs, brûlage
  d'ordures, bâtiment qui penche, feu de brousse, chiens errants… soit
  **94 scènes** pour les 103 types (les 9 « Autre » prennent le décor de
  leur service avec un panneau « ? ») ;
- **deux états** : « avant » (le problème) et « réparé » (nid-de-poule
  rebouché, lampadaire allumé, caniveau propre, feux au vert, pastille
  verte quand rien ne se voit) ;
- la mention **« Illustration »** en bas à droite : personne ne les prend
  pour de vraies photos ;
- le motif est choisi par le **nom du type**, pas par son numéro : la base
  du binôme peut numéroter autrement. Un type créé plus tard par
  l'administrateur prend le décor « Autre » de son service ;
- même graine, même image : une scène par type et par état, gardée en
  mémoire pendant la génération (environ 1 000 photos en une minute).

Les photos « avant », « après » et celles des réponses « Est-ce vraiment
réparé ? » (oui : la scène réparée, non : la scène du problème) utilisent
ces images.

## 2. « Tous les types » pour un agent (file de gestion)

Un membre d'un service ne voyait qu'un menu « Toutes les catégories »
inutile (il n'a qu'un service). Dans « Mon service », le premier menu de
la barre de filtres devient **« Type de problème »** avec « Tous les
types » et les types de son service (`partage/filtres.ts`, paramètre
`sous_categorie` déjà accepté par l'API).

- « Tous les services » efface le type choisi et remet le menu des
  catégories ; « Mon service » efface la catégorie.
- Le nombre de filtres actifs et « Effacer les filtres » comptent le type.

## 3. Périodes rapides et calendrier (`partage/periode.ts`)

Un bouton remplace les deux champs « Du … au … » du navigateur, qui
n'avaient pas les couleurs du site :

- **le bouton dit la période en clair** : « Toutes les dates », « 7
  derniers jours », « Du 8 au 20 déc. », « Le 5 nov. », « Depuis le 1er
  sept. », « Jusqu'au 30 juin 2025 » (l'année n'apparaît que si elle
  n'est pas l'année en cours) ;
- **périodes rapides** : Aujourd'hui, Hier, 7 derniers jours, 30 derniers
  jours, Ce mois-ci, Le mois dernier, Cette année, et « Toutes les dates »
  (« Depuis le début » sur les statistiques) ;
- **calendrier** : un premier clic choisit le premier jour, un second le
  dernier (dans n'importe quel ordre), la bande se colore au survol ;
  bornes en bleu encre, jours compris en jaune pâle, aujourd'hui cerclé ;
  les jours à venir sont fermés ;
- **clavier** : flèches, Page précédente / suivante pour le mois, Début /
  Fin pour le lundi ou le dimanche de la semaine, Entrée pour choisir,
  Échap pour fermer ;
- le panneau s'ouvre **au premier plan** du navigateur (API `popover`) :
  avant, la barre de filtres (requêtes de conteneur) le coupait et les
  lignes du tableau passaient dessus. Il se place sous le bouton, ou
  au-dessus s'il manque de place, suit le défilement ; sur téléphone il
  s'affiche au centre, les périodes rapides en puces au-dessus ;
- utilisé dans la **file de gestion**, le **journal** (« Hier » donne
  `?du=…&au=…`) et les **statistiques** (en haut à droite, la période est
  gardée dans l'adresse : `?date_debut=…&date_fin=…`).

Côté serveur, `/api/gestion/statistiques/` accepte `date_debut` et
`date_fin` (jours de création compris) : compteurs, répartition par type
ou par service, communes, évolution mensuelle, délais et signalements les
plus soutenus suivent la période. Une date invalide est refusée (400). La
réponse rappelle la période (`periode: {debut, fin}`).

## 4. Lignes compactes dans la file (`/gestion/signalements`)

Bouton **Confort / Compact** à droite de la barre d'outils, gardé par le
navigateur (`localStorage`, clé `ua-file-densite`). En compact (à partir
de 561 pixels ; sur téléphone la file reste en cartes) :

- une ligne fait **47 pixels** au lieu d'environ 80 ;
- le titre tient sur une ligne et se coupe avec « … » (titre complet,
  type, quartier et commune au survol) ; le quartier suit sur la même
  ligne ; la catégorie disparaît dans « Mon service » (c'est toujours la
  même) ;
- la priorité n'affiche que ses barres, les dates sont courtes (« il y a
  4 j », « 18 sept. »), le détail reste au survol (« en retard », « par
  … ») ;
- sous le statut, seul « Proposé à moi » reste visible.

## 5. Mini-carte sur le tableau de bord (`/gestion`)

Premier panneau de la colonne de droite : **« Dossiers ouverts »**.

- Les dossiers en attente (ambre) et en cours (bleu) du service, toute la
  ville pour l'administrateur général ; les urgences et les retards gardent
  leur marque. Légende et total (« 32 dossiers »).
- Carte fixe (pas de glisser ni de zoom) : un clic sur un repère ouvre le
  dossier, un clic sur un groupe ouvre la carte de gestion centrée dessus
  (zoom 14 au moins), le lien **« Agrandir »** ouvre la carte de gestion.
- Le composant carte (`partage/carte.ts`) a deux nouveautés : l'entrée
  `bulles` (sans bulle, un clic sur un repère émet `pointChoisi`) et
  `lireVue()` partagé, pour que `/gestion/carte?lat=…&lng=…&zoom=…`
  s'ouvre à l'endroit demandé comme la carte publique.

## 6. Petits correctifs

- Journal : « Maintenant : … » n'a plus d'espace avant les virgules.
- `tempsRelatif` sait écrire court (« il y a 4 j ») ; la jauge de priorité
  sait n'afficher que ses barres.

## 7. Tests

| Fichier | Ce qui est vérifié |
|---|---|
| `UrbanAlert/api/tests/test_gestion.py` | `StatistiquesPeriodeTests` (3 tests) : sans période tout est compté, une période limite compteurs et répartition (une seule borne aussi), une date invalide est refusée |
| `UrbanAlert/api/tests/test_demo.py` | `IllustrationsTests` (2 tests) : chaque type du référentiel a sa scène (sauf « Autre »), avant et après sont deux JPEG 640 × 480 différents, gardés en mémoire |
| `frontend/src/app/partage/periode.spec.ts` | 5 tests : périodes rapides (dont « le mois dernier » en janvier), texte du bouton, période rapide d'un clic, deux clics dans le désordre donnent une période dans l'ordre, jours à venir fermés |

Vérifié aussi dans le navigateur (comptes de démonstration) : type et
période dans la file d'un agent, calendrier au clavier, statistiques et
journal sur une période, file compacte à 1 440 pixels, mini-carte (32
dossiers, un clic ouvre le dossier), photos avant / après d'une fiche
résolue.

Non vérifié dans le navigateur : la mini-carte de l'administrateur général
(avec les groupes), faute de compte de démonstration à ce rôle.
