# ==========================================
# NOUVELLE NOMENCLATURE : 9 CATÉGORIES, 1 SERVICE PAR CATÉGORIE
# Règle du tri : un problème va au service qui le répare.
# - Les caniveaux (avant : dans 3 catégories) vont à l'assainissement.
# - L'eau potable et les eaux usées sont séparées.
# - L'éclairage public rejoint l'électricité.
# - « Services publics » disparaît (bâtiments → urbanisme, hôpitaux → santé).
# Chaque sous-catégorie reçoit un délai cible et une priorité de départ.
# Les signalements existants sont reclassés (table ANCIENNES ci-dessous),
# leur priorité et leur urgence remises à la valeur de départ : elles
# étaient choisies par le citoyen, ce qui n'est plus permis.
# Rejouable : fonctionne sur une base vide comme sur une base existante.
# ==========================================

from datetime import timedelta

from django.db import migrations

F, M, E = 'faible', 'moyen', 'eleve'

# (ordre, nom, service, couleur, icône, description, ancien nom)
CATEGORIES = [
    (1, 'Routes et voirie', 'Service de la voirie', '#e2572c', 'route',
     "Chaussée, ponts, trottoirs, signalisation et sécurité routière.",
     'Voirie & Infrastructure'),
    (2, 'Eau potable', "Service de l'eau potable", '#2f80ed', 'gouttes',
     "Distribution d'eau (réseau SEG) : coupures, fuites, bornes-fontaines, qualité de l'eau.",
     'Eau & Assainissement'),
    (3, 'Électricité et éclairage public', "Service de l'électricité et de l'éclairage", '#e5a50a', 'eclair',
     "Réseau électrique (EDG), poteaux, câbles, transformateurs et lampadaires.",
     'Électricité EDG'),
    (4, 'Assainissement et drainage', "Service de l'assainissement", '#0f8a8a', 'vagues',
     "Caniveaux, canaux de drainage, égouts, fosses septiques et eaux stagnantes.",
     'Services Publics'),
    (5, 'Déchets et salubrité', 'Service de la propreté urbaine', '#3f9d3a', 'poubelle',
     "Ordures, points de collecte, brûlage, marchés et toilettes publiques.",
     'Hygiène & Déchets'),
    (6, 'Urbanisme et domaine public', "Service de l'urbanisme", '#8e44ad', 'batiment',
     "Constructions, bâtiments dangereux, occupation de la voie publique, équipements publics.",
     'Bâtiments & Domaine public'),
    (7, 'Environnement et risques naturels', "Service de l'environnement", '#8d6e3f', 'feuille',
     "Inondations, éboulements, érosion, arbres, pollutions et extraction de sable.",
     'Environnement & Catastrophes'),
    (8, 'Santé publique', 'Service de santé publique', '#d63384', 'sante',
     "Centres de santé, médicaments, maladies contagieuses, animaux et hygiène alimentaire.",
     'Santé Publique'),
    (9, 'Sécurité et tranquillité publique', 'Service de la sécurité publique', '#34495e', 'bouclier',
     "Insécurité, racket, nuisances, vente de carburant et divagation d'animaux.",
     'Sécurité & Ordre public'),
]

# Sous-catégories par ordre de catégorie : (nom, délai en jours, priorité, sensible)
SOUS_CATEGORIES = {
    1: [
        ("Nid-de-poule ou chaussée dégradée", 30, M, False),
        ("Route en terre impraticable (boue, ravines)", 30, M, False),
        ("Affaissement ou effondrement de chaussée", 3, E, False),
        ("Pont ou passerelle endommagé", 7, E, False),
        ("Trottoir dégradé ou absent", 60, F, False),
        ("Feux tricolores en panne", 2, E, False),
        ("Panneau de signalisation absent ou abîmé", 30, M, False),
        ("Passage piéton effacé", 60, F, False),
        ("Ralentisseur dangereux ou non signalé", 30, M, False),
        ("Carrefour ou tronçon accidentogène", 30, E, False),
        ("Chantier routier abandonné", 30, M, False),
        ("Véhicule ou épave abandonné sur la voie", 15, F, False),
    ],
    2: [
        ("Coupure d'eau prolongée (réseau SEG)", 3, E, False),
        ("Pression faible ou eau seulement la nuit", 15, M, False),
        ("Fuite sur une conduite", 7, M, False),
        ("Conduite éclatée (rue inondée d'eau propre)", 2, E, False),
        ("Eau trouble, colorée ou malodorante", 3, E, False),
        ("Borne-fontaine en panne", 15, M, False),
        ("Forage ou puits public en panne", 15, M, False),
        ("Branchement clandestin", 30, F, False),
        ("Compteur endommagé ou volé", 15, F, False),
    ],
    3: [
        ("Coupure de courant prolongée dans le quartier", 2, E, False),
        ("Baisse de tension (courant faible)", 7, M, False),
        ("Fils électriques tombés ou à nu", 1, E, False),
        ("Câbles trop bas au-dessus de la rue", 3, E, False),
        ("Poteau penché, cassé ou pourri", 3, E, False),
        ("Transformateur en panne ou en feu", 1, E, False),
        ("Coffret électrique ouvert", 3, E, False),
        ("Branchements anarchiques (« toile d'araignée »)", 30, M, False),
        ("Lampadaire éteint", 15, F, False),
        ("Lampadaire allumé en journée", 30, F, False),
        ("Lampadaire endommagé ou volé", 30, M, False),
        ("Rue sans éclairage public", 90, F, False),
    ],
    4: [
        ("Caniveau bouché", 7, M, False),
        ("Caniveau sans dalle (trou ouvert)", 7, E, False),
        ("Caniveau cassé ou effondré", 15, M, False),
        ("Canal de drainage obstrué", 7, E, False),
        ("Égout ou regard qui déborde", 3, E, False),
        ("Plaque d'égout manquante", 3, E, False),
        ("Eaux usées qui coulent dans la rue", 7, M, False),
        ("Fosse septique pleine ou qui déborde", 7, M, False),
        ("Vidange de fosse déversée dans la nature", 7, M, False),
        ("Eau stagnante (gîte à moustiques)", 15, M, False),
        ("Rue qui reste inondée après la pluie", 7, E, False),
    ],
    5: [
        ("Dépôt sauvage d'ordures", 7, M, False),
        ("Ordures non ramassées (passage manqué)", 3, M, False),
        ("Point de collecte plein ou débordant", 3, M, False),
        ("Pas de point de collecte dans le quartier", 60, F, False),
        ("Brûlage d'ordures", 3, M, False),
        ("Décharge qui déborde sur la voie", 7, E, False),
        ("Déchets sur une plage ou une berge", 15, F, False),
        ("Déchets médicaux abandonnés", 2, E, False),
        ("Gravats et déchets de chantier", 15, F, False),
        ("Carcasse d'animal", 2, M, False),
        ("Marché insalubre", 15, M, False),
        ("Toilettes publiques insalubres ou fermées", 15, F, False),
    ],
    6: [
        ("Construction sans autorisation", 30, M, False),
        ("Construction sur la voie publique ou un caniveau", 30, M, False),
        ("Construction en zone à risque (bord de mer, ravin, sous ligne électrique)", 15, E, False),
        ("Bâtiment menaçant ruine", 7, E, False),
        ("Occupation anarchique du trottoir (étals, kiosques)", 30, F, False),
        ("Garage ou atelier sur la voie publique", 30, F, False),
        ("Parking ou gare routière sauvage", 30, F, False),
        ("Terrain ou espace public accaparé", 60, M, False),
        ("Espace vert ou place publique dégradé", 60, F, False),
        ("Équipement public dégradé (école, marché, stade)", 30, M, False),
        ("Panneau publicitaire dangereux", 7, E, False),
        ("Chantier privé non sécurisé", 7, E, False),
    ],
    7: [
        ("Inondation de quartier (habitations touchées)", 1, E, False),
        ("Éboulement ou glissement de terrain", 2, E, False),
        ("Ravinement ou érosion du sol", 30, M, False),
        ("Érosion côtière", 90, M, False),
        ("Arbre tombé ou menaçant de tomber", 2, E, False),
        ("Coupe abusive d'arbres", 15, F, False),
        ("Extraction illégale de sable", 15, M, False),
        ("Fumées d'usine ou d'atelier", 30, M, False),
        ("Rejet d'huiles de vidange ou de carburant", 7, M, False),
        ("Pollution de la mer ou d'un cours d'eau", 15, M, False),
        ("Feu de brousse", 1, E, False),
    ],
    8: [
        ("Centre de santé fermé ou sans personnel", 7, E, False),
        ("Structure de santé insalubre ou sans équipement", 30, M, False),
        ("Rupture de médicaments essentiels", 7, E, False),
        ("Vente de médicaments dans la rue", 30, M, False),
        ("Cas suspects de maladie contagieuse", 1, E, True),
        ("Chiens errants ou morsures (risque de rage)", 7, E, False),
        ("Abattage clandestin d'animaux", 15, M, False),
        ("Vente d'aliments avariés", 7, M, False),
    ],
    9: [
        ("Zone d'insécurité (agressions fréquentes)", 15, E, False),
        ("Barrage ou racket illégal", 7, E, True),
        ("Vente de carburant au bord de la route", 15, M, False),
        ("Nuisances sonores (bars, ateliers, haut-parleurs)", 15, F, False),
        ("Divagation d'animaux sur la voie", 15, F, False),
        ("Bâtiment abandonné squatté", 30, M, False),
    ],
}

AUTRE = "Autre (à préciser dans la description)"

# Ancienne sous-catégorie (ancienne catégorie, nom) → (ordre de la
# nouvelle catégorie, nouvelle sous-catégorie)
ANCIENNES = {
    ('Voirie & Infrastructure', 'Routes dégradées'): (1, "Nid-de-poule ou chaussée dégradée"),
    ('Voirie & Infrastructure', 'Ponts endommagés'): (1, "Pont ou passerelle endommagé"),
    ('Voirie & Infrastructure', 'Caniveaux bouchés'): (4, "Caniveau bouché"),
    ('Voirie & Infrastructure', 'Trottoirs inaccessibles'): (1, "Trottoir dégradé ou absent"),
    ('Voirie & Infrastructure', 'Éclairage public défaillant'): (3, "Lampadaire éteint"),
    ('Eau & Assainissement', "Coupure d'eau SEG"): (2, "Coupure d'eau prolongée (réseau SEG)"),
    ('Eau & Assainissement', "Fuite d'eau"): (2, "Fuite sur une conduite"),
    ('Eau & Assainissement', 'Eau non potable'): (2, "Eau trouble, colorée ou malodorante"),
    ('Eau & Assainissement', 'Fosse septique'): (4, "Fosse septique pleine ou qui déborde"),
    ('Électricité EDG', 'Délestage EDG'): (3, "Coupure de courant prolongée dans le quartier"),
    ('Électricité EDG', 'Poteau électrique'): (3, "Poteau penché, cassé ou pourri"),
    ('Électricité EDG', 'Fils électriques nus'): (3, "Fils électriques tombés ou à nu"),
    ('Électricité EDG', 'Transformateur en panne'): (3, "Transformateur en panne ou en feu"),
    ('Hygiène & Déchets', "Dépôt sauvage d'ordures"): (5, "Dépôt sauvage d'ordures"),
    ('Hygiène & Déchets', 'Marché insalubre'): (5, "Marché insalubre"),
    ('Hygiène & Déchets', 'Caniveau malodorant'): (4, "Caniveau bouché"),
    ('Bâtiments & Domaine public', 'Construction illégale'): (6, "Construction sans autorisation"),
    ('Bâtiments & Domaine public', 'Bâtiment dangereux'): (6, "Bâtiment menaçant ruine"),
    ('Bâtiments & Domaine public', 'Occupation illégale'): (6, "Construction sur la voie publique ou un caniveau"),
    ('Environnement & Catastrophes', 'Inondation'): (7, "Inondation de quartier (habitations touchées)"),
    ('Environnement & Catastrophes', 'Érosion'): (7, "Ravinement ou érosion du sol"),
    ('Environnement & Catastrophes', 'Pollution des eaux'): (7, "Pollution de la mer ou d'un cours d'eau"),
    ('Santé Publique', 'Foyer de paludisme'): (4, "Eau stagnante (gîte à moustiques)"),
    ('Santé Publique', 'Épidémie'): (8, "Cas suspects de maladie contagieuse"),
    ('Santé Publique', 'Centre de santé fermé'): (8, "Centre de santé fermé ou sans personnel"),
    ('Sécurité & Ordre public', 'Zone à risque'): (9, "Zone d'insécurité (agressions fréquentes)"),
    ('Sécurité & Ordre public', 'Accident de la route'): (1, "Carrefour ou tronçon accidentogène"),
    ('Sécurité & Ordre public', 'Barrage abusif'): (9, "Barrage ou racket illégal"),
    ('Services Publics', 'École non fonctionnelle'): (6, "Équipement public dégradé (école, marché, stade)"),
    ('Services Publics', 'Hôpital en difficulté'): (8, "Structure de santé insalubre ou sans équipement"),
    ('Services Publics', 'Mairie inaccessible'): (6, "Équipement public dégradé (école, marché, stade)"),
}


def appliquer(apps, schema_editor):
    Categorie = apps.get_model('signalements', 'CategorieProbleme')
    SousCategorie = apps.get_model('signalements', 'SousCategorie')
    Signalement = apps.get_model('signalements', 'Signalement')

    # 1. Où va chaque ancienne sous-catégorie (lu avant de renommer)
    destination_ancienne = {}
    for sc in SousCategorie.objects.select_related('categorie'):
        cible = ANCIENNES.get((sc.categorie.nom, sc.nom))
        if cible:
            destination_ancienne[sc.pk] = cible

    # 2. Les 9 catégories : l'ancienne est renommée (même identifiant),
    #    sinon la catégorie est créée
    categories = {}
    for ordre, nom, service, couleur, icone, description, ancien_nom in CATEGORIES:
        categorie = (
            Categorie.objects.filter(nom=ancien_nom).first()
            or Categorie.objects.filter(nom=nom).first()
            or Categorie(nom=nom)
        )
        categorie.nom = nom
        categorie.service = service
        categorie.couleur = couleur
        categorie.icone = icone
        categorie.description = description
        categorie.ordre = ordre
        categorie.save()
        categories[ordre] = categorie

    # 3. Les sous-catégories, « Autre » en dernier dans chaque catégorie
    nouvelles = {}
    for ordre_categorie, liste in SOUS_CATEGORIES.items():
        categorie = categories[ordre_categorie]
        for rang, (nom, delai, priorite, sensible) in enumerate(liste + [(AUTRE, 15, M, False)], 1):
            sc, _ = SousCategorie.objects.get_or_create(categorie=categorie, nom=nom)
            sc.delai_jours = delai
            sc.priorite_defaut = priorite
            sc.sensible = sensible
            sc.ordre = rang if nom != AUTRE else 99
            sc.save()
            nouvelles[(ordre_categorie, nom)] = sc

    # 4. Reclassement des signalements existants (corbeille comprise)
    for ancienne_pk, cible in destination_ancienne.items():
        Signalement.objects.filter(sous_categorie_id=ancienne_pk).update(
            sous_categorie=nouvelles[cible]
        )

    # 5. Les anciennes sous-catégories devenues inutiles disparaissent
    gardees = {sc.pk for sc in nouvelles.values()}
    SousCategorie.objects.exclude(pk__in=gardees).filter(signalements__isnull=True).delete()

    # 6. Priorité de départ, plus d'urgence choisie par le citoyen,
    #    échéance = date de création + délai cible
    for signalement in Signalement.objects.select_related('sous_categorie'):
        sc = signalement.sous_categorie
        signalement.priorite = sc.priorite_defaut
        signalement.est_urgence = False
        signalement.date_echeance = signalement.date_creation + timedelta(days=sc.delai_jours)
        signalement.save(update_fields=['priorite', 'est_urgence', 'date_echeance'])


class Migration(migrations.Migration):

    dependencies = [
        ('signalements', '0007_services_delais_doublons'),
    ]

    operations = [
        migrations.RunPython(appliquer, migrations.RunPython.noop),
    ]
