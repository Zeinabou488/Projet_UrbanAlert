# API JSON (Django)

Depuis la refonte, Django ne fabrique plus de pages HTML pour le site : il
répond en JSON sous `/api/`, et l'interface Angular affiche les données.
Seule l'administration Django (`/admin/`) garde ses propres pages.

Code : application `UrbanAlert/api/`.

| Fichier | Rôle |
|---|---|
| `urls.py` | Toutes les routes `/api/...` |
| `vues_publiques.py` | Session, référentiel, accueil, liste, carte, signalements proches, détail, votes, commentaires, « mes signalements », transparence |
| `vues_compte.py` | Connexion, déconnexion, inscription, activation, profil, confirmation d'une nouvelle adresse, notifications, mots de passe |
| `vues_gestion.py` | Espace des services et de l'administrateur général |
| `vues_missions.py` | Missions et signaleurs certifiés (lot 5) : liste et fiche publiques, places, certification et attestation, publication, tableau de suivi, validation des envois, clôture, décisions de certification |
| `vues_administration.py` | Lot 8 : barème des points, services et types de problèmes, annonces de travaux (publiques et gestion) |
| `vues_journal.py` | Lot 8 : journal complet (fil, filtres, export CSV) et résumé du jour |
| `vues_chaleur.py` | Lot 8 : carte de chaleur (publique et gestion), palmarès des quartiers |
| `vues_open311.py` | Lot 8 : export Open311 (GeoReport v2), lecture seule |
| `serialiseurs.py` | Transformation des objets Django en dictionnaires JSON |
| `outils.py` | Réponses d'erreur communes, pagination, échec CSRF en JSON |
| `tests/` | 320 tests (voir plus bas) |

La logique métier est sortie des vues pour être réutilisable et testable :

| Fichier | Contenu |
|---|---|
| `signalements/services.py` | Création d'un signalement (photos, historique, limite anti-spam, échéance), signalements proches, notifications aux services |
| `moderation/services.py` | Changement de statut (workflow autorisé, photo « après », verrou), priorité, transfert, doublon, rejet / suppression, journal des actions |
| `notifications/` | Notifications sur le site et emails (envoyés après l'enregistrement en base) |
| `missions/services.py` | Missions (code, zone, conditions de participation, rattachement d'un signalement, validation, clôture) et certification (conditions, demande, décision, suspension sous 95 %) |
| `utilisateurs/services.py` | Jetons d'activation, emails, confirmation d'une nouvelle adresse, réinitialisation du mot de passe, blocage après échecs de connexion |

---

## Connexion et CSRF

- Connexion par **session Django** (cookie), comme avant : pas de jeton à
  stocker dans le navigateur.
- Chaque requête qui modifie quelque chose (POST, DELETE) doit
  envoyer l'en-tête `X-CSRFToken` avec la valeur du cookie `csrftoken`.
  Angular le fait automatiquement (`withXsrfConfiguration` dans
  `frontend/src/app/app.config.ts`).
- Un échec CSRF renvoie du JSON (`CSRF_FAILURE_VIEW = 'api.outils.echec_csrf'`)
  au lieu de la page HTML de Django.

## Format des erreurs

Toutes les erreurs ont la même forme :

```json
{ "erreur": "Message lisible", "code": "code_technique", "champs": { "titre": ["Trop court."] } }
```

- `champs` n'apparaît que pour les erreurs de formulaire (code 400) : Angular
  affiche chaque message sous le champ concerné.
- Une adresse `/api/...` inconnue renvoie un 404 en JSON, jamais la page
  d'accueil.
- Exemples de `code` : `formulaire` (champs à corriger), `email_non_verifie`
  (compte pas encore activé), `trop_de_tentatives` et `limite` (429, anti-spam),
  `auteur` (vote sur son propre signalement), `non_connecte`, `interdit`,
  `mot_de_passe_provisoire` (403 : le compte doit d'abord remplacer le mot de
  passe donné par son administrateur, lot 6).

## Routes

### Public

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/session/` | Utilisateur connecté (ou `null`) et ses droits ; pour un citoyen, aussi `points` et `niveau` (`gagne_des_points` vaut `false` pour les comptes des services) |
| GET | `/api/referentiel/` | Catégories, régions, communes (avec leur région et leur centre) et quartiers, statuts, priorités, rôles ; `sans_reparation` sur chaque sous-catégorie, `vehicules` et `video` (durée et poids maximum) pour le lot 4 bis |
| GET | `/api/accueil/` | Chiffres clés et signalements mis en avant ; **lot 11** : `par_region` (total et à traiter) et `en_direct` (les 2 derniers signalements de chaque région) |
| GET | `/api/signalements/` | Liste filtrée et paginée (`categorie`, `region`, `commune`, `statut`, `urgence`, `recherche`, `tri`, `page`). **Lot 7** : `quartier` ; `statut=ouverts` (en attente ou en cours) ; « près de moi » avec `lat`, `lng` et `rayon` (`100`, `500` ou `1000` mètres, les trois ensemble, sinon 400) : trié du plus proche au plus loin, `distance_m` sur chaque signalement |
| GET | `/api/signalements/carte/` | Points de la **zone affichée** (`sud`, `ouest`, `nord`, `est`, `zoom`, `categories`, + filtres) ; regroupés par cases au-delà de 300 points sous le zoom 17 ; renvoie `points`, `groupes`, `total`, `par_categorie` |
| GET | `/api/signalements/proches/` | Signalements ouverts à moins de 100 m (`lat`, `lng`, `categorie`) : doublons possibles |
| GET | `/api/signalements/<id>/` | Détail public (photos avant / après, service, échéance, doublon) ; bloc `verification` d'un signalement résolu (état, fin des 7 jours, oui / non, ma réponse, `peut_repondre`, et depuis le lot 7 la règle du « non » : contestation, simple avis ou pause) ; **lot 7** : `suivi` (`suit`, `automatique` : `auteur`, `soutien` ou `null` ; `null` pour un visiteur ou un compte de service), `auteur.profil` (le nom mène au profil public) |
| POST / DELETE | `/api/signalements/<id>/suivi/` | **Lot 7** : suivre ou ne plus suivre un signalement public (habitants seulement, 403 code `citoyens` sinon ; 400 `deja_suivi` pour l'auteur et ceux qui l'ont confirmé, qui le suivent d'office) |
| GET | `/api/recherche/?q=` | **Lot 7** : recherche rapide (2 caractères au moins). Un numéro (`204`, `n° 204`, `#204`) renvoie ce signalement s'il est visible ; sinon 6 signalements publics (titre, description, quartier, adresse, type) et 4 quartiers avec leur nombre de signalements ouverts |
| GET | `/api/citoyens/<identifiant>/` | **Lot 7** : profil public d'un habitant (niveau, points, fiabilité dès 5 signalements jugés, badges, `compteurs` `total` / `resolus` / `ouverts`, 12 derniers signalements, `est_moi`). **Jamais les signalements anonymes.** 404 pour un compte de service, inactif ou un profil masqué |
| POST | `/api/signalements/<id>/verification/` | « Est-ce vraiment réparé ? » (multipart) : `reponse` `oui` / `non`, `photo` (obligatoire pour `non`), `commentaire`, `note` 1 à 5 (auteur seulement). Voir [reparation-confirmee.md](reparation-confirmee.md) |
| POST | `/api/signalements/` | Nouveau signalement (multipart, jusqu'à 4 photos et une vidéo `video` ; ni priorité ni urgence ; cause facultative `cause_connue`, `cause_vehicule`, `cause_plaque`, `cause_date`, `cause_recit`, obligatoire pour une conduite dangereuse ; code de mission facultatif `mission`, lot 5) ; renvoie `publie`, `service`, `echeance`. **Refusé à un compte de service et, depuis le lot 7, à l'administrateur général** (403, code `interdit`) : ils suivent et traitent, ils ne signalent pas |
| GET | `/api/signalements/<id>/video/` | Vidéo du signalement (lot 4 bis), servie par morceaux (Range, 206). Publique une fois validée par le service ; avant, 404 pour tous sauf l'auteur et le service. Voir [degats-et-conduites.md](degats-et-conduites.md) |
| POST | `/api/signalements/<id>/vote/` | Soutenir (« moi aussi ») ou retirer son soutien ; refusé à l'auteur (`auteur`) ; **habitants seulement depuis le lot 7** (403 code `citoyens` pour les comptes de service et l'administration) ; 30 par minute au plus |
| POST | `/api/signalements/<id>/commentaires/` | Commenter (l'auteur du signalement est prévenu) |
| DELETE | `/api/commentaires/<id>/` | Supprimer son commentaire |
| GET | `/api/mes-signalements/` | Signalements de l'utilisateur connecté, y compris ceux retirés avec leur motif |
| GET | `/api/transparence/` | Chiffres par service, par région et par commune (`periode` : `30`, `90`, `365` ou vide ; `region` : une seule région, lot 11) ; par service et au global : `faux_resolus`, `note_moyenne`, `nb_notes` ; bloc `degats` (dégâts dont la cause est connue, responsables identifiés, réparés aux frais du responsable, véhicules immobilisés, conduites dangereuses, véhicules en cause) sur la période ; bloc `remuneration` (total versé, dons, citoyens payés, 12 derniers mois, 5 cagnottes de quartier), toutes périodes |
| GET | `/api/transparence/quartiers/` | **Lot 8, palmarès des quartiers** (`periode` : `30`, `90`, `365` ou vide ; `region`, lot 11) : `mobilises`, `mieux_repares` (5 signalements au moins), `plus_vite` (délai médian, 3 résolus au moins), 5 quartiers chacun ; jamais de « pire » |
| GET | `/api/carte/chaleur/` | **Lot 8** : `{points: [[lat, lng, poids]], total}` des signalements publics, mêmes filtres que la carte (`statut`, `urgence`, `categories`) ; poids 1, + 0,5 pour une urgence, + 0,2 par confirmation (5 au plus) ; 5 000 points au plus |
| GET | `/api/travaux/` | **Lot 8** : annonces de travaux en cours et à venir (`service` pour filtrer) |
| GET | `/api/travaux/au-point/` | **Lot 8** : `lat`, `lng`, `sous_categorie` facultatif : annonces en cours ou qui commencent dans les 3 jours dont la zone contient le point (formulaire « Signaler ») |
| GET | `/api/classement/` | Les 20 citoyens qui ont le plus de points (`rang`, `utilisateur`, `points`, `resolus`, `niveau`, `est_moi`), `participants`, la place du citoyen connecté (`moi`), le barème, les niveaux (conditions, bonus, avantages) et `fiabilite_minimum`. Filtres facultatifs : `periode` (`tout` ou `mois`), `commune`, `quartier`, `service` (une valeur invalide est ignorée). Jamais la liste des signalements |
| GET | `/api/missions/` | **Missions (lot 5)** : `?etat=ouvertes` (par défaut) ou `terminees` ; missions, compteurs, règles, statut de certification de la personne connectée. Voir [missions-et-certifies.md](missions-et-certifies.md) |
| GET | `/api/missions/<code>/` | Fiche d'une mission (code corrigé : minuscules, espaces et tirets acceptés) : conditions pour participer, `peut_participer`, `peut_quitter`, mes envois, signalements validés |
| POST | `/api/missions/<code>/participation/` | `{"participer": true \| false}` : prendre ou libérer sa place (gardée après un premier envoi) |

### Compte

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/compte/connexion/` | Se connecter |
| POST | `/api/compte/deconnexion/` | Se déconnecter |
| POST | `/api/compte/inscription/` | Créer un compte (email d'activation envoyé) |
| POST | `/api/compte/activation/` | Activer le compte avec le lien reçu |
| POST | `/api/compte/activation/renvoyer/` | Renvoyer le lien d'activation |
| GET / POST | `/api/compte/profil/` | Voir / modifier son profil (photo, préférence emails, et pour un habitant `profil_public` depuis le lot 7 ; un champ absent ne change rien). Une nouvelle adresse email reste « à confirmer » (`email_a_confirmer`) |
| GET | `/api/compte/suivis/?page=` | **Lot 7** : signalements suivis (par le bouton « Suivre »), 12 par page |
| GET / POST | `/api/compte/alertes/` | **Lot 7** : alertes de quartier `{"alertes": [{quartier, commune, ouverts, depuis}], "maximum": 5}` ; POST `{"quartier": id}` (400 code `maximum` au-delà de 5) |
| DELETE | `/api/compte/alertes/<quartier>/` | **Lot 7** : retirer une alerte de quartier |
| POST | `/api/compte/email/confirmer/` | Confirmer la nouvelle adresse avec le lien reçu |
| GET | `/api/notifications/` | Ses notifications, paginées (`?non_lues=1`) |
| POST | `/api/notifications/<id>/ouverte/` | Marque **cette** notification comme lue, quand son destinataire l'ouvre ; renvoie `non_lues`. Il n'y a plus de « tout marquer comme lu » (l'ancienne route `/api/notifications/lues/` est supprimée) : chaque notification doit être vue |
| GET | `/api/portefeuille/` | **Portefeuille (lot 4, simulé)** : soldes (`disponibles`, `en_attente`, `reserves`, `payes`, `verse_gnf`), réglages publics, `conditions`, `peut_demander`, téléphone, moyens, demande en cours, `budget_epuise`, demandes, mois des relevés. Voir [remuneration-simulee.md](remuneration-simulee.md) |
| POST | `/api/portefeuille/telephone/code/` | `{"telephone"}` : code de vérification renvoyé dans `code_simule` (SMS simulé), **seulement si `SMS_SIMULES`** ; sinon 503. 403 pour un compte de service |
| POST | `/api/portefeuille/telephone/verifier/` | `{"code"}` : 10 minutes, 5 essais ; un numéro vérifié pour un seul compte |
| POST | `/api/portefeuille/demandes/` | `{"points", "moyen", "quartier"}` (`credit`, `orange_money`, `mtn_momo`, `cagnotte`) ; 400 avec la condition manquante ; 403 pour un compte de service |
| POST | `/api/portefeuille/demandes/<id>/annulation/` | Annuler sa demande encore en attente |
| GET | `/api/portefeuille/releve/?mois=AAAA-MM` | Relevé PDF du mois (404 pour un mois sans relevé) |
| GET | `/api/missions/miennes/` | Missions où le citoyen a une place (zone, types, bonus), pour « Signaler » |
| GET / POST | `/api/certification/` | **Signaleur certifié (lot 5)** : statut, conditions, charte ; demande `{"charte": true, "motivation"}` |
| GET | `/api/certification/attestation/` | Attestation d'engagement citoyen en PDF (403 si pas certifié) |
| GET | `/api/compte/points/` | Ses points : total, niveau (progression, niveau suivant avec les résolus et la fiabilité exigés), problèmes résolus, `fiabilite` (`pourcentage`, `resolus`, `juges`), `serie` (`en_cours`, `record`), `badges` (obtenus ou non, avec progression), barème, niveaux, historique paginé (`page`) |
| POST | `/api/compte/mot-de-passe/` | Changer son mot de passe |
| POST | `/api/compte/mot-de-passe/oublie/` | Demander un lien de réinitialisation |
| POST | `/api/compte/mot-de-passe/reinitialiser/` | Choisir un nouveau mot de passe |

### Gestion (services et administrateur général)

Un membre d'un service voit tout ce qui est visible, mais n'agit que sur sa
catégorie : ailleurs, les actions répondent 403 avec le code `hors_service`.
Depuis le lot 6, un **agent** n'agit que sur un dossier libre ou à lui, et
seulement pour en cours, résolu, prise en charge et « Je suis sur place » ;
le reste répond 403 « Cette action est réservée à l'administrateur du
service. ». Chaque élément renvoyé porte `peut_agir` et `actions` (`null` en
lecture seule) ; `actions.administrer` dit si le compte peut rejeter et
supprimer. La fiche porte aussi `prise_en_charge`, `peut_prendre`,
`peut_liberer`, `peut_sur_place`, `peut_administrer`, `membres` (les
**agents** à qui confier ; depuis le lot 7 avec leur charge
`dossiers_ouverts`, `en_retard`, `proposes`, `moins_charge`, classés du
moins chargé au plus chargé, comme `agents` dans la file ; depuis le lot 11,
ceux de la région du dossier d'abord, avec `region` et `meme_region`) et
`auteur_verifie`. Détail :
[roles-et-file.md](roles-et-file.md). Lot 6 bis : la fiche porte aussi
`proposition`, `refus`, `peut_proposer`, `peut_repondre`, `notes` (`null`
pour un compte qui ne les voit pas) et `reponses_types` ; chaque ligne de
la file porte `proposition`, `refus`, `pour_moi` et `nb_notes`. Détail :
[confort-de-la-file.md](confort-de-la-file.md).

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/gestion/tableau-de-bord/` | Compteurs (dont `en_retard` et `contestations`), résolutions contestées, urgences, retards, derniers signalements, par région et par commune, journal ; pour l'administrateur : les 9 services et leurs agents |
| GET | `/api/gestion/signalements/` | File de traitement du service (`?perimetre=tous` : tous les services, en lecture seule ailleurs) ; filtres `retard`, `sous_categorie`, tri `echeance` ; compteurs du périmètre affiché. Lot 6 : tri par défaut urgences, puis **signaleurs vérifiés**, puis échéance ; `?dossier=miens\|libres\|<id du membre>` ; compteurs `miens` et `libres` ; `membres` pour l'administrateur du service ; chaque ligne porte `prise_en_charge`, `auteur_verifie`, `peut_prendre` |
| POST | `/api/gestion/signalements/<id>/prise-en-charge/` | **Lot 6** : `{"membre": "moi"}` (je m'en occupe, **agent seulement** depuis le lot 6 bis : 403 pour un administrateur), `null` (rendre ; pour l'administrateur, remettre dans la file, ce qui annule une proposition ou classe un refus), un numéro d'**agent** (**lot 6 bis** : propose le dossier, l'agent doit l'accepter) ; notifications « Dossier proposé » / « Dossier retiré » / « Proposition annulée » |
| POST | `/api/gestion/signalements/<id>/proposition/` | **Lot 6 bis**, l'agent à qui le dossier est proposé : `{"decision": "accepter" \| "refuser", "motif"}` (motif facultatif, 300 caractères) ; notifications « Dossier accepté » / « Dossier refusé » |
| POST | `/api/gestion/signalements/<id>/notes/` | **Lot 6 bis** : `{"texte"}` (1 000 caractères, 200 notes par dossier) ; 201 `{notes}` ; 404 pour un compte qui ne voit pas les notes |
| POST / DELETE | `/api/gestion/notes/<id>/` | Corriger (auteur seulement) / supprimer (auteur, ou administrateur : l'auteur reçoit « Note retirée ») ; renvoie `{notes}` |
| GET / POST | `/api/gestion/reponses-types/` | **Lot 6 bis** : `{service, peut_modifier, usages, reponses}` (`?service=` pour l'administrateur général) / ajouter (`usage`, `titre`, `texte`), administrateur du service |
| POST / DELETE | `/api/gestion/reponses-types/<id>/` | Modifier / retirer (administrateur du service, ou général) ; 404 pour un autre service |
| POST | `/api/gestion/signalements/groupe/` | **Lot 6 bis** : `{"action": "prendre" \| "rendre" \| "proposer" \| "remettre" \| "accepter" \| "refuser", "ids": [...] (50 au plus), "membre", "motif"}` → `{reussis, echecs: [{id, erreur}], message}` ; une seule notification pour le groupe |
| GET | `/api/gestion/signalements/export/` | **Lot 6 bis** : CSV (`;`, UTF-8 avec BOM) des dossiers `?ids=` ou de la file avec ses filtres (5 000 lignes au plus) ; sans identité ni contact de l'auteur ; formules neutralisées |
| GET | `/api/gestion/tournee/?ids=` | **Lot 6 bis** : arrêts dans l'ordre de passage (40 au plus), distance depuis l'arrêt précédent, distance totale, dossiers ignorés |
| GET | `/api/gestion/tournee/pdf/?ids=` | Feuille de tournée A4 avec un QR code par arrêt (lien vers la fiche) |
| POST | `/api/gestion/signalements/<id>/sur-place/` | **Lot 6** : `{"latitude", "longitude"}` du téléphone ; refusé au-delà de 200 m (400, avec la distance) ; en attente → en cours ; renvoie la fiche et `message` |
| GET | `/api/gestion/carte/` | **Carte de gestion** : signalements de la zone affichée (`?sud=&ouest=&nord=&est=&zoom=`), `?etat=ouverts` (défaut) / `en_attente` / `en_cours` / `retard` / `urgences` / `contestes` / `resolu` / `rejete` / `tous`, `?perimetre=tous`, filtres de la file (`sous_categorie`, `categorie`, `priorite`…), `?categories=` ; chaque point a en plus `priorite`, `en_retard`, `echeance`, `sous_categorie`, `peut_agir` ; `compteurs` de chaque état dans la zone. Regroupement partagé avec la carte publique |
| GET | `/api/gestion/signalements/<id>/` | Détail avec contact de l'auteur (sauf anonyme pour un agent), historique, journal, réponses des habitants à « Est-ce vraiment réparé ? » (`verifications`, photos comprises) et `peut_trancher` |
| POST | `/api/gestion/signalements/<id>/statut/` | Changer le statut (étapes autorisées) ; multipart `photos` exigé pour « résolu » sans photo « après » |
| POST | `/api/gestion/signalements/<id>/priorite/` | Priorité et urgence |
| POST | `/api/gestion/signalements/<id>/contestation/` | `{"decision": "confirmer" \| "refuser", "motif": "…"}` : trancher la contestation d'un « résolu ». Confirmer rouvre le signalement (+10 pour chaque habitant qui l'a contesté) ; refuser ne retire rien. Réservé à l'administrateur du service ; 403 pour celui qui a marqué « résolu » (l'administrateur général tranche alors) |
| POST | `/api/gestion/signalements/<id>/exemplaire/` | `{"exemplaire": true}` : signalement jugé exemplaire, +5 points pour l'auteur à la résolution ; ne peut plus être retiré une fois le problème résolu (400) ; refusé pour un signalement rejeté |
| POST | `/api/gestion/signalements/<id>/transfert/` | Changer de sous-catégorie, donc de service (motif obligatoire) ; `{transfere: true}` si le signalement n'est plus visible |
| POST | `/api/gestion/signalements/<id>/doublon/` | Marquer comme doublon d'un autre (`original`) |
| POST | `/api/gestion/signalements/<id>/moderation/` | Rejeter ou mettre à la corbeille (motif obligatoire) |
| POST | `/api/gestion/commentaires/<id>/masquer/` | Masquer (motif obligatoire, journalisé) / rétablir un commentaire |
| POST | `/api/gestion/signalements/<id>/suivi/` | Lot 4 bis, suivi « casseur-payeur » : `{"responsable_identifie", "vehicule_immobilise", "reparation_payee", "proces_verbal", "montant_prejudice", "note"}`. L'identification donne +10 à l'auteur (une fois) et ne se retire plus ; 400 sans cause déclarée ou pour un signalement rejeté |
| POST | `/api/gestion/signalements/<id>/video/` | `{"publique": true}` : la vidéo devient visible de tous (jamais pour un signalement sensible) ; `false` la retire |
| POST | `/api/gestion/signalements/<id>/reponses/` | `{"texte"}` : réponse officielle du service, publique ; l'auteur et ses soutiens sont prévenus |
| POST | `/api/gestion/reponses/<id>/masquage/` | Administrateur général : `{"masquee", "motif"}` (motif obligatoire pour masquer) |
| GET | `/api/gestion/signalements/<id>/dossier/` | Dossier PDF du signalement, pour le service qui le traite et l'administration (403 pour un autre service) |
| GET / POST | `/api/gestion/equipe/` | **Lot 6, administrateur du service** (ou général avec `?service=`) : membres et leur charge / créer un agent (`first_name`, `last_name`, `telephone`, `email`, `quartier`, `photo_profil`) ; renvoie 201 `{membre, identifiant, mot_de_passe}` (montré une fois) |
| GET / POST | `/api/gestion/equipe/<id>/` | Fiche d'un agent / modification (403 pour un agent d'un autre service ou un administrateur) |
| POST | `/api/gestion/equipe/<id>/activation/` | `{"actif"}` ; renvoie `dossiers_liberes` (dossiers ouverts remis dans la file) |
| POST | `/api/gestion/equipe/<id>/mot-de-passe/` | Nouveau mot de passe provisoire (montré une fois) |
| GET | `/api/gestion/delais/` | Délais et priorités de départ des sous-catégories (administrateur du service ou général, comme statistiques et rapports) |
| POST | `/api/gestion/delais/<id>/` | Changer un délai (1 à 365 jours), une priorité de départ ; `sensible` réservé à l'administrateur |
| GET | `/api/gestion/statistiques/` | Statistiques (par sous-catégorie pour un agent), respect des délais ; **lot 9** : `?date_debut=AAAA-MM-JJ&date_fin=AAAA-MM-JJ` (jours de création compris, une seule borne possible) limite tous les chiffres, la réponse rappelle `periode: {debut, fin}`, une date invalide est refusée (400) |
| GET / POST | `/api/gestion/rapports/` | Liste / génération d'un rapport PDF (limité à sa catégorie pour un agent) |
| GET | `/api/gestion/rapports/<id>/pdf/` | Télécharger un PDF (fichier privé) |
| GET / POST | `/api/gestion/utilisateurs/` | Comptes (filtres `role`, `service`, `actif`) / **créer un compte** **(administrateur général)** |
| GET / POST | `/api/gestion/utilisateurs/<id>/` | Voir / modifier un compte, son rôle et son service **(administrateur général)** |
| POST | `/api/gestion/utilisateurs/<id>/activation/` | Activer / désactiver un compte **(administrateur général)** |
| GET | `/api/gestion/paiements/` | Demandes de paiement (`?etat=en_attente` par défaut, `payee`, `refusee`, `annulee`, `toutes` ; `page`), budget du mois, réglages, compteurs ; chaque demande à traiter porte `alertes` (« même agent », jamais bloquante), `blocages` et `soldes` **(administrateur général)** |
| POST | `/api/gestion/paiements/<id>/` | `{"decision": "valider" \| "refuser", "motif"}` : paiement simulé (référence `SIM-…`) ou refus motivé ; 400 si un blocage l'empêche **(administrateur général)** |
| POST | `/api/gestion/paiements/reglages/` | `valeur_point`, `seuil_points`, `budget_mensuel`, `fiabilite_minimum` **(administrateur général)** |
| GET / POST | `/api/gestion/missions/` | **Missions (lot 5)** du service (toutes pour l'administrateur) / publier : `titre`, `description`, `categorie` (administrateur), `sous_categories`, `latitude`, `longitude`, `rayon_m`, `bonus`, `places`, `objectif`, `date_limite`, `reservee_certifies` ; renvoie 201 `{id, code, message}` |
| GET | `/api/gestion/missions/<id>/` | Tableau de suivi : mission, participants, envois, paiement (points et GNF simulés versés, budget) ; 403 pour un autre service |
| POST | `/api/gestion/missions/<id>/cloture/` | `{"bilan"}` facultatif : plus aucun envoi, participants prévenus |
| POST | `/api/gestion/contributions/<id>/` | `{"decision": "valider" \| "refuser", "motif"}` : bonus disponible tout de suite, ou refus motivé (5 caractères au moins) ; validation refusée au-delà de l'objectif |
| GET | `/api/gestion/certifications/` | **Administrateur général** : `?etat=demandee` (par défaut), `certifie` ou `autres` |
| POST | `/api/gestion/certifications/<id>/` | `{"decision": "certifier" \| "refuser" \| "retirer", "motif"}` (motif obligatoire pour refuser et retirer) |
| GET / POST | `/api/gestion/points/bareme/` | **Lot 8, administrateur général** : barème en vigueur, champs (libellé, minimum 0, maximum 500), historique des versions avec leurs différences / nouveau barème (les dix montants et `motif`) : en vigueur tout de suite, **seulement pour l'avenir** |
| GET / POST | `/api/gestion/services/` | **Lot 8, administrateur général** : services avec types, chiffres, responsables et `supprimable`, icônes possibles / créer un service (`nom`, `service`, `couleur`, `icone`, `description`, `types` : au moins un ; « Autre » ajouté) |
| POST | `/api/gestion/services/<id>/` | Modifier un service |
| POST | `/api/gestion/services/<id>/suppression/` | Seulement un service jamais utilisé (aucun signalement, compte, mission ni annonce) |
| POST | `/api/gestion/services/<id>/types/` | Nouveau type (`nom`, `description`, `delai_jours`, `priorite_defaut`, `sensible`, `sans_reparation`), placé avant « Autre » |
| POST | `/api/gestion/types/<id>/` | Modifier un type ; `active: false` = plus proposé (un service garde au moins un type proposé) |
| GET / POST | `/api/gestion/travaux/` | **Lot 8, administrateur de service** (général : tous) : annonces du service, natures, limites / publier (`nature`, `titre`, `description`, `debut`, `fin`, `lieu`, `latitude`, `longitude`, `rayon_m`, `quartiers`, `sous_categories`, `categorie` pour l'administrateur général) ; renvoie `prevenus` |
| GET / POST | `/api/gestion/travaux/<id>/` | Une annonce / la modifier |
| POST | `/api/gestion/travaux/<id>/annulation/` | `{"motif"}` (5 caractères au moins) ; habitants prévenus |
| GET | `/api/gestion/journal/` | **Lot 8** : fil de 50 événements (`famille` : `moderation`, `equipe`, `administration`, `habitants` ; `service` pour l'administrateur général ; `compte`, `numero`, `du`, `au` ; `avant` = curseur de la page suivante) ; l'administrateur d'un service ne voit que le sien |
| GET | `/api/gestion/journal/export/` | Même filtres, CSV (`;`, 5 000 lignes au plus, formules neutralisées) |
| GET | `/api/gestion/journal/resume/` | Résumé d'un jour (`jour`, hier par défaut ; `service` pour l'administrateur général) : chiffres et phrase |
| GET | `/api/gestion/carte/chaleur/` | **Lot 8** : chaleur avec les filtres de la carte de gestion (`perimetre=tous`, `etat`, type, priorité) |

### Open311 (lot 8)

Lecture seule, sans connexion, au format GeoReport v2 : `GET
/api/open311/v2/discovery.json`, `services.json` (types proposés et non
sensibles), `requests.json` (`service_request_id`, `service_code`,
`start_date`, `end_date`, `status` = `open` ou `closed` ; 90 derniers jours
par défaut, 1 000 au plus), `requests/<id>.json`. Erreurs au format de la
norme (`[{code, description}]`) ; un POST reçoit 405.

## Service de l'interface par Django

- `UrbanAlert/UrbanAlert/spa.py` : toute adresse qui ne commence pas par
  `/api/`, `/admin/`, `/media/` ou `/static/` renvoie `index.html`
  d'Angular (c'est Angular qui choisit la page à afficher).
- WhiteNoise sert les fichiers construits (`WHITENOISE_ROOT = SPA_ROOT`).
  Les fichiers avec empreinte (`main-AB12CD34.js`) sont mis en cache un an
  par le navigateur ; `index.html` n'est jamais mis en cache, donc une
  nouvelle version est prise immédiatement.
- Les fichiers d'Angular (polices, images) sont dans `/ressources/` et non
  `/media/`, pour ne pas se mélanger avec les photos des signalements.

## Tests (345)

| Fichier | Nombre | Ce qui est vérifié |
|---|---|---|
| `api/tests/test_public.py` | 33 | Référentiel, filtres et recherche (400 si filtre invalide), liste à nombre de requêtes constant, carte, rejetés et corbeille invisibles au public (sauf le rejet pour son auteur), auteur anonyme jamais envoyé, commentaires masqués absents, soumission avec photos allégées, 5 photos refusées, honeypot, faux fichier image, limite anti-spam, position hors Conakry refusée, votes (pas d'auto-vote, retrait possible), commentaires (longueur, limite, suppression par l'auteur), CSRF refusé en JSON, 404 JSON pour `/api/` inconnu, pages Angular servies par Django |
| `api/tests/test_gestion.py` | 22 | Accès par rôle (visiteur, citoyen, agent de service, administrateur), superutilisateur protégé, impossible de se désactiver soi-même, désactivation puis réactivation, workflow des statuts (réouverture avec note, rejet seulement par la modération), actions proposées selon le workflow, motif obligatoire, rejet journalisé, corbeille avec journal conservé, PDF stockés hors de `/media/` et refusés aux citoyens ; lot 9 : statistiques sur une période (sans période tout est compté, une période ou une seule borne limite compteurs et répartition, date invalide refusée) |
| `api/tests/test_services.py` | 34 | File limitée au service et compteurs du périmètre affiché, lecture seule ailleurs (`hors_service`), administrateur qui agit partout, tableaux de bord (service et général), agent sans service refusé, priorité et urgence décidées par le service, transfert, masquage journalisé, booléens stricts, photo « après » obligatoire, notifications à l'auteur et aux soutiens, image piégée refusée sans être décodée, le citoyen ne choisit ni priorité ni urgence, description limitée à 3 000 caractères, sous-catégorie sensible non publiée, signalements proches, doublons, anonymat préservé dans les commentaires, notification lue seulement quand on l'ouvre (pas celle d'un autre compte, plus de « tout lire »), agent de service qui ne peut pas signaler, lien de la notification de retrait, confirmation d'une nouvelle adresse (jeton falsifié refusé), préférence emails, création d'un agent par l'administrateur, seul un superutilisateur nomme un administrateur, délais réglés par le service, alerte des retards une seule fois, transparence |
| `api/tests/test_demo.py` | 15 | Commande `generer_demo` : refusée si `DEBUG=False`, comptes des services (administrateurs et 2 ou 3 agents par service) et des citoyens avec leurs mots de passe, prises en charge cohérentes, signalements cohérents (dates, photo « après » pour chaque résolu, historique, doublons, notifications, fichiers), réponses des habitants cohérentes (photo pour chaque « non », notes de l'auteur seulement, contestés jamais confirmés), portefeuilles cohérents (points disponibles datés, aucun solde négatif, numéros vérifiés uniques), dégâts causés par un tiers (véhicule de chaque conduite dangereuse, +10 décisifs, vidéos privées), missions (envois dans la zone, bonus des seuls validés, places et objectif respectés), relance refusée puis réinitialisation et suppression, vrais comptes jamais touchés ; lot 8 : annonces (états, service, quartier), barème daté, journal d'administration rattaché au service, résumés ; lot 9 : chaque type du référentiel a sa scène dessinée, avant et après sont deux JPEG 640 × 480 différents ; **lot 11** : habitants, agents et signalements dans chaque région, noms de quartiers dans les phrases |
| `api/tests/test_verifications.py` | 12 | Réparation confirmée par les habitants : invitations, Sentinelle, une seule réponse, confirmation (tous oui ou 7 jours, commande `confirmer_resolutions`), note de l'auteur publiée, « non » sans photo refusé, contestation au tableau de bord et sur la carte, celui qui a résolu ne tranche pas, contestation confirmée (+10, rouvert) ou refusée (rien retiré), réouverture qui confirme, retrait du site, barème et badge |
| `api/tests/test_remuneration.py` | 16 | Rémunération simulée : points en attente puis disponibles, reprise, vérification du téléphone (essais comptés, un numéro par compte, jamais de code hors développement), conditions, agents exclus, annulation, validation par l'administrateur général, refus motivé, budget du mois, fiabilité, alerte « même agent » non bloquante, réglages, relevé PDF, Transparence |
| `api/tests/test_degats.py` | 13 | Dégâts causés par un tiers et conduites dangereuses : cause et vidéo à l'envoi (GPS effacé), refus (cause incomplète, date future, plaque, vidéo trop longue, trop lourde ou fausse), plaque cachée au public, vidéo privée puis publique (lecture par morceaux), sensible jamais publiée, suivi et +10 décisif une seule fois, réponse du service et masquage, conduite traitée sans photo ni vérification, dossier PDF, Transparence |
| `api/tests/test_missions.py` | 13 | Missions et signaleurs certifiés : publication et ses erreurs, conditions pour participer, mission réservée, envoi pour une mission (place, code corrigé, zone, type, repère), validation (bonus disponible, notification, journal) et refus motivé, objectif atteint, clôture, date limite, ce que voient le public, l'auteur et le service, anonymat, certification (demande, décision, attestation numérotée, suspension, retrait), × 1,5 sans cumul |
| `api/tests/test_file.py` | 25 | Lot 6 bis : proposition (seulement à un agent, l'administrateur ne prend pas), acceptation, refus (dossier bloqué jusqu'à la décision, dossier déjà pris qui reste à son agent), annulation, nettoyage à la résolution et à la désactivation ; notes (qui voit, qui corrige, suppression par l'administrateur avec notification) ; réponses types (fournies, droits, limites) ; actions groupées (réussites et échecs, une notification) ; export CSV (colonnes, pas d'identité, formules neutralisées) ; tournée et PDF |
| `api/tests/test_equipe.py` | 35 | Lot 6 : droits de l'agent, prise en charge et attribution, « Je suis sur place » (200 m, en attente → en cours, auteur prévenu une fois par 12 h), contestations tranchées par l'administrateur du service, tête de file et filtres, tableau de bord, coordonnées de l'auteur, équipe (création, identifiant, limites, désactivation), mot de passe provisoire |
| `api/tests/test_points.py` | 23 | Points des citoyens, deuxième étape : barème, quartier peu couvert, une seule fois par signalement, aucune pénalité (retrait, rejet, doublon) et anciennes pénalités rendues, fiabilité, 5 premiers qui confirment, exemplaire, niveaux par résolus, bonus de niveau, séries, badges, « Mes points », classements par période et par zone, signaleur vérifié, recalcul |
| `api/tests/test_carte_gestion.py` | 7 | Carte de gestion : refusée au visiteur et au citoyen, ouverts du service par défaut (rejetés du service visibles), « tous les services » en lecture seule sans les rejets des autres, retards, urgences et compteurs, filtres par type et par zone, administrateur, carte publique inchangée |
| `api/tests/test_compte.py` | 10 | Inscription puis activation par le lien, email en double, téléphone invalide, connexion, blocage après 5 échecs, déconnexion en POST uniquement, mot de passe oublié (même réponse pour une adresse inconnue), changement de mot de passe sans déconnexion, profil |
| `api/tests/test_revue_droits.py` | 11 | Lot 7, revue des droits : « Moi aussi » pour les habitants seulement, l'administrateur général ne signale plus, « Je suis sur place » pour les agents, « en cours » et « résolu » par l'agent (sauf service sans agent actif), réouverture par l'administrateur, badge du service sur les commentaires ; « non » encadré (moins de 200 m, motif, simple avis après 2 refus en 90 jours, transformé en contestation par le service, pause de 30 jours après 3) |
| `api/tests/test_administration.py` | 37 | Lot 8 : barème (droits, bornes, motif, seulement pour l'avenir, historique, journal) ; services (créer avec « Autre », modifier, types placés avant « Autre », type plus proposé refusé au formulaire, au moins un type, suppression d'un service jamais utilisé) ; annonces (droits par service, zone, durée, dates, quartiers prévenus, annulation, au point) ; journal (familles, service imposé à son administrateur, anonymat, curseur, CSV) ; résumé du jour et commande `resume_quotidien` (une seule fois) ; chaleur, palmarès sans « pire », Open311 (types, filtres, 404, 405, rien de privé) |
| `api/tests/test_citoyens.py` | 21 | Lot 7, citoyens : suivre et ne plus suivre, suivi d'office de l'auteur et des soutiens, comptes de service exclus, nouvelles reçues, doublon qui fait suivre l'original ; alertes de quartier (5 au plus, notification à la création, ni l'auteur ni les sensibles) ; recherche par numéro, mots et quartiers ; profil public (sans les anonymes, masquable, absent pour les services) ; « près de moi » trié par distance, quartier, « en attente ou en cours » ; agents classés par charge ; aperçu du lien pour WhatsApp et Facebook (titre, photo, quartier, statut ; rien pour un rejeté) |
| `api/tests/test_regions.py` | 18 | **Lot 11** : contour du pays, 8 régions et leurs communes, commune la plus proche, repère loin de la commune refusé, filtre par région, accueil, transparence, classement, palmarès, tableau de bord et statistiques par région, agents prévenus dans leur région, badge et quartier peu couvert par région |

Ces tests remplacent les anciens `tests.py` des applications `signalements`,
`moderation` et `rapports`, qui testaient les pages HTML supprimées.
