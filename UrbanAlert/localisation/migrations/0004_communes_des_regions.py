# ==========================================
# LOT 11 — LES 8 RÉGIONS, étape 2/3 : les données
# - Crée les 8 régions et y range les communes.
# - Ajoute les 33 communes urbaines (chefs-lieux de préfecture) des 7 régions
#   de l'intérieur, avec leurs quartiers.
# - Donne à chaque commune son centre.
# Sources : quartiers de l'« Annuaire statistique 2017 de l'administration du
# territoire et de la décentralisation » (MATD, publié par l'Institut national
# de la statistique) ; positions d'OpenStreetMap. Les numéros romains sont
# écrits en chiffres, comme à Conakry (« Petel I » devient « Petel 1 »).
# Rejouable : rien n'est créé deux fois (comparaison sans les majuscules).
# ==========================================

from django.db import migrations

# nom → (latitude et longitude du chef-lieu) ; l'ordre est celui de l'affichage
REGIONS = {
    'Conakry': (9.509, -13.712),
    'Boké': (10.9409, -14.2967),
    'Kindia': (10.0497, -12.8542),
    'Mamou': (10.3741, -12.0836),
    'Labé': (11.3183, -12.2833),
    'Faranah': (10.0425, -10.7408),
    'Kankan': (10.3835, -9.3069),
    'Nzérékoré': (7.759, -8.816),
}

# Les communes de Conakry existent déjà : on leur donne leur centre
CONAKRY = {
    'Kaloum': (9.512, -13.708),
    'Dixinn': (9.548, -13.678),
    'Matam': (9.540, -13.658),
    'Ratoma': (9.590, -13.650),
    'Matoto': (9.575, -13.605),
}

# région → commune → (latitude, longitude, quartiers)
COMMUNES = {
    'Boké': {
        'Boké': (10.9409, -14.2967, [
            'Baralandé', 'Corréra', 'Dibia', 'Djoumaya', 'Gorèye', 'Guillère', 'Kaitiguira',
            'Korignewadé 1', 'Korignewadé 2', 'Koulifaniya', 'Lambanyi', 'Madina', 'Tomboya',
            'Wakrya', 'Yomboya',
        ]),
        'Boffa': (10.1812, -14.0377, [
            'Almamya 1', 'Almamya 2', 'Balandougou', 'Bolondé 1', 'Bolondé 2', 'Dar-es-Salam',
            'Dobinet', 'Dominghia', 'Farenghia', 'Khatia', 'Kossinssing', 'Lakhata', 'Lonking',
            'Marara', 'Sakama', 'Sekhebadé', 'Thia', 'Torodoya', 'Walia', 'Wereya', 'Yimmaya',
        ]),
        'Fria': (10.3670, -13.5830, [
            'Alpha Yaya', 'Aviation 1', 'Aviation 2', 'Fatala', 'Kaoutou École', 'Kaoutou Mosquée',
            'Katourou 2', 'Katourou 3', 'Kolonfikhé', 'Kondé Khouré', 'Kounsikhubely',
            'Sabendé 1', 'Sabendé 2', 'Tabossy', 'Tabossy 1', 'Tigué Lakö', 'Tigué Mosquée',
        ]),
        'Gaoual': (11.7541, -13.2003, [
            'Barkéré', 'Bassanto', 'Dadoun', 'Hafia', 'Houmbaya', 'Kayan', 'Madina Kembera',
            'Sinthourou', 'Toulon',
        ]),
        'Koundara': (12.4852, -13.2985, [
            'Andaïda', 'Athiabaly', 'Boussoura', 'Dar-es-Salam', 'École', 'Hafia', 'Hamdallaye',
            'Mosquée',
        ]),
    },
    'Kindia': {
        'Kindia': (10.0497, -12.8542, [
            'Abattoir 1', 'Abattoir 2', 'Banlieue', 'Bagueya', 'Bamban', 'Bambaya', 'Bendougou',
            'Bokaria', 'Cacia 1', 'Cacia 2', 'Caravansérail', 'Condetta 3', 'Condetta Mosquée',
            'Dar-es-Salam', 'Féréfou 1', 'Féréfou 2', 'Filigbé', 'Fissa École', 'Fissa Hôpital',
            'Gadha Wawa', 'Gangan', 'Garanguelaya', 'Gare', 'Kaaly', 'Kénendé', 'Koba Pastoria',
            'Koliady 1', 'Koliady 2', 'Koumbaya', 'Manquepas Mosquée', 'Manquepas TP', 'Naribily',
            'Sambaya', 'Sarakoléah', 'Ségueya', 'Sékouya', 'Sinaniya', 'Tabounna',
            'Tafory Almamya', 'Tafory Météo', 'Tanéné Kéla', 'Tatagui', 'Thierno Djibiya',
            'Wolia', 'Wondy', 'Yéolé',
        ]),
        'Coyah': (9.7090, -13.3890, [
            'Batouyah', 'Coyah Centre', 'Doumbouyah Alkhaly', 'Doumbouyah Centre',
            'Doumbouyah École', 'Fily 1', 'Fily 2', 'Karouba', 'Km 54', 'Labô', 'Laminayah',
            'Nakiry', 'Nord 1', 'Nord 2', 'Somayah Centre', 'Somayah Labô', 'Somayah Mosquée',
            'Somayah Plateau', 'Tougandé',
        ]),
        'Dubréka': (9.7890, -13.5170, [
            'Ansoumaniah Plateau', 'Ansoumaniah Village', 'Baïlobaya Centre', 'Baïlobaya Plateau',
            'Bondabon', 'Dar-es-Salam', 'Dogbéré', 'Dondolikhouré', 'Fofomeré', 'Gbéréyiré',
            'Kagbélen Plateau', 'Kagbélen Village', 'Keitayah', 'Kénendé', 'Kindiady', 'Kirikilan',
            'Kobian', 'Koléyansira', 'Mafoudia', 'Négueyah', 'Samatran Plateau',
            'Samatran Village', 'Simbaya', 'Tanéné', 'Tangan', 'Terset', 'Tobolon 1', 'Tobolon 2',
            'Tompétin', 'Toumaniah', 'Yorokoguéyah',
        ]),
        'Forécariah': (9.4325, -13.0807, [
            'Fatako 1', 'Fatako 2', 'Koutoumania', 'Madina', 'Tatagui 1', 'Tatagui 2',
        ]),
        'Télimélé': (10.9020, -13.0327, [
            'Baguiré', 'Barkéré', 'Fanta', 'Gomboya', 'Goulgoul', 'Hafia', 'Kolly', 'Megnéré',
            'Mindia', 'Missidéa', 'Niabély', 'Sodio', 'Soïndé', 'Sokoliba',
        ]),
    },
    'Mamou': {
        'Mamou': (10.3741, -12.0836, [
            'Abattoir 1', 'Abattoir 2', 'Almamya Dumez', 'Almamya Mosquée', 'Almamya Résidence',
            'Almamya Terrain', 'Boulbinet', 'Horé Fello 1', 'Horé Fello 2', 'Horé Mamou',
            'Kimbely 1', 'Kimbely 2', 'Koumi', 'Loppé 1', 'Loppé 2', 'Loppé École',
            'Madina Km 15', 'Madina Mosquée', 'Madina Scierie', 'Madina Tambassa', 'Pétel 1',
            'Pétel 2', 'Poudrière 1', 'Poudrière 2', 'Sabou', 'Sèrè', 'Téliko', 'Thiewgol',
        ]),
        'Dalaba': (10.6912, -12.2516, [
            'Dalaba Missidé', 'Dar-es-Salam', 'Diaguissa', 'Hérémakonon', 'Kollaguel',
            'Pellel Yéro', 'Sily', 'Tangama',
        ]),
        'Pita': (11.0565, -12.3950, [
            'Bendougou', 'Dow Saré', 'Gadha Koubi', 'Guémé 1', 'Guémé 2', 'Hafia', 'Ley Saré',
            'Marché 1', 'Marché 2', 'Missira', "N'Douyebhé Sally", 'Salloubhé', 'Séwa',
        ]),
    },
    'Labé': {
        'Labé': (11.3183, -12.2833, [
            'Bambaya', 'Compaya', 'Daka 1', 'Daka 2', 'Donghol', 'Donghol Dayebhé', 'Donghora',
            'Dow Saré', 'Fady', 'Fafabhé', 'Falo Bowé', 'Horé Saala', 'Konkola', 'Koulidara',
            'Kouroula', 'Lombonna', 'Madina', 'Mairie', 'Mosquée', 'Nadhel', 'Pétewel', 'Poréko',
            'Pounthioun', "Saala N'Douyébhé", 'Safatou 1', 'Safatou 2', 'Tata 1', 'Tata 2',
        ]),
        'Koubia': (11.5860, -11.8943, [
            'Bassarata', 'Gordio', 'Hérico', 'Kabéléya', 'Kiri', 'Koubia 1', 'Koubia 2',
            'Madina Korbé', 'Madina Kossi', 'Malamma', 'Missira Timbobhé', 'Moromi',
            'Timba Centre',
        ]),
        'Lélouma': (11.4257, -12.6829, [
            'Diala 1', 'Diala 2', 'Djinkan', 'Kénéri', 'Pétel', 'Poyé', 'Sanama',
        ]),
        'Mali': (12.0755, -12.2957, [
            'Bandouya', 'Bara', 'Bérébéré', 'Bhandou Hollandé', 'Bogoma', 'Donghol Amouyabhé',
            'Donghol Kaasso', 'Horé Fello Yandi', 'Kortoméré', 'Koumba', 'Ley Thiel', 'Mali 1',
            'Mali 2', 'Mali 3', 'Mali Missidé', 'Mali Mosquée', "N'Dantawi", 'Pakaya', 'Sopary',
            'Teinsira', 'Wanwan',
        ]),
        'Tougué': (11.4395, -11.6629, [
            'Ballama', 'Bolé', 'Ganfata', 'Kalanka', 'Kambaya', 'Kégna', 'Keléla', 'Oulenko',
            'Pandjé Fello', 'Sandanké', 'Souméta', 'Soumpoura', 'Tougué 1', 'Tougué 2',
            'Wourétembé',
        ]),
    },
    'Faranah': {
        'Faranah': (10.0425, -10.7408, [
            'Abattoir 1', 'Abattoir 2', 'Aviation', 'Dandaya', 'Faranah Koura', 'Marché 1',
            'Marché 2', 'Mosquée', 'Sirikoloni 1', 'Sirikoloni 2', 'Tonkolonko 1', 'Tonkolonko 2',
        ]),
        'Dabola': (10.7422, -11.1065, [
            'Babilia', 'Baniré', 'Dabolakoro', 'Deux Kilo', 'Foundeng 1', 'Foundeng 2',
            'Hamdallaye', 'Hérémakonon', 'Kalela', 'Kambaya', 'Konkronya', 'Saourou', 'Sincery',
            'Sognessa', 'Tinkisso',
        ]),
        'Dinguiraye': (11.2964, -10.7149, [
            'Ballagnoumaya', 'Bouriah', 'Hellayabhé', 'Kamban Ahidhé', 'Kamban Sabé', 'Kébaly',
            'Koubia Ley Fello', 'Koubia Ley Séré', 'Kouroula', 'Lankon', 'Manden', 'Paradji',
            'Parawol Diagui', 'Sébékoro', 'Tinkisso',
        ]),
        'Kissidougou': (9.1924, -10.0983, [
            'Dar-es-Salam', 'Douninkono', 'Ernesto', 'Farako', 'Gbangban', 'Hamdallaye', 'Kènèma',
            'Kérédou', 'Kèrèma Kono', 'Korodou 1', 'Korodou 2', 'Lymaniya', "M'Balia", 'Madina 1',
            'Madina 2', 'Marah', 'Missira', 'Sogbè 1', 'Sogbè 2', 'Sogbè 3', 'Timbo', 'TP',
            'Yassafè Koro', 'Yassafè Koura',
        ]),
    },
    'Kankan': {
        'Kankan': (10.3835, -9.3069, [
            'Aviation', 'Banankoroda', 'Bordo', 'Bourban', 'Briqueterie', 'Dalako', 'Dar-es-Salam',
            'Djodon', 'Énergie', 'Farako 1', 'Farako 2', 'Gare', 'Hérémakono 1', 'Hérémakono 2',
            'Kabada 1', 'Kabada 2', 'Kankan Koura', 'Konkonikoro', 'Korialen', 'Madina', 'Météo',
            'Missira', 'Salamani', 'Senkefara 1', 'Senkefara 2', 'Sogbè', 'Timbo',
        ]),
        'Kérouané': (9.2706, -9.0076, [
            'Bafouro', 'Diala', 'Iraya', 'Kamandou', 'Koundjan', "M'Balia 1", "M'Balia 2",
            'Manifadou', 'Maténin Moridou', 'Nany Frédou', 'Nasser Marché', 'Nouny Touré',
            'Souloukoudenka',
        ]),
        'Kouroussa': (10.6514, -9.8810, [
            'Diaragbèla 1', 'Diaragbèla 2', 'Doula', 'Komoniko', 'Kouroussa Koura', 'Saman',
            'Samankouda', 'Sando', 'Wassabada', 'Wassako',
        ]),
        'Mandiana': (10.6221, -8.6950, [
            "Château d'Eau", 'Hérémakonon', 'Kadiaran', 'Kissidoukoura', 'Mandiana 1',
            'Noumoussoulou', 'Oudiala', 'Zangbèla',
        ]),
        'Siguiri': (11.4195, -9.1752, [
            'Bambala', 'Bananikoro', 'Bolibana 1', 'Bolibana 2', 'Dankakoro', 'Dankakoura',
            'Diatéla', 'Djilèngbè', 'Énergie', 'Fadjougoula', 'Falama', 'Fodéba Keïta',
            'Fodéoulènbougou', 'Gboukoroma', 'Hérémakonon', 'Kinièbakoro', 'Kissakolèn', 'Kobada',
            'Koda', 'Kofilani', 'Kolènda', 'Kourouni', 'Kouroudakoro 1', 'Kouroudakoro 2',
            'Moyafara', 'Niandankoura', 'ORS', 'Saint-Alexis', 'Saourou', 'Sébékoro',
            'Siguiri Koro 1', 'Siguiri Koro 2', 'Siguiri Koura 1', 'Siguiri Koura 2',
            'Somonobougou Niger', 'Sougoula', 'Tambabougou', 'Téléladji', 'Tiguibiry', 'Yöröla',
        ]),
    },
    'Nzérékoré': {
        'Nzérékoré': (7.7590, -8.8160, [
            'Belle-Vue', 'Commercial', 'Dorota 1', 'Dorota 2', 'Gbangana', 'Gonia 1', 'Gonia 2',
            'Gonia 3', 'Horoya 1', 'Horoya 2', 'Kpoyéba', 'Kwéléyéba', 'Kwitéyapoulou', 'Mohomou',
            'Nakoyakpala', 'Nyen 1', 'Nyen 2', "N'Zébéla Tokpa", 'Sokoura 1', 'Sokoura 2',
            'Tilépoulou', 'Wessoua',
        ]),
        'Beyla': (8.6898, -8.6483, [
            'Banankoro', 'Dabadou', 'Diakolidou Sobakono', 'Diakolidou Tinikan', 'Diakoro',
            'Doukouréla', 'Dramé Oumar', 'Férébory Camara', 'Fooma', 'Gboro', 'Kémé Bouréma',
            'Kissibou', 'Koïmoridou', 'Morisanjarédou', 'Mougnèdou', 'Samory Touré',
        ]),
        'Guéckédou': (8.5616, -10.1328, [
            'Bafilaben', 'Balladou', 'Bambo', 'Boyada', 'Carrière', 'Farako', 'Gbangbayésa',
            'Gnalenko', 'Gnoumouhou', 'Guéckédou Lélé', 'Hermakono', 'Kango', 'Kiessanéi',
            'Macenta Koura', 'Madina', 'Mangala', 'Nongola', 'Sandia', 'Sokoro', 'Waoutoh',
            'Yèndènin',
        ]),
        'Lola': (7.7997, -8.5286, [
            'Balémou', 'Doussou', 'Flaya Po', 'Gama Koni-Koni', 'Gama Yalé', 'Gbécké', 'Gogota 1',
            'Gogota 2', 'Göh', 'Gonota Yalé', 'Gotté Koly', 'Kpélé Koly', 'Lomou', 'Lougouéta 1',
            'Lougouéta 2', 'Momia Koly 1', 'Momia Koly 2', "N'Zon", 'Souowla Koly 1',
            'Souowla Koly 2', 'Thiéta', 'Tighen Mo 1', 'Tighen Mo 2', 'Tokpanata', 'Weyakoré',
            'Woroya Po',
        ]),
        'Macenta': (8.5458, -9.4679, [
            'Bamala', 'Banizé', 'Bokoni 1', 'Bokoni 2', 'Bongomadou', 'Bouzié', 'Bowa 1', 'Bowa 2',
            'Fassankoni', 'Kpagbalamaï', 'Kpokolofassama', 'Macenta Koura', 'Madina', 'Maéta',
            'Mohamed V', 'Moilaminidou', 'Patrice', 'Tripo', 'Zézé Bokoni',
        ]),
        'Yomou': (7.5696, -9.2597, [
            'Gbamou', 'Gbanakoly', 'Gbokomey', 'Kolipilita', 'Komou', 'Koulakoly', 'Kpaolé',
            'Monèkoly',
        ]),
    },
}


def appliquer(apps, schema_editor):
    Region = apps.get_model('localisation', 'Region')
    Commune = apps.get_model('localisation', 'Commune')
    Quartier = apps.get_model('localisation', 'Quartier')

    regions = {}
    for ordre, (nom, (latitude, longitude)) in enumerate(REGIONS.items(), start=1):
        regions[nom], _ = Region.objects.update_or_create(
            nom=nom, defaults={'latitude': latitude, 'longitude': longitude, 'ordre': ordre},
        )

    for nom, (latitude, longitude) in CONAKRY.items():
        Commune.objects.filter(nom=nom).update(
            region=regions['Conakry'], latitude=latitude, longitude=longitude,
        )

    for nom_region, communes in COMMUNES.items():
        for nom, (latitude, longitude, quartiers) in communes.items():
            description = (
                f"Chef-lieu de la région de {nom_region}" if nom == nom_region
                else f"Commune urbaine de la région de {nom_region}"
            )
            commune, creee = Commune.objects.get_or_create(nom=nom, defaults={
                'region': regions[nom_region], 'description': description,
                'latitude': latitude, 'longitude': longitude,
            })
            if not creee:
                Commune.objects.filter(pk=commune.pk).update(
                    region=regions[nom_region], latitude=latitude, longitude=longitude,
                )
            presents = {q.lower() for q in Quartier.objects.filter(commune=commune).values_list('nom', flat=True)}
            Quartier.objects.bulk_create([
                Quartier(commune=commune, nom=q) for q in quartiers if q.lower() not in presents
            ])

    # Une commune ajoutée à la main avant ce lot était forcément à Conakry
    Commune.objects.filter(region=None).update(
        region=regions['Conakry'], latitude=REGIONS['Conakry'][0], longitude=REGIONS['Conakry'][1],
    )


class Migration(migrations.Migration):

    dependencies = [
        ('localisation', '0003_regions'),
    ]

    operations = [
        migrations.RunPython(appliquer, migrations.RunPython.noop),
    ]
