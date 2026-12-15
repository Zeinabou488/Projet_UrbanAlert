# ==========================================
# COMMUNES ET QUARTIERS DE CONAKRY
# - Crée les 5 communes si la base est vide (nouvelle installation).
# - Replace dans la bonne commune les quartiers mal rangés au départ
#   (ex. Hamdallaye était dans Dixinn, Lambanyi dans Matoto).
# - Complète la liste des quartiers.
# Sources : liste publiée par le ministère de l'Administration du
# territoire (Guineenews, 29/04/2024) pour Ratoma et Matoto ; quartiers
# usuels pour Kaloum, Dixinn et Matam. Les quartiers des nouvelles
# communes de 2024 (Lambanyi, Sonfonia, Gbessia, Tombolia) restent
# rattachés à leur commune d'origine (Ratoma ou Matoto).
# Rejouable : rien n'est créé deux fois (comparaison sans les majuscules).
# ==========================================

from django.db import migrations

COMMUNES = {
    'Kaloum': "Commune centrale de Conakry, centre administratif et des affaires",
    'Dixinn': "Commune universitaire de Conakry",
    'Matam': "Commune de Conakry, marchés de Madina et de Matam",
    'Ratoma': "Commune la plus peuplée de Conakry",
    'Matoto': "Commune de Conakry, aéroport de Gbessia",
}

# Quartiers mal rangés : nom → (ancienne commune, bonne commune)
DEPLACEMENTS = {
    'Hamdallaye': ('Dixinn', 'Ratoma'),
    'Koloma': ('Matam', 'Ratoma'),
    'Lambanyi': ('Matoto', 'Ratoma'),
    'Kakimbo': ('Matoto', 'Ratoma'),
    'Enco 5': ('Ratoma', 'Matoto'),
    'Dar-es-Salam': ('Matam', 'Matoto'),
}

QUARTIERS = {
    'Kaloum': [
        'Almamya', 'Boulbinet', 'Coronthie', 'Fotoba', 'Kaloum Centre', 'Kassa',
        'Kouléwondy', 'Manquepas', 'Sandervalia', 'Sans-Fil', 'Témenetaye', 'Tombo',
    ],
    'Dixinn': [
        'Belle-Vue', 'Camayenne', 'Cameroun', 'Dixinn Centre', 'Dixinn Gare',
        'Dixinn Port', 'Hafia', 'Kénien', 'Landreah', 'Minière',
    ],
    'Matam': [
        'Bonfi', 'Boussoura', 'Cimenterie', 'Coléah', 'Hermakonon', 'Lanseboundji',
        'Madina', 'Matam Centre', 'Touguiwondy',
    ],
    'Ratoma': [
        # Ratoma
        'Bambeto', 'Cosa', 'Hamdallaye', 'Hamdallaye 1', 'Hamdallaye 2', 'Kakimbo',
        'Kaporo Centre', 'Kaporo Rails', 'Kipé', 'Koloma', 'Koloma Soloprimo',
        'Ratoma Centre', 'Ratoma Dispensaire', 'Taouyah',
        # Secteur de Lambanyi
        'Bantounka 1', 'Bantounka 2', 'Kinifi', 'Lambanyi', 'Nassouroulaye',
        'Nongo Centre', 'Nongo Taady', 'Simbaya Gare', 'Soumambossia', 'Wanindara',
        'Wanindara Rails', 'Waréah', 'Yattaya Centre', 'Yembeya',
        # Secteur de Sonfonia
        'Kobayah', 'Sonfonia', 'Sonfonia Centre 1', 'Sonfonia Centre 2',
        'Sonfonia Gare 1', 'Sonfonia Gare 2', 'Yattaya Fossidet',
    ],
    'Matoto': [
        # Matoto
        'Dar-es-Salam', 'Enco 5', 'Kissosso', 'Kissosso Plateau', 'Matoto Centre',
        'Matoto Khabitaya', 'Matoto Marché', 'Sangoyah Marché', 'Sangoyah Mosquée',
        'Simbaya 2', 'Simbaya École', 'Wanindara Dispensaire', 'Wanindara Marché',
        'Yimbaya',
        # Secteur de Gbessia
        'Béhanzin', "Cité de l'Air", 'Dabondy 1', 'Dabondy 2', 'Dabondy 3',
        'Dabondy École', 'Dabondy Rails', 'Gbessia Centre', 'Gbessia Cité 1',
        'Gbessia Cité 2', 'Gbessia Cité 3', 'Gbessia École', 'Gbessia Port 1',
        'Gbessia Port 2', 'Hamdallaye Mosquée', 'Koloma 1', 'Koloma 2',
        'Nassouroulaye', 'Simbaya 1', 'Tanènè Marché', 'Tanènè Mosquée',
        'Yimbaya École', 'Yimbaya Permanence', 'Yimbaya Port', 'Yimbaya Tannerie',
        # Secteur de Tombolia
        'Dabompa Plateau', 'Dabompa Village', 'Enta Fassa', 'Enta Marché',
        'Lansanayah', 'Tombolia', 'Tombolia Plateau',
    ],
}


def appliquer(apps, schema_editor):
    Commune = apps.get_model('localisation', 'Commune')
    Quartier = apps.get_model('localisation', 'Quartier')

    communes = {}
    for nom, description in COMMUNES.items():
        commune, _ = Commune.objects.get_or_create(nom=nom, defaults={'description': description})
        if not commune.description:
            commune.description = description
            commune.save()
        communes[nom] = commune

    for nom, (ancienne, bonne) in DEPLACEMENTS.items():
        deja = Quartier.objects.filter(commune=communes[bonne], nom__iexact=nom).exists()
        if not deja:
            Quartier.objects.filter(commune=communes[ancienne], nom__iexact=nom).update(
                commune=communes[bonne]
            )

    for nom_commune, quartiers in QUARTIERS.items():
        commune = communes[nom_commune]
        for nom in quartiers:
            if not Quartier.objects.filter(commune=commune, nom__iexact=nom).exists():
                Quartier.objects.create(commune=commune, nom=nom)


class Migration(migrations.Migration):

    dependencies = [
        ('localisation', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(appliquer, migrations.RunPython.noop),
    ]
