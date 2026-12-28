# Interface Angular

Tout le site a été refait en **Angular 22** dans le dossier `frontend/`. Les
pages HTML de Django (Bootstrap) ont été supprimées. Django ne sert plus que
l'API JSON, l'administration technique (`/console-django/`) et l'interface
construite.

- **Branche :** `refonte-angular`, fusionnée dans `main` (pull request #3)
- **Lancer, construire, tester :** voir [installation.md](installation.md)
- **API utilisée :** voir [api.md](api.md)

---

## 1. Choix techniques

| Choix | Pourquoi |
|---|---|
| Composants autonomes (*standalone*), sans `NgModule` | Moins de code, chaque fichier déclare ce qu'il utilise |
| Signaux (`signal`, `computed`) et détection *zoneless* | Mises à jour ciblées, application plus légère |
| Syntaxe `@if` / `@for` / `@let` | Gabarits plus lisibles |
| Pages chargées à la demande (`loadComponent`) | Le premier chargement ne pèse que **100 Ko** (compressé), animations comprises ; la carte, les graphiques ou l'espace de gestion se téléchargent seulement quand on les ouvre |
| Transitions de page (View Transitions) | Passage fluide d'une page à l'autre ; la photo d'une fiche « voyage » jusqu'à la page de détail. Désactivé si l'utilisateur a demandé moins d'animations |
| Animations sans bibliothèque | Directives maison + CSS : rien à télécharger en plus, et aucun cycle Angular à chaque mouvement de souris (voir § 4) |
| Filtres dans l'adresse (`?commune=3&urgence=1`) | Une recherche se partage par lien et survit au bouton « retour » |
| Angular CDK (menus) | Menus accessibles au clavier sans réinventer la roue |

Bibliothèques : Leaflet (carte), Chart.js (graphiques), Lucide (icônes),
police Overpass. Toutes incluses dans le build : aucun CDN.

## 2. Organisation du code (`frontend/src/app/`)

| Dossier | Contenu |
|---|---|
| `core/` | Services partagés : `api.ts` (tous les appels à Django), `session.ts` (utilisateur connecté, son service, notifications non lues), `referentiel.ts` (catégories, communes…), `notifications.ts`, `gardes.ts` (pages réservées : `connecte`, `gestionnaire`, `administrateur`, `invite`), `resolveurs.ts` (détail chargé avant d'ouvrir la page), `titre.ts` (titre de l'onglet), `modeles.ts` (types des données de l'API) |
| `coque/` | Les deux « coques » : `coque-publique` (en-tête, menu mobile, pied de page) et `coque-gestion` (barre latérale de l'espace de gestion) |
| `partage/` | Composants réutilisés : carte (avec regroupement), fiche de signalement, badges, filtres, dépôt de photos, graphique, boîte de dialogue, pagination, icônes, logo, **`cloche.ts`** (notifications), `outils.ts` (pipes de dates, pluriels, nom de service), **`animations.ts`** (apparitions, compteurs, inclinaison, boutons aimantés, pastille de menu) |
| `pages/` | Une page par dossier : `accueil`, `signalements` (liste, détail, formulaire), `carte`, `transparence`, `compte` (dont notifications), `missions` (liste, fiche, signaleur certifié), `gestion` (dont délais, missions, certifications), `introuvable` |
| `../styles/` | Styles globaux : `_jetons.scss` (couleurs, tailles, ombres, durées), `_base.scss`, `_controles.scss` (boutons, champs), `_surfaces.scss` (panneaux, badges, carte), `_mouvement.scss` (apparitions, reflets, contour lumineux, transitions de page) |

## 3. Design « Panneau »

L'identité s'inspire des **panneaux de signalisation** : le jaune sert à agir,
l'encre à lire, et les couleurs d'état ne servent qu'aux états.

Depuis le lot 10, les couleurs sont celles du drapeau guinéen, avec un bleu
nuit pour les grandes surfaces sombres (§ 14 et
[design-national.md](design-national.md)).

| Couleur | Code | Usage |
|---|---|---|
| Nuit | `#0b2132` | Bandeaux en tête des pages, pied de page, barre de gestion |
| Encre | `#0f2a3d` | Texte, boutons secondaires |
| Papier | `#f4f5f1` | Fond des pages |
| Jaune signal | `#fcd116` | Bouton « Signaler », logo, éléments actifs |
| Mangrove | `#009460` | Résolu |
| Latérite | `#ce1126` | Urgence, erreurs |
| Lagune | `#2f7de1` | En cours |
| Ambre | `#e0a800` | En attente |

- **Police Overpass**, dessinée d'après la signalisation routière ; échelle de
  tailles régulière (rapport 1,25).
- Le logo est un losange jaune « ! » ; la page 404 reprend ce panneau.
- Les animations sont décrites au § 4. Elles sont toutes coupées si le
  système demande moins d'animations.

## 4. Animations

### La lampe torche, retirée

Une première version éclairait l'élément visé par la souris et assombrissait
le reste de la page. Trop fatigante pour les yeux : elle a été **retirée**
(fichiers `partage/torche.ts` et `torche.spec.ts` supprimés, bouton « lampe »
enlevé de l'en-tête et de la barre de gestion).

### Outils d'animation (`partage/animations.ts`)

| Outil | Effet | Utilisé sur |
|---|---|---|
| `uaApparition` | L'élément apparaît en entrant dans l'écran (variantes : monte, gauche, droite, zoom, `groupe` = les enfants arrivent un à un) | Blocs de l'accueil, indicateurs, chronologie du suivi |
| `ua-compteur` | Le nombre défile jusqu'à sa valeur quand il devient visible (format français : « 33,3 % ») ; les lecteurs d'écran lisent directement la valeur finale | Chiffres de l'accueil, tableau de bord, statistiques |
| `uaPointeur` | Donne au CSS la position du curseur sur l'élément | Inclinaison 3D, reflet, contour lumineux, loupe |
| `uaAimant` | Le bouton glisse de quelques pixels vers le curseur | Boutons principaux de l'accueil, « Moi aussi » |
| `uaPastille` | Une pastille glisse sous le lien survolé d'un menu | Menu de l'en-tête, barre latérale de gestion |

### Où les voir

- **Accueil** : titre dévoilé mot par mot, panneau jaune qui s'incline vers le
  curseur (son ombre glisse à l'opposé), carte en parallaxe au défilement,
  chiffres qui défilent, barres des catégories qui poussent, pointillés du
  parcours qui se tracent et coche finale dessinée, lueur jaune qui suit la
  souris dans le bloc final et ruban de chantier qui défile au survol.
- **Fiches de signalement** : contour jaune qui s'allume côté curseur, reflet,
  photo qui grossit ; les fiches de l'accueil s'inclinent en 3D.
- **Passage au détail** : la photo et le titre de la fiche cliquée glissent
  jusqu'à leur place dans la page de détail. Pour cela, le détail est chargé
  **avant** de changer de page (`core/resolveurs.ts`).
- **Détail** : loupe qui suit la souris sur la photo, chronologie qui se
  déroule, gerbe d'étincelles et « +1 » quand on confirme un problème.
- **Formulaire « Signaler »** : les étapes glissent dans le sens de la marche
  (vers la gauche en avançant, vers la droite en revenant), tuiles de catégorie
  qui arrivent une à une, **pluie de confettis** aux couleurs du site à
  l'envoi.
- **Connexion / inscription** : le petit panneau arrive en se balançant ; un
  message d'erreur fait une petite secousse.
- **Espace de gestion** : indicateurs qui s'inclinent et dont le trait
  d'accent se dessine, compteurs, graphiques dessinés quand ils entrent dans
  l'écran (barres et points un à un), lignes des tableaux qui arrivent en
  cascade.
- **Partout** : boutons pleins traversés par un trait de lumière au survol,
  barre jaune de progression de lecture sous l'en-tête, en-tête et barre
  latérale qui restent immobiles pendant les changements de page.

## 5. Pages

### Public

| Adresse | Page |
|---|---|
| `/` | Accueil : carte de Conakry en fond, panneau jaune « Signalez ce qui ne va pas dans votre quartier », chiffres clés, problèmes les plus confirmés, répartition par catégorie, les 4 étapes du traitement, derniers problèmes résolus |
| `/signalements` | Liste + carte côte à côte (une seule à la fois sur téléphone, bouton Liste / Carte), filtres, survol synchronisé liste ↔ carte, pagination ; **le tri (« Trier : Pertinence ») est sur la ligne du nombre de résultats**, aligné à droite (voir « Barre de filtres » plus bas) |
| `/signalements/:id` | Détail : photos avec agrandissement, **avant / après** une fois résolu, service chargé et échéance (badge « En retard »), bandeau « doublon de… », « Moi aussi, je l'ai vu » (pas pour l'auteur), partage, suivi des étapes, mini-carte (le lien « Ouvrir dans OpenStreetMap » a été retiré), discussion ; une fois résolu, **bloc « Est-ce vraiment réparé ? »** (trois étapes, oui / non, photo, étoiles pour l'auteur, ancre `#verification`, voir [reparation-confirmee.md](reparation-confirmee.md)) ; **lot 4 bis** : vidéo (publique, ou « Visible de vous et du service seulement » pour l'auteur), **« Réponse du service »** (ancre `#reponses`), **« Ce qui a causé ce dégât »** / « Le véhicule en cause » avec les étapes casseur-payeur (plaque et récit pour l'auteur seulement), pas de « vraiment réparé ? » pour une conduite dangereuse (voir [degats-et-conduites.md](degats-et-conduites.md)) |
| `/signaler` | **Visiteurs et citoyens seulement** (un agent de service est renvoyé vers la gestion). Formulaire en 4 étapes (le problème, le lieu, les détails, vérification) : 9 catégories puis le type précis, **service destinataire et délai affichés**, **signalements semblables à moins de 100 m proposés** (bouton « Moi aussi »), avertissement pour les sujets sensibles non publiés ; plus de choix de priorité ni d'urgence ; description de 15 à 3 000 caractères ; brouillon conservé si on recharge la page, géolocalisation, jusqu'à 4 photos, barre de progression ; **lot 4 bis** : une vidéo (durée et poids vérifiés avant l'envoi, aperçu, « Retirer »), case **« Je sais ce qui a causé ce dégât »** (type de véhicule en boutons, plaque, date et heure, récit ; ouverte d'office et obligatoire pour une conduite dangereuse, qui exige aussi une vidéo ou une photo), lignes « Vidéo » et « Cause » au récapitulatif |
| `/carte` | Carte plein écran avec filtres (panneau à gauche, boutons + et − en haut à droite pour ne pas le chevaucher) (statuts, urgences, catégories avec leur nombre) ; ne charge que la zone affichée et **regroupe les points** quand ils sont nombreux (pastille chiffrée, un clic zoome dessus) |
| `/transparence` | Chiffres publics par service et par région, puis par commune dans une région (lot 11) (30 jours, 3 mois, 12 mois, depuis le début), en cartes sur téléphone ; **faux « résolus »** démasqués par les habitants et **note** des auteurs, au global et par service ; bloc **« Argent versé aux citoyens »** (lot 4, simulé) : totaux, colonnes du montant versé chaque mois sur un an (mobile money et crédit en vert, dons en bleu rayé, montant au survol), cagnottes de quartier les plus soutenues ; bloc **« Dégâts causés par un véhicule »** (lot 4 bis) : « N dégâts réparés aux frais du responsable », dégâts dont la cause est connue, responsables identifiés, véhicules immobilisés, conduites dangereuses, barres par type de véhicule |
| `/classement` | **Classement des citoyens** : filtres période (depuis le début, mois en cours), région ou commune, quartier, service ; les 20 premiers (rang, podium, niveau avec la coche « signaleur vérifié », problèmes résolus, points), nombre de citoyens classés et portée, « Votre place », barème, niveaux avec conditions, bonus et avantages (« bientôt » pour ceux à venir). Voir [points-et-niveaux.md](points-et-niveaux.md) |
| `/notifications` | Notifications du compte (aussi par la cloche de l'en-tête, rafraîchie chaque minute). **Une notification devient lue quand on l'ouvre**, et seulement ainsi : plus de « Tout marquer comme lu » ni de bouton « Marquer comme lue » ; un badge « N à lire » les compte |
| `/portefeuille` | **Mon portefeuille** (citoyens, lot 4, simulé) : bandeau « Paiement simulé », montant disponible en GNF, barre des points (disponibles, en attente rayés, demandés, payés), conditions, **vérification du téléphone** (code dans une bulle « SMS simulé »), demande (curseur, quatre moyens en cartes, commune et quartier pour une cagnotte, fenêtre de confirmation), demande en cours avec **Annuler**, **relevés PDF** mensuels, historique. Lien dans le menu du compte, le menu mobile, le pied de page et « Mes points ». Voir [remuneration-simulee.md](remuneration-simulee.md) |
| `/missions` | **Missions de la ville** (lot 5) : les trois étapes pour participer, onglets « En cours » / « Terminées », une carte par mission (service, jauge d'avancement, bonus, places, jours restants, code), carte des zones en **cercles** (pointillés une fois terminée, clic vers la fiche). Lien dans le menu principal, le menu mobile et le pied de page |
| `/missions/:code` | Fiche d'une mission : description, types recherchés, zone et signalements validés sur la carte, conditions cochées ou non, **« Prendre une place »**, **« Signaler pour cette mission »** (`/signaler?mission=CODE`), « Libérer ma place », mes envois, bilan. Un code tapé en minuscules ou avec un tiret est corrigé dans l'adresse ; un visiteur est envoyé vers la connexion puis revient |
| `/certification` | **Signaleur certifié** (citoyens, menu du compte) : statut, avantages, conditions, charte, demande, attestation PDF. Dans **`/signaler`** : cercles bleus des missions où l'on a une place, carte recadrée sur la mission choisie, proposition quand le repère tombe dans un cercle, champ « J'ai un code de mission », alerte si le repère sort du cercle |
| `/citoyens/:identifiant` | **Profil public** d'un habitant (lot 7) : niveau, points, problèmes résolus et encore ouverts, fiabilité (« bientôt » avant 5 signalements jugés), badges, ses signalements (jamais les anonymes). Lien sur le nom de l'auteur, des commentaires et du classement ; page « Profil introuvable » pour un profil masqué |
| `/compte/email/:jeton` | Confirmation d'une nouvelle adresse email |
| `/compte/premier-mot-de-passe` | **Lot 6** : « Choisissez votre mot de passe ». Un compte créé par un administrateur (mot de passe provisoire) y est envoyé par les gardes `motDePasseChoisi` (site public) et `gestionnaire` tant qu'il n'a pas choisi le sien |
| `/connexion`, `/inscription` | Comptes ; lien pour renvoyer l'email d'activation si besoin |
| `/compte/activation/...`, `/mot-de-passe-oublie`, `/compte/mot-de-passe/nouveau/...` | Liens reçus par email |
| `/mes-signalements`, `/profil` | Suivi de ses signalements (pas pour un agent de service) (onglet « Retirés » avec le motif) ; profil, **section « Mes points »** pour un citoyen (`/profil#points` : total, niveau et ce qu'il manque pour le suivant, bande « problèmes résolus / fiabilité / série », badges obtenus ou en cours, barème, historique), mot de passe, nouvelle adresse « en attente de confirmation », interrupteur des emails de notification |

Les anciennes adresses `/dashboard-admin` redirigent vers `/gestion`.

### Espace de gestion (`/gestion`, services et administrateur général)

Chaque membre d'un service voit le nom de son service en haut du menu ; tout
est limité à sa catégorie. L'administrateur général voit les 9 services.
Lot 6 : l'**agent de terrain** a un menu réduit (Tableau de bord,
Signalements, Carte, Notifications) ; Missions, **Mon équipe**,
Statistiques, Délais, Rapports PDF et (lot 6 bis) **Réponses types** sont
réservés à l'administrateur du service (garde `responsable`). Le bas du menu affiche le prénom et le nom
et le rôle. Voir [roles-et-file.md](roles-et-file.md).

| Adresse | Page |
|---|---|
| `/gestion` | Tableau de bord : bouton **« Voir sur la carte »**, panneau **« Résolutions contestées »** quand il y en a, compteurs (dont **en retard**), nouveaux signalements sur 14 jours, urgences, **retards**, répartition par commune, journal des actions ; pour l'administrateur, **tableau des 9 services** (ouverts, retards, résolus, dans les délais, équipe) avec un lien **« Créer son compte »** pour un service sans compte ; **lot 6** : bloc **« Mes dossiers »** pour l'agent (ouverts, en retard, sans personne, liste), bloc **« L'équipe »** pour l'administrateur du service (charge de chaque agent) ; **lot 6 bis** : « N proposés à vous » pour l'agent, bloc **« Répartition des dossiers »** pour l'administrateur (sans personne, en attente de réponse, refusés à réattribuer) ; **lot 9** : **mini-carte « Dossiers ouverts »** en tête de la colonne de droite (en attente en ambre, en cours en bleu, urgences et retards marqués, légende et total ; un clic sur un repère ouvre le dossier, sur un groupe la carte de gestion centrée dessus, « Agrandir » ouvre la carte de gestion) |
| `/gestion/signalements` | **« Mon service / Tous les services »** (agents), **lot 6** : **« Tous les dossiers / Mes dossiers / Non pris en charge »** avec leurs nombres et « Dossiers d'un agent… » (administrateur du service), qui a le dossier **sous le statut** (ou « Personne »), pastille « Vérifié » (signaleur vérifié, en tête de file) ; onglets par statut, filtres, puce « En retard », ligne « N signalements » avec le tri à droite (dont « Échéance la plus proche »), colonne échéance ; menu « Traiter » (avec **« Je m'en occupe »** pour un agent, rejeter et supprimer pour l'administrateur seulement) sur les lignes de son service, œil « lecture seule » sur les autres ; **lot 6 bis** : pastilles **« Proposés à moi » / « Proposés »** et **« Refusés »**, « À accepter », « Proposé à … », « Refusé par … » sous le statut, nombre de notes, **cases à cocher** et **barre d'actions groupées** collée en bas (Je m'en occupe, Accepter, Refuser, Rendre, Confier à…, Remettre dans la file, Feuille de tournée, Export CSV), bouton **« Exporter (CSV) »** pour toute la file filtrée, **aperçu à droite** à partir de 1 280 pixels (`apercu.ts`), colonnes masquées selon la place réelle du tableau (requêtes de conteneur) : plus de débordement à 1 024 pixels ; **lot 9** : menu **« Type de problème / Tous les types »** dans « Mon service », **période** par le calendrier (`ua-periode`), bouton **Confort / Compact** gardé par le navigateur (lignes de 47 pixels, titre sur une ligne avec le détail au survol, dates courtes, priorité en barres) |
| `/gestion/carte` | **Carte de gestion** (voir § 6) : les signalements du service là où ils sont, liste de la zone affichée, filtres d'état (dont **« Contestés »**), de type et de priorité, couleur par statut, priorité ou service ; **lot 9** : `?lat=…&lng=…&zoom=…` ouvre la carte à cet endroit |
| `/gestion/signalements/:id` | Fiche (**lot 6** : bloc **« Prise en charge »** en haut à droite avec « Je m'en occupe » (agent), « Confier à un agent… » (**lot 6 bis** : l'agent accepte ou refuse ; encarts « Proposé à … » et « Refusé par … », boutons **Accepter / Refuser** pour l'agent, `proposition.ts`), « Rendre le dossier » / « Remettre dans la file », **« Je suis sur place »** par la position du téléphone, dernière présence ; bandeau « Pris en charge par … » en lecture seule ; les blocs réservés n'apparaissent que pour l'administrateur du service) : traitement (photo « après » exigée pour « résolu »), **priorité et urgence**, **transférer à un autre service**, **marquer comme doublon** (signalements proches proposés), **« Qualité du signalement » : juger exemplaire** (+5 points pour l'auteur, tampon jaune), contact de l'auteur, historique, journal, masquage des commentaires avec motif ; bandeau « lecture seule » pour un autre service ; **« Vérification par les habitants »** (réponses, photos, notes, résolutions précédentes repliées), bandeau « Résolution contestée » et fenêtre **« Trancher la contestation »** (photos côte à côte, deux choix, motif) ; **lot 4 bis** : panneau **Vidéo** (« Valider et publier » / « Retirer du public »), panneau **« Ce qui a causé ce dégât »** (véhicule, plaque, date, récit) avec le formulaire **« Suite donnée »** (interrupteurs responsable identifié, véhicule immobilisé, réparation payée ; procès-verbal, montant, note), panneau **« Réponse du service »** (« Masquer » / « Rétablir » avec motif pour l'administrateur général), lien **« Dossier PDF à transmettre »** ; pour une conduite dangereuse, « résolu » demande une note au lieu d'une photo ; **lot 6 bis** : bloc **« Notes de l'équipe »** (`notes.ts` : ajouter, corriger la sienne, supprimer), liste **« Réponses types… »** au-dessus de la note, du motif et de la réponse du service (`partage/reponses-types.ts`), **« Prendre une photo »** (appareil, caméra arrière) à côté de « Choisir dans la galerie » sur téléphone (`partage/depot-photos.ts`, aussi dans /signaler) |
| `/gestion/delais` | **Délai cible et priorité de départ** de chaque type de problème ; case « sensible » pour l'administrateur |
| `/gestion/notifications` | Nouveaux signalements, retards, transferts du service |
| `/gestion/statistiques` | Évolution mensuelle, catégories (types de problème pour un agent : **les 7 plus fréquents en 7 couleurs distinctes**, vérifiées pour les daltoniens, le reste regroupé en gris « N autres types », détaillé au survol ; chaque libellé porte son nombre), priorités, communes avec retards, **part résolue dans les délais** ; **lot 9** : **période** en haut à droite (« Depuis le début » par défaut, gardée dans l'adresse) |
| `/gestion/rapports` | Rapports PDF (limités au service pour un agent) |
| `/gestion/paiements` | **Paiements (administrateur général, lot 4, simulé)** : budget du mois (reste, versé, demandé) et jauge, onglets À traiter / Payées / Refusées / Annulées / Toutes, chaque demande avec le citoyen, le montant, le moyen, les contrôles, l'**alerte « même agent »** (ambre, non bloquante) et les **blocages** (rouge, « Payer » grisé), boutons **Payer (simulé)** et **Refuser** (motif obligatoire), fenêtre **Réglages** (valeur du point, seuil, budget, fiabilité minimum) |
| `/gestion/missions` | **Missions** (lot 5) du service (toutes pour l'administrateur) et carte des zones ; « Publier une mission » |
| `/gestion/missions/nouvelle` | Formulaire : titre, description, types, **zone** (clic pour le centre, curseur pour le rayon ; la carte zoome sur le cercle), bonus, places, objectif, date limite, citoyens fiables ou certifiés seulement, budget maximal |
| `/gestion/missions/:id` | **Tableau de suivi** : indicateurs, envois à valider / validés / refusés, « Valider (+N) » et « Refuser » avec motif, carte coloriée par état avec légende, participants, « Clôturer » avec bilan. La fiche de traitement d'un signalement de mission a le même bandeau Valider / Refuser |
| `/gestion/certifications` | **Certifications (administrateur général)** : demandes, certifiés, refusés et retirés ; certifier, refuser ou retirer avec motif |
| `/gestion/tournee?ids=` | **Lot 6 bis, feuille de tournée** : carte Leaflet avec les arrêts numérotés reliés par un trait, liste dans l'ordre de passage (distance à vol d'oiseau depuis l'arrêt précédent), **Imprimer** (cases « Fait / Pas fait » à l'impression), **PDF avec QR codes** |
| `/gestion/reponses-types` | **Lot 6 bis, administrateur du service** (choix du service pour l'administrateur général) : réponses types par usage (note « en cours », note « résolu », motif de rejet, réponse du service), « Fournie » pour celles du site, ajouter, modifier, retirer ; les repères `{numero}`, `{type}`, `{quartier}`, `{commune}`, `{service}` |
| `/gestion/equipe` | **Mon équipe (lot 6, administrateur du service ; « Équipes » pour l'administrateur général, avec le choix du service)** : une fiche par agent (charge, téléphone, secteur, dernière connexion, « Première connexion à faire »), « Ses dossiers », modifier, nouveau mot de passe provisoire, désactiver ; « Ajouter un agent » puis fenêtre « Compte créé » avec l'identifiant et le mot de passe provisoire à copier |
| `/gestion/utilisateurs` | Comptes **(administrateur général)** : **créer un compte** (rôle dont « Administrateur de service », service, mot de passe initial généré et **provisoire**), modifier rôle et service, filtres par rôle et service, état « Mot de passe provisoire » |
| `/gestion/travaux` | **Lot 8, Travaux annoncés** (administrateur du service ; tous les services pour l'administrateur général) : en cours et à venir, puis terminées et annulées, carte des zones ; fenêtre **Nouvelle annonce** (fenêtre large) : nature, titre, ce qui change, début et fin, repère, zone sur la carte avec le curseur du rayon, quartiers à prévenir par commune, types concernés ; Modifier, Annuler avec un motif |
| `/gestion/journal` | **Lot 8, Journal** (administrateurs) : résumé de la veille en tête, familles (Modération, Équipe, Administration, Habitants), filtres compte, numéro, période (**lot 9** : le calendrier `ua-periode`) et service (administrateur général) gardés dans l'adresse, fil groupé par jour, « Voir les plus anciens », Exporter en CSV |
| `/gestion/services` | **Lot 8, Services (administrateur général)** : une carte par service ; « Gérer » : nom, nom du service, couleur, icône, description, tableau des types (Proposé, Sensible, Sans réparation, délai, priorité), ajouter un type ; **Nouveau service** ; supprimer un service jamais utilisé |
| `/gestion/reglages` | **Lot 8, Réglages des points (administrateur général)** : les dix montants du barème avec un motif, historique des versions et de ce qui a changé ; réglages de la rémunération |

### Barre de filtres (liste publique, file de gestion, comptes)

Même disposition partout (`partage/filtres.ts`) :

1. la recherche, sur toute la largeur ;
2. les menus en **colonnes de même largeur** : quatre sur une ligne quand
   la place le permet, sinon deux par ligne, et un par ligne sur téléphone.
   Jamais « trois, puis un seul en dessous » : un menu resté seul prend
   toute la ligne. Sur la liste publique, la puce « Urgences » occupe la
   quatrième case ;
3. la période (lot 9 : un bouton qui dit la période en clair et ouvre les
   périodes rapides et le calendrier, voir [design.md](design.md)), les
   puces « Urgences » / « En retard » et « Effacer les filtres », alignées
   à gauche (gestion) ;
4. le **tri n'est plus dans la barre** : il est sur la ligne du nombre de
   résultats, à droite (composant `ua-tri`). Sur téléphone, « page 1 sur
   N » est masqué sur cette ligne (il reste sous la liste) pour que le tri
   tienne à côté du nombre.

La page des comptes (`/gestion/utilisateurs`) suit la même disposition
(recherche, puis trois menus de même largeur) et a retrouvé ses marges.

Le menu « Traiter » ne propose que les étapes autorisées par le workflow
(voir [base-de-donnees.md](base-de-donnees.md)) ; une note est demandée quand
elle est obligatoire, un motif pour un rejet ou une suppression, une photo
des travaux pour « résolu ».

## 6. Carte

- Fond **OpenStreetMap** (`tile.openstreetmap.org`), gratuit et sans clé.
  Les fonds CARTO utilisés au début de la refonte exigent maintenant une clé
  (« API KEY REQUIRED »), d'où le changement.
- OpenStreetMap refuse les tuiles sans en-tête « Referer » : Django envoie
  donc `strict-origin-when-cross-origin` (voir [securite.md](securite.md)).
  Mention obligatoire « © les contributeurs d'OpenStreetMap » sur la carte et
  dans le pied de page.
- On peut se déplacer sur **toute la Guinée** (lot 7) et, depuis le lot 11,
  signaler partout dans le pays. Zoom 6 au plus loin, pour voir le pays
  entier sur un téléphone. La carte fixe de l'accueil n'a pas de limite, pour décaler la
  ville à droite du panneau jaune. La molette ne zoome qu'après un clic sur
  la carte, pour ne pas bloquer le défilement de la page.
- Lot 7 : bouton **Plan / Satellite** en haut à droite des cartes
  interactives (`poserFond` dans `partage/carte.ts`, aussi sur la feuille
  de tournée) : photo aérienne Esri World Imagery avec les noms des lieux,
  mention « Imagerie © Esri, Maxar, Earthstar Geographics ». Le choix est
  gardé dans le navigateur (`localStorage`, clé `ua-fond-carte`).
- Repères colorés par statut ; les urgences ouvertes pulsent ; les résolus
  sont estompés.
- **Chargement par zone** : à chaque déplacement (après 250 ms d'arrêt), la
  carte demande seulement les signalements de la zone visible. C'est vrai
  pour la carte plein écran **et pour la carte de la liste** `/signalements`.
- **Les nombres des pastilles** : quand la zone affichée contient plus de
  300 signalements (et sous le zoom 17), le serveur découpe la zone en cases
  d'un quart de tuile de carte au zoom courant. Une case de plus de
  3 signalements devient une pastille ; son nombre est le nombre de
  signalements de la case, placée à leur position moyenne. En zoomant, les
  cases rétrécissent : les pastilles se séparent, puis disparaissent au
  zoom 17.
- **Clic sur une pastille** : sur la carte plein écran et la carte de la
  liste, zoom de deux niveaux dessus. Sur l'accueil (carte vitrine sans
  boutons de zoom), le clic **ouvre la carte plein écran au niveau du
  quartier** (`/carte?lat=…&lng=…&zoom=15`), où les signalements
  apparaissent un par un et où l'on peut dézoomer.

- **Zones des missions** (lot 5) : la carte dessine des cercles
  (`cercles`, pointillés pour une mission terminée, info-bulle, clic vers la
  fiche), un cercle jaune autour du centre choisi (`rayonChoix`, formulaire
  de mission) et se cadre sur une zone (`cadrer`, formulaire « Signaler »).
  Une carte encore cachée (étape pas encore affichée, largeur nulle)
  attend d'être visible pour se cadrer.

### Carte de gestion (`/gestion/carte`)

Avant, un agent connecté n'avait **aucune carte** dans l'espace de
gestion : il devait repasser par la carte publique, qui ne montre ni les
retards, ni les priorités, ni les signalements rejetés ou sensibles de son
service. La carte de gestion est dans la barre latérale, entre
« Signalements » et « Notifications ».

- **Ce qu'on voit** : par défaut les signalements **ouverts** de son
  service (l'administrateur : tous les services). « Tous les services »
  ajoute ceux des autres, en lecture seule, comme dans la file.
- **États** (puces avec leur nombre dans la zone) : Ouverts, À traiter,
  En cours, En retard, Urgences, Résolus, Rejetés, Tous. `?etat=retard`
  dans l'adresse ouvre directement sur les retards.
- **Filtres** : type de problème (agent sur son service) ou service
  (administrateur, « Tous les services »), priorité.
- **Couleur des repères** : par **statut** (par défaut pour un agent : tout
  son service a la même couleur de catégorie), par **priorité**, ou par
  **service** (par défaut pour l'administrateur). Une légende est toujours
  affichée.
- **Repères** : les retards ont un **contour rouge fixe**, les urgences
  gardent leur **onde rouge** ; résolus et rejetés sont estompés.
- **Bulle** : statut, urgence, retard, type, lieu, priorité et échéance,
  lien **« Traiter »** vers la fiche de traitement (« Voir la fiche » pour un
  autre service).
- **Liste de la zone** à gauche : urgences d'abord, puis retards, puis
  échéance la plus proche (80 lignes au plus). Survoler une ligne met le
  repère en avant ; survoler un repère surligne la ligne.
- Mêmes règles que la carte publique : chargement par zone, pastilles
  chiffrées au-delà de 300 signalements. Sous 1 100 px, la carte passe
  au-dessus et la liste dessous.
- **Lot 9** : comme la carte publique, elle s'ouvre à l'endroit donné par
  l'adresse (`?lat=…&lng=…&zoom=…`, fonction `lireVue()` partagée dans
  `partage/carte.ts`) ; c'est ce qu'utilise la mini-carte du tableau de
  bord.

## 7. Accessibilité et confort

- Lien « Aller au contenu », titres d'onglet explicites (« Carte · UrbanAlert »),
  focus visible, menus et boîtes de dialogue utilisables au clavier.
- Boutons icône avec un nom lisible par les lecteurs d'écran (y compris le
  bouton « + » de l'en-tête sur téléphone et l'œil « lecture seule »).
- Le titre animé de l'accueil est lu une seule fois (les mots animés sont
  masqués aux lecteurs d'écran).
- Liens du pied de page d'au moins 28 px de haut (cible tactile).
- `/signalements` : un titre de niveau 2 (« Résultats ») avant les fiches.
- Testé sur ordinateur (1280 et 1440 px) et téléphone (375 px) : aucune page
  ne déborde horizontalement.
- Réglage système « réduire les animations » respecté : apparitions,
  compteurs, transitions de page et inclinaisons sont coupés.

## 8. Tests

- `frontend/src/app/core/gardes.spec.ts` : 14 tests des gardes de navigation
  (Vitest). Ils échouent si le bug de la page blanche (ci-dessous) revient.
  Lot 6 : garde du premier mot de passe (redirection, pas de boucle sur sa
  propre page, visiteurs et comptes ordinaires qui passent) et garde
  `responsable`.
- `frontend/src/app/pages/signalements/verification.spec.ts` : 6 tests du
  bloc « Est-ce vraiment réparé ? » (« non » sans photo n'envoie rien,
  étoiles réservées à l'auteur, envoi de la réponse, rappel après la
  réponse ; lot 7 : simple avis annoncé, « non » en pause désactivé).
- `frontend/src/app/pages/compte/portefeuille.spec.ts` : 2 tests du
  portefeuille (sans téléphone vérifié, pas de formulaire mais le code du
  SMS simulé s'affiche ; demande sous le seuil impossible, demande
  envoyée avec le bon moyen).
- `frontend/src/app/pages/gestion/file.spec.ts` : 8 tests du lot 6 bis
  (repères des réponses types, distances de la tournée, l'agent refuse avec
  un motif, les autres voient « Proposé à … » sans bouton, l'administrateur
  confie sans « Je m'en occupe », l'agent accepte et prend, l'administrateur
  supprime la note d'un agent qui est prévenu, l'auteur corrige la sienne).
- `frontend/src/app/partage/periode.spec.ts` : 5 tests du lot 9 (périodes
  rapides dont « le mois dernier » en janvier, texte du bouton, période
  rapide d'un clic, deux clics dans le désordre donnent une période dans
  l'ordre, jours à venir fermés).
- `frontend/src/app/pages/gestion/paiements.spec.ts` : 3 tests de la page
  Paiements (alerte « même agent » sans blocage, blocage qui grise
  « Payer », refus impossible sans motif).
- `frontend/src/app/pages/missions/missions.spec.ts` : 9 tests du lot 5
  (code de mission corrigé, distance en mètres, jours restants, cercles de
  la carte, jauge plafonnée à 100 %).
- **Lot 5, vérifié le 22 décembre** dans le navigateur avec les comptes de
  démonstration, à 1 024, 1 121 et 1 180 px et sur téléphone : page
  Missions, fiche d'une mission, place prise, « Signaler pour cette
  mission » jusqu'à l'écran final et au bandeau de la fiche (citoyen) ;
  page Signaleur certifié d'un habitant ; liste, tableau de suivi,
  validation, refus avec motif depuis la fiche de traitement, publication
  puis clôture d'une mission d'essai (agent de la propreté). Les essais ont
  été effacés en régénérant la démo. La page Certifications est couverte
  par les tests (pas de compte administrateur de test).
- `frontend/src/app/partage/degats.spec.ts` : 5 tests des blocs du lot 4 bis
  (plaque absente pour le public et présente pour l'auteur, pas d'étape
  « réparation payée » pour une conduite dangereuse, réponse officielle sans
  bouton pour le public, « Masquer » pour l'administrateur).
- **Lot 4 bis, vérifié le 22 décembre** dans le navigateur avec les comptes
  de démonstration : fiche publique d'un dégât réparé aux frais du
  responsable (sans plaque), vidéo d'une conduite dangereuse, fiche de
  gestion (vidéo validée, suivi enregistré, réponse publiée, dossier PDF)
  avec l'agent de la voirie, formulaire « Signaler » d'une conduite
  dangereuse avec vidéo en visiteur (signalement d'essai supprimé ensuite),
  page Transparence, fiche sur téléphone. Le bouton « Masquer » d'une
  réponse est couvert par les tests (pas de compte administrateur de test).
- **Lot 4, vérifié le 21 décembre** dans le navigateur avec les comptes de
  démonstration : vérification d'un téléphone (mauvais code puis le bon),
  don à la cagnotte de Kipé, relevé PDF, portefeuille sur téléphone, bloc
  « Argent versé aux citoyens » de la Transparence. La page Paiements de
  l'administrateur général est couverte par les tests mais n'a pas été
  ouverte dans le navigateur (pas de compte administrateur de test).
- **Lot 3, vérifié le 20 décembre** dans le navigateur avec les comptes de
  démonstration : réponse « oui » avec 4 étoiles d'un auteur, tableau de
  bord et fiche d'un signalement contesté (agent de l'assainissement),
  faux « résolu » avec ses deux photos de fin de travaux (agent de la
  voirie), puce « Contestés » de la carte, page Transparence, « Mes
  points » d'un habitant qui a démasqué un faux « résolu ».
- Animations vérifiées dans le navigateur, sur ordinateur et téléphone, en
  visiteur, citoyen (vote, envoi d'un signalement) et administrateur, sur une
  base temporaire supprimée ensuite.
- Parcours complet vérifié dans le navigateur, sur une base temporaire :
  inscription et activation par email, connexion (et message d'erreur),
  signalement complet avec photo, commentaire, vote refusé à l'auteur,
  changement de statut, masquage de commentaire, rapport PDF, changement de
  rôle, accès refusé à un citoyen.
- **Refonte des services, vérifiée le 15 décembre** sur une copie temporaire
  de la base (supprimée ensuite) avec des comptes d'essai : tableau de bord
  de l'administrateur, création d'un agent par « Créer son compte »,
  changement de son service, tableau de bord de l'agent, résolution avec
  photo « après », file « Tous les services » et lecture seule, transfert
  vers un autre service, transparence, formulaire (service destinataire,
  signalements proches), en-tête et file de gestion sur téléphone.

## 9. Bugs trouvés pendant ces tests, et corrigés

| Bug | Cause | Correction |
|---|---|---|
| **Page blanche** quand un citoyen ouvrait `/gestion` | `inject()` appelé après un `await` dans les gardes (erreur Angular NG0203) | Tous les `inject()` avant le premier `await` (`core/gardes.ts`) + tests |
| Carte vide (« API KEY REQUIRED ») | Les fonds CARTO demandent maintenant une clé | Passage aux tuiles OpenStreetMap |
| Le point « · » collé au mot suivant (« Infrastructure ·Routes ») | Dans la police Overpass, ce caractère a une largeur nulle | Ce seul caractère est dessiné par une police système (`_jetons.scss`) |
| Texte des boîtes de dialogue aligné à droite dans les tableaux | Le `<dialog>` héritait de l'alignement de la cellule | Alignement remis à gauche dans le composant `Dialogue` |
| Page de 540 px de large sur un téléphone de 375 px (statistiques, tableau de bord) | Une colonne de grille `1fr` s'élargit pour un graphique | `minmax(0, 1fr)` partout |
| Tableaux de gestion illisibles sur téléphone, bouton « Traiter » hors écran | Tableau trop large | Sous 560 px, chaque ligne devient une carte (titre, puis statut et actions) |
| Panneaux de la fiche moins larges que la photo sur téléphone | `align-items: start` hérité de la grille ordinateur | `stretch` en une colonne |
| Ombre grise sur le bord gauche de l'espace de gestion (téléphone) | Le tiroir fermé gardait son ombre et restait atteignable au clavier | Ombre et visibilité seulement à l'ouverture |
| Barre de défilement parasite à côté des onglets de statut | Le soulignement de l'onglet actif dépassait | Trait du bas dessiné à l'intérieur |
| « Du … » et « au … » des dates séparés sur deux lignes | Retour à la ligne entre les deux champs | Les deux champs forment un seul bloc |
| Liste des rôles : « Citoyen (par défaut) » et « Citoyen », dans l'ordre alphabétique | Option vide en plus des vrais rôles | Trois rôles dans l'ordre hiérarchique, Citoyen présélectionné |
| « Traiter les 1 en attente », « 1 signalements au total », « 0 résolus », « – j » | Pluriels et unité non gérés | Accords corrects, pas d'unité quand il n'y a pas de délai |
| Nom de catégorie qui poussait le badge de statut hors de la fiche | Le badge pouvait rétrécir | Le nom de catégorie se raccourcit en premier |
| « 33.3 % » (point anglais) sur l'accueil et dans la gestion | Nombre affiché tel quel | Format français partout : « 33,3 % » |
| « 1 problèmes signalés à Conakry » | Pluriel non géré | « 1 problème signalé » / « 6 problèmes signalés » |
| Titre dédoublé pendant le passage fiche → détail | Ancien et nouveau titre visibles en même temps | L'ancien s'efface vite, le nouveau apparaît en fin de trajet |
| Confettis coupés en haut de l'écran de réussite | Section en `overflow: clip` | Confettis moins hauts, seul le débordement horizontal est coupé |
| « transmis au service Service de la voirie » | Les noms de service commencent déjà par « Service » | Pipe `service` : « transmis au service de la voirie » |
| Onglets de la file à « Tous 2 » alors que la liste « Tous les services » en montrait 7 | Compteurs calculés sur le seul service | Compteurs du périmètre affiché (serveur) + test |
| Dernière colonne de la file coupée à 1280 px | Libellé « Consulter » et titre trop large | Œil seul (avec nom accessible), colonne titre à 14 rem minimum |
| Bouton menu ☰ coupé sur téléphone | Logo, +, cloche, avatar et menu ne tenaient pas en 375 px | Avatar masqué sous 520 px (le menu ☰ reprend ses liens) |
| « Urgencedanger pour les personnes » | Angular supprime l'espace entre deux balises | Aide sur sa propre ligne |
| Formulaire de création rouvert à chaque rechargement | `?nouveau=` restait dans l'adresse | Paramètre retiré après ouverture |
| « 0 j » de délai moyen | Résolu le jour même | « moins d'1 j » |
| Un agent de service pouvait signaler un problème | Aucune règle | Boutons masqués, garde `pasAgent`, refus du serveur (403) + tests |
| Notifications marquées lues sans être vues | « Tout marquer comme lu » et bouton par ligne | Lue seulement à l'ouverture (`/api/notifications/<id>/ouverte/`) + test |
| « Par type de problème » : toutes les parts de la même couleur | Les types d'un service héritaient de la couleur de sa catégorie | 7 couleurs distinctes, le reste en « autres types » |
| « Trier : Pertinence » seul sur sa ligne, mal aligné | Le tri était le dernier élément de la barre de filtres | Composant `ua-tri` sur la ligne du nombre de résultats |
| Filtres mal placés sur toutes les pages : menus de largeurs inégales, « Trier » et « Effacer » seuls sur une ligne à droite | Tous les éléments dans une même ligne qui passait à la ligne au hasard, le tri poussé à droite | Barre en trois rangées (recherche, menus en grille, options), tri sur la ligne des résultats |
| Boutons + et − de la carte plein écran par-dessus le panneau des filtres | Les deux en haut à gauche | Boutons déplacés en haut à droite (`coinZoom`) |
| Filtres de la page des comptes collés au bord du panneau | Les marges de la barre n'existaient que dans la page des signalements | Marges et séparation propres à la page des comptes |
| Notification de retrait menant à une page introuvable | Lien `/compte/mes-signalements` au lieu de `/mes-signalements` | Lien corrigé + redirection de l'ancienne adresse + test |
| Accueil : un clic sur une pastille zoomait encore et encore, sans moyen de dézoomer | La carte de l'accueil ne redemandait jamais les signalements : la pastille ne se séparait pas, et cette carte n'a pas de boutons de zoom | Le clic ouvre la carte plein écran sur le quartier (zoom 15) |
| Carte de la liste : les pastilles ne se séparaient jamais en zoomant | Elle ne chargeait qu'une vue d'ensemble, une seule fois | Elle recharge la zone affichée à chaque zoom ou déplacement |
| « Mes signalements » sur deux lignes dans le menu à 1024 px | Un lien de plus (« Classement ») dans le menu | Liens resserrés entre 900 et 1180 px, jamais coupés |
| Le lien `/profil#points` arrêtait la section sous l'en-tête collant | Le défilement vers une ancre d'Angular ignore `scroll-padding-top` | Décalage de la hauteur de l'en-tête réglé pour tout le site (`app.config.ts`) |
| Poids d'une petite vidéo affiché « 0.0 Mo » dans le formulaire | Arrondi au dixième de mégaoctet | En Ko sous 1 Mo, virgule à la française au-delà (`partage/depot-video.ts`) |
| En-tête du site qui débordait à 1 024 px une fois connecté (lot 5) | Un lien de plus (« Missions ») dans le menu | « Mes signalements » passe dans le menu du compte sous 1 120 px (`lien-secondaire`) |
| « Signaler pour cette mission » : la carte restait sur tout Conakry, le cercle à peine visible (lot 5) | La carte était cadrée pendant que l'étape « Le lieu » était encore cachée (largeur nulle) | Nouvelle entrée `cadrer` de la carte, appliquée dès que la carte devient visible |
| Formulaire de mission : la carte ne zoomait pas sur la zone au premier clic (lot 5) | Le cercle était créé par l'effet de position, qui ne recadre pas | Zoom sur le cercle dès qu'il est créé |
| Tableau d'une mission : tuile « À valider » surlignée avec 0 envoi, « Les 0 participants sont prévenus » (lot 5) | Surlignage fixe, phrase non accordée | Surlignage seulement s'il y a des envois ; phrase accordée (aucun, un ou plusieurs participants), aussi dans le message du serveur |

## 10. Limites connues

- Avec un seul signalement, la carte de l'accueil zoome jusqu'au niveau de la
  rue (zoom plafonné à 15). C'est voulu : le repère reste lisible.
- Le serveur de tuiles d'OpenStreetMap est fait pour un usage modéré. Si le
  site reçoit beaucoup de visites, prévoir un fournisseur de tuiles (avec
  clé) ou son propre serveur.
- La parallaxe de l'accueil et la barre de progression de lecture utilisent
  les animations liées au défilement (`animation-timeline`) : visibles dans
  Chrome, Edge et Safari récents ; ailleurs elles sont simplement absentes,
  sans rien casser.
- Dans un onglet en arrière-plan, le navigateur met les animations en pause :
  les compteurs finissent leur course quand on revient sur l'onglet.

## 11. Lot 7 : citoyens (récapitulatif)

Détail dans [citoyens-et-revue.md](citoyens-et-revue.md).

- **Recherche rapide** (`partage/recherche-rapide.ts`) : loupe dans
  l'en-tête, touche « / » ou Ctrl+K ; fenêtre `<dialog>` native, attente
  de 220 ms entre deux frappes, flèches haut / bas, Entrée ouvre le
  signalement d'un numéro ou la liste filtrée. Pour lui faire de la place,
  l'en-tête passe au **menu ☰ dès 1 020 pixels** (avant : 900) : entre 900
  et 1 020, « Se connecter » sortait de l'écran.
- **Fiche d'un signalement** : bouton **Suivre / Ne plus suivre** (ou « Vous
  suivez ce signalement d'office »), partage **WhatsApp**, **Facebook**,
  **Copier le lien** et menu de partage du téléphone ; noms cliquables vers
  le profil public ; badge du service sur les commentaires des équipes ;
  « Non, c'est toujours là » avec la position, le motif et la règle
  annoncée (simple avis, pause).
- **Liste des signalements** : bouton **Près de moi** (100 m, 500 m, 1 km,
  cercle sur la carte, distance sur chaque fiche), filtre **quartier**
  (après la commune), statut « **En attente ou en cours** ». L'adresse
  `/signalements?pres=1&statut=ouverts` lance « Près de moi » à
  l'ouverture (lien « Déjà signalé ? » du formulaire).
- **Formulaire « Signaler »** : position demandée à l'ouverture sur
  téléphone, ou si elle est déjà autorisée ; un repère déjà placé n'est
  jamais déplacé.
- **Mon profil** sur deux colonnes, avec les rubriques **Signalements
  suivis** (`pages/compte/suivis.ts`) et **Alertes de quartier**
  (`pages/compte/alertes-quartier.ts`), et la case « Profil public » dans
  Informations ; « Ce que deviennent vos points » dans Mes points.
- **Gestion** : « Confier à… » classe les agents du moins chargé au plus
  chargé (`libelleAgent` dans `pages/gestion/barre-selection.ts`).
- **Accueil** : encadré jaune collé à gauche, ville entière à sa droite.

## 12. Lot 8 : administration (récapitulatif)

Détail dans [administration.md](administration.md).

- **Menu de gestion** : « Travaux annoncés » (après Missions) et
  « Journal » (après Rapports PDF) pour les administrateurs ; « Services »
  et « Réglages des points » (avant Comptes) pour l'administrateur général.
  Site public : « Travaux annoncés » (`/travaux`, `pages/travaux/travaux.ts`)
  dans le menu mobile et le pied de page (pas dans l'en-tête, déjà plein).
- **Carte de chaleur** (`partage/chaleur.ts`) : couche Leaflet faite
  maison, sans bibliothèque de plus. Chaque signalement dépose une tache
  floue sur un canevas, l'intensité est ramenée au point le plus chaud de
  la vue puis recolorée avec une rampe d'une seule famille chaude (jaune
  pâle → brun), lisible sur le plan comme sur le satellite. Entrée
  `[chaleur]` du composant carte. Taille CSS fixée sur le canevas : la
  règle générale `max-width: 100%` l'écrasait à 0 pixel dans le calque.
- **Carte publique** : « Repères / Carte de chaleur » avec sa légende,
  case « Travaux annoncés » (zones en cercle). **Carte de gestion** :
  « Affichage : Repères / Chaleur » ; en chaleur, la légende des statuts et
  le choix « Couleur » laissent place à la légende de chaleur.
- **Composant carte** : une carte sans repère (travaux) se recadre sur ses
  cercles quand ils arrivent.
- **Fenêtre de dialogue** : entrée `large` (820 pixels au lieu de 560)
  pour les formulaires sur deux colonnes.
- **Formulaire « Signaler »** : encadré bleu « Des travaux sont annoncés
  ici » sous la carte quand le repère tombe dans une zone de travaux du
  type choisi ; les types qui ne sont plus proposés n'apparaissent plus.
- **Transparence** : « Palmarès des quartiers » (trois listes de cinq,
  premier en jaune), selon la période choisie en haut de la page.

## 13. Lot 9 : design (récapitulatif)

Détail dans [design.md](design.md).

- **`partage/periode.ts`** (`ua-periode`) : bouton qui dit la période en
  clair, périodes rapides, calendrier aux couleurs du site (bornes en bleu
  encre, jours compris en jaune pâle, aujourd'hui cerclé, jours à venir
  fermés), clavier complet ; panneau au premier plan (API `popover`) placé
  sous le bouton ou au-dessus, au centre sur téléphone. Utilisé dans la
  barre de filtres de la file, le journal et les statistiques.
- **Barre de filtres** : « Type de problème / Tous les types » pour un
  membre d'un service dans « Mon service » (`sous_categorie`).
- **File** : bouton Confort / Compact (`localStorage`, clé
  `ua-file-densite`) ; en compact, `tempsRelatif(…, court)` et la jauge de
  priorité sans texte (`compact`).
- **Tableau de bord** : mini-carte des dossiers ouverts ; le composant
  carte gagne l'entrée `bulles` (sans bulle, un clic émet `pointChoisi`).
- **Données de démonstration** : les photos sont des scènes dessinées par
  type de problème (voir [donnees-de-demonstration.md](donnees-de-demonstration.md)).

## 14. Lot 10 : design national (récapitulatif)

Détail dans [design-national.md](design-national.md).

- **`styles/_jetons.scss`** : couleurs du drapeau, `--nuit`, `--texte-nuit`,
  rayons plus grands, courbes d'animation de la maquette.
- **`styles/_nuit.scss`** (nouveau) : le bandeau `entete-page bandeau-nuit`
  en tête des pages publiques (motif de points, lueur jaune, titres blancs,
  puces et boutons clairs), le `mini-drapeau`.
- **`partage/carte-guinee.ts`** (nouveau, `ua-carte-guinee`) : la carte de
  la Guinée en points sur un `canvas`, reprise de la maquette (vague depuis
  Conakry, balayage toutes les 7 s, villes, `ping(couleur, lat, lng)`),
  arrêtée hors de l'écran ; contour dans `partage/guinee.ts` (Natural Earth,
  domaine public). Utilisée sur l'accueil et les pages de compte.
- **`pages/accueil/`** : réécrite d'après la maquette ; `versFlux()` choisit
  l'état affiché de chaque signalement qui défile (testé).
- **`coque/coque-publique.*`** : en-tête flottant (signaux `clair` et
  `defile`, repère le `.bandeau-nuit` de la page), lien « Accueil », pied de
  page nuit, bande du drapeau au fond (`drapeau-fin`).
- **`coque/coque-gestion.*`** : barre latérale nuit, bande du drapeau en bas.
- **`partage/animations.ts`** : `uaPastille="repos"`, la pastille revient se
  poser sur le lien actif (en-tête public et barre de gestion).
- **`partage/logo.ts`** : losange jaune de la maquette, qui tourne au survol.
- **`pages/gestion/tournee.ts`** : sans dossier coché, la feuille de tournée
  affiche « Aucun dossier choisi » au lieu d'une page blanche.


## 15. Lot 11 : les 8 régions (récapitulatif)

Détail dans [regions.md](regions.md).

- **`partage/carte-guinee.ts`** : les 8 chefs-lieux pulsent ; entrée
  `regions` (chiffres de l'accueil) qui pose un lien vers
  `/carte?region=…` sur chaque ville.
- **`partage/guinee.ts`** : `enGuinee()`, le même contrôle que le serveur
  (contour, 5 km de marge, îles de Loos).
- **`partage/filtres.ts`** : menu unique « Région ou commune »
  (`valeurLieu`, `lireLieu` : `r7` pour une région, `c12` pour une commune) ;
  paramètre `region` dans l'adresse.
- **`partage/carte.ts`** : `cadrer` accepte un rectangle (`limites`), marges
  du panneau respectées, un clic de loin s'approche avant de poser le repère.
- **`core/referentiel.ts`** : `regions`, `communesParRegion`,
  `communeLaPlusProche`, `zoneRegion`, `zoneCommune`.
- **Pages** : `signaler` (commune et quartier avant la carte, commune
  proposée d'après le repère), `carte` (« Aller à »), `transparence`,
  `classement`, `tableau-de-bord`, `statistiques`, `equipe`.
- **Tests** : `partage/regions.spec.ts`, 7 tests.
