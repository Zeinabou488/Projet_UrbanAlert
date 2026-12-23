# Administration (lot 8)

Branche `administration`, partie de `main` après la pull request #16,
fusionnée dans `main` le 23 décembre 2026 (pull request #17).
Contenu prévu par la feuille de route pour le lot 8 : page des services,
annonces de travaux, carte de chaleur et palmarès des quartiers, journal
complet, réglages des points, export Open311 (Q26). Réponses d'Ibrahima
du 23 décembre 2026 (Q29 à Q32 de la feuille de route) :
l'administrateur général peut **aussi créer un service** ; un nouveau
barème ne vaut **que pour l'avenir** ; l'administrateur d'un service
**voit tout ce qui concerne son service** (fil et résumé : qui a pris
quel signalement, etc.) ; carte de chaleur et palmarès **pour tout le
monde** (habitants, agents, administrateurs).

**Après le `git pull` : sauvegarde, `migrate`, `npm run build`.** Une
nouvelle application (`travaux`) et cinq migrations, toutes des ajouts :
`points/0007_bareme_des_points` (crée le barème d'origine),
`moderation/0012_journal_complet` (rattache chaque ligne du journal à son
service), `signalements/0016_type_de_probleme_actif`,
`notifications/0010_travaux_et_resume`, `travaux/0001_initial`.
Pour retrouver la démonstration : `python manage.py generer_demo --reinitialiser`.

## 1. Qui fait quoi (Q18)

| Page | Agent | Administrateur de service | Administrateur général |
|---|---|---|---|
| Travaux annoncés (gestion) | voit | **publie, modifie, annule** pour son service | tout, pour tous les services |
| Journal | — | **tout son service** | toute la plateforme, filtre par service |
| Services | — | — | **crée, modifie, supprime** |
| Réglages des points | — | — | **barème et rémunération** |
| Carte de chaleur, palmarès | oui | oui | oui (et tous les habitants) |

## 2. Page Services (administrateur général)

Menu de gestion › **Services**. Une carte par service (nom, couleur,
icône, nombre de types, d'agents et de signalements), puis « Gérer » :

| Action | Règle |
|---|---|
| **Créer un service** | Nom, nom du service (« Service de la voirie »), couleur, icône parmi 26, **au moins un type de problème**. Le type « **Autre (à préciser dans la description)** » est ajouté tout seul, en dernier |
| Modifier | Nom, nom du service, couleur, icône, description |
| **Types de problèmes** | Ajouter (placé avant « Autre »), renommer, délai et priorité par défaut, **Sensible** (jamais public), **Sans réparation** (ex. vente de carburant au bord de la route) |
| **Ne plus proposer un type** | Le type disparaît du formulaire « Signaler » mais **ses signalements restent** ; un service garde toujours au moins un type proposé. Envoyer un type retiré est refusé : « Ce type de problème n'est plus proposé : choisissez-en un autre. » |
| Supprimer un service | **Seulement s'il n'a jamais servi** (aucun signalement, compte, mission ni annonce) ; sinon, on retire ses types |

Chaque changement est écrit au journal (famille « Administration »).

## 3. Annonces de travaux

Les services préviennent **avant** que les habitants signalent : travaux,
coupure d'eau, coupure d'électricité, route fermée ou déviation, collecte
ou nettoyage, autre.

| Où | Ce qu'on voit |
|---|---|
| **Gestion › Travaux annoncés** | « Nouvelle annonce » : nature, titre, ce qui change pour les habitants, début et fin, repère lisible, **zone en cercle sur la carte** (50 m à 3 km), quartiers à prévenir, types de problèmes concernés (aucun = tous ceux du service). Modifier, **annuler avec un motif** (5 caractères au moins) |
| **Page publique `/travaux`** | Annonces en cours et à venir, filtre par service, carte des zones. Lien dans le menu mobile et le pied de page |
| **Carte publique** | Case « Travaux annoncés » : les zones en cercle, lien vers la liste |
| **Formulaire « Signaler »** | Repère placé dans une zone de travaux (en cours ou commençant dans les 3 jours, du même service et du même type) : encadré « **Des travaux sont annoncés ici** » ; le service est déjà au courant, on peut signaler quand même |
| **Notifications** | Les habitants abonnés aux **alertes de quartier** (lot 7) des quartiers choisis sont prévenus à la publication et à l'annulation (pas d'email) |

Règles : centre dans Conakry, **90 jours au plus**, début passé d'un jour
au plus, fin jamais passée, 15 quartiers au plus.

## 4. Journal complet

Menu de gestion › **Journal**. Un seul fil, du plus récent au plus ancien,
groupé par jour, qui rassemble :

| Famille | Contenu |
|---|---|
| **Modération** | Statuts, rejets, retraits, doublons, transferts, contestations tranchées |
| **Équipe** | Prises en charge (**quel agent a pris quel signalement**), « Je suis sur place », réponses du service, notes internes, missions |
| **Administration** | Comptes et agents (le mot de passe provisoire n'est jamais écrit), délais, services et types, barème, réglages, paiements, certifications, annonces de travaux |
| **Habitants** | Nouveaux signalements, commentaires, confirmations, vérifications |

- Filtres : famille, service (administrateur général), compte,
  numéro de signalement, du… au… ; « Voir les plus anciens » charge la
  suite ; **export CSV** (5 000 lignes au plus).
- L'administrateur d'un service voit **tout son service**, rien d'autre.
- L'auteur d'un signalement anonyme reste caché, sauf pour
  l'administrateur général.

**Résumé de la veille** en tête de page, et chaque matin dans les
notifications : nouveaux signalements (dont urgences), prises en charge
par agent, passés « en cours », résolus par agent, rejetés, « non » des
habitants, commentaires ; puis l'état du moment (ouverts, en retard, sans
personne, urgences ouvertes). Envoi par la commande
`python manage.py resume_quotidien` (à lancer chaque matin ;
`--simulation` pour voir sans envoyer, `--jour AAAA-MM-JJ` pour un autre
jour ; jamais deux fois le même résumé).

## 5. Réglages des points (administrateur général)

Menu de gestion › **Réglages des points**.

**Barème** : dix montants modifiables (0 à 500 points), avec un motif.

| Gain | Barème d'origine |
|---|---|
| Problème résolu, gravité faible / moyenne / élevée | 10 / 25 / 50 |
| En plus si c'était une urgence | 25 |
| Signalement jugé exemplaire | 5 |
| Chacun des 5 premiers qui ont confirmé | 1 |
| Réparation vérifiée, photo à l'appui | 3 |
| Faux « résolu » démasqué | 10 |
| Signalement décisif (responsable du dégât identifié) | 10 |
| Série de 4 semaines avec un problème résolu | 20 |

**Seulement pour l'avenir (Q30)** : chaque version a sa date d'entrée en
vigueur ; un gain est calculé avec le barème **du jour où il est gagné**
(résolution, vérification…). Les points déjà gagnés ne changent jamais.
L'historique montre chaque version, qui l'a faite, pourquoi, et ce qui a
changé.

**Rémunération** : valeur du point, seuil de demande, budget, fiabilité
minimum, réunis ici avec le barème (la page Paiements garde aussi son
bouton « Réglages »).

## 6. Carte de chaleur et palmarès (pour tout le monde)

- **Carte publique** : bouton « Repères / Carte de chaleur », avec les
  mêmes filtres (statut, urgences, services). Du jaune pâle (peu) au brun
  (beaucoup) ; une urgence et les confirmations pèsent un peu plus.
- **Carte de la gestion** : « Affichage : Repères / Chaleur », avec les
  filtres de la page (son service ou tous, état, type, priorité).
- **Page Transparence › Palmarès des quartiers**, selon la période choisie :
  **les plus mobilisés** (signalements, confirmations, vérifications),
  **les mieux réparés** (part des résolus, 5 signalements au moins),
  **réparés le plus vite** (délai médian, 3 résolus au moins). Cinq
  quartiers par liste. **Jamais de « pire quartier »** : on montre ce qui
  marche.

## 7. Export Open311 (Q26)

Format standard d'échange des signalements urbains (GeoReport v2), en
lecture seule, pour des outils comme « AG Clic » de l'AGEROUTE :

| Adresse | Contenu |
|---|---|
| `/api/open311/v2/discovery.json` | Description du service |
| `/api/open311/v2/services.json` | Types de problèmes proposés et non sensibles (groupe = service) |
| `/api/open311/v2/requests.json` | Signalements publics ; filtres `service_code`, `status` (open, closed), `start_date`, `end_date`, `service_request_id` ; 90 derniers jours par défaut, 1 000 au plus |
| `/api/open311/v2/requests/<numéro>.json` | Un signalement |

Rien de privé : aucun nom de compte, ni plaque, ni vidéo, ni signalement
sensible ou rejeté ; la première photo seulement. Pas d'envoi de
signalement par Open311 (réponse 405).

## 8. Données de démonstration

`generer_demo` ajoute maintenant :

- **10 annonces de travaux** (4 en cours, 3 à venir, 2 terminées,
  1 annulée avec son motif), placées de préférence dans des quartiers
  suivis : les habitants abonnés reçoivent la notification ;
- une **deuxième version du barème**, entrée en vigueur cinq semaines
  avant la fin (vérification 3 → 5, série 20 → 25) : les gains d'avant
  gardent l'ancien barème ;
- environ **55 lignes d'administration** au journal (agents ajoutés,
  délais réglés, missions publiées et clôturées, annonces) ;
- le **résumé de la veille** reçu ce matin par chaque administrateur de
  service.

`--supprimer` retire aussi ces annonces, ces lignes et ce barème.

## 9. Corrections faites en vérifiant dans le navigateur

- Carte de chaleur invisible : la règle générale « `max-width: 100%` » des
  images écrasait le canevas à 0 pixel dans la carte. Taille fixée.
- Chaleur trop vite saturée : l'intensité est maintenant ramenée au point
  le plus chaud de la vue (dégradé lisible du clair au foncé).
- Formulaire d'annonce qui débordait de la fenêtre : nouvelle fenêtre
  « large » (820 pixels) pour les formulaires sur deux colonnes.
- Chiffres du palmarès sortis des cartes (classe déjà utilisée ailleurs
  dans la page) ; virgules précédées d'une espace ; « Travaux publiée »
  devenu « Annonce publiée (travaux) ».

## 10. Tests

- `api/tests/test_administration.py` : **37 tests** (barème 6, services 9,
  travaux 7, journal 7, résumé 2, chaleur, palmarès et Open311 6).
- `api/tests/test_demo.py` : un test de plus pour les données du lot 8.
- Suite complète : **320 tests** Django, **47 tests** Angular.
- Vérifié dans le navigateur (comptes de démonstration, sur le poste) :
  carte de chaleur publique et de gestion, travaux (liste publique, gestion,
  fenêtre de création sans l'envoyer), journal et résumé, palmarès,
  encadré « Des travaux sont annoncés ici » du formulaire.
- **Pas vérifié dans le navigateur** : les pages Services et Réglages des
  points, réservées à l'administrateur général (aucun compte de
  démonstration de ce rôle) ; leurs adresses de l'API sont couvertes par
  les tests.
