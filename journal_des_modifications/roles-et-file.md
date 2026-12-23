# Rôles des services et file de traitement (lot 6, première partie)

Branche `roles-et-file`, fusionnée dans `main` le 23 décembre 2026
(pull request #14).
Règles décidées par Ibrahima (feuille de route, lot 6, questions Q4, Q18 et
Q19, point 14 du lot 2), puis quatre choix faits au début du lot, le
22 décembre 2026 :

- **découpage en deux parties** : cette première partie (rôles, comptes des
  agents, « Je m'en occupe », « Je suis sur place », tête de file) ; le
  **lot 6 bis** viendra ensuite (aperçu à droite de la liste, sélection
  multiple, feuille de tournée, notes internes, réponses types, export CSV,
  photo prise avec l'appareil) ;
- **accès d'un agent** : l'administrateur du service lui donne un **mot de
  passe provisoire**, que l'agent remplace à sa première connexion ;
- **un seul agent par dossier** : les autres voient « Pris par … » et ne
  peuvent pas agir ; l'administrateur du service confie ou reprend
  (**changé au lot 6 bis** : il ne prend ni ne reprend plus de dossier, il
  le confie et l'agent accepte ou refuse, voir
  [confort-de-la-file.md](confort-de-la-file.md)) ;
- **agents de démonstration** : 2 ou 3 par service, créés par
  `generer_demo`.

## Les quatre comptes

Les 9 comptes de service qui existaient (rôle « Agent de service ») sont
devenus **administrateurs de service** : ce sont eux qui géraient chaque
service. Le nom « Agent de service » désigne maintenant les **agents de
terrain** que l'administrateur du service crée.

| Compte | Ce qu'il fait (Q18) |
|---|---|
| **Agent de service** (terrain) | Prend un dossier (« Je m'en occupe »), le passe **en cours** ou **résolu** (photo des travaux), indique qu'il est **sur place**, rend un dossier. Voit toute la file de son service et les autres services en lecture seule |
| **Administrateur de service** | Tout ce que fait l'agent **sauf « Je m'en occupe »** (lot 6 bis), plus : **son équipe** (créer, modifier, désactiver les agents, nouveau mot de passe provisoire), **confier** un dossier (l'agent accepte ou refuse, lot 6 bis), rejeter, supprimer, remettre en attente, priorité et urgence, transfert, doublon, signalement exemplaire, réponse officielle, suivi « casseur-payeur », vidéo publique, masquer un commentaire, dossier PDF, **contestations**, délais, statistiques, rapports, missions |
| **Administrateur principal** | Tout, pour tous les services, plus les comptes, les certifications et les paiements. Voit l'équipe du service qu'il choisit (menu « Équipes ») et crée les administrateurs de service |
| Citoyen | Inchangé |

### Choix appliqués (non tranchés par la feuille de route)

Ils peuvent être changés si Ibrahima le souhaite :

1. **Réservés à l'administrateur du service** : priorité et urgence,
   « exemplaire », réponse officielle, suivi « casseur-payeur », vidéo
   publique, masquer un commentaire, dossier PDF, validation des envois de
   mission.
2. Un agent qui agit sur un dossier **libre** le prend automatiquement
   (passer en cours, résolu ou « Je suis sur place »).
3. « Je suis sur place » sur un signalement **en attente** le passe **en
   cours**.
4. L'auteur est prévenu qu'une équipe est sur place **au plus une fois
   toutes les 12 heures**.
5. La tête de file ne compte que les auteurs vérifiés **qui n'ont pas
   publié anonymement**.
6. Un **transfert** vers un autre service vide la prise en charge.
7. Désactiver un membre, changer son service ou son rôle **remet ses
   dossiers ouverts dans la file** (avec une ligne au journal).
8. L'email d'un agent est **facultatif** (le téléphone est obligatoire).
9. L'administrateur du service supervise : **depuis le lot 6 bis**, il ne
   prend plus de dossier lui-même ; il le confie à un agent, qui accepte ou
   refuse.
10. Un agent ne rouvre un signalement résolu **que s'il l'a lui-même
    marqué résolu**.

## Prise en charge

| Élément | Règle |
|---|---|
| « Je m'en occupe » | Un **agent** prend un dossier **ouvert** (en attente ou en cours) qui n'est à personne, n'est proposé à personne et n'attend pas une décision après un refus (lot 6 bis). Ligne au journal « Pris en charge par … » |
| Rendre le dossier | L'agent le remet dans la file |
| Confier à… | **Lot 6 bis** : l'administrateur du service **propose** le dossier à **un agent actif** de son service ; l'agent **accepte** (le dossier lui est affecté) ou **refuse** (motif facultatif, l'administrateur est informé). Il peut aussi le remettre dans la file (ce qui annule une proposition). Plus de « Je le reprends ». Détail : [confort-de-la-file.md](confort-de-la-file.md) |
| Dossier d'un collègue | Visible, sans actions ; un bandeau dit « Pris en charge par … : l'administrateur du service peut vous le confier » |
| Dossier clos | Ne se confie pas (« rouvrez-le pour le confier ») ; le nom de celui qui l'a traité reste affiché |
| Coordonnées de l'auteur | Visibles par l'administrateur du service et par **l'agent qui a le dossier** ; jamais pour un auteur anonyme (sauf l'administrateur principal) |
| Retards | L'alerte quotidienne des retards va à l'administrateur du service et à l'agent qui a le dossier (à toute l'équipe si personne ne l'a) |

## « Je suis sur place » (Q19)

1. Le téléphone donne sa position ; le serveur vérifie qu'elle est **à moins
   de 200 m** du signalement. Sinon : « Vous êtes à 1,0 km du signalement :
   « Je suis sur place » n'est possible qu'à moins de 200 m. »
2. Le dossier est pris s'il était libre, l'heure est notée, une ligne va au
   journal (avec la distance).
3. En attente : le signalement **passe en cours** avec la note « Une équipe
   du service est sur place. » (l'auteur et ceux qui suivent sont prévenus
   comme pour tout changement de statut). Déjà en cours : l'auteur reçoit
   « Une équipe est sur place » (au plus une fois par 12 h).
4. L'administrateur du service est prévenu.
5. La page publique affiche « Une équipe du service est venue sur place le … ».

Si la localisation est refusée ou introuvable, un message dit quoi faire
(autoriser la localisation, sortir à découvert, activer le GPS).

## Contestations (Q4)

L'**administrateur du service** tranche les contestations d'un faux
« résolu ». S'il avait lui-même marqué « résolu », c'est **l'administrateur
principal**. L'agent qui a résolu est prévenu de la contestation, ne tranche
pas, mais peut repasser le signalement « en cours » (ce qui confirme la
contestation).

## Tête de file (point 14 du lot 2)

La file d'un service est triée par défaut : **urgences**, puis
signalements d'un **signaleur vérifié** (niveau Gardien du quartier et
au-delà, non anonyme), puis échéance la plus proche. Une pastille
« Vérifié » les signale dans la liste.

## Mon équipe et mot de passe provisoire

| Élément | Règle |
|---|---|
| Créer un agent | Prénom, nom, téléphone (obligatoires), email, secteur (commune puis quartier) et photo (facultatifs). Le service est **celui de l'administrateur** (l'administrateur principal le choisit) |
| Identifiant | Fabriqué par le serveur : `prenom.nom` sans accents (« Aïssatou Camara » → `aissatou.camara`), suivi d'un chiffre s'il est pris (`aissatou.camara2`) |
| Mot de passe provisoire | 3 groupes de 4 caractères (ex. `k7mp-2qxs-r9tw`), **montré une seule fois** avec des boutons « Copier », à transmettre en main propre ou par téléphone |
| Première connexion | Tant que le mot de passe provisoire n'est pas remplacé, le serveur refuse tout (code `mot_de_passe_provisoire`) sauf la session et le changement de mot de passe ; le site ouvre la page **« Choisissez votre mot de passe »**. Le nouveau doit être différent de l'ancien |
| Mot de passe oublié | « Nouveau mot de passe provisoire » sur la fiche de l'agent : l'ancien cesse de fonctionner |
| Désactiver | L'agent ne peut plus se connecter ; ses dossiers ouverts retournent dans la file. Réactivable à tout moment |
| Limites | Un administrateur de service gère **les agents de son service** seulement, jamais lui-même ni un autre administrateur |
| Comptes créés par l'administrateur principal | Page Comptes : nouveau rôle « Administrateur de service » (service obligatoire), et le mot de passe initial devient lui aussi **provisoire** |

## Écrans

| Où | Quoi |
|---|---|
| Menu de gestion | L'agent voit Tableau de bord, Signalements, Carte, Notifications. L'administrateur du service voit en plus **Mon équipe**, Missions, Statistiques, Délais, Rapports PDF (l'administrateur principal : « Équipes ») |
| Tableau de bord | Bloc **« Mes dossiers »** (ouverts, en retard, sans personne dans le service, liste) pour l'agent ; bloc **« L'équipe »** (charge de chacun, lien vers ses dossiers) pour l'administrateur du service ; prénom dans le bonjour |
| File de traitement | Choix **Tous les dossiers / Mes dossiers / Non pris en charge** avec leurs nombres, menu « Dossiers d'un agent… » pour l'administrateur ; sous le statut, **qui a le dossier** (ou « Personne ») ; pastille « Vérifié » ; « Je m'en occupe » dans le menu « Traiter » ; rejeter et supprimer seulement pour l'administrateur |
| Fiche de traitement | Bloc **Prise en charge** en haut à droite : qui, depuis quand, « Je m'en occupe » / « Je le reprends », « Confier à… », « Rendre le dossier » / « Remettre dans la file », **« Je suis sur place »** et la dernière présence. Les blocs réservés (priorité, exemplaire, orientation, réponse officielle, suivi, vidéo, masquer, dossier PDF) n'apparaissent que pour l'administrateur |
| **Mon équipe** | Une fiche par agent : photo, identifiant, état (« Première connexion à faire », « Désactivé »), dossiers ouverts, en retard, résolus en 30 jours, téléphone, secteur, dernière connexion ; « Ses dossiers », modifier, nouveau mot de passe provisoire, désactiver ; formulaire « Ajouter un agent » ; fenêtre « Compte créé » avec l'identifiant et le mot de passe à copier |
| Choisissez votre mot de passe | Page de première connexion (mot de passe provisoire, nouveau, confirmation, robustesse) |
| Comptes (administrateur principal) | Rôle « Administrateur de service » dans le filtre et les formulaires, état « Mot de passe provisoire », prénom et nom sous l'identifiant |
| Fiche publique | « Une équipe du service est venue sur place le … » |
| Notifications | Deux nouveaux types : « Dossier attribué » et « Équipe sur place » |

## API

| Route | Rôle |
|---|---|
| `POST /api/gestion/signalements/<id>/prise-en-charge/` | `{membre: "moi"}` (je m'en occupe, agent), `{membre: null}` (libérer), `{membre: 12}` (proposer à un agent, administrateur ; lot 6 bis) |
| `POST /api/gestion/signalements/<id>/sur-place/` | `{latitude, longitude}` du téléphone ; réponse avec `message` (« vous êtes à 44 m ») |
| `GET /api/gestion/signalements/?dossier=miens\|libres\|<id>` | Filtre de la file ; compteurs `miens` et `libres` ; `membres` pour l'administrateur du service |
| `GET`/`POST /api/gestion/equipe/` | Équipe d'un service (`?service=` pour l'administrateur principal) ; création d'un agent (réponse : identifiant et mot de passe provisoire) |
| `GET`/`POST /api/gestion/equipe/<id>/` | Fiche d'un agent ; modification |
| `POST /api/gestion/equipe/<id>/activation/` | `{actif}` ; réponse avec le nombre de dossiers remis dans la file |
| `POST /api/gestion/equipe/<id>/mot-de-passe/` | Nouveau mot de passe provisoire (montré une fois) |

Nouveau niveau d'accès `responsable` (administrateur de service ou
principal) pour délais, statistiques, rapports et équipe. La session
renvoie `est_agent`, `est_admin_service`, `est_membre_service`,
`est_responsable`, `prenom`, `nom`, `mot_de_passe_provisoire`.

## Base de données (5 migrations)

| Migration | Contenu |
|---|---|
| `utilisateurs 0008_quartier_et_mot_de_passe_provisoire` | Secteur (quartier) de l'agent, mot de passe provisoire |
| `utilisateurs 0009_administrateurs_de_service` | Nouveau rôle « Administrateur de service » ; les comptes « Agent de service » existants le reçoivent |
| `signalements 0014_prise_en_charge` | Qui a le dossier, depuis quand, dernière présence sur place |
| `moderation 0009_prise_en_charge_et_sur_place` | Deux actions du journal : prise en charge ou attribution, équipe sur place |
| `notifications 0007_attribution_et_sur_place` | Deux types de notifications |

Les deux migrations `utilisateurs` sont séparées exprès : sur la vraie base,
PostgreSQL refusait de créer l'index du quartier après la mise à jour des
comptes dans la même transaction (« pending trigger events »). Les tests ne
le voyaient pas, leur base étant vide. Trouvé en migrant la base `alert`.

## Données de démonstration

`generer_demo` crée maintenant, en plus des 9 administrateurs de service
(`ibravoir`, `ibraeaup`…), **2 ou 3 agents par service** : `ibravoir1`,
`ibravoir2`… (prénom, nom, téléphone, secteur), avec **le même mot de passe
que les comptes de service** (voir
[donnees-de-demonstration.md](donnees-de-demonstration.md)). Les agents
traitent la plupart des dossiers, certains confiés par l'administrateur,
avec leurs présences sur place, le journal et les notifications qui vont
avec.

Dernière génération (22 décembre 2026) : 24 agents ; 102 des 211
signalements ouverts sont pris en charge (dont 25 encore en attente) ;
323 des 373 résolus l'ont été par un agent ; 202 présences sur place ;
426 lignes de journal de prise en charge.

## Tests

| Fichier | Ce qui est vérifié |
|---|---|
| `api/tests/test_equipe.py` (35 tests) | Droits de l'agent (prendre, rendre, pas le dossier d'un collègue, prise automatique, ni rejet ni suppression ni priorité ni réponse ni dossier PDF, annuler un rejet refusé, rouvrir seulement ce qu'il a résolu, pages réservées, pas de signalement) ; attribution par l'administrateur et notifications, membre d'un autre service ou inactif refusé, dossier clos, transfert, désactivation et changement de service qui libèrent les dossiers ; sur place (200 m, en attente → en cours, auteur prévenu une fois par 12 h, page publique) ; contestations (Q4) ; tête de file et filtres ; tableau de bord ; coordonnées de l'auteur ; équipe (création, identifiant, champs obligatoires, service imposé, administrateur principal, limites, modification), première connexion avec le mot de passe provisoire, nouveau mot de passe provisoire, administrateur de service créé par l'administrateur principal |
| `api/tests/test_demo.py` | 9 administrateurs de service, 2 ou 3 agents par service, prises en charge cohérentes (membre du bon service, après la création du signalement) |
| `frontend/…/core/gardes.spec.ts` | Garde du premier mot de passe (redirection, pas de boucle), garde `responsable` |

Les tests existants utilisent maintenant `admin_service()` (l'ancien
`agent()`), et `agent()` crée un agent de terrain.

Résultat : **225 tests Django** et **37 tests Angular**, tous OK.

## Vérifié dans le navigateur

Avec les comptes de démonstration, à 1 024 px, 1 239 px et sur mobile
(375 px) :

1. Agent `ibravoir1` : menu réduit, « Mes dossiers » au tableau de bord,
   « Je m'en occupe » depuis la liste (le dossier quitte « Non pris en
   charge »).
2. « Je suis sur place » avec une position simulée à 44 m : accepté, le
   signalement passe en cours ; à 1 km : refusé avec la distance.
3. Fiche de l'agent : seuls « Rendre le dossier », « Je suis sur place » et
   « Marquer comme résolu » ; aucun bloc réservé.
4. Administrateur `ibravoir` : Mon équipe (3 agents et leur charge),
   formulaire « Ajouter un agent » (ouvert, pas envoyé), « Confier à… »
   (notification envoyée), bloc « L'équipe » au tableau de bord, journal.
5. Page publique : ligne « équipe venue sur place ».
6. Corrigés pendant le test : la colonne « Pris en charge » faisait déborder
   la liste, elle est passée **sous le statut** ; textes sans « il » ni
   « elle » (« Dossier confié à Oumou Sow, qui reçoit une notification ») ;
   titres collés à leur icône ; bloc « Mes dossiers » vide caché pour
   l'administrateur.

Pas vérifiés dans le navigateur, mais couverts par les tests : la création
réelle d'un agent et sa première connexion (pour ne pas créer de compte hors
de la démonstration), et les pages de l'administrateur principal.

À 1 024 px, la liste des signalements défile déjà sur le côté (colonnes
« Échéance » et « Signalé ») : c'était le cas avant ce lot, le lot 6 bis
(aperçu à droite) refera cette liste.

## Après le `git pull`

```bash
mkdir -p sauvegardes && pg_dump -Fc -U postgres -f sauvegardes/alert-$(date +%F).dump alert
cd UrbanAlert && python manage.py migrate && cd ..
cd frontend && npm run build && cd ..
```

Les comptes de service existants deviennent administrateurs de service ;
ils créent ensuite leurs agents depuis **Gestion › Mon équipe**. Pour avoir
les agents de démonstration (poste de développement seulement) :
`cd UrbanAlert && python manage.py generer_demo --reinitialiser`.

## Fichiers

- Nouveaux : `moderation/prise_en_charge.py` (prendre, confier, libérer,
  sur place), `api/tests/test_equipe.py`, les 5 migrations,
  `frontend/src/app/pages/gestion/equipe.ts` (`.html`, `.scss`),
  `pages/compte/premier-mot-de-passe.ts`.
- Modifiés côté Django : `utilisateurs/models.py` (rôles, droits),
  `forms.py` (formulaire d'agent), `services.py` (identifiant, mot de passe
  provisoire) ; `signalements/models.py` ; `moderation/models.py` et
  `services.py` (droits de l'agent, contestations) ; `notifications/` ;
  `interactions/verifications.py` ; `missions/services.py` ; `points/services.py`
  (niveaux vérifiés) ; `alerter_retards.py` ; `api/outils.py` (accès
  `responsable`, mot de passe provisoire), `urls.py`, `serialiseurs.py`,
  `vues_gestion.py`, `vues_compte.py`, `vues_publiques.py` ; `generer_demo.py`
  et `_textes_demo.py` ; tous les fichiers de tests (`admin_service()`).
- Modifiés côté Angular : routes et gardes, session, `core/api.ts`,
  `core/modeles.ts`, menu de gestion, file de traitement (et `filtres.ts`),
  composant « Traiter », fiche de traitement, tableau de bord, Comptes,
  connexion, fiche publique, icônes, cloche et notifications.
