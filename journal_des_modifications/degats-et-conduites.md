# Dégâts causés par un tiers et conduites dangereuses (lot 4 bis)

Branche `degats-et-conduites`, fusionnée dans `main` le 22 décembre 2026
(pull request #12). Règles décidées
par Ibrahima le 22 décembre 2026 (feuille de route, lot 4 bis, questions Q20
à Q28), après l'affaire du camion qui a abîmé un trottoir à Conakry : la
vidéo avait circulé sur Facebook et les autorités avaient remercié les
citoyens.

**Le site n'inflige aucune amende.** Il garde la trace de ce que le service
a fait contre le responsable (principe « casseur-payeur ») et le montre au
public, sans jamais publier de plaque ni de nom.

## Les règles

| Élément | Règle |
|---|---|
| « Je sais ce qui a causé ce dégât » (Q20) | Case proposée pour **tous les services** (trottoir abîmé, poteau renversé, camion qui dérape sur des boutiques…). Champs : **type de véhicule** (obligatoire), **plaque**, **date et heure des faits**, **récit** (500 caractères) |
| Plaque, date, récit | Visibles de **l'auteur et du service** seulement, jamais du public ni des autres services. Le public voit le type de véhicule et la suite donnée |
| Conduite dangereuse (Q21) | Nouvelle sous-catégorie du **Service de la sécurité publique** : « Conduite dangereuse (trottoir, contresens, vitesse…) », délai 15 jours. Véhicule **obligatoire**, et **une vidéo ou une photo** obligatoire |
| Vidéo (Q22) | Une par signalement : **30 secondes conseillées, 60 au plus, 45 Mo au plus**, MP4, MOV (iPhone) ou 3GP. Contrôlée comme les photos (voir plus bas). **Privée** (service, administration, auteur) jusqu'à ce qu'**un agent du service la valide** ; jamais publiée pour un signalement sensible |
| Suivi « casseur-payeur » (Q23) | Le service note : **responsable identifié**, **véhicule immobilisé**, **procès-verbal** (référence), **montant du préjudice** (GNF), **réparation payée par le responsable**, note interne. Chaque enregistrement est journalisé |
| Signalement décisif (Q25) | Quand le service confirme que le responsable est identifié : **+10 points** pour l'auteur, une seule fois, **disponibles tout de suite**, et un **message de remerciement** du service. L'identification ne peut plus être retirée |
| Réponse du service (Q24) | Réponse **officielle**, visible de tous sur la fiche, au nom du service (pas de l'agent). L'auteur et les habitants qui suivent le signalement sont prévenus. Publiée directement par l'agent et journalisée ; **l'administrateur général peut la masquer**, motif obligatoire |
| Dossier PDF (Q26) | Le service télécharge le **dossier du signalement** à transmettre (AGEROUTE, police) : problème, position, auteur, cause, suivi, photos, réponses, historique |
| Page Transparence (Q23) | « **N dégâts réparés aux frais du responsable** », dégâts dont la cause est connue, responsables identifiés, véhicules immobilisés, conduites dangereuses, véhicules en cause. Des totaux seulement |

Faits depuis : le **partage WhatsApp et Facebook** (lot 7, Q27) et
l'export **Open311** (lot 8, voir [administration.md](administration.md)).

## Conduite dangereuse : rien à réparer

Une conduite dangereuse n'a pas de travaux à photographier :

- pour la passer « résolue », l'agent écrit **une note obligatoire** (conducteur
  identifié, verbalisé, averti…) au lieu de joindre une photo « après » ;
- il n'y a **pas de « Est-ce vraiment réparé ? »** : le traitement est
  confirmé tout de suite et les points de l'auteur deviennent disponibles ;
- l'auteur et ses soutiens reçoivent « a été traité par le Service de la
  sécurité publique ».

## La vidéo

1. **Dans le navigateur** : la durée et le poids sont vérifiés avant l'envoi
   (pas de données mobiles gaspillées) et la vidéo s'affiche en aperçu.
2. **Sur le serveur** (`UrbanAlert/videos.py`, en Python pur, sans ffmpeg) :
   - le fichier doit être une vraie vidéo MP4, MOV ou 3GP ;
   - la durée est lue dans le fichier lui-même, et non dans ce que le
     navigateur affirme ;
   - **la position GPS et les autres informations enregistrées par le
     téléphone sont effacées** : le titre, la date et le modèle de l'appareil
     disparaissent aussi ;
   - le fichier est renommé au hasard.
3. **Stockage** : les vidéos sont rangées dans le dossier privé `prive/videos/`,
   hors de `/media/`. Elles ne sont servies que par
   `/api/signalements/<id>/video/`, qui vérifie les droits à chaque requête.
   La vue sert la vidéo par morceaux (en-tête Range, réponse 206) : le
   lecteur démarre vite et l'on peut avancer dans la vidéo, ce que Safari
   exige.
4. **Validation** : l'agent la regarde sur la fiche de gestion, vérifie qu'on
   n'y reconnaît personne d'autre que le véhicule, puis clique « Valider et
   publier ». Il peut la retirer du public ensuite. Chaque décision est
   journalisée.

L'aperçu dans le formulaire demandait d'ajouter `media-src 'self' blob:` à
la politique de sécurité du contenu (CSP).

## Écrans

| Écran | Nouveautés |
|---|---|
| Signaler (étape « Les détails ») | Dépôt de la vidéo avec aperçu ; case « Je sais ce qui a causé ce dégât » (ouverte d'office pour une conduite dangereuse) : type de véhicule, plaque, date et heure, récit ; rappel de prudence et de confidentialité ; récapitulatif avant l'envoi |
| Fiche publique | Vidéo (si publiée, ou pour l'auteur avec la mention « Visible de vous et du service seulement ») ; « Réponse du service » ; « Ce qui a causé ce dégât » ou « Le véhicule en cause » avec les étapes (responsable identifié, véhicule immobilisé, réparation payée) ; plaque et récit pour l'auteur seulement |
| Fiche de gestion | Vidéo avec « Valider et publier » / « Retirer du public » ; cause complète ; formulaire « Suite donnée » ; réponse officielle (et « Masquer » / « Rétablir » pour l'administrateur général) ; bouton **Dossier PDF à transmettre** ; journal (suivi, vidéo, réponse, réponse masquée) |
| Traitement | Pour une conduite dangereuse, « résolu » demande une note et plus de photo |
| Transparence | Bloc « Dégâts causés par un véhicule » |
| Mes points | Ligne du barème « Signalement décisif : +10 » |
| Notifications | « Réponse du service » et « Remerciement du service », avec leurs icônes |

## API

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/signalements/` | Champs ajoutés : `video`, `cause_connue`, `cause_vehicule`, `cause_plaque`, `cause_date`, `cause_recit` |
| GET | `/api/signalements/<id>/video/` | La vidéo, par morceaux. 404 si elle n'est pas publique et que le compte n'est ni l'auteur ni le service |
| POST | `/api/gestion/signalements/<id>/suivi/` | `{"responsable_identifie", "vehicule_immobilise", "reparation_payee", "proces_verbal", "montant_prejudice", "note"}` |
| POST | `/api/gestion/signalements/<id>/video/` | `{"publique": true \| false}` |
| POST | `/api/gestion/signalements/<id>/reponses/` | `{"texte"}` (10 à 1 500 caractères) |
| POST | `/api/gestion/reponses/<id>/masquage/` | Administrateur général : `{"masquee", "motif"}` |
| GET | `/api/gestion/signalements/<id>/dossier/` | Dossier PDF (403 pour un autre service) |

Les fiches portent `cause` (avec `prive` et `suivi` selon le compte), `video`
et `reponses_service`. Le référentiel porte `vehicules`, `video` (durée et
poids maximum) et `sans_reparation` sur chaque sous-catégorie. La
Transparence porte un bloc `degats`. Le barème porte `decisif`.

## Base de données (5 migrations)

| Migration | Contenu |
|---|---|
| `signalements/0011_degats_causes_par_un_tiers` | Tables `CauseDegat` (véhicule, plaque, date, récit, suivi ; contrainte « réparation payée seulement par un responsable identifié »), `VideoSignalement` et `ReponseService` ; champ `sans_reparation` des sous-catégories |
| `signalements/0012_conduite_dangereuse` | Crée la sous-catégorie « Conduite dangereuse (trottoir, contresens, vitesse…) » dans « Sécurité et tranquillité publique » (15 jours, priorité moyenne) |
| `points/0005_signalement_decisif` | Motif et nature « Signalement décisif » |
| `notifications/0005_reponse_et_remerciement` | Types « Réponse du service » et « Remerciement du service » |
| `moderation/0007_actions_degats` | Actions du journal : suivi, vidéo, réponse, réponse masquée |

Cause, vidéos et réponses sont visibles en lecture seule dans
l'administration Django : on agit depuis l'espace de gestion, qui applique
les règles et tient le journal.

## Données de démonstration

`generer_demo` ajoute des dégâts dont l'habitant a vu le véhicule (trottoir,
poteau, lampadaire, panneau, passerelle, caniveau), des conduites
dangereuses, les suivis (responsables identifiés, véhicules immobilisés,
procès-verbaux, réparations payées), les remerciements et les +10 points,
des vidéos (dont une partie publiées) et des réponses du service. Les
vidéos de démonstration (6 secondes, un rectangle qui traverse l'écran) sont
fabriquées avec **ffmpeg s'il est installé** ; sinon la démo se fait sans
vidéo. Démo du 22 décembre : 35 causes déclarées, 13 responsables
identifiés, 10 dégâts réparés aux frais du responsable, 13 conduites
dangereuses, 15 vidéos (6 publiques), 33 réponses du service.

## Tests

- `api/tests/test_degats.py` (13 tests) : envoi avec cause et vidéo (position
  GPS effacée, nom aléatoire, dossier privé) ; cause incomplète, date future
  ou plaque invalide refusées ; vidéo trop longue, trop lourde ou qui n'en
  est pas une ; MOV accepté ; conduite dangereuse sans véhicule ou sans
  preuve refusée ; plaque cachée au public et aux autres services ; vidéo
  privée puis publique (lecture par morceaux) ; vidéo d'un signalement
  sensible jamais publiée ; suivi, +10 une seule fois, remerciement,
  identification non retirable ; suivi refusé (autre service, citoyen, sans
  cause, montant invalide) ; réponse du service, notification, masquage par
  l'administrateur seulement ; conduite traitée avec une note, sans
  vérification ; dossier PDF réservé au service ; Transparence et
  référentiel.
- `api/tests/test_demo.py` : règles du lot 4 bis respectées par la démo.
- Angular : `partage/degats.spec.ts` (5 tests : plaque absente pour le
  public, présente pour l'auteur, pas de « réparation » pour une conduite,
  réponse officielle sans bouton pour le public, masquage par
  l'administrateur).

Deux défauts trouvés en test et corrigés avant la livraison : un doublon de
conduite dangereuse créé par la démo n'avait pas de véhicule ; le poids d'une
petite vidéo s'affichait « 0.0 Mo » (maintenant en Ko).

## Vérifié dans le navigateur

Avec les comptes de démonstration :

- fiche publique d'un dégât réparé aux frais du responsable : la plaque n'y
  figure pas ;
- vidéo publique d'une conduite dangereuse : elle se lit par morceaux
  (réponse 206) et la fiche n'affiche pas « Est-ce vraiment réparé ? » ;
- avec l'agent de la voirie (ibravoir), sur un dégât en attente :
  - vidéo validée ;
  - responsable identifié, avec procès-verbal et montant ;
  - réponse publiée ;
  - dossier PDF téléchargé ;
  - vérifié en base : +10 points disponibles pour l'auteur, son
    remerciement, la notification de réponse et le journal ;
- formulaire « Signaler » en visiteur, pour une conduite dangereuse :
  - les messages d'erreur s'affichent ;
  - l'aperçu de la vidéo fonctionne ;
  - le signalement est enregistré, plaque mise en forme, vidéo privée et
    position GPS effacée ;
  - ce signalement d'essai a ensuite été supprimé ;
- page Transparence ;
- fiche publique sur téléphone.

Pas ouvert dans le navigateur, faute de compte administrateur de test : le
bouton « Masquer » d'une réponse du service. Il est couvert par les tests de
l'API et d'Angular.

## Après le `git pull`

```bash
cd UrbanAlert && python manage.py migrate && cd ..
cd frontend && npm run build && cd ..
```

Pour la démo : `python manage.py generer_demo --reinitialiser` (avec ffmpeg
installé pour avoir des vidéos : `sudo apt install ffmpeg`). Le site
lui-même n'a pas besoin de ffmpeg.

## Fichiers

- Règles :
  - `signalements/models.py` (`CauseDegat`, `VideoSignalement`, `ReponseService`, `sans_reparation`, stockage privé) ;
  - `UrbanAlert/videos.py` (nouveau : contrôle des vidéos) ;
  - `moderation/degats.py` (nouveau : suivi, vidéo, réponse, masquage) ;
  - `moderation/services.py` (« résolu » d'une conduite dangereuse) ;
  - `interactions/verifications.py` (pas de vérification sans réparation) ;
  - `points/services.py` (+10 décisif) ;
  - `signalements/forms.py` et `signalements/services.py` (envoi) ;
  - `signalements/dossier.py` (nouveau : dossier PDF) ;
  - `signalements/admin.py` ;
  - `UrbanAlert/settings.py` (CSP `media-src`).
- API :
  - `api/vues_gestion.py`, `api/vues_publiques.py` (vidéo, Transparence, référentiel) ;
  - `api/outils.py` (fichier servi par morceaux) ;
  - `api/serialiseurs.py`, `api/urls.py`.
- Démo : `generer_demo.py`, `_textes_demo.py`.
- Interface :
  - `partage/depot-video.ts` et `partage/degats.ts` (nouveaux) ;
  - `pages/signalements/signaler.*`, `pages/signalements/detail.*` ;
  - `pages/gestion/signalement.*`, `pages/gestion/traitement.ts` ;
  - `pages/transparence/transparence.ts`, `pages/compte/mes-points.ts` ;
  - notifications et icônes (camion, vidéo, merci, réponse, dossier) ;
  - `core/modeles.ts`, `core/api.ts`.
