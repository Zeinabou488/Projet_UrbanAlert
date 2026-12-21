# Feuille de route : fonctionnalités à ajouter

Analyse du 19 décembre 2026, **relue et corrigée par Ibrahima le même
jour**. Cette fiche dit ce qui est **validé**, ce qui est **retiré** et ce
qui est **fait**. Les 19 questions ouvertes ont reçu leur réponse le
19 décembre : Ibrahima a pris **toutes mes propositions** (§ « Questions
répondues »). Tout reste **local** : aucun
hébergement, service payant ni argent réel. L'audit de sécurité est mis de
côté pour l'instant.

Elle est réécrite à chaque décision et à chaque lot terminé.

## Ordre de travail validé

Lots 1, 2 et 3 (faits), lot 4 (fait, pull request #11 à relire), puis lots 5 à 9.

| Lot | Contenu | État |
|---|---|---|
| 1 | Carte de gestion | ✅ Fusionné dans `main` (pull request #8) |
| 2 | Points, deuxième étape : fiabilité, nouveaux gains, niveaux, badges, classements | ✅ Fusionné dans `main` (pull request #9) |
| 3 | Réparation confirmée par les habitants, contestation d'un faux « résolu » | ✅ Fusionné dans `main` (pull request #10) |
| 4 | Rémunération simulée | ✅ Fait sur la branche `remuneration-simulee` (pull request #11, à relire) |
| 5 | Missions et signaleurs certifiés | À faire |
| 6 | Rôles (administrateur de service, agent) et file de travail des agents | À faire |
| 7 | Citoyens : profil public, alerte de quartier, suivi, recherche, partage, recherche près de soi, position automatique | À faire |
| 8 | Administration : services, annonces de travaux, carte de chaleur, journal, réglages des points | À faire |
| 9 | Design | À faire |

## Règle générale sur les points (décidée par Ibrahima)

- **On ne retire jamais de points** : un rejet ne coûte rien, il fait
  seulement disparaître le signalement du site.
- Les nouveaux gains sont **baissés** : 10 devient 5, 5 devient 3, 3 et 2
  deviennent 1.

## Lot 1 : carte de gestion ✅

Fusionnée dans `main` (pull request #8). Détail dans
[frontend-angular.md](frontend-angular.md) § 6.

## Lot 2 : points, deuxième étape ✅

Fusionné dans `main` (pull request #9) : détail complet dans
[points-et-niveaux.md](points-et-niveaux.md). Colonne « État » : ✅ fait,
⏳ dépend d'un autre lot.

| N° | Décision | État |
|---|---|---|
| 2 | **Fiabilité en %** à côté du niveau : résolus ÷ (résolus + rejetés + retirés), affichée à partir de 5 signalements jugés. Validée **à l'essai** : on la retire si le résultat ne plaît pas | ✅ |
| 3 | **Confirmer un problème** (« Moi aussi je l'ai vu ») : seuls les **5 premiers** à confirmer gagnent des points, quand le problème est résolu. Pas de limite par jour. Montant : Q2 | ✅ 1 point (Q2) |
| 4 | **Doublon** : ne rapporte rien et ne coûte rien. Le doublon est retiré du site public et relié à l'original ; l'auteur reçoit un seul message : « déjà signalé, pensez à regarder la carte avant de signaler » (Q9). L'auteur d'un doublon ne compte pas parmi les 5 premiers qui confirment | ✅ message (Q9) ; hors fiabilité |
| 4 bis | **Chercher avant de signaler** : filtrer les signalements en attente ou en cours par quartier et « près de moi » (Q10) | ⏳ lot 7 |
| 5 | ~~Points quand d'autres signalent le même problème après soi~~ : **retiré** | — |
| 6 | **Vérifier une réparation** (répondre « oui, c'est réparé » avec une photo prise sur place, lot 3) : 3 points (Q3) | ✅ lot 3 |
| 7 | **Démasquer un faux « résolu »** : **10 points** si la contestation est confirmée (méthode au lot 3, Q4) | ✅ lot 3 |
| 8 | **Signalement exemplaire** (bouton de l'agent) : **5 points** | ✅ |
| 9 | **Quartier peu couvert** (moins de signalements que la moyenne de la ville sur 30 jours) : points × 1,5 | ✅ |
| 10 | **Série** : un signalement résolu chaque semaine pendant 4 semaines de suite : **20 points** | ✅ |
| 11 | **Rejet** : ne coûte **rien** | ✅ (et retrait : 0, Q5) |
| 12 | ~~Vigilant : 5 photos au lieu de 3~~ : **retiré** | — |
| 13 | **Sentinelle** : sa vérification d'une réparation compte ; il peut signaler un doublon | ✅ vérifie n'importe quelle réparation (lot 3) ; « signaler un doublon » à faire |
| 14 | **Gardien du quartier**, fiable à 90 % : badge « signaleur vérifié », ses signalements passent en tête de la file | ✅ coche « signaleur vérifié » ; ⏳ tête de file au lot 6 |
| 15 | **Pilier de la ville**, fiable à 95 % : ambassadeur de quartier (masque un commentaire injurieux, l'agent tranche), accès aux missions payées | ✅ titre d'ambassadeur ; ⏳ masquer un commentaire, missions (lot 5) |
| — | **Seuils baissés** : Vigilant 25 points, Sentinelle 100, Gardien 250, Pilier : Q6. **Nombre de signalements résolus exigé** par niveau (20 pour Vigilant) : Q7. **Bonus à chaque passage de niveau** : Q8 | ✅ niveaux par résolus seulement (Q7) : 20, 40, 80, 150 ; bonus (Q8) |
| 16 | **Badges** : premier problème résolu, 10 problèmes résolus, œil de lynx (10 exemplaires), toutes les communes, lève-tôt (avant 7 h), pompier (5 urgences résolues), fidèle (12 semaines), vérificateur (20 réparations vérifiées) | ✅ 8 badges (Vérificateur avec le lot 3) |
| 17-19 | **Classements** : du mois (remis à zéro), de tous les temps, par commune, par quartier, par service | ✅ |

## Lot 3 : réparation confirmée par les habitants ✅

Fusionné dans `main` le 20 décembre 2026 (pull request #10). Détail complet dans
[reparation-confirmee.md](reparation-confirmee.md). Ce qui était décidé :

1. Le service marque « résolu » avec sa photo.
2. L'auteur et les 5 premiers qui ont confirmé reçoivent : « Est-ce
   vraiment réparé ? Oui / Non ».
3. **Oui avec une photo** : vérification (point 6 du lot 2).
4. **Non** : **une nouvelle photo est obligatoire**, qui montre que le
   problème est toujours là. Le signalement passe « contesté » et revient
   dans la file du service. Quelqu'un tranche (Q4) :
   - contestation **confirmée** : le signalement est rouvert, le citoyen
     gagne 10 points, la page Transparence compte un « faux résolu » pour ce
     service ;
   - contestation **refusée** (photo d'un autre endroit, travaux bien
     faits) : rien ne change, aucun point retiré.
5. **Oui**, ou **7 jours** sans réponse : la résolution est confirmée et
   les points deviennent disponibles pour un paiement (fait au lot 4).
6. L'auteur note le service de 1 à 5 étoiles avec un mot ; moyenne sur la
   page Transparence.

Précisions apportées en le construisant :

- **Qui tranche (Q4)** : en attendant le rôle d'administrateur de service
  (lot 6), c'est **un autre agent du service** ou l'administrateur
  général ; celui qui a marqué « résolu » ne tranche jamais son propre
  travail.
- Celui qui a marqué « résolu » peut **repasser le signalement « en
  cours »** : cela confirme la contestation (+10 pour l'habitant).
- La réparation est aussi confirmée **avant** les 7 jours si **tous** les
  habitants invités ont répondu « oui ».
- Les citoyens **Sentinelle** ou plus peuvent répondre sur n'importe quel
  signalement résolu (avantage du lot 2).
- Une commande quotidienne, `confirmer_resolutions`, confirme les
  réparations échues.

## Lot 4 : rémunération (simulée en local) ✅

Fait sur la branche `remuneration-simulee`. Détail complet dans
[remuneration-simulee.md](remuneration-simulee.md). Ce qui était décidé
(avec les réponses Q12 à Q15) :

| Élément | Décision |
|---|---|
| Portefeuille | Points **en attente** (résolution pas encore confirmée) et points **disponibles** |
| Valeur | 1 point = 10 GNF, réglable par l'administrateur |
| Seuil | À partir de 500 points disponibles (5 000 GNF) |
| Fréquence | **À tout moment** dès que le seuil est atteint |
| Moyens | Crédit téléphonique, don à une cagnotte de quartier, Orange Money et MTN MoMo (Q12, simulés) |
| Validation | Chaque demande validée ou refusée avec motif, par l'administrateur principal (Q14) ; relevé PDF mensuel pour chaque citoyen |
| Budget | Enveloppe mensuelle réglable ; épuisée, les demandes attendent le mois suivant |
| Fraude | Un seul compte par numéro de téléphone ; demandes bloquées si la fiabilité baisse ; **pas de plafond de points par jour** ; alerte « toujours le même agent » pour l'administrateur, sans rien bloquer (Q15) |
| Conditions | Email confirmé, téléphone vérifié (code affiché en local), fiabilité ≥ 80 % (Q13) |
| Transparence | Total versé chaque mois affiché sur la page Transparence |

Précisions apportées en le construisant :

- Une seule demande **en attente** à la fois ; le citoyen peut l'annuler
  avant la décision.
- Les points d'un signalement deviennent disponibles à la **confirmation
  de la réparation** (lot 3) ; une fois disponibles, ils le restent.
- La fiabilité ne bloque pas tant qu'elle n'est pas mesurée (moins de
  5 signalements jugés).
- Alerte « toujours le même agent » : au moins 5 problèmes résolus, dont
  au moins 75 % marqués « résolu » par le même compte.
- Le code du téléphone n'est affiché qu'en développement (`SMS_SIMULES`) ;
  en production, il faudra une passerelle SMS.
- Les réglages (valeur du point, seuil, budget, fiabilité minimum) sont
  déjà modifiables sur la page Paiements ; le lot 8 gardera les réglages
  des autres points.

## Lot 5 : missions et signaleurs certifiés

- **Missions** publiées par un service ou l'administrateur : zone sur la
  carte, catégories acceptées, bonus par signalement validé, nombre de
  places, date limite. Rattachement d'un signalement à une mission : Q16.
- **Signaleur certifié** : niveau Pilier, fiabilité ≥ 95 %, charte
  acceptée, validation par l'administrateur. Accès aux missions, barème plus
  élevé (Q17), attestation d'engagement citoyen en PDF.
- Pas de formulaires personnalisables pour l'instant (idée retirée par
  Ibrahima).
- Tableau de suivi des missions : progression, carte, clôture, paiement.

## Lot 6 : rôles et file de travail

- **Quatre comptes** : administrateur principal, **administrateur de
  service**, **agent**, citoyen. Les comptes de service actuels (`ibra*`)
  deviennent administrateurs de service. Partage des droits : Q18.
- L'administrateur de service **crée les agents** de son service : photo,
  nom, prénom, quartier, téléphone, email (pas d'affiliation).
- L'administrateur principal voit toutes les personnes et filtre par rôle,
  service, etc.
- **« Je m'en occupe »** : un agent (par exemple un chef d'équipe de
  l'électricité avec 4 personnes) prend un signalement ; filtre « Mes
  dossiers ».
- **« Je suis sur place »** : prévient l'administrateur du service (Q19).
  **Pas d'itinéraire** (retiré).
- Aperçu à droite de la liste, sélection multiple, feuille de tournée,
  notes internes, réponses types, export CSV, photo prise avec l'appareil.

## Lot 7 : citoyens

- Profil public (niveau, fiabilité, badges, résolus hors anonymes), alerte
  de quartier, suivre n'importe quel signalement, recherche rapide, partage
  WhatsApp.
- **Recherche près de soi** avant de signaler (Q10).
- **Position automatique** du téléphone dans le formulaire (Q11).
- Plus tard : description vocale, langues nationales, application hors
  réseau.

## Lot 8 : administration

Page Services (nom, couleur, icône, sous-catégories, sensibilité),
**annonces de travaux** des services (carte publique, proposées avant
l'envoi), carte de chaleur et palmarès des quartiers, administrateur de
service qui **reçoit tout ce qui concerne son service**, journal complet
filtrable, réglages des points (barème, valeur, budget, paiements).

## Lot 9 : design

Illustrations de démonstration par type de problème, « Tous les types »
pour un agent, périodes rapides et calendrier aux couleurs du site, lignes
compactes dans la file, mini-carte sur le tableau de bord.

## Questions répondues (19 décembre 2026)

Ibrahima a répondu « Oui, tes propositions » : chaque question a pour
réponse la proposition ci-dessous.

| N° | Question | Réponse | Appliquée |
|---|---|---|---|
| Q1 | Le barème des résolutions (10 / 25 / 50, +25 urgence) baisse-t-il aussi ? | Non, on le garde : c'est le gain principal | ✅ lot 2 |
| Q2 | Confirmer un problème : 2 points ou 1 point ? | 1 point | ✅ lot 2 |
| Q3 | Vérifier une réparation avec photo : 3 points ? | Oui | Lot 3 |
| Q4 | Qui tranche une contestation de « résolu » ? | L'administrateur du service, ou l'administrateur principal si c'est l'administrateur du service qui avait marqué « résolu » | Lot 3 |
| Q5 | Retrait pour faux ou abus : passer de −25 à 0 ? | Oui : seuls les points gagnés par ce signalement sont annulés | ✅ lot 2 (anciennes pénalités rendues) |
| Q6 | Seuil du niveau Pilier ? | 500 points ; **sans objet** depuis Q7 (niveaux par résolus) | — |
| Q7 | Niveaux : points et résolus, ou résolus seulement ? | Résolus seulement : 20, 40, 80, 150, avec la fiabilité pour Gardien (90 %) et Pilier (95 %) | ✅ lot 2 |
| Q8 | Bonus à chaque passage de niveau ? | Vigilant +5, Sentinelle +10, Gardien +25, Pilier +50 | ✅ lot 2 |
| Q9 | Doublon : un seul message « déjà signalé, regardez la carte avant » ? | Oui | ✅ lot 2 |
| Q10 | « Près de moi » : rayons 100 m, 500 m, 1 km ? | Oui | Lot 7 |
| Q11 | Position demandée automatiquement à l'ouverture du formulaire sur téléphone ? | Oui, la carte reste pour corriger | Lot 7 |
| Q12 | Orange Money et MTN MoMo en plus du crédit et de la cagnotte ? | Oui (simulés) | Lot 4 |
| Q13 | Conditions de paiement : email confirmé, téléphone vérifié (code affiché en local), fiabilité ≥ 80 % ? | Oui | Lot 4 |
| Q14 | Qui valide les paiements ? | L'administrateur principal | Lot 4 |
| Q15 | Alerte « toujours le même agent » pour l'administrateur, sans rien bloquer ? | Oui | Lot 4 |
| Q16 | Rattacher un signalement à une mission : bouton « Signaler pour cette mission » + proposition automatique dans la zone + code court de mission ? | Oui | Lot 5 |
| Q17 | Signaleur certifié : barème × 1,5, sans cumul avec le quartier peu couvert ? | Oui | Lot 5 |
| Q18 | Droits : agent (prendre, traiter, résoudre, sur place, notes) ; administrateur de service (en plus : agents, rejets, retraits, transferts, doublons, délais, stats, rapports, missions, annonces, contestations) ; administrateur principal (tout, plus services, points, paiements, comptes) ? | Oui | Lot 6 |
| Q19 | « Je suis sur place » : position vérifiée (200 m) et l'auteur prévenu « une équipe est sur place » ? | Oui | Lot 6 |
