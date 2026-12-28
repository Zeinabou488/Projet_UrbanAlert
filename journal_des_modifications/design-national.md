# Design national (lot 10)

Fait le 24 décembre 2026 sur la branche `design-national` (pull request
#19). **Pas encore fusionné** : le nouveau design reste sur un serveur
d'essai (http://localhost:8002) et le serveur habituel (8001) garde
l'ancien.

**Décision d'Ibrahima (24 décembre 2026).** On termine d'abord la première
version complète du projet sur 8001, avec l'ancien design. **Le choix du
design à garder se fera à ce moment-là**, puis on fera la mise à jour
complète du serveur de base. D'ici là, la pull request #19 reste ouverte.

**La demande.** Ibrahima a préféré le design de la maquette « plateforme
nationale » (servie à part sur le port 8090, dossier `maquettes/` hors git)
à celui du site. Il fallait :

- reprendre **la page d'accueil à l'identique**, avec les mêmes animations :
  la carte de la Guinée, les derniers signalements qui défilent sur la zone
  de Conakry ;
- **s'en inspirer pour toutes les autres pages**, publiques et de gestion ;
- descendre **la bande rouge, jaune, vert** fixée tout en haut du site **au
  fond du pied de page**.

Rien à migrer, rien de changé côté Django. Après le `git pull` :
`npm run build`.

## 1. Les couleurs du drapeau

La palette « Panneau » garde ses rôles (le jaune pour agir, les couleurs
d'état seulement pour les états), avec les couleurs du drapeau guinéen et
un bleu nuit pour les grandes surfaces sombres.

| Couleur | Avant | Maintenant | Usage |
|---|---|---|---|
| Nuit | — | `#0b2132` | Bandeaux en tête des pages, pied de page, barre de gestion |
| Jaune | `#ffc21a` | `#fcd116` | Bouton « Signaler », logo, page active |
| Vert (mangrove) | `#12805c` | `#009460` | Résolu |
| Rouge (latérite) | `#d2401e` | `#ce1126` | Urgence, erreurs, retards |
| Bleu (lagune) | `#2563c9` | `#2f7de1` | En cours |
| Ambre | `#c58a00` | `#e0a800` | En attente |

L'encre (`#0f2a3d`) et le papier (`#f4f5f1`) ne changent pas. Les anciens
codes écrits en dur dans les pages ont été remplacés partout.

Le reste suit la maquette :

- titres très gras (900) et serrés ;
- coins plus arrondis ;
- boutons en pilule ; le jaune brille légèrement et se soulève au survol ;
- un bouton clair pour les fonds nuit (`.btn-nuit`) ;
- un point coloré devant chaque badge d'état.

## 2. La page d'accueil (copie de la maquette)

1. **Le haut de page nuit**, du haut vers le bas :
   - un sceau avec le mini-drapeau : « Plateforme citoyenne nationale de
     signalement urbain » ;
   - le titre « Signalez / … / Suivez sa réparation. ». Le mot du milieu
     change toutes les 2,6 secondes sur une plaque jaune : une route
     abîmée, une fuite d'eau, des ordures, un égout bouché, une
     inondation ;
   - les boutons « Signaler un problème » et « Voir la carte en direct » ;
   - les garanties : gratuit, sans application à installer, suivi public.
2. **La carte de la Guinée en points** (composant `ua-carte-guinee`). Le
   contour vient de Natural Earth, qui est dans le domaine public. Son
   animation :
   - une vague part de Conakry, puis un balayage repasse toutes les
     7 secondes ;
   - Conakry pulse, et les grandes villes sont nommées ;
   - un « ping » coloré marque chaque nouveau signalement ;
   - la carte s'arrête quand elle sort de l'écran.
3. **Les derniers signalements qui défilent**, avec de vraies données :
   - les 10 plus récents, sans les rejetés ;
   - une nouvelle carte toutes les 3,2 secondes, et 3 cartes visibles à la
     fois ;
   - chaque carte montre le type de problème, le quartier, la commune et
     l'état : Signalé, En cours, Urgent, Réparé, ou Résolu quand le type
     ne demande pas de travaux.
4. **Le ruban jaune incliné** qui fait défiler les 9 catégories.
5. **Les chiffres réels**, qui comptent jusqu'à leur valeur :
   - les signalements à Conakry ;
   - les problèmes résolus ;
   - les communes couvertes ;
   - le délai moyen avant la résolution ;
   - une jauge pour la part des problèmes résolus.
6. **Le trajet d'un signalement**, en 4 étapes dont la ligne se remplit au
   défilement : Vous signalez, Le service vérifie, Les équipes
   interviennent, C'est réparé.
7. Gardés de l'ancienne page, dans le nouveau style :
   - « Ce qui mobilise les habitants » ;
   - « Récemment réparés » ;
   - l'encadré final « Un problème près de chez vous ? ».

Trois textes diffèrent de la maquette, pour coller au site :

- « **Le service** vérifie » au lieu de « La commune vérifie » ;
- « problèmes **résolus** » au lieu de « réparés », parce que certains types
  se résolvent sans travaux ;
- « une notification vous prévient », une tournure neutre.

## 3. L'en-tête et le pied de page

1. **L'en-tête flotte en pilule.**
   - Sur un bandeau nuit, il est en verre sombre. Il devient blanc dès qu'on
     sort du bandeau, et se resserre au défilement.
   - Une pastille glisse sous le lien survolé puis revient sur la page
     active.
   - Un lien « Accueil » est ajouté.
   - Le logo losange tourne au survol.
   - La barre de lecture est rangée dans la pilule.
2. **Le menu du téléphone** s'ouvre en carte blanche sous la pilule.
3. **Le pied de page est nuit.** La bande du drapeau reste en haut du pied de
   page.
4. **La bande qui était fixée tout en haut du site est maintenant tout au fond
   du pied de page.** Elle se trace de gauche à droite quand elle apparaît.

## 4. Un bandeau nuit en tête de chaque page publique

Le titre et l'introduction de chaque page passent dans un bandeau nuit, sur
toute la largeur, avec le motif de points et la lueur jaune de Conakry.

1. **Ont un bandeau :**
   - Signalements (avec le bouton Liste / Carte sur téléphone) ;
   - la fiche d'un signalement (fil d'Ariane, type, titre, priorité, lieu) ;
   - Signaler ;
   - Missions et la fiche d'une mission ;
   - Travaux annoncés ;
   - Transparence ;
   - Classement ;
   - le profil public ;
   - Mes signalements ;
   - Mon profil (avatar, points en jaune) ;
   - le portefeuille ;
   - les notifications ;
   - Signaleur certifié.
2. **La carte** occupe tout l'écran, et l'en-tête flotte par-dessus.
3. **Connexion, inscription et mot de passe oublié** : la page entière est
   nuit, avec la carte de la Guinée à côté du formulaire (cachée sur
   téléphone).
4. **La page 404** est nuit, avec le panneau « 404 » qui brille.

Côté code :

- le bandeau, ce sont les classes `entete-page bandeau-nuit`
  (`styles/_nuit.scss`) ;
- l'en-tête du site repère le bandeau `.bandeau-nuit` pour savoir quand
  passer au blanc.

## 5. L'espace de gestion

1. **La barre latérale est nuit.**
   - La pastille arrondie glisse sous les liens et reste sur la page active.
   - L'icône active est jaune.
   - La bande du drapeau ferme le bas de la barre.
2. **Les pages gardent leur disposition.** Elles prennent les nouvelles
   couleurs, les boutons en pilule et les titres plus gras.
3. Le titre des **notifications** de gestion est aligné sur celui des autres
   pages.

## 6. Corrigé au passage

- **La feuille de tournée** ouverte sans dossier coché restait blanche, parce
  que le paramètre `ids` absent valait `undefined`. Elle affiche maintenant
  « Aucun dossier choisi » avec le lien vers la file.

## 7. Le serveur d'essai

- Une copie de travail de la branche (`git worktree`, dans `.claude/`, hors
  git) a sa propre interface construite.
- Django tourne sur **127.0.0.1:8002** avec la **même base `alert`**.
- Les captures sont dans `maquettes/captures-design-national/` (hors git) :
  - 40 captures pleine page (pages publiques, espace citoyen, espace de
    gestion, téléphone) ;
  - 4 planches qui les rassemblent.
- Les pages réservées à l'administrateur général (Utilisateurs, Paiements,
  Certifications, Services, Réglages) n'ont pas été capturées : la
  démonstration n'a pas de compte administrateur général. Elles utilisent les
  mêmes styles.
- **À la fin de la première version**, si ce design est choisi :
  - mettre la branche à jour avec `main`, et donner le même style aux pages
    ajoutées entre-temps ;
  - fusionner dans `main`, puis lancer `npm run build` dans le dossier
    principal. Le serveur 8001 prend alors le nouveau design.

## 8. Tests

- Angular : **56 tests**, OK. Les 4 nouveaux vérifient l'état affiché dans le
  défilement de l'accueil.
- Django : rien n'a changé (325 tests).
- Toutes les animations sont coupées si le système demande moins
  d'animations.
