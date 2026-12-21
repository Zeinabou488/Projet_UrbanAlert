# Rémunération simulée des citoyens (lot 4)

Branche `remuneration-simulee`, fusionnée dans `main` le 21 décembre 2026
(pull request #11). Règles validées par
Ibrahima le 19 décembre 2026 (feuille de route, lot 4, questions Q12 à Q15).

**Tout est simulé, en local.** Aucun argent n'est versé, aucun SMS n'est
envoyé et aucun service extérieur (Orange Money, MTN MoMo) n'est appelé. Un
paiement validé reçoit une référence d'essai `SIM-…`. La mention « Paiement
simulé : aucun argent réel n'est versé » figure sur chaque écran, chaque
notification et chaque relevé.

## Les règles

| Élément | Règle |
|---|---|
| Portefeuille | Points **en attente** (réparation pas encore confirmée par les habitants) et points **disponibles** (payables) |
| Valeur | 1 point = **10 GNF**, réglable par l'administrateur général |
| Seuil | Une demande porte sur **500 points au moins** (5 000 GNF), et jamais plus que les points disponibles |
| Fréquence | À tout moment, **une seule demande en attente** à la fois |
| Moyens | **Crédit téléphonique**, **Orange Money**, **MTN MoMo** (au numéro vérifié du compte) ou **don à la cagnotte d'un quartier** (au choix du citoyen) |
| Conditions (Q13) | Email confirmé ; **téléphone vérifié** par un code ; **fiabilité d'au moins 80 %** (tant qu'elle n'est pas mesurée, moins de 5 signalements jugés, elle ne bloque pas) |
| Validation (Q14) | Par **l'administrateur général** seulement : payée (simulé) ou **refusée avec un motif** envoyé au citoyen. Un refus rend aussitôt les points |
| Budget | **Enveloppe mensuelle** réglable (1 000 000 GNF par défaut). Épuisée, une demande ne peut plus être payée : elle attend le mois suivant |
| Fraude (Q15) | **Un numéro vérifié = un seul compte** ; demande impossible (et paiement bloqué) si la fiabilité passe sous 80 % ; **aucun plafond de points par jour** ; alerte « **toujours le même agent** » pour l'administrateur, **sans rien bloquer** |
| Relevé | **Relevé PDF mensuel** pour chaque citoyen |
| Transparence | **Total versé chaque mois** sur la page Transparence, avec les dons aux cagnottes |

## Points en attente ou disponibles

Chaque ligne de l'historique des points a maintenant une **date de
disponibilité** :

- un bonus sans signalement (niveau, série) est disponible **tout de suite** ;
- un **faux « résolu » démasqué** (+10) aussi : le service a déjà tranché ;
- un gain lié à un signalement (résolution, confirmations, exemplaire,
  vérification) reste **en attente** jusqu'à ce que les habitants
  **confirment la réparation** (lot 3 : 7 jours au plus). La confirmation
  le rend disponible ;
- une **reprise** (signalement retiré du site) compte tout de suite, et les
  gains en attente qu'elle annule aussi : rien ne reste bloqué ;
- **une fois disponibles, des points le restent**, même si le signalement
  est rouvert ensuite.

Le portefeuille affiche : **disponibles** (moins ce qui est déjà payé ou
demandé), **en attente**, **demandés** et **déjà payés**. Le total des points
(classement, niveaux) ne change pas : payer ne fait pas reculer au
classement.

Si un signalement déjà payé est retiré du site, le solde disponible peut
passer sous zéro : il s'affiche à 0 et les gains suivants comblent d'abord
ce manque. L'administrateur voit alors « Ses points disponibles ne couvrent
plus la demande ».

## Vérification du téléphone

1. Le citoyen indique son numéro (`620000000` ou `+224 620 00 00 00`) ; le
   numéro du profil est proposé d'office.
2. Un code à 6 chiffres est créé. **En local, il s'affiche à l'écran dans une
   bulle « SMS simulé »** ; en production, il faudra une passerelle SMS.
3. Le code est valable **10 minutes** et **5 essais** ; un nouveau code
   au plus toutes les minutes. Seule une empreinte du code est gardée en base.
4. Code juste : le numéro devient celui du compte, **vérifié**. Un numéro
   déjà vérifié sur un autre compte est refusé (contrainte en base).
5. Changer de numéro dans le profil retire la vérification.

Le réglage `SMS_SIMULES` (vrai par défaut seulement quand `DEBUG=True`)
autorise l'affichage du code. **Hors du poste de développement, l'API ne
renvoie jamais le code** : la vérification répond « L'envoi de SMS n'est pas
encore disponible ».

## Demande, validation, refus

- **Citoyen** : choisit le nombre de points (curseur, tout le disponible
  proposé), le moyen, et pour une cagnotte la commune puis le quartier ;
  confirme dans une fenêtre qui rappelle le montant. Il peut **annuler** sa
  demande tant qu'elle n'est pas traitée.
- **Administrateur général** (menu **Gestion › Paiements**) : les demandes à
  traiter, les plus anciennes d'abord. Pour chacune : citoyen, niveau,
  montant, moyen et numéro complet, fiabilité, points disponibles après
  paiement, en attente, déjà reçus.
  - **Alerte** (fond ambre) : « 5 de ses 5 problèmes résolus l'ont été par le
    même agent (…). À vérifier, rien n'est bloqué. » Elle apparaît à partir
    de 5 problèmes résolus, si au moins 75 % ont été marqués « résolu » par
    le même compte.
  - **Blocages** (fond rouge) : budget du mois épuisé (« la demande attendra
    le mois prochain »), fiabilité tombée sous le minimum (« ne peut qu'être
    refusée »), numéro plus vérifié, compte désactivé, points qui ne couvrent
    plus la demande. Le bouton **Payer (simulé)** est alors grisé.
  - **Refuser** ouvre une fenêtre avec un motif obligatoire.
- Le citoyen reçoit une notification « Votre paiement a été effectué
  (simulé) » avec la référence (ex. `SIM-OM-202612-00042`), ou « Demande de
  paiement refusée » avec le motif. Les administrateurs reçoivent « Demande
  de paiement de … » à chaque nouvelle demande.
- La valeur du point et le montant sont **figés à la demande** : changer la
  valeur ne modifie pas les demandes déjà envoyées.

## Réglages

Bouton **Réglages** de la page Paiements (administrateur général) : valeur
d'un point (1 à 1 000 GNF), seuil (50 points au moins), budget mensuel,
fiabilité minimum (0 à 100 %). Qui a modifié et quand est affiché. Les
réglages sont aussi visibles dans l'administration Django.

## Relevé PDF mensuel

Page « Mon portefeuille », bloc **Relevés mensuels** : choisir un mois (du
premier point gagné à aujourd'hui) puis **Télécharger**. Le PDF contient le
bandeau « Paiement simulé », le mois en bref (points gagnés, devenus
disponibles, paiements reçus, soldes du jour), chaque mouvement de points
avec son état (« Disponible le … » ou « En attente ») et chaque demande de
paiement avec son état, son motif ou sa référence. Le numéro est masqué
(`620 •• •• 56`).

## Page Transparence

Nouveau bloc **Argent versé aux citoyens** : total versé, dont dons aux
cagnottes, nombre de citoyens payés ; graphique du montant versé chaque
mois sur un an (crédit et mobile money en vert, dons en bleu rayé, montant
au survol) ; les 5 cagnottes de quartier les plus soutenues. Ajouté à
« Comment lire ces chiffres ».

## Écrans

| Où | Quoi |
|---|---|
| **Mon portefeuille** (`/portefeuille`, citoyens) | Bandeau « Paiement simulé » ; montant disponible en GNF en grand, barre des points (disponibles, en attente, demandés, payés) ; conditions cochées ou non, avec leur explication ; vérification du téléphone ; formulaire de demande ; demande en attente avec **Annuler** ; relevés PDF ; historique des demandes (montant, moyen, état, référence, motif de refus) |
| Menu du compte et menu mobile | Lien **Mon portefeuille** (citoyens) ; pied de page aussi |
| « Mes points » (profil) | Lien **Mon portefeuille** à côté de « Voir le classement » |
| **Gestion › Paiements** (administrateur général) | Budget du mois (reste, versé, demandé), jauge, onglets À traiter / Payées / Refusées / Annulées / Toutes, demandes avec alertes et blocages, Payer / Refuser, Réglages |
| Transparence | Bloc « Argent versé aux citoyens » |
| Notifications | Icône billet pour les paiements |

## API

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/api/portefeuille/` | Soldes, réglages publics, conditions, `peut_demander`, téléphone, moyens, demande en cours, `budget_epuise`, 30 dernières demandes, mois des relevés |
| POST | `/api/portefeuille/telephone/code/` | `{"telephone"}` → `code_simule` (seulement si `SMS_SIMULES`, sinon 503) |
| POST | `/api/portefeuille/telephone/verifier/` | `{"code"}` → portefeuille |
| POST | `/api/portefeuille/demandes/` | `{"points", "moyen", "quartier"}` → portefeuille (400 avec la condition manquante) |
| POST | `/api/portefeuille/demandes/<id>/annulation/` | Annule sa demande en attente |
| GET | `/api/portefeuille/releve/?mois=AAAA-MM` | Relevé PDF (404 pour un mois sans relevé) |
| GET | `/api/gestion/paiements/?etat=&page=` | Administrateur général : réglages, budget du mois, compteurs, demandes (alertes, blocages, soldes) |
| POST | `/api/gestion/paiements/<id>/` | `{"decision": "valider" \| "refuser", "motif"}` |
| POST | `/api/gestion/paiements/reglages/` | `{"valeur_point", "seuil_points", "budget_mensuel", "fiabilite_minimum"}` |

Les agents reçoivent 403 sur les routes de gestion des paiements, et un
portefeuille « Réservé aux citoyens ». La Transparence porte un bloc
`remuneration`. La session et les fiches de comptes portent
`telephone_verifie`.

## Base de données (4 migrations)

| Migration | Contenu |
|---|---|
| `points/0004_points_disponibles` | `disponible_le` sur chaque ligne de points, avec la reprise de l'historique existant (bonus et faux « résolus » à leur date, gains des réparations confirmées à la confirmation, reprises à leur date, le reste en attente) |
| `utilisateurs/0007_telephone_verifie` | `telephone_verifie` ; contrainte « un numéro vérifié, un seul compte » ; table des codes de vérification (empreinte, expiration, essais) |
| `remuneration/0001_initial` | Nouvelle application `remuneration` : réglages (une seule ligne) et demandes de paiement (points, valeur du point, montant, moyen, numéro ou quartier, état, décision, motif, référence). Contraintes : une seule demande en attente par citoyen, montant = points × valeur |
| `notifications/0004_type_paiement` | Type de notification « paiement » |

Les demandes sont visibles en lecture seule dans l'administration Django.

## Données de démonstration

`generer_demo` vérifie le téléphone de la plupart des citoyens (numéros
`62…` chez Orange, `66…` chez MTN), date les points disponibles comme le
site (à la confirmation des réparations), puis simule les demandes mois
après mois sur les points disponibles à ce moment-là : payées ou refusées
quelques jours plus tard, et quelques demandes récentes encore à traiter.
Les réglages du site ne sont pas modifiés. Les citoyens gagnent en moyenne
peu de points : sur 5 mois, seuls quelques-uns dépassent 500 points, donc
les paiements sont rares, comme ils le seraient en vrai.

## Tests

- `api/tests/test_remuneration.py` (16 tests) : points en attente jusqu'à la
  confirmation puis disponibles pour de bon ; une reprise libère ce qu'elle
  annule ; vérification du téléphone (code, essai compté, un numéro par
  compte, profil modifié) ; code expiré ou trop d'essais ; aucun code
  renvoyé hors développement ; conditions d'une demande ; agents exclus ;
  annulation ; validation par l'administrateur général seulement (référence
  `SIM-`, notification, soldes) ; refus avec motif ; budget épuisé puis
  nouveau mois ; fiabilité tombée ; alerte « même agent » sans blocage ;
  réglages ; relevé PDF ; total versé sur la Transparence.
- `api/tests/test_demo.py` : portefeuilles de la démo cohérents (aucun solde
  négatif, une demande en attente au plus, numéros vérifiés uniques).
- Angular : `pages/compte/portefeuille.spec.ts` (2 tests : pas de formulaire
  sans téléphone vérifié, code du SMS simulé affiché, demande sous le seuil
  impossible) et `pages/gestion/paiements.spec.ts` (3 tests : alerte non
  bloquante, blocage qui grise « Payer », refus avec motif obligatoire).

Un défaut trouvé par les tests et corrigé avant la livraison : le refus
d'un mauvais code annulait aussi l'essai compté, les essais étaient donc
illimités. Le refus est maintenant levé après l'enregistrement de l'essai.

## Vérifié dans le navigateur

Avec les comptes de démonstration : demande d'un don à la cagnotte de Kipé
(ibraae), vérification d'un numéro avec un mauvais code puis le bon
(ibraat), téléchargement du relevé PDF, bloc de la page Transparence,
portefeuille sur téléphone. La page **Gestion › Paiements** est réservée à
l'administrateur général : elle est couverte par les tests (API et Angular)
mais n'a pas été ouverte dans le navigateur, faute de compte administrateur
de test.

## Après le `git pull`

```bash
cd UrbanAlert && python manage.py migrate && cd ..
cd frontend && npm run build && cd ..
```

La migration classe tout l'historique existant en points en attente ou
disponibles : rien à recalculer. Pour la démo : `python manage.py
generer_demo --reinitialiser`.

## Fichiers

- Règles : `UrbanAlert/remuneration/` (nouvelle application : `models.py`,
  `services.py`, `releve.py`, `admin.py`), `points/services.py`
  (`disponible_des_maintenant`, `liberer`, `ecrire`),
  `interactions/verifications.py` (la confirmation libère les points),
  `utilisateurs/services.py` (code du téléphone), `utilisateurs/models.py`,
  `utilisateurs/forms.py`, `UrbanAlert/settings.py` (`SMS_SIMULES`).
- API : `api/vues_remuneration.py` (nouveau), `api/urls.py`,
  `api/vues_publiques.py` (Transparence), `api/serialiseurs.py`.
- Démo : `signalements/management/commands/generer_demo.py`,
  `_textes_demo.py` (motifs de refus).
- Interface : `pages/compte/portefeuille.ts` (nouveau),
  `pages/gestion/paiements.ts` (nouveau), routes, menus, « Mes points »,
  Transparence, notifications, icônes (portefeuille, billet, cagnotte,
  mobile), `core/modeles.ts`, `core/api.ts`.
