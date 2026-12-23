# Citoyens et revue des droits (lot 7)

Branche `citoyens-et-revue`, partie de `main` après la pull request #15,
fusionnée dans `main` le 23 décembre 2026 (pull request #16).
Contenu prévu par la feuille de route pour le lot 7 (profil public, alerte
de quartier, suivi d'un signalement, recherche rapide, partage, recherche
près de soi et position automatique), avec les retours d'Ibrahima du
23 décembre 2026 : revue des droits par rôle, « Non, c'est toujours là »
encadré, profil sur deux colonnes, données de démonstration plus vivantes,
carte avec photo satellite, charge des agents dans « Confier à… ».

**Après le `git pull` : sauvegarde, `migrate`, `npm run build`.** Quatre
migrations, toutes des ajouts (aucune donnée modifiée) :
`utilisateurs/0010_profil_public`, `interactions/0006_non_encadre`,
`interactions/0007_suivis_et_alertes`, `notifications/0009_alerte_de_quartier`.
Pour retrouver la démonstration : `python manage.py generer_demo --reinitialiser`.

## 1. Revue des droits par rôle (choix d'Ibrahima)

| Action | Avant | Maintenant |
|---|---|---|
| « Moi aussi, je l'ai vu » | Tout compte, sauf sur le sien | **Les habitants seulement.** Les agents, les administrateurs de service et l'administrateur général ne le voient plus ; le serveur refuse (code `citoyens`) |
| « Je suis sur place » | Agents et administrateurs | **Les agents seulement** : c'est l'agent qui est sur le terrain |
| Passer « en cours » puis « résolu » (photo de fin de travaux) | Agent, administrateur du service, administrateur général | **L'agent.** L'administrateur confie le dossier à un agent. Exception : un service **sans agent actif**, pour qu'aucun dossier ne reste bloqué. L'administrateur garde le droit de **rouvrir** un « résolu » |
| Signaler | Habitants et administrateur général | **Les habitants seulement** : l'administrateur général ne crée plus de signalement |
| Commentaires des comptes de service | Nom seul | **Badge du service** à côté du nom (« Service de la voirie · agent »), pour qu'on sache que c'est le service qui répond |

## 2. « Non, c'est toujours là » encadré

Un « non » suspend la confirmation d'une réparation : il fallait éviter les
contestations faites de chez soi ou par habitude.

| Règle | Détail |
|---|---|
| Sur place | La photo est prise **à moins de 200 m** du signalement (position du téléphone, comme « Je suis sur place ») ; la distance est enregistrée |
| Motif obligatoire | Rien n'a été fait · Réparé à moitié · Le problème est revenu · Réparé au mauvais endroit |
| Simple avis | Après **2 contestations refusées en 90 jours**, le « non » d'un habitant devient un **simple avis** : le service est prévenu, la vérification continue. Le service peut le **transformer en contestation** si la photo le convainc |
| Pause | Après **3 refus en 90 jours**, plus de « non » pendant **30 jours** à compter du dernier refus ; « oui » reste possible. Aucun point n'est retiré |
| Explication | Le bloc « Est-ce vraiment réparé ? » explique ces règles avant l'envoi |

## 3. Profil, points et portefeuille

- **Mon profil sur deux colonnes** : menu à gauche (Mon activité, Mon
  compte), la rubrique choisie à droite. Deux nouvelles rubriques :
  **Signalements suivis** et **Alertes de quartier**.
- **Mes points** et **Mon portefeuille** ne disent plus la même chose :
  - Mes points = ce qu'on a **gagné** (total, niveau, badges, historique) ;
  - un encadré « Ce que deviennent vos points » fait le compte : gagnés =
    disponibles + en attente + demandés + déjà payés ;
  - Mon portefeuille = ce qu'on **en fait** (demandes de paiement, relevés).
- **Signaleur certifié** : la page explique comment les points sont
  attribués (résolu selon la gravité, confirmations, vérifications, bonus,
  × 1,5 pour les certifiés).

## 4. Les nouveautés du lot 7 pour les citoyens

| Fonction | Où | Règles |
|---|---|---|
| **Profil public** | `/citoyens/<identifiant>`, lien sur le nom de l'auteur, des commentaires et du classement | Niveau, points, fiabilité (à partir de 5 signalements jugés), badges, nombre de signalements résolus et ouverts, 12 derniers signalements. **Jamais les signalements anonymes.** Les comptes de service n'ont pas de profil public. Un habitant peut **masquer** son profil (Mon profil › Informations) |
| **Suivre un signalement** | Bouton « Suivre » sur la fiche | Pour n'importe quel signalement public : on reçoit ses nouvelles (prise en charge, résolution, réponse du service). L'auteur et ceux qui ont confirmé le suivent **d'office**. Liste dans Mon profil › Signalements suivis. Si le signalement devient un doublon, on suit l'original |
| **Alertes de quartier** | Mon profil › Alertes de quartier | Jusqu'à **5 quartiers**. Chaque nouveau signalement d'un de ces quartiers arrive dans les notifications (pas par email), sauf les signalements sensibles et les siens |
| **Recherche rapide** | Loupe dans l'en-tête, touche « / » ou Ctrl+K | Par **numéro** (« 204 », « n° 204 »), par mots (titre, description, quartier, adresse, type de problème) ; propose aussi les quartiers avec leur nombre de signalements ouverts. Pour lui faire de la place, l'en-tête passe au menu ☰ dès 1 020 pixels (avant : 900) |
| **Partage** | Fiche d'un signalement | **WhatsApp** (message prêt : titre, quartier, lien), **Facebook**, **Copier le lien**, et le menu de partage du téléphone. **Aperçu du lien** : WhatsApp et Facebook affichent la photo, le titre, le quartier et le statut (Django les écrit dans la page, leurs robots ne lisant pas le JavaScript). Rien pour un signalement rejeté ou sensible |
| **Près de moi** | Liste des signalements, et lien « Déjà signalé ? » du formulaire | Rayons **100 m, 500 m, 1 km** (Q10), trié du plus proche au plus loin, distance affichée sur chaque fiche, cercle sur la carte. Nouveau filtre **quartier** et statut « **En attente ou en cours** » |
| **Position automatique** | Formulaire « Signaler » | Sur téléphone (ou si la position est déjà autorisée), la position est demandée à l'ouverture et le repère posé ; **la carte reste pour corriger** (Q11). Un repère déjà placé n'est jamais déplacé |

## 5. Carte et accueil

- **Plan ou Satellite** : bouton sur toutes les cartes interactives
  (photo aérienne Esri avec les noms des lieux, gratuite pour un usage non
  commercial avec la mention de la source). Le choix est retenu par le
  navigateur. Google n'a pas été retenu : ses fonds demandent un compte
  Google Cloud avec carte bancaire et une clé.
- **Limitée à la Guinée** : on se déplace sur tout le pays (zoom 7 au plus
  loin), sans pouvoir en sortir. Les signalements, eux, restent placés dans
  la zone de Conakry couverte par le site.
- Accueil : l'encadré jaune est collé à gauche, la ville se voit en entier
  à sa droite (vérifié à 1 024 et 1 440 pixels).

## 6. « Confier à… » montre la charge de chaque agent

La liste des agents est classée **du moins chargé au plus chargé** :
« Aïssatou Diallo · 3 dossiers dont 1 en retard, 1 proposé · le moins
chargé ». Même ordre dans les actions groupées de la file.

## 7. Données de démonstration

Voir [donnees-de-demonstration.md](donnees-de-demonstration.md) : discussions
à plusieurs voix avec les équipes des services, historique de paiements
(seuil de démonstration à 100 points), « non » avec motif et distance,
contestations refusées, simples avis, suivis, alertes de quartier, profils
masqués. Le compte `ibraat` est un des habitants les plus actifs.

## 8. Tests

`api/tests/test_revue_droits.py` (droits par rôle, « non » encadré) et
`api/tests/test_citoyens.py` (suivre, alertes, recherche, profil public,
près de moi, charge des agents, aperçu du lien).
