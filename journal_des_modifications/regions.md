# Les 8 régions de Guinée (lot 11)

Demandé par Ibrahima le 28 décembre 2026, fait sur la branche `regions`
(pull request #20).
Le code passe d'abord par le serveur d'essai (8002) ; il ira sur le serveur
de base (8001) quand Ibrahima l'aura validé.

**La demande.** Sur la carte de l'accueil, seule Conakry clignotait. Toutes
les **régions administratives** doivent clignoter, avec derrière de vraies
données de test cohérentes : au moins **10 citoyens par région**.

**Le principe retenu.** Une région ne clignote pas pour faire joli : le site
marche vraiment partout. On peut signaler à Kankan, filtrer sur Labé,
comparer les régions, et chaque service a une personne sur place.

## Après le `git pull`

```bash
pg_dump -Fc -U postgres -f sauvegardes/alert-$(date +%F).dump alert
cd UrbanAlert && python manage.py migrate
python manage.py generer_demo --reinitialiser   # poste de développement seulement
cd ../frontend && npm run build
```

## 1. Les régions en base

| Région | Communes | Quartiers |
|---|---|---|
| Conakry | Dixinn, Kaloum, Matam, Matoto, Ratoma | 112 |
| Boké | Boffa, Boké, Fria, Gaoual, Koundara | 70 |
| Kindia | Coyah, Dubréka, Forécariah, Kindia, Télimélé | 116 |
| Mamou | Dalaba, Mamou, Pita | 49 |
| Labé | Koubia, Labé, Lélouma, Mali, Tougué | 84 |
| Faranah | Dabola, Dinguiraye, Faranah, Kissidougou | 66 |
| Kankan | Kankan, Kérouané, Kouroussa, Mandiana, Siguiri | 98 |
| Nzérékoré | Beyla, Guéckédou, Lola, Macenta, Nzérékoré, Yomou | 112 |
| **8 régions** | **38 communes** | **707** |

1. **Ce sont les communes urbaines**, chefs-lieux des 33 préfectures. Les
   communes rurales n'y sont pas encore.
2. **Les noms des quartiers** viennent de l'Annuaire statistique 2017 du
   ministère de l'Administration du territoire. Les positions viennent
   d'OpenStreetMap.
3. **4 migrations** : `localisation/0003` à `0005` (table `Region`, région et
   centre de chaque commune, les données) et `signalements/0017` (position
   GPS en Guinée). Elles ne retirent aucune donnée et se rejouent sans rien
   créer deux fois.

## 2. Où peut-on placer un repère ?

1. **Partout en Guinée**, jusqu'à 5 km au-delà du contour (villes
   frontières, côte) et sur les îles de Loos. Dakar, Freetown, Bamako ou le
   large sont refusés.
2. **Le repère et la commune choisie vont ensemble** : à plus de 100 km du
   centre de la commune, l'envoi est refusé et le message propose la commune
   la plus proche. Une commune mal choisie enverrait l'équipe à 500 km.
3. Mêmes règles pour les missions et les annonces de travaux.

Le calcul est dans `localisation/zones.py` et, pour la page, dans
`frontend/src/app/partage/guinee.ts`.

## 3. Ce qu'on voit

1. **La carte de l'accueil** (et des pages de connexion) :
   - les 8 chefs-lieux clignotent, décalés les uns des autres ; Conakry
     reste un peu plus grande ;
   - toucher une ville ouvre la carte de sa région, avec au survol le nombre
     de signalements et ceux à traiter ;
   - les signalements qui défilent viennent de toutes les régions, et
     chacun s'allume à sa vraie place.
2. **La carte plein écran** : un menu « Aller à » pour une région ou une
   commune. Le pays entier s'affiche à côté du panneau, et aussi sur
   téléphone.
3. **Les filtres** : un seul menu « Région ou commune », dans la liste, la
   file de gestion et le classement.
4. **Signaler** : la commune et le quartier passent avant la carte, qui
   s'approche de la commune choisie. Dans l'autre sens, un repère posé
   propose la commune la plus proche.
5. **Transparence** : comparaison des 8 régions, puis les communes, les
   services et le palmarès des quartiers d'une région.
6. **Classement des citoyens** : tout le pays, une région, une commune ou un
   quartier.
7. **Gestion** :
   - « Par région » sur le tableau de bord ;
   - régions puis communes dans les statistiques ;
   - lignes par région dans le rapport PDF ;
   - colonne « Région » dans l'export CSV.
8. **Les textes** « à Conakry » et « de la ville » parlent maintenant de la
   Guinée. « Missions de la ville » devient « Missions citoyennes ».

## 4. Les services et leurs agents

1. **Les 9 services restent nationaux** : un administrateur par service, pour
   tout le pays.
2. **Un nouveau signalement prévient** l'administrateur du service, les
   agents de la même région, et ceux qui n'ont pas de quartier renseigné.
   Un agent de Labé ne reçoit plus ceux de Conakry. Même règle pour les
   retards.
3. **« Confier à… »** met les agents de la région du dossier en tête et
   affiche la région de chacun.
4. **À décider** : un agent voit encore tous les dossiers de son service,
   dans tout le pays.

## 5. Les points

1. **Quartier peu couvert** (× 1,5) : un quartier se compare à la moyenne de
   sa région, plus à celle de Conakry.
2. **Badge « Toutes les communes »** : un problème résolu dans chaque
   commune d'une même région (avec 38 communes, personne ne l'aurait eu).

## 6. Les données de test

Détail et comptes dans
[donnees-de-demonstration.md](donnees-de-demonstration.md) : 12 à 18 citoyens
dans chaque région de l'intérieur, 52 à Conakry, et un agent de chaque
service dans chaque région.

## 7. Corrigé pendant les essais

- **Îles de Loos** : la page refusait un repère à Kassa et Fotoba, alors que
  le serveur l'acceptait.
- **Formulaire « Signaler »** : les boutons « Ma position » et « Retirer »
  recouvraient le choix Plan / Satellite.
- **Carte plein écran** : le panneau des filtres cachait la région de Boké.
- **Données de test** : le compte `ibraat` pouvait s'inscrire trop tard pour
  gagner des points ; il est maintenant là dès le début.

## 8. Tests

- `api/tests/test_regions.py` : 18 tests (contour du pays, régions et
  communes, repère loin de la commune, filtres, accueil, transparence,
  classement, palmarès, agents prévenus, points).
- `api/tests/test_demo.py` : 2 tests de plus (chaque région a ses habitants
  et ses signalements ; les noms de quartiers se lisent bien dans les
  phrases).
- `frontend/src/app/partage/regions.spec.ts` : 7 tests.
- En tout : Django 345 tests, Angular 63 tests, OK.
