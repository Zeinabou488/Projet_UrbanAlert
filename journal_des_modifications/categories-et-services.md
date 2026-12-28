# Catégories, services et droits

> **Statut : validé et appliqué** (dans `main` depuis la pull request #3).
> Cette fiche est la référence des catégories, des services et des droits.
> Le tri est appliqué par la migration `signalements.0008_nomenclature_services` ;
> la base `alert` a été migrée le 15 décembre 2026 après une sauvegarde
> (`sauvegardes/`, ignoré par git).

## 1. Pourquoi refaire le tri

Les 9 anciennes catégories se chevauchaient. Un citoyen hésitait, et avec un
service par catégorie, le même problème aurait atterri chez deux services.
Le tri s'inspire de ce que traitent les plateformes de signalement en service
depuis des années (voirie, eau, électricité, propreté…), adapté à Conakry.

| Problème de l'ancien tri | Où il apparaissait |
|---|---|
| Les caniveaux sont dans **trois** catégories | « Caniveaux bouchés » (Voirie), « Caniveau malodorant » (Hygiène), « Inondation » (Environnement) |
| L'eau potable et les eaux usées sont mélangées | « Eau & Assainissement » : coupure SEG et fosse septique ensemble, alors que ce sont deux métiers |
| L'éclairage public est séparé de l'électricité | « Éclairage public » est dans Voirie |
| Les hôpitaux sont dans deux catégories | « Centre de santé fermé » (Santé) et « Hôpital en difficulté » (Services publics) |
| Le paludisme est dans Santé, mais sa cause (eau stagnante) relève de l'assainissement | « Foyer de paludisme » |
| « Services publics » mélange des bâtiments, l'état civil et les mairies | Rien de cela n'est un problème dans l'espace public |

**Règle du nouveau tri :** un problème va au service qui le répare. Chaque
catégorie correspond à un seul métier.

## 2. Les 9 catégories

| # | Catégorie | Service responsable | Vient de |
|---|---|---|---|
| 1 | Routes et voirie | Service de la voirie | Voirie & Infrastructure (sans caniveaux ni éclairage) |
| 2 | Eau potable | Service de l'eau potable | Eau & Assainissement (partie eau) |
| 3 | Électricité et éclairage public | Service de l'électricité et de l'éclairage | Électricité EDG + éclairage public |
| 4 | Assainissement et drainage | Service de l'assainissement | Eau & Assainissement (partie eaux usées) + tous les caniveaux |
| 5 | Déchets et salubrité | Service de la propreté urbaine | Hygiène & Déchets |
| 6 | Urbanisme et domaine public | Service de l'urbanisme | Bâtiments & Domaine public + bâtiments publics dégradés |
| 7 | Environnement et risques naturels | Service de l'environnement | Environnement & Catastrophes |
| 8 | Santé publique | Service de santé publique | Santé publique + hôpitaux |
| 9 | Sécurité et tranquillité publique | Service de la sécurité publique | Sécurité & Ordre public |

« Services publics » disparaît. Ses bâtiments vont en Urbanisme, ses
hôpitaux en Santé, et l'état civil sort du périmètre.

Les noms d'organismes réels (SEG, EDG) restent dans les textes d'aide, par
exemple : « Coupure d'eau (réseau SEG) ». Les services portent des noms
génériques, pour ne pas laisser croire qu'un organisme réel utilise
l'application.

## 3. Les sous-catégories

Chaque sous-catégorie a :

- un **délai cible** : au-delà, le signalement passe « en retard » ;
- une **priorité de départ** : le service peut la changer, le citoyen ne la
  choisit plus.

Chaque catégorie se termine par « Autre (à préciser) ».

### 1. Routes et voirie
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Nid-de-poule ou chaussée dégradée | 30 jours | Moyenne |
| Route en terre impraticable (boue, ravines) | 30 jours | Moyenne |
| Affaissement ou effondrement de chaussée | 3 jours | Élevée |
| Pont ou passerelle endommagé | 7 jours | Élevée |
| Trottoir dégradé ou absent | 60 jours | Faible |
| Feux tricolores en panne | 2 jours | Élevée |
| Panneau de signalisation absent ou abîmé | 30 jours | Moyenne |
| Passage piéton effacé | 60 jours | Faible |
| Ralentisseur dangereux ou non signalé | 30 jours | Moyenne |
| Carrefour ou tronçon accidentogène | 30 jours | Élevée |
| Chantier routier abandonné | 30 jours | Moyenne |
| Véhicule ou épave abandonné sur la voie | 15 jours | Faible |

### 2. Eau potable
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Coupure d'eau prolongée (réseau SEG) | 3 jours | Élevée |
| Pression faible ou eau seulement la nuit | 15 jours | Moyenne |
| Fuite sur une conduite | 7 jours | Moyenne |
| Conduite éclatée (rue inondée d'eau propre) | 2 jours | Élevée |
| Eau trouble, colorée ou malodorante | 3 jours | Élevée |
| Borne-fontaine en panne | 15 jours | Moyenne |
| Forage ou puits public en panne | 15 jours | Moyenne |
| Branchement clandestin | 30 jours | Faible |
| Compteur endommagé ou volé | 15 jours | Faible |

### 3. Électricité et éclairage public
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Coupure de courant prolongée dans le quartier | 2 jours | Élevée |
| Baisse de tension (courant faible) | 7 jours | Moyenne |
| Fils électriques tombés ou à nu | 1 jour | Élevée |
| Câbles trop bas au-dessus de la rue | 3 jours | Élevée |
| Poteau penché, cassé ou pourri | 3 jours | Élevée |
| Transformateur en panne ou en feu | 1 jour | Élevée |
| Coffret électrique ouvert | 3 jours | Élevée |
| Branchements anarchiques (« toile d'araignée ») | 30 jours | Moyenne |
| Lampadaire éteint | 15 jours | Faible |
| Lampadaire allumé en journée | 30 jours | Faible |
| Lampadaire endommagé ou volé | 30 jours | Moyenne |
| Rue sans éclairage public | 90 jours | Faible |

### 4. Assainissement et drainage
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Caniveau bouché | 7 jours | Moyenne |
| Caniveau sans dalle (trou ouvert) | 7 jours | Élevée |
| Caniveau cassé ou effondré | 15 jours | Moyenne |
| Canal de drainage obstrué | 7 jours | Élevée |
| Égout ou regard qui déborde | 3 jours | Élevée |
| Plaque d'égout manquante | 3 jours | Élevée |
| Eaux usées qui coulent dans la rue | 7 jours | Moyenne |
| Fosse septique pleine ou qui déborde | 7 jours | Moyenne |
| Vidange de fosse déversée dans la nature | 7 jours | Moyenne |
| Eau stagnante (gîte à moustiques) | 15 jours | Moyenne |
| Rue qui reste inondée après la pluie | 7 jours | Élevée |

### 5. Déchets et salubrité
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Dépôt sauvage d'ordures | 7 jours | Moyenne |
| Ordures non ramassées (passage manqué) | 3 jours | Moyenne |
| Point de collecte plein ou débordant | 3 jours | Moyenne |
| Pas de point de collecte dans le quartier | 60 jours | Faible |
| Brûlage d'ordures | 3 jours | Moyenne |
| Décharge qui déborde sur la voie | 7 jours | Élevée |
| Déchets sur une plage ou une berge | 15 jours | Faible |
| Déchets médicaux abandonnés | 2 jours | Élevée |
| Gravats et déchets de chantier | 15 jours | Faible |
| Carcasse d'animal | 2 jours | Moyenne |
| Marché insalubre | 15 jours | Moyenne |
| Toilettes publiques insalubres ou fermées | 15 jours | Faible |

### 6. Urbanisme et domaine public
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Construction sans autorisation | 30 jours | Moyenne |
| Construction sur la voie publique ou un caniveau | 30 jours | Moyenne |
| Construction en zone à risque (bord de mer, ravin, sous ligne électrique) | 15 jours | Élevée |
| Bâtiment menaçant ruine | 7 jours | Élevée |
| Occupation anarchique du trottoir (étals, kiosques) | 30 jours | Faible |
| Garage ou atelier sur la voie publique | 30 jours | Faible |
| Parking ou gare routière sauvage | 30 jours | Faible |
| Terrain ou espace public accaparé | 60 jours | Moyenne |
| Espace vert ou place publique dégradé | 60 jours | Faible |
| Équipement public dégradé (école, marché, stade) | 30 jours | Moyenne |
| Panneau publicitaire dangereux | 7 jours | Élevée |
| Chantier privé non sécurisé | 7 jours | Élevée |

### 7. Environnement et risques naturels
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Inondation de quartier (habitations touchées) | 1 jour | Élevée |
| Éboulement ou glissement de terrain | 2 jours | Élevée |
| Ravinement ou érosion du sol | 30 jours | Moyenne |
| Érosion côtière | 90 jours | Moyenne |
| Arbre tombé ou menaçant de tomber | 2 jours | Élevée |
| Coupe abusive d'arbres | 15 jours | Faible |
| Extraction illégale de sable | 15 jours | Moyenne |
| Fumées d'usine ou d'atelier | 30 jours | Moyenne |
| Rejet d'huiles de vidange ou de carburant | 7 jours | Moyenne |
| Pollution de la mer ou d'un cours d'eau | 15 jours | Moyenne |
| Feu de brousse | 1 jour | Élevée |

### 8. Santé publique
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Centre de santé fermé ou sans personnel | 7 jours | Élevée |
| Structure de santé insalubre ou sans équipement | 30 jours | Moyenne |
| Rupture de médicaments essentiels | 7 jours | Élevée |
| Vente de médicaments dans la rue | 30 jours | Moyenne |
| Cas suspects de maladie contagieuse | 1 jour | Élevée |
| Chiens errants ou morsures (risque de rage) | 7 jours | Élevée |
| Abattage clandestin d'animaux | 15 jours | Moyenne |
| Vente d'aliments avariés | 7 jours | Moyenne |

### 9. Sécurité et tranquillité publique
| Sous-catégorie | Délai cible | Priorité de départ |
|---|---|---|
| Zone d'insécurité (agressions fréquentes) | 15 jours | Élevée |
| Barrage ou racket illégal | 7 jours | Élevée |
| Vente de carburant au bord de la route | 15 jours | Moyenne |
| Nuisances sonores (bars, ateliers, haut-parleurs) | 15 jours | Faible |
| Divagation d'animaux sur la voie | 15 jours | Faible |
| Bâtiment abandonné squatté | 30 jours | Moyenne |

**Total : 102 sous-catégories**, en comptant les « Autre », contre 31 aujourd'hui.

**Signalements sensibles.** Deux sous-catégories ne sont pas publiées sur la
carte publique, pour ne pas affoler la population ni exposer qui que ce
soit :

- Cas suspects de maladie contagieuse ;
- Barrage ou racket illégal.

Seuls leur auteur, leur service et l'administrateur général les voient.
Le citoyen est prévenu avant l'envoi que son signalement ne sera pas publié.

## 4. Reprise des 31 anciennes sous-catégories

Les 9 signalements existants ont été conservés et reclassés automatiquement.
Leur échéance a été calculée à partir de leur date de création.

**À savoir :** l'urgence n'est plus choisie par le citoyen. Les 7 signalements
qui avaient été marqués « urgents » par leur auteur ont été remis à « non
urgent » par la migration ; c'est désormais au service de décider.

| Ancienne | Nouvelle |
|---|---|
| Routes dégradées | Routes › Nid-de-poule ou chaussée dégradée |
| Ponts endommagés | Routes › Pont ou passerelle endommagé |
| Caniveaux bouchés, Caniveau malodorant | Assainissement › Caniveau bouché |
| Trottoirs inaccessibles | Routes › Trottoir dégradé ou absent |
| Éclairage public défaillant | Électricité › Lampadaire éteint |
| Coupure d'eau SEG | Eau › Coupure d'eau prolongée |
| Fuite d'eau | Eau › Fuite sur une conduite |
| Eau non potable | Eau › Eau trouble, colorée ou malodorante |
| Fosse septique | Assainissement › Fosse septique pleine ou qui déborde |
| Délestage EDG | Électricité › Coupure de courant prolongée |
| Poteau électrique | Électricité › Poteau penché, cassé ou pourri |
| Fils électriques nus | Électricité › Fils électriques tombés ou à nu |
| Transformateur en panne | Électricité › Transformateur en panne ou en feu |
| Dépôt sauvage d'ordures | Déchets › Dépôt sauvage d'ordures |
| Marché insalubre | Déchets › Marché insalubre |
| Construction illégale | Urbanisme › Construction sans autorisation |
| Bâtiment dangereux | Urbanisme › Bâtiment menaçant ruine |
| Occupation illégale | Urbanisme › Construction sur la voie publique ou un caniveau |
| Inondation | Environnement › Inondation de quartier |
| Érosion | Environnement › Ravinement ou érosion du sol |
| Pollution des eaux | Environnement › Pollution de la mer ou d'un cours d'eau |
| Foyer de paludisme | Assainissement › Eau stagnante (gîte à moustiques) |
| Épidémie | Santé › Cas suspects de maladie contagieuse |
| Centre de santé fermé | Santé › Centre de santé fermé ou sans personnel |
| Hôpital en difficulté | Santé › Structure de santé insalubre ou sans équipement |
| Zone à risque | Sécurité › Zone d'insécurité |
| Barrage abusif | Sécurité › Barrage ou racket illégal |
| Accident de la route | Routes › Carrefour ou tronçon accidentogène |
| École non fonctionnelle, Mairie inaccessible | Urbanisme › Équipement public dégradé |

## 5. Les rôles

| Rôle | Qui | Comment le compte est créé |
|---|---|---|
| Citoyen | Tout habitant | Inscription sur le site, email à confirmer |
| Agent de service (terrain) | Les agents d'un service : prennent les dossiers, les traitent, vont sur place | Par l'**administrateur du service**, depuis **Gestion › Mon équipe** (identifiant `prenom.nom` et mot de passe provisoire fabriqués par le site) |
| Administrateur de service | Dirige un service et son équipe | Par l'administrateur général, depuis **Gestion › Comptes › Créer un compte** |
| Administrateur général | Au-dessus des 9 services | Seul un superutilisateur peut nommer un administrateur |

Pour créer le compte de l'administrateur d'un service : **Gestion › Tableau
de bord**, tableau « Les services », lien **Créer son compte** sur la ligne
du service (le service est déjà choisi). Le bouton **Générer** propose un
mot de passe initial solide, à transmettre en main propre : il est
**provisoire**, la personne choisit le sien à la première connexion.
L'administrateur du service crée ensuite ses agents depuis **Mon équipe**.
Détail du lot 6 : [roles-et-file.md](roles-et-file.md).

## 6. Qui peut faire quoi

| Action | Citoyen | Agent d'un service | Administrateur de service | Administrateur général |
|---|---|---|---|---|
| Signaler | Oui | **Non** (voir plus bas) | **Non** | **Non** (lot 7) |
| Commenter | Oui | Oui, avec le badge du service (lot 7) | Oui, avec le badge du service | Oui, avec le badge « Administration UrbanAlert » |
| Soutenir (« Moi aussi ») | Oui, pas le sien | **Non** (lot 7) | **Non** | **Non** |
| Suivre un signalement, alertes de quartier, profil public (lot 7) | Oui | — | — | — |
| Voir tous les signalements publics | Oui | Oui | Oui | Oui |
| Voir les signalements sensibles | Les siens | Ceux de son service | Ceux de son service | Tous |
| Notifications « nouveau signalement » et « en retard » | — | Sa catégorie ; les retards de ses dossiers | Sa catégorie | Récapitulatif des retards |
| « Je m'en occupe » | — | Dossiers libres (ni proposés ni refusés) | **Non** (lot 6 bis) | **Non** |
| « Je suis sur place » | — | Dossiers libres ou les siens | **Non** (lot 7) | **Non** |
| Confier un dossier à un agent (l'agent accepte ou refuse) | — | Accepter ou refuser ce qu'on lui propose | Son service | Tous |
| Notes de l'équipe sur un dossier | — | Écrire ; corriger et supprimer les siennes | Écrire ; supprimer celles des autres (l'auteur est prévenu) | Pareil, partout |
| Réponses types | — | S'en servir | Les modifier pour son service | Pour tous les services |
| Feuille de tournée, export CSV | — | Oui | Oui | Oui |
| En cours, résolu (photo « après ») | — | Dossiers libres ou les siens | **Non** : le dossier est confié à un agent ; possible seulement si le service n’a aucun agent actif (lot 7) | Pareil |
| Rouvrir un « résolu » | — | — | Sa catégorie | Toutes |
| Remettre en attente, rejet, suppression, priorité, urgence | — | — | Sa catégorie | Toutes |
| Transférer à un autre service | — | — | Oui, avec un motif | Oui |
| Marquer comme doublon | — | — | Sa catégorie | Toutes |
| Masquer un commentaire (motif obligatoire) | — | — | Sur sa catégorie | Partout |
| Trancher une contestation de « résolu » | — | — | Sauf s'il l'a résolu lui-même | Oui |
| Coordonnées de l'auteur | — | Des dossiers qu'il a, sauf anonyme | Oui, sauf anonyme | Oui |
| Délais, statistiques, rapports, missions | — | — | Ceux de sa catégorie | Tous |
| Marquer une sous-catégorie « sensible » | — | — | — | Oui |
| Créer et gérer les agents | — | — | Ceux de son service | Tous |
| Créer et gérer les comptes | — | — | — | Oui |
| Services : créer, modifier, supprimer un service jamais utilisé ; ajouter, renommer ou ne plus proposer un type de problème (lot 8) | — | — | — | Oui |
| Annonces de travaux : publier, modifier, annuler (lot 8) | Voir et être prévenu (alertes de quartier) | Voir | Son service | Tous |
| Journal complet et résumé de la veille (lot 8) | — | — | Tout son service | Toute la plateforme |
| Barème des points et réglages de la rémunération (lot 8) | — | — | — | Oui |
| Carte de chaleur, palmarès des quartiers (lot 8) | Oui | Oui | Oui | Oui |

Un compte de service **suit et traite** les signalements, il n'en crée pas :
le bouton « Signaler » et « Mes signalements » n'apparaissent pas pour lui,
les adresses `/signaler` et `/mes-signalements` le renvoient vers l'espace de
gestion, et le serveur refuse l'envoi (403). Un agent qui constate un
problème hors de son travail le signale avec un compte citoyen personnel.

Depuis le lot 8, l'administrateur général peut **créer un nouveau service**
(page Services) : il reçoit d'office le type « Autre (à préciser dans la
description) ». Un type de problème qui n'est **plus proposé** disparaît
du formulaire « Signaler », ses signalements restent. Détail :
[administration.md](administration.md).

Chaque service a son espace de gestion : tableau de bord, file de traitement,
retards, statistiques et rapports PDF, limités à sa catégorie. Les
signalements des autres services restent consultables en lecture seule
(bouton « Mon service / Tous les services » dans la file). Toute tentative
d'agir hors de son service est refusée par le serveur (code `hors_service`).

## 7. Parcours d'un signalement

1. **Le citoyen signale.** Il ne choisit ni la priorité ni l'urgence. Le
   formulaire lui indique le service destinataire et son délai. Dès que la
   position est posée, le site lui montre les signalements ouverts de la même
   catégorie à moins de 100 m : il peut les soutenir au lieu de créer un
   doublon.
2. **Le service est prévenu** (notification sur le site et email). La
   priorité de départ et l'échéance viennent de la sous-catégorie.
3. **Le service traite** : « en cours », priorité et urgence, transfert si la
   catégorie est mauvaise (le délai repart de zéro), doublon (l'auteur et les
   soutiens sont reportés sur l'original) ou rejet avec motif.
4. **Le service clôture** avec une photo « après », obligatoire pour passer à
   « résolu ». Elle est publiée à côté de la photo d'origine.
5. **Le citoyen est prévenu à chaque étape**, y compris rejet, suppression
   (avec le motif, visible dans l'onglet « Retirés » de « Mes
   signalements »), transfert, doublon et nouveau commentaire. Les personnes
   qui ont soutenu le signalement sont prévenues de sa résolution.
6. **Au-delà de l'échéance**, le signalement passe « en retard » (en rouge
   dans la file et le tableau de bord). La commande `alerter_retards`, à
   lancer une fois par jour, prévient le service (une seule fois par
   signalement) et envoie un récapitulatif aux administrateurs.

## 8. Délais

Page **Gestion › Délais** : pour chaque sous-catégorie, le délai cible en
jours (1 à 365) et la priorité de départ. Un agent règle ceux de sa
catégorie, l'administrateur général tous. Un changement s'applique aux
nouveaux signalements ; les échéances déjà fixées ne bougent pas.

## 9. Transparence

Page publique **Transparence** (lien dans le menu), sur 30 jours, 3 mois,
12 mois ou depuis le début :

- **vue d'ensemble** : signalements, taux de résolution, délai moyen, part
  résolue dans les délais, retards en cours ; faux « résolus » démasqués
  par les habitants et note moyenne des auteurs (lot 3) ;
- **par service** : signalés, résolus, délai moyen, dans les délais, en
  retard, faux « résolus », note des habitants (voir
  [reparation-confirmee.md](reparation-confirmee.md)) ;
- **par région** (lot 11) : les 8 régions, puis les communes de celle
  choisie, avec un lien vers leurs signalements.

Les signalements rejetés n'y sont pas comptés. Les sensibles comptent dans les
totaux (le service doit en rendre compte) mais ne sont jamais détaillés.
