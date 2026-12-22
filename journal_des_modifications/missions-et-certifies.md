# Missions et signaleurs certifiés (lot 5)

Branche `missions-et-certifies`, fusionnée dans `main` le 22 décembre 2026
(pull request #13).
Règles décidées par Ibrahima le 22 décembre 2026 (feuille de route, lot 5,
questions Q16 et Q17, puis trois choix faits au début du lot) :

- **qui participe** : le service choisit, pour chaque mission, entre « les
  citoyens fiables » et « les signaleurs certifiés seulement » ;
- **qui peut être certifié** : à partir du niveau **Gardien du quartier**
  (80 problèmes résolus), et non plus Pilier de la ville ;
- **quand le bonus est gagné** : quand l'agent **valide** le signalement
  pour la mission, et il est **disponible tout de suite**.

La zone d'une mission est **un cercle** (un centre et un rayon) : c'est
simple à dessiner pour l'agent et simple à comprendre pour l'habitant.

## Une mission, c'est quoi

Un service a besoin des habitants sur une zone précise, pour un temps donné :
recenser les nids-de-poule de Ratoma, repérer les dépôts sauvages de Matam
avant les fêtes, les lampadaires éteints de Kaloum… Il publie une mission ;
les habitants prennent une place, signalent dans le cercle les problèmes
demandés, et chaque signalement **validé par l'agent** rapporte le bonus de
la mission à son auteur.

## Les règles des missions

| Élément | Règle |
|---|---|
| Qui publie | Un agent, pour **son service** ; l'administrateur général, pour **n'importe quel service** (il le choisit dans le formulaire) |
| Contenu | Titre (5 à 120 caractères), description (20 à 1 500), types de problèmes recherchés (aucun coché : tous ceux du service), **zone** (centre dans Conakry, rayon de 100 m à 5 km), **bonus** par signalement validé (1 à 50 points), **places** (1 à 500), **objectif** (1 à 1 000 signalements validés), **date limite** (6 mois au plus) |
| Qui participe | **Citoyens fiables** : fiabilité d'au moins **80 %**, ou pas encore mesurée. Ou **signaleurs certifiés seulement** (zone sensible, recensement exigeant). Les comptes des services ne participent pas |
| Code de mission | 5 caractères, **sans 0, O, 1, I ni L** pour se dicter sans erreur (ex. `SHZA6`). Il se tape en minuscules, avec un espace ou un tiret : il est corrigé tout seul |
| Prendre une place | Sur la fiche de la mission. On peut la libérer tant qu'on n'a rien envoyé ; après un premier envoi, la place est gardée |
| Envoyer un signalement pour la mission | Trois chemins (Q16) : le bouton **« Signaler pour cette mission »**, la **proposition** dans « Signaler » quand le repère tombe dans la zone d'une mission où l'on a une place, et le champ **« J'ai un code de mission »** |
| Conditions d'un envoi | Avoir une place, mission **ouverte**, **type accepté**, **repère placé dans le cercle**. Sinon, un message clair dit quoi corriger |
| Validation | L'agent du service (ou l'administrateur) **valide** ou **refuse** chaque envoi, depuis le tableau de la mission ou depuis la fiche de traitement du signalement. Un refus demande un **motif** (5 caractères au moins), envoyé à l'auteur. Le signalement reste traité normalement par le service |
| Bonus | Gagné à la validation, **disponible tout de suite** (pas d'attente comme les points de résolution), avec la notification « +N points » |
| Budget borné | Au-delà de l'objectif, plus aucune validation : le service sait d'avance le maximum de points (et de GNF simulés) qu'il versera |
| Fin d'une mission | Objectif atteint (« complète »), date limite passée (« terminée »), ou **clôture** par le service avec un **bilan** facultatif. Les participants sont prévenus. Les envois en attente restent à valider |
| Ce que voit le public | La liste des missions, leur zone sur la carte, l'avancement, le bonus, les places, et les signalements **validés** (repères sur la carte de la mission). Jamais qui participe |
| Ce que voit le service | Le tableau de suivi : indicateurs, envois à valider / validés / refusés, carte coloriée par état, participants, paiement. Un envoi **anonyme** ne dit pas qui l'a fait, sauf à l'administrateur général |
| Journal | Chaque validation ou refus est noté dans le journal du signalement (nouvelle action « mission ») |

## Signaleur certifié

| Élément | Règle |
|---|---|
| Conditions | Compte de citoyen, niveau **Gardien du quartier** (80 problèmes résolus), **fiabilité d'au moins 95 %**, **charte acceptée** (6 engagements) |
| Demande | Page **« Signaleur certifié »** (menu du compte) : les conditions remplies ou manquantes, la charte, un message facultatif (500 caractères). L'administrateur général est prévenu |
| Décision | **L'administrateur général** certifie ou refuse (motif obligatoire), page **Gestion › Certifications**. Il peut aussi **retirer** une certification (motif obligatoire) |
| Après un refus ou un retrait | Nouvelle demande possible **30 jours** plus tard |
| Suspension | Si la fiabilité repasse **sous 95 %**, la certification est **suspendue** (plus d'avantages) jusqu'à ce qu'elle remonte, sans nouvelle demande |
| Avantages | Accès aux **missions réservées** ; **points × 1,5** sur chaque problème résolu (Q17), **sans cumul** avec le bonus « quartier peu couvert » (× 1,5 une seule fois) ; **attestation d'engagement citoyen** en PDF, numérotée `UA-CERT-2026-0001`, à joindre à un CV ou à un dossier ; pastille **« Certifié »** à côté du niveau, partout sur le site |
| × 1,5 au bon moment | C'est l'état **à l'envoi** du signalement qui compte : un signalement envoyé avant la certification n'est pas multiplié, un signalement envoyé pendant l'est même si la certification est suspendue plus tard |

La charte :

1. Je signale seulement ce que j'ai vu moi-même, sur place.
2. Mes photos et mes vidéos sont prises sur le lieu du problème, sans montrer
   le visage des passants.
3. Je ne publie jamais de plaque, de nom ni d'accusation : ces informations
   ne vont qu'au service.
4. Je ne me mets pas en danger pour signaler : circulation, inondation,
   câble tombé.
5. Je reste respectueux envers les agents et les habitants, dans mes
   signalements comme dans mes commentaires.
6. J'accepte que le service vérifie mes signalements de mission, et que ma
   certification soit retirée en cas d'abus.

## Écrans

| Où | Quoi |
|---|---|
| **Missions** (menu principal, pied de page, menu mobile) | Les trois étapes pour participer, onglets « En cours » / « Terminées », cartes des missions (service, avancement, bonus, places, jours restants, code), carte des zones en cercles (pointillés pour les missions terminées) |
| Fiche d'une mission `/missions/CODE` | Description, types recherchés, zone et signalements validés sur la carte, avancement, conditions pour participer (cochées ou non), « Prendre une place », « Signaler pour cette mission », « Libérer ma place », mes envois et leur état, bilan de clôture |
| **Signaler** | Cercles bleus des missions où l'on a une place ; mission choisie (avec « Retirer ») et alerte si le repère sort du cercle ; proposition automatique ; champ « J'ai un code de mission » ; ligne « Pour la mission … » dans la vérification et sur l'écran final (« +N points dès que le service valide ») |
| Fiche d'un signalement | Bandeau « Envoyé pour la mission … » : en attente, validé (+N points) ou refusé (motif), avec le lien vers la mission |
| **Signaleur certifié** (menu du compte) | Statut (demande envoyée, certifié, suspendu, refusé, retiré), avantages, conditions, charte, formulaire de demande, téléchargement de l'attestation |
| Mes points | Lignes du barème : bonus de mission (de 1 à 50 points) et « Signaleur certifié × 1,5 » |
| Gestion › **Missions** | Missions du service (l'administrateur voit tout), « Publier une mission », carte des zones |
| Gestion › Publier une mission | Formulaire : titre, description, types, **zone sur la carte** (clic pour le centre, curseur pour le rayon, la carte zoome sur le cercle), bonus, places, objectif, date limite, qui peut participer, budget maximal en points et en GNF simulés |
| Gestion › Suivi d'une mission | Indicateurs (validés, à valider, participants, bonus versés), onglets des envois, « Valider (+N) » / « Refuser » avec motif, carte coloriée (jaune à valider, vert validé, latérite refusé), participants, « Clôturer » avec bilan |
| Gestion › fiche de traitement | Bandeau de mission avec « Valider (+N) » et « Refuser » |
| Gestion › **Certifications** (administrateur général) | Onglets demandes / certifiés / refusés et retirés, niveau, fiabilité, motivation, certifier, refuser ou retirer avec motif |

## API

| Route | Rôle |
|---|---|
| `GET /api/missions/?etat=ouvertes\|terminees` | Liste publique, compteurs, règles, statut de certification de la personne connectée |
| `GET /api/missions/miennes/` | Missions où le citoyen a une place (pour « Signaler ») |
| `GET /api/missions/<code>/` | Fiche d'une mission (conditions, mes envois, signalements validés) |
| `POST /api/missions/<code>/participation/` | `{participer: true\|false}` : prendre ou libérer sa place |
| `GET`/`POST /api/certification/` | Statut et conditions ; demande `{charte, motivation}` |
| `GET /api/certification/attestation/` | Attestation PDF (signaleur certifié seulement) |
| `GET`/`POST /api/gestion/missions/` | Missions du service ; publication |
| `GET /api/gestion/missions/<id>/` | Tableau de suivi |
| `POST /api/gestion/missions/<id>/cloture/` | Clôture `{bilan}` |
| `POST /api/gestion/contributions/<id>/` | `{decision: valider\|refuser, motif}` |
| `GET /api/gestion/certifications/?etat=demandee\|certifie\|autres` | Demandes et certifiés (administrateur général) |
| `POST /api/gestion/certifications/<id>/` | `{decision: certifier\|refuser\|retirer, motif}` |

L'envoi d'un signalement (`POST /api/signalements/`) accepte un champ
`mission` (le code). Une mission inconnue répond 404 dans la gestion, et
un agent d'un autre service reçoit 403.

## Base de données (5 migrations)

| Migration | Contenu |
|---|---|
| `missions 0001_initial` | Nouvelle application `missions` : **Mission** (service, types, centre, rayon, bonus, places, objectif, date limite, réservée aux certifiés, code, clôture, bilan), **Participation** (une place par citoyen et par mission), **ContributionMission** (un signalement pour une mission, état, bonus, décision, motif), **Certification** (une par citoyen : état, charte, motivation, décision, numéro d'attestation) |
| `signalements 0013_signaleur_certifie` | `auteur_certifie` sur le signalement : l'état de l'auteur **à l'envoi** (pour le × 1,5) |
| `points 0006_bonus_de_mission` | Nouveau mouvement de points « bonus de mission » |
| `notifications 0006_mission_et_certification` | Deux nouveaux types de notifications : mission et certification |
| `moderation 0008_action_mission` | Nouvelle action du journal : « mission » |

## Données de démonstration

`generer_demo` crée maintenant **6 missions** (d'août 2026 à janvier 2027),
avec des signalements placés dans leurs zones :

| Mission | Service | Période | État |
|---|---|---|---|
| Recenser les nids-de-poule de Ratoma | Voirie | 1er août – 15 septembre | Clôturée avec bilan |
| Caniveaux bouchés et eau stagnante à Matoto | Assainissement | 10 août – 30 septembre | Clôturée avec bilan (objectif atteint) |
| Lampadaires éteints à Kaloum | Électricité | 1er octobre – 30 novembre | Clôturée avec bilan |
| Dépôts sauvages d'ordures à Matam | Propreté | 15 novembre – 15 janvier | Ouverte |
| Trottoirs abîmés par les camions à Dixinn | Voirie | 1er décembre – 20 janvier | Ouverte |
| Fils électriques dangereux à Ratoma | Électricité | 5 décembre – 31 janvier | Ouverte, **réservée aux certifiés** (vide) |

Dernière génération (22 décembre 2026, avec le lot 6) : 37 places prises,
69 signalements de mission (53 validés, 13 refusés, 3 à valider), 53 bonus
versés. Les
**codes changent** à chaque génération : les lire sur la page Missions.
Aucun citoyen de la démonstration ne remplit les conditions de la
certification (niveau Gardien du quartier et fiabilité de 95 %), d'où la
mission réservée vide.

`--supprimer` (et donc `--reinitialiser`) retire maintenant aussi les
signalements qu'un compte de démonstration a envoyés **à la main** en
testant le site : avant, ils restaient en base sans auteur. Trouvé en
testant ce lot (le signalement d'essai n° 619 avait survécu).

## Tests

| Fichier | Ce qui est vérifié |
|---|---|
| `api/tests/test_missions.py` (13 tests) | Publication et ses erreurs ; conditions pour participer (places, fiabilité 80 %, agent refusé, place gardée après un envoi) ; mission réservée aux certifiés ; envoi pour une mission (place, code corrigé, hors zone, mauvais type, sans repère, code inconnu, visiteur) ; validation (bonus disponible, notification, journal), refus avec motif, signalement rejeté ; objectif atteint, clôture et son message ; date limite passée ; ce que voient le public, l'auteur et le service ; tableau et anonymat ; demande de certification, décision, attestation PDF et son numéro, suspension sous 95 %, retrait ; × 1,5 sans cumul |
| `api/tests/test_demo.py` | Missions de la démonstration cohérentes : envois dans la zone, du bon type, pendant la mission, par un participant ; bonus seulement pour les validés, daté de la validation et disponible tout de suite ; places et objectif respectés ; mission réservée vide ; suppression complète, y compris un signalement envoyé à la main par un compte de démonstration |
| `frontend/…/missions/missions.spec.ts` (9 tests) | Code de mission corrigé, distance en mètres, jours restants, cercles de la carte, jauge plafonnée à 100 % |

Résultat : **189 tests Django** et **31 tests Angular**, tous OK.

## Vérifié dans le navigateur

Avec les comptes de démonstration, à 1 024 px, 1 121 px, 1 180 px et sur
mobile (375 px), sans erreur dans la console :

1. Page Missions : étapes, onglets, cartes, cercles sur la carte.
2. Fiche de mission : l'adresse en minuscules avec tiret est corrigée vers
   le bon code ; « Prendre une place », « Signaler pour cette mission ».
3. Signaler pour la mission : service présélectionné, **carte recadrée sur
   le cercle** (corrigé pendant le test : elle restait sur tout Conakry),
   « +5 points si le service valide », ligne de la mission dans la
   vérification et sur l'écran final, bandeau sur la fiche.
4. Page Signaleur certifié pour un citoyen « Habitant » : conditions
   manquantes en rouge.
5. Agent de la propreté : liste, tableau de suivi, validation (+5, compteurs
   mis à jour), refus avec motif depuis la fiche de traitement.
6. Publier une mission : **la carte zoome sur le cercle** au premier clic
   (corrigé pendant le test), budget affiché, redirection vers le tableau,
   clôture avec bilan.
7. Corrigés aussi : la tuile « À valider » n'est plus surlignée quand il n'y a
   rien à valider, et « Les 0 participants sont prévenus » devient une phrase
   accordée (aucun, un ou plusieurs participants).
8. En-tête du site : avec le lien « Missions », **« Mes signalements » passe
   dans le menu du compte sous 1 120 px** pour ne plus déborder à 1 024 px.

Les pages de l'administrateur général (Certifications) sont couvertes par les
tests seulement : pas de compte administrateur de test.

## Après le `git pull`

```bash
mkdir -p sauvegardes && pg_dump -Fc -U postgres -f sauvegardes/alert-$(date +%F).dump alert
cd UrbanAlert && python manage.py migrate && cd ..
cd frontend && npm run build && cd ..
```

Pour avoir les missions de démonstration (poste de développement seulement) :
`cd UrbanAlert && python manage.py generer_demo --reinitialiser`.

## Fichiers

- Nouveaux : `UrbanAlert/missions/` (modèles, services, attestation PDF,
  administration Django, migration), `api/vues_missions.py`,
  `api/tests/test_missions.py`, les 4 autres migrations,
  `frontend/src/app/pages/missions/` (liste, fiche, certification, styles,
  tests), `pages/gestion/missions.ts`, `mission.ts`, `certifications.ts`.
- Modifiés côté Django : réglages (application `missions`), `api/urls.py`,
  `api/serialiseurs.py` (pastille certifié, mission du signalement),
  `api/vues_publiques.py`, `signalements/forms.py` et `services.py` (champ
  mission), `signalements/models.py`, `points/models.py` et `services.py`
  (bonus, × 1,5), `notifications/models.py`, `moderation/models.py`,
  `generer_demo.py` et `_textes_demo.py`, `api/tests/test_demo.py`.
- Modifiés côté Angular : routes, menus (site et gestion), `core/api.ts`,
  `core/modeles.ts`, carte (cercles, rayon, recadrage), icônes, cloche et
  notifications, pastille de niveau, Signaler, fiche d'un signalement, fiche
  de traitement, Mes points, tableau de bord (journal).
