# ==========================================
# TEXTES ET LIEUX DES DONNÉES DE DÉMONSTRATION
# Utilisés par la commande generer_demo. Le « _ » au début du nom
# empêche Django de prendre ce fichier pour une commande.
# ==========================================

# Points de repère à terre, par commune (latitude, longitude).
# Chaque signalement est placé à quelques centaines de mètres de l'un
# d'eux : assez pour la carte et les regroupements, sans viser l'exactitude
# d'un quartier précis.
REPERES_COMMUNES = {
    'Kaloum': [(9.5095, -13.7120), (9.5150, -13.7060), (9.5205, -13.7000), (9.5135, -13.6985)],
    'Dixinn': [(9.5330, -13.6880), (9.5400, -13.6790), (9.5470, -13.6720), (9.5440, -13.6620)],
    'Matam': [(9.5390, -13.6560), (9.5470, -13.6480), (9.5520, -13.6380), (9.5580, -13.6290)],
    'Ratoma': [
        (9.5680, -13.6450), (9.5780, -13.6550), (9.5750, -13.6280), (9.5950, -13.6400),
        (9.6150, -13.6250), (9.6400, -13.6150), (9.6550, -13.5950),
    ],
    'Matoto': [(9.5720, -13.6020), (9.5650, -13.5800), (9.5900, -13.5800), (9.6050, -13.5650), (9.6200, -13.5450)],
}
# Centre-ville, pour une commune absente de la liste ci-dessus
REPERE_PAR_DEFAUT = [(9.5500, -13.6600)]

# Part des signalements par commune (les plus peuplées en tête)
POIDS_COMMUNES = {'Ratoma': 32, 'Matoto': 30, 'Matam': 14, 'Dixinn': 13, 'Kaloum': 11}

# ------------------------------------------
# Lot 11 : les 7 régions de l'intérieur
# ------------------------------------------

# région → (code des identifiants, citoyens, poids des signalements)
# Citoyens : ibraboke1, ibraboke2... ; agent de chaque service dans la
# région : identifiant du service + code (ibravoirkank à Kankan)
REGIONS = {
    'Boké': ('boke', 14, 1.1),
    'Kindia': ('kind', 16, 1.4),
    'Mamou': ('mamo', 12, 0.8),
    'Labé': ('labe', 15, 1.1),
    'Faranah': ('fara', 12, 0.9),
    'Kankan': ('kank', 18, 1.4),
    'Nzérékoré': ('nzer', 16, 1.2),
}
PART_CHEF_LIEU = 0.5           # signalements envoyés du chef-lieu de la région

# Communes au bord de la mer ou d'un estuaire : seules à parler de côte et de mangrove
COMMUNES_COTIERES = ('Boffa', 'Dubréka', 'Forécariah')
TYPES_COTIERS = ('Érosion côtière',)
TYPES_GRANDES_VILLES = ('Feux tricolores en panne',)   # Conakry et chefs-lieux de région
AUTRES_INTERIEUR = {
    "Mangrove coupée en bord de mer": "Arbres de la rive coupés au bord de la rivière",
}
HOPITAL_DE_CONAKRY = "l'hôpital de Donka"

# Rayon de la ville où tombent les signalements, en km (1 par défaut)
RAYONS_VILLES = {
    'Kankan': 1.4, 'Siguiri': 1.3, 'Nzérékoré': 1.5, 'Labé': 1.5, 'Kindia': 1.4, 'Mamou': 1.2,
    'Boffa': 0.5, 'Koubia': 0.6, 'Lélouma': 0.6, 'Mali': 0.7, 'Tougué': 0.7, 'Yomou': 0.6,
    'Mandiana': 0.7, 'Kérouané': 0.7, 'Gaoual': 0.7, 'Dalaba': 0.7, 'Forécariah': 0.6,
}

# Quartiers dont la position est connue (OpenStreetMap). Les autres sont
# répartis autour du centre de leur commune, toujours au même endroit.
POSITIONS_QUARTIERS = {
    'Kindia': {
        'Abattoir 1': (10.0524, -12.8566), 'Abattoir 2': (10.0528, -12.8548), 'Banlieue': (10.0586, -12.8557),
        'Cacia 1': (10.0595, -12.8499), 'Cacia 2': (10.0648, -12.8502), 'Caravansérail': (10.0514, -12.8519),
        'Condetta 3': (10.0376, -12.8521), 'Condetta Mosquée': (10.0412, -12.8574),
        'Dar-es-Salam': (10.0503, -12.8441), 'Féréfou 1': (10.0308, -12.8797), 'Féréfou 2': (10.0332, -12.8847),
        'Filigbé': (10.0272, -12.8336), 'Fissa École': (10.0557, -12.8665), 'Fissa Hôpital': (10.0514, -12.8609),
        'Gadha Wawa': (10.0551, -12.8471), 'Gangan': (10.0438, -12.877), 'Garanguelaya': (10.0659, -12.8578),
        'Gare': (10.0471, -12.8493), 'Kénendé': (10.062, -12.8654), 'Koliady 1': (10.0616, -12.8424),
        'Koliady 2': (10.0742, -12.8516), 'Manquepas Mosquée': (10.046, -12.8576),
        'Manquepas TP': (10.0452, -12.8614), 'Sambaya': (10.0461, -12.8408), 'Sarakoléah': (10.0445, -12.8665),
        'Sékouya': (10.0461, -12.8549), 'Sinaniya': (10.0321, -12.8656), 'Tafory Almamya': (10.0451, -12.8736),
        'Tafory Météo': (10.0374, -12.8758), 'Thierno Djibiya': (10.034, -12.8595), 'Wondy': (10.0389, -12.8434),
        'Yéolé': (10.0487, -12.8521),
    },
    'Dubréka': {
        'Bondabon': (9.7901, -13.4774), 'Dar-es-Salam': (9.7988, -13.4835), 'Dogbéré': (9.7847, -13.5253),
        'Dondolikhouré': (9.7434, -13.476), 'Gbéréyiré': (9.8235, -13.4916), 'Kagbélen Plateau': (9.7256, -13.5019),
        'Kagbélen Village': (9.7428, -13.5011), 'Kénendé': (9.7751, -13.494), 'Kindiady': (9.754, -13.4594),
        'Kirikilan': (9.7113, -13.5197), 'Koléyansira': (9.7851, -13.5391), 'Négueyah': (9.7895, -13.4858),
        'Simbaya': (9.8119, -13.4742), 'Tanéné': (9.8067, -13.4925), 'Terset': (9.8351, -13.5051),
        'Tobolon 1': (9.7243, -13.4917), 'Tobolon 2': (9.7228, -13.5189), 'Tompétin': (9.786, -13.5107),
        'Toumaniah': (9.7942, -13.4972), 'Yorokoguéyah': (9.8505, -13.4721),
    },
    'Télimélé': {
        'Barkéré': (10.9122, -13.0361), 'Hafia': (10.9044, -13.0324), 'Missidéa': (10.9003, -13.0304),
    },
    'Labé': {
        'Compaya': (11.3637, -12.2846),
    },
    'Lélouma': {
        'Diala 1': (11.4182, -12.6773), 'Diala 2': (11.4182, -12.6773), 'Pétel': (11.4324, -12.6804),
    },
    'Mali': {
        'Mali 1': (12.0753, -12.2968), 'Mali 2': (12.0759, -12.2954), 'Mali 3': (12.0738, -12.2965),
        'Mali Mosquée': (12.0783, -12.2968),
    },
    'Kissidougou': {
        'Ernesto': (9.1807, -10.0919), 'Kérédou': (9.1979, -10.0837), 'Korodou 1': (9.1717, -10.0927),
        'Korodou 2': (9.1717, -10.0927),
    },
    'Nzérékoré': {
        'Dorota 1': (7.7539, -8.8146), 'Dorota 2': (7.7539, -8.8146),
    },
    'Guéckédou': {
        'Boyada': (8.5654, -10.1293), 'Gnalenko': (8.5695, -10.1354), 'Kango': (8.5497, -10.1372),
        'Madina': (8.5695, -10.13), 'Mangala': (8.5582, -10.1288), 'Sandia': (8.6095, -10.1028),
        'Yèndènin': (8.5687, -10.1276),
    },
}

# Noms de quartiers qui sont des noms communs : « du quartier Gare », pas « de Gare »
NOMS_COMMUNS = (
    'Abattoir', 'Aviation', 'Banlieue', 'Briqueterie', 'Caravansérail', 'Carrière', "Château d'Eau",
    'Commercial', 'Deux Kilo', 'École', 'Énergie', 'Gare', 'Km 54', 'Mairie', 'Marché', 'Météo',
    'Mosquée', 'Nord', 'ORS', 'Poudrière', 'TP',
)

# Lieu précis, complété par le nom du quartier
LIEUX = [
    "près du marché de {q}",
    "au grand carrefour de {q}",
    "derrière l'école primaire de {q}",
    "face à la grande mosquée de {q}",
    "sur la route principale de {q}",
    "à côté du centre de santé de {q}",
    "devant la station-service de {q}",
    "près du terrain de foot de {q}",
    "à l'entrée de {q}",
    "vers l'arrêt de taxis de {q}",
]

# Titre d'un signalement « Autre (à préciser...) », par catégorie
AUTRES = {
    'Routes et voirie': ["Sable et gravats sur la chaussée", "Glissière de sécurité arrachée"],
    'Eau potable': ["Odeur de chlore très forte au robinet", "Vanne du réseau qui fuit"],
    'Électricité et éclairage public': ["Compteur électrique qui grésille", "Câble arraché par un camion"],
    'Assainissement et drainage': ["Odeurs d'égout persistantes", "Grille de caniveau volée"],
    'Déchets et salubrité': ["Sacs d'ordures déposés devant l'école", "Bac à ordures renversé"],
    'Urbanisme et domaine public': ["Clôture de chantier tombée sur le trottoir", "Kiosque abandonné sur la voie"],
    'Environnement et risques naturels': ["Fumée noire d'un four à charbon", "Mangrove coupée en bord de mer"],
    'Santé publique': ["Seringues usagées près d'une pharmacie", "Eau stagnante dans la cour du centre de santé"],
    'Sécurité et tranquillité publique': ["Rue sans aucune patrouille la nuit", "Attroupements violents le soir"],
}
AUTRES_PAR_DEFAUT = ["Problème à vérifier sur place"]

CONSTATS = [
    "Le problème dure depuis {n} jours.",
    "Cela dure depuis plus d'une semaine.",
    "C'est apparu après la dernière grosse pluie.",
    "Plusieurs voisins l'ont déjà remarqué.",
    "La situation empire de jour en jour.",
    "Je passe par là tous les matins et rien ne change.",
]

# Conséquences, par catégorie
IMPACTS = {
    'Routes et voirie': [
        "Les voitures font des écarts dangereux et les embouteillages se forment aux heures de pointe.",
        "Les taxis-motos refusent maintenant de passer par là.",
        "Un accident a déjà eu lieu la semaine dernière.",
        "Les piétons, surtout les enfants qui vont à l'école, sont en danger.",
    ],
    'Eau potable': [
        "Les familles doivent acheter des bidons d'eau très cher.",
        "Les femmes font la queue des heures à la borne-fontaine voisine.",
        "Beaucoup d'eau potable est perdue chaque jour.",
        "On craint des maladies si ça continue.",
    ],
    'Électricité et éclairage public': [
        "Les commerçants perdent leurs produits frais.",
        "Les enfants ne peuvent plus étudier le soir.",
        "Les gens ont peur de passer à côté, surtout quand il pleut.",
        "La rue est plongée dans le noir et les agressions augmentent.",
    ],
    'Assainissement et drainage': [
        "L'eau sale déborde dans les cours des maisons.",
        "Les moustiques se multiplient et il y a des cas de paludisme.",
        "L'odeur est insupportable pour les riverains.",
        "À chaque pluie, la rue se transforme en rivière.",
    ],
    'Déchets et salubrité': [
        "L'odeur attire les mouches et les rats.",
        "Les ordures bloquent une partie de la route.",
        "Les enfants jouent à côté, c'est dangereux pour leur santé.",
        "À la prochaine pluie, tout va finir dans les caniveaux.",
    ],
    'Urbanisme et domaine public': [
        "Les piétons sont obligés de marcher sur la chaussée.",
        "Les riverains craignent un effondrement.",
        "La circulation est très ralentie.",
        "Les habitants ne peuvent plus profiter de cet espace public.",
    ],
    'Environnement et risques naturels': [
        "Plusieurs maisons sont menacées.",
        "Des familles ont dû quitter leur logement pour la nuit.",
        "La fumée gêne tout le quartier, surtout les enfants.",
        "Le sol recule un peu plus à chaque saison des pluies.",
    ],
    'Santé publique': [
        "Les malades doivent aller jusqu'à l'hôpital de Donka.",
        "Les habitants s'inquiètent pour leurs enfants.",
        "Plusieurs personnes du quartier sont tombées malades.",
        "Personne ne contrôle ce qui se passe.",
    ],
    'Sécurité et tranquillité publique': [
        "Les habitants n'osent plus sortir après 20 h.",
        "Les commerçants ferment plus tôt par peur.",
        "Il y a déjà eu plusieurs blessés.",
        "Le bruit empêche tout le quartier de dormir.",
    ],
}
IMPACTS_PAR_DEFAUT = ["Les habitants attendent une intervention."]

DEMANDES = [
    "Merci d'envoyer une équipe rapidement.",
    "Les habitants attendent une intervention.",
    "Pouvez-vous intervenir avant que quelqu'un ne se blesse ?",
    "Merci de faire le nécessaire.",
    "",
]

# Note de l'agent au passage « en cours » (None : pas de note)
NOTES_PRISE_EN_CHARGE = [
    None, None,
    "Équipe envoyée sur place pour constater.",
    "Intervention programmée cette semaine.",
    "Matériel commandé, travaux dès réception.",
    "Visite de terrain effectuée, travaux planifiés.",
]

NOTES_RESOLUTION = [
    "Travaux terminés, photo jointe.",
    "Intervention réalisée par l'équipe du service.",
    "Réparation effectuée et zone nettoyée.",
    "Problème réglé, merci pour le signalement.",
    "Travaux achevés et contrôlés sur place.",
]

MOTIFS_REJET = [
    "Aucun problème constaté sur place lors de la visite.",
    "Description trop vague : impossible de localiser le problème.",
    "Le problème concerne une propriété privée, pas le domaine public.",
    "Photo sans rapport avec le problème décrit.",
    "Problème déjà réglé avant notre passage.",
]

MOTIFS_TRANSFERT = [
    "Ce problème relève de {service}.",
    "Mauvaise catégorie choisie à l'envoi.",
    "Après visite, le problème concerne {service}.",
]

COMMENTAIRES_SOUTIEN = [
    "Même problème dans ma rue.",
    "Je confirme, c'est dangereux.",
    "Ça dure depuis trop longtemps.",
    "Merci d'avoir signalé, j'allais le faire.",
    "Mon fils a failli tomber hier à cet endroit.",
    "Il faut agir vite avant la prochaine pluie.",
    "Toujours pas réglé ce matin.",
    "Les voisins sont tous d'accord, il faut intervenir.",
]

COMMENTAIRES_RESOLU = [
    "Merci au service, c'est réglé !",
    "Bravo pour l'intervention rapide.",
    "C'est beaucoup mieux maintenant, merci.",
    "Enfin ! Merci à l'équipe.",
]

# « Est-ce vraiment réparé ? » (lot 3)
VERIFICATIONS_OUI = [
    "C'est propre, merci.",
    "Je passe là tous les jours : c'est bien réparé.",
    "Travail correct, enfin on circule.",
    "Réparé, mais il a fallu attendre longtemps.",
    "Rien à redire, merci au service.",
]

VERIFICATIONS_NON = [
    "Ils sont venus, mais rien n'a changé.",
    "Réparé à moitié : le problème revient déjà.",
    "La photo du service ne montre pas le bon endroit.",
    "Toujours pareil ce matin, voyez la photo.",
]

# Lot 7 : le « non » encadré a un motif ; le texte de l'habitant va avec
VERIFICATIONS_NON_PAR_MOTIF = {
    'rien_fait': [
        "Ils sont venus, mais rien n'a changé.",
        "Toujours pareil ce matin, voyez la photo.",
    ],
    'a_moitie': [
        "Réparé à moitié : il reste toute la partie près du carrefour.",
        "Ils ont commencé puis sont repartis, le travail n'est pas fini.",
    ],
    'revenu': [
        "Réparé à moitié : le problème revient déjà.",
        "C'était bon la semaine dernière, mais c'est revenu après la pluie.",
    ],
    'mauvais_endroit': [
        "La photo du service ne montre pas le bon endroit.",
        "Ils ont réparé dans la rue d'à côté, pas ici.",
    ],
}

# Lot 7 : contestation écartée par l'administrateur du service (motif obligatoire)
MOTIFS_CONTESTATION_ECARTEE = [
    "La photo envoyée montre une autre rue : la réparation a bien été faite à l'adresse signalée.",
    "Notre équipe est repassée : l'ouvrage est en état. La flaque visible vient de la pluie d'hier.",
    "Le travail restant relève d'un autre chantier, déjà programmé ; ce signalement-ci est réglé.",
    "Vérification faite sur place avec le chef de quartier : la réparation tient.",
]

# Lot 7 : discussions à plusieurs voix sous un signalement. Rôles : l'auteur,
# deux voisins et l'équipe du service (badge « service · agent »). Moment :
# « ouvert » (avant la prise en charge), « en_cours », « resolu ».
DISCUSSIONS = [
    ('ouvert', [
        ('voisin', "Je confirme, je l'ai vu ce matin sur la route du marché de {quartier}."),
        ('auteur', "Merci. Si vous l'avez vu aussi, appuyez sur « Moi aussi » : ça fait remonter le signalement."),
        ('voisin2', "C'est fait. Les enfants passent par là pour aller à l'école, il faut faire vite."),
    ]),
    ('ouvert', [
        ('voisin', "Quelqu'un sait si la mairie est au courant ?"),
        ('voisin2', "Le signalement part directement au service concerné, pas besoin de passer par la mairie."),
        ('voisin', "D'accord, merci pour l'information."),
    ]),
    ('ouvert', [
        ('voisin', "Ça s'aggrave de jour en jour, il faut une intervention avant la prochaine pluie."),
        ('auteur', "Oui, c'est pour ça que je l'ai signalé. Merci à tous ceux qui confirment."),
    ]),
    ('ouvert', [
        ('voisin2', "Même chose deux rues plus loin, vers la mosquée de {quartier}."),
        ('voisin', "Faites un signalement à part pour cet endroit, avec une photo : ce n'est pas la même équipe qui passera."),
    ]),
    ('en_cours', [
        ('voisin', "Toujours rien de notre côté, quelqu'un a des nouvelles ?"),
        ('equipe', "Bonjour, le dossier est pris en charge. Une équipe passe dans les prochains jours pour évaluer les travaux."),
        ('auteur', "Merci pour la réponse, on reste attentifs."),
    ]),
    ('en_cours', [
        ('equipe', "Bonjour, pour l'équipe sur le terrain : le problème est-il avant ou après le carrefour ?"),
        ('auteur', "Juste après le carrefour, en face de la boutique de téléphones."),
        ('equipe', "Merci, c'est noté. L'équipe a le repère exact."),
    ]),
    ('en_cours', [
        ('voisin2', "J'ai vu une équipe sur place cet après-midi, ça avance."),
        ('voisin', "Bonne nouvelle, merci pour l'information !"),
    ]),
    ('en_cours', [
        ('auteur', "Le délai annoncé arrive bientôt : est-ce que l'intervention est toujours prévue ?"),
        ('equipe', "Oui, elle est prévue cette semaine. Il nous manquait du matériel, il vient d'arriver."),
    ]),
    ('resolu', [
        ('auteur', "C'est réparé, merci au service !"),
        ('voisin', "Je confirme, la rue est dégagée depuis hier."),
        ('equipe', "Merci pour vos signalements et vos confirmations : ils nous aident à intervenir plus vite."),
    ]),
    ('resolu', [
        ('voisin', "Réparé, mais il faudra surveiller à la prochaine pluie."),
        ('equipe', "Bien noté. Si le problème revient, répondez « Non, c'est toujours là » avec une photo prise sur place."),
        ('voisin2', "Merci, on n'y manquera pas."),
    ]),
    ('resolu', [
        ('voisin2', "Enfin ! Ça faisait des semaines qu'on attendait."),
        ('auteur', "Merci à tous pour les confirmations, ça a compté."),
    ]),
]

MOTIFS_FAUX_RESOLU = [
    "La photo de l'habitant montre que le travail n'était pas terminé. L'équipe repasse.",
    "Réparation provisoire qui n'a pas tenu. Intervention reprogrammée.",
    "Erreur d'adresse de l'équipe : elle intervient au bon endroit cette semaine.",
]

COMMENTAIRES_RETARD = [
    "Toujours rien depuis mon signalement.",
    "Le délai est dépassé, quand allez-vous intervenir ?",
]


# Refus d'une demande de paiement (rémunération simulée, lot 4)
MOTIFS_REFUS_PAIEMENT = [
    "Plusieurs signalements de ce compte ont été retirés ce mois-ci : nous vérifions avant de payer.",
    "Le numéro indiqué ne répond pas au nom du compte. Mettez-le à jour puis refaites la demande.",
    "Activité inhabituelle sur ce compte : demande suspendue le temps d'une vérification.",
]


# ------------------------------------------
# Lot 4 bis : dégâts causés par un tiers et conduites dangereuses
# ------------------------------------------

# Sous-catégories où l'habitant peut avoir vu le véhicule responsable,
# avec les véhicules plausibles et le récit
DEGATS_TIERS = {
    'Trottoir dégradé ou absent': (['camion', 'camion', 'engin', 'minibus'], [
        "Le camion est monté sur le trottoir pour éviter le bouchon et a cassé les bordures.",
        "Une toupie de béton a reculé sur le trottoir : les dalles sont fendues sur plusieurs mètres.",
        "Le minibus a roulé sur le trottoir pour doubler la file, les bordures sont arrachées.",
    ]),
    'Poteau penché, cassé ou pourri': (['camion', 'voiture', 'minibus'], [
        "Un camion a accroché le poteau en manœuvrant, il penche au-dessus de la route.",
        "Une voiture a perdu le contrôle la nuit et a percuté le poteau.",
    ]),
    'Lampadaire endommagé ou volé': (['camion', 'voiture'], [
        "Un camion benne a heurté le lampadaire en reculant, il est couché sur le trottoir.",
    ]),
    'Panneau de signalisation absent ou abîmé': (['camion', 'voiture', 'moto'], [
        "Un camion a plié le panneau en prenant le virage trop large.",
        "Une voiture a renversé le panneau stop en sortant de la route.",
    ]),
    'Pont ou passerelle endommagé': (['camion'], [
        "Un camion trop chargé a arraché le garde-corps de la passerelle.",
    ]),
    'Caniveau cassé ou effondré': (['camion', 'engin'], [
        "Un engin de chantier a écrasé les dalles du caniveau en se garant.",
    ]),
}
PART_CAUSE_CONNUE = 0.7

PLAQUES_LETTRES = ['RC', 'RC', 'RC', 'AG', 'AB', 'KD']

# Conduites dangereuses : titre, description (avec le lieu) et véhicules
CONDUITES = [
    ("Camion sur le trottoir pour éviter le bouchon", ['camion'],
     "Un camion est monté sur le trottoir {lieu} pour contourner le bouchon, au milieu des piétons. Les commerçants ont dû se pousser."),
    ("Taxi-moto à contresens", ['moto'],
     "Plusieurs taxis-motos remontent la voie à contresens {lieu} aux heures de pointe. Un piéton a failli être renversé."),
    ("Minibus qui roule sur le trottoir", ['minibus'],
     "Un minibus roule sur le trottoir {lieu} pour doubler la file. Les élèves qui sortent de l'école sont en danger."),
    ("Voiture à très grande vitesse devant l'école", ['voiture'],
     "Une voiture passe chaque matin à très grande vitesse {lieu}, juste devant l'école, sans ralentir au passage piéton."),
    ("Camion benne qui dépose ses gravats sur la chaussée", ['camion'],
     "Un camion benne roule benne ouverte {lieu} et perd des gravats sur la chaussée : les motos glissent."),
]
NOTES_CONDUITE = [
    "Conducteur identifié par la police routière et verbalisé.",
    "Véhicule retrouvé grâce à la vidéo : le propriétaire a été convoqué et averti.",
    "Contrôles renforcés à cet endroit aux heures de pointe : plusieurs conducteurs verbalisés.",
    "Le transporteur a été convoqué ; le chauffeur est suspendu par son employeur.",
]

# Suivi « casseur-payeur »
NOTES_SUIVI = [
    "Le transporteur s'est engagé à payer la réfection.",
    "Le propriétaire du véhicule a été convoqué au service.",
    "Dossier transmis à la police routière pour le procès-verbal.",
    "Le responsable a réglé le montant du préjudice au service.",
]

# Réponses officielles du service (publiques)
REPONSES_DEGAT = [
    "Merci pour votre signalement et pour la vidéo. Le véhicule a été identifié et son propriétaire convoqué : "
    "la réparation sera à ses frais.",
    "Merci aux habitants qui ont relayé cette information. Le responsable a été retrouvé ; "
    "les travaux de remise en état sont programmés à ses frais.",
    "Nous avons bien reçu votre signalement. Une équipe a constaté les dégâts et la recherche du véhicule est en cours "
    "avec la police routière.",
]
REPONSES_GENERALES = [
    "Merci pour ce signalement. Une équipe passe sur place cette semaine pour évaluer les travaux.",
    "Bonjour, l'intervention est programmée. Nous vous tiendrons informés de son avancement ici.",
    "Merci de votre patience : le matériel est commandé, les travaux commencent dès sa livraison.",
]


# ------------------------------------------
# Lot 5 : missions des services
# (titre, description, service, types acceptés, commune, centre, rayon en m,
# bonus, places, objectif, début, date limite, réservée aux certifiés, bilan ;
# « envois » : signalements prévus dans la zone sur toute la durée)
# Le début et la date limite sont des (mois, jour) de 2026 ; (1, x) = 2027.
# ------------------------------------------
MISSIONS = [
    {
        'titre': "Recenser les nids-de-poule de Ratoma avant les pluies",
        'description': (
            "Avant les grosses pluies, aidez la voirie à repérer chaque nid-de-poule et chaque "
            "affaissement de chaussée autour de Hamdallaye et de Bambeto. Une photo par trou, "
            "le repère bien placé : l'équipe de rebouchage partira de votre carte."
        ),
        'service': 'Routes et voirie',
        'types': ['Nid-de-poule ou chaussée dégradée', 'Affaissement ou effondrement de chaussée',
                  'Route en terre impraticable (boue, ravines)'],
        'commune': 'Ratoma', 'centre': (9.5780, -13.6550), 'rayon_m': 1500, 'bonus': 5, 'places': 15, 'objectif': 15, 'envois': 15,
        'debut': (8, 1), 'limite': (9, 15), 'certifies': False,
        'bilan': "Merci à tous : les trous recensés ont servi à planifier le rebouchage de septembre.",
    },
    {
        'titre': "Caniveaux bouchés et eau stagnante à Matoto",
        'description': (
            "Saison des pluies : signalez les caniveaux bouchés, les canaux obstrués et les flaques "
            "qui ne sèchent pas autour de Matoto. Ce sont des gîtes à moustiques : chaque signalement "
            "validé aide l'équipe de curage à passer au bon endroit."
        ),
        'service': 'Assainissement et drainage',
        'types': ['Caniveau bouché', 'Canal de drainage obstrué', 'Eau stagnante (gîte à moustiques)',
                  'Rue qui reste inondée après la pluie'],
        'commune': 'Matoto', 'centre': (9.5720, -13.6020), 'rayon_m': 1800, 'bonus': 8, 'places': 20, 'objectif': 20, 'envois': 24,
        'debut': (8, 10), 'limite': (9, 30), 'certifies': False,
        'bilan': "Les canaux signalés ont été curés en priorité. Merci aux habitants de Matoto.",
    },
    {
        'titre': "Lampadaires éteints à Kaloum",
        'description': (
            "Le service de l'éclairage fait le tour des lampadaires de Kaloum. Signalez ceux qui sont "
            "éteints, cassés ou volés, et les rues restées sans lumière, de préférence le soir."
        ),
        'service': 'Électricité et éclairage public',
        'types': ['Lampadaire éteint', 'Lampadaire endommagé ou volé', 'Rue sans éclairage public'],
        'commune': 'Kaloum', 'centre': (9.5150, -13.7060), 'rayon_m': 1300, 'bonus': 4, 'places': 10, 'objectif': 12, 'envois': 11,
        'debut': (10, 1), 'limite': (11, 30), 'certifies': False,
        'bilan': "Recensement terminé : la liste des lampadaires à remplacer est transmise à l'EDG.",
    },
    {
        'titre': "Dépôts sauvages d'ordures à Matam",
        'description': (
            "Avant les fêtes, la propreté urbaine veut faire disparaître les dépôts sauvages de Matam. "
            "Signalez les tas d'ordures, les points de collecte qui débordent et les feux d'ordures."
        ),
        'service': 'Déchets et salubrité',
        'types': ["Dépôt sauvage d'ordures", 'Point de collecte plein ou débordant', "Brûlage d'ordures"],
        'commune': 'Matam', 'centre': (9.5470, -13.6480), 'rayon_m': 1500, 'bonus': 5, 'places': 12, 'objectif': 25, 'envois': 22,
        'debut': (11, 15), 'limite': (1, 15), 'certifies': False, 'bilan': '',
    },
    {
        'titre': "Trottoirs abîmés par les camions à Dixinn",
        'description': (
            "Des camions montent sur les trottoirs pour éviter les embouteillages. Signalez les trottoirs "
            "cassés : si vous avez vu le véhicule, indiquez-le (« Je sais ce qui a causé ce dégât »)."
        ),
        'service': 'Routes et voirie',
        'types': ['Trottoir dégradé ou absent'],
        'commune': 'Dixinn', 'centre': (9.5400, -13.6790), 'rayon_m': 1500, 'bonus': 6, 'places': 10, 'objectif': 12, 'envois': 12,
        'debut': (12, 1), 'limite': (1, 20), 'certifies': False, 'bilan': '',
    },
    {
        'titre': "Fils électriques dangereux à Ratoma",
        'description': (
            "Mission réservée aux signaleurs certifiés : repérer les fils tombés, les câbles trop bas et "
            "les poteaux penchés. Ne touchez à rien et restez à distance : une photo suffit."
        ),
        'service': 'Électricité et éclairage public',
        'types': ['Fils électriques tombés ou à nu', 'Câbles trop bas au-dessus de la rue',
                  'Poteau penché, cassé ou pourri'],
        'commune': 'Ratoma', 'centre': (9.5950, -13.6400), 'rayon_m': 2000, 'bonus': 10, 'places': 8, 'objectif': 10, 'envois': 0,
        'debut': (12, 5), 'limite': (1, 31), 'certifies': True, 'bilan': '',
    },
    # Lot 11 : une mission dans chaque région de l'intérieur
    {
        'titre': "Forages et bornes-fontaines en panne à Kankan",
        'description': (
            "Avant la saison sèche, le service de l'eau veut connaître chaque forage et chaque "
            "borne-fontaine en panne de la ville. Une photo du point d'eau et le repère sur la carte "
            "suffisent : l'équipe de réparation suivra vos signalements."
        ),
        'service': 'Eau potable',
        'types': ['Forage ou puits public en panne', 'Borne-fontaine en panne', 'Fuite sur une conduite'],
        'commune': 'Kankan', 'centre': (10.3835, -9.3069), 'rayon_m': 1600, 'bonus': 7, 'places': 12, 'objectif': 15, 'envois': 11,
        'debut': (10, 15), 'limite': (11, 30), 'certifies': False,
        'bilan': "Les points d'eau signalés sont vérifiés et les pompes commandées. Merci aux habitants de Kankan.",
    },
    {
        'titre': "Ravins et rues coupées par la pluie à Labé",
        'description': (
            "Les pluies ont creusé des ravins dans plusieurs quartiers de Labé. Signalez les rues "
            "coupées et les sols qui partent, à bonne distance du bord : le service de "
            "l'environnement prépare les travaux de protection."
        ),
        'service': 'Environnement et risques naturels',
        'types': ['Ravinement ou érosion du sol', 'Éboulement ou glissement de terrain',
                  'Arbre tombé ou menaçant de tomber'],
        'commune': 'Labé', 'centre': (11.3183, -12.2833), 'rayon_m': 1700, 'bonus': 6, 'places': 12, 'objectif': 12, 'envois': 9,
        'debut': (9, 1), 'limite': (10, 15), 'certifies': False,
        'bilan': "Les ravins les plus proches des maisons seront traités en premier. Merci à tous.",
    },
    {
        'titre': "Routes abîmées par les camions à Boké",
        'description': (
            "Les camions des mines abîment la chaussée. Signalez les trous, les affaissements et les "
            "tronçons dangereux : si vous avez vu le véhicule, indiquez-le (« Je sais ce qui a causé "
            "ce dégât »)."
        ),
        'service': 'Routes et voirie',
        'types': ['Nid-de-poule ou chaussée dégradée', 'Affaissement ou effondrement de chaussée',
                  'Carrefour ou tronçon accidentogène'],
        'commune': 'Boké', 'centre': (10.9409, -14.2967), 'rayon_m': 1300, 'bonus': 6, 'places': 10, 'objectif': 12, 'envois': 12,
        'debut': (12, 1), 'limite': (1, 25), 'certifies': False, 'bilan': '',
    },
    {
        'titre': "Kindia propre : les dépôts d'ordures à enlever",
        'description': (
            "La ville prépare une grande opération de nettoyage. Signalez les dépôts sauvages, les "
            "points de collecte pleins et les abords de marché insalubres de votre quartier."
        ),
        'service': 'Déchets et salubrité',
        'types': ["Dépôt sauvage d'ordures", 'Point de collecte plein ou débordant', 'Marché insalubre'],
        'commune': 'Kindia', 'centre': (10.0497, -12.8542), 'rayon_m': 1700, 'bonus': 5, 'places': 14, 'objectif': 18, 'envois': 14,
        'debut': (12, 5), 'limite': (1, 20), 'certifies': False, 'bilan': '',
    },
    {
        'titre': "Caniveaux bouchés à Nzérékoré",
        'description': (
            "Il pleut presque toute l'année en Forêt : les caniveaux bouchés inondent les rues. "
            "Signalez-les, avec les eaux stagnantes, pour préparer le curage des quartiers bas."
        ),
        'service': 'Assainissement et drainage',
        'types': ['Caniveau bouché', 'Eau stagnante (gîte à moustiques)', 'Rue qui reste inondée après la pluie'],
        'commune': 'Nzérékoré', 'centre': (7.7590, -8.8160), 'rayon_m': 1700, 'bonus': 6, 'places': 12, 'objectif': 14, 'envois': 12,
        'debut': (9, 10), 'limite': (10, 31), 'certifies': False,
        'bilan': "Le curage a commencé par les rues que vous avez signalées. Merci aux habitants.",
    },
    {
        'titre': "Rues sans lumière à Faranah",
        'description': (
            "Le service de l'éclairage prépare la pose de lampes solaires. Signalez les rues sans "
            "éclairage et les lampadaires éteints, de préférence à la tombée de la nuit."
        ),
        'service': 'Électricité et éclairage public',
        'types': ['Rue sans éclairage public', 'Lampadaire éteint', 'Lampadaire endommagé ou volé'],
        'commune': 'Faranah', 'centre': (10.0425, -10.7408), 'rayon_m': 1200, 'bonus': 5, 'places': 10, 'objectif': 12, 'envois': 9,
        'debut': (12, 10), 'limite': (1, 31), 'certifies': False, 'bilan': '',
    },
    {
        'titre': "Trottoirs et rues encombrés au carrefour de Mamou",
        'description': (
            "Mamou est le carrefour du pays : étals, garages et stationnements débordent sur la route. "
            "Signalez les endroits où les piétons n'ont plus la place de passer."
        ),
        'service': 'Urbanisme et domaine public',
        'types': ['Occupation anarchique du trottoir (étals, kiosques)', 'Garage ou atelier sur la voie publique',
                  'Parking ou gare routière sauvage'],
        'commune': 'Mamou', 'centre': (10.3741, -12.0836), 'rayon_m': 1400, 'bonus': 4, 'places': 10, 'objectif': 10, 'envois': 8,
        'debut': (11, 20), 'limite': (1, 10), 'certifies': False, 'bilan': '',
    },
]
PART_REFUS_MISSION = 0.08
MOTIFS_REFUS_MISSION = [
    "Photo trop floue pour vérifier le problème.",
    "Le problème est déjà réparé sur la photo.",
    "Ce n'est pas le type de problème recherché par la mission.",
    "Même endroit qu'un signalement déjà validé pour la mission.",
]
MOTIF_REFUS_REJETE = "Le signalement a été rejeté par le service : il ne compte pas pour la mission."


# ------------------------------------------
# Lot 6 : agents de terrain des services (noms fictifs)
# ------------------------------------------

PRENOMS_AGENTS = [
    "Mamadou", "Alpha", "Ibrahima", "Ousmane", "Abdoulaye", "Sékou", "Mohamed", "Thierno",
    "Lansana", "Moussa", "Boubacar", "Amadou", "Fatoumata", "Mariama", "Aïssatou", "Kadiatou",
    "Hawa", "Fanta", "Mariam", "Djénabou", "Aminata", "Oumou", "Saran", "Nènè",
]
NOMS_AGENTS = [
    "Diallo", "Barry", "Bah", "Camara", "Sylla", "Soumah", "Condé", "Keïta", "Touré", "Kouyaté",
    "Baldé", "Sow", "Cissé", "Doumbouya", "Kaba", "Fofana", "Bangoura", "Traoré", "Konaté", "Kanté",
]
# « Je m'en occupe » : les agents prennent eux-mêmes la plupart des dossiers ;
# l'administrateur du service en confie certains, et en traite lui-même quelques-uns
PART_TRAITES_PAR_L_ADMINISTRATEUR = 0.15
PART_CONFIES_PAR_L_ADMINISTRATEUR = 0.25
PART_EN_ATTENTE_PRIS = 0.3     # signalements en attente déjà pris par un agent
PART_SUR_PLACE = 0.55          # dossiers d'un agent où il a dit « Je suis sur place »

# Lot 6 bis : l'administrateur du service propose un dossier à un agent,
# qui l'accepte ou le refuse ; notes internes de l'équipe
PART_REFUS_AVANT_ACCEPTATION = 0.15  # dossiers confiés qu'un premier agent avait refusés
PART_EN_ATTENTE_PROPOSES = 0.12      # en attente : proposés à un agent qui n'a pas encore répondu
PART_EN_ATTENTE_REFUSES = 0.05       # en attente : refusés, l'administrateur doit décider
PART_AVEC_NOTES = 0.3                # dossiers d'un agent avec des notes internes
MOTIFS_REFUS = [
    "En congé jusqu'à lundi.",
    "Trop loin de mon secteur cette semaine.",
    "Je n'ai pas le matériel pour ce type de travaux.",
    "Déjà trois chantiers en cours.",
    "Il faut une équipe de deux pour ce dossier.",
    "",
]
NOTES_INTERNES = [
    "Il faut une échelle de 4 m pour atteindre le poteau.",
    "Le gardien de l'école ouvre le portail après 10 h.",
    "Accès difficile en voiture : se garer au carrefour et finir à pied.",
    "Matériel commandé, livraison prévue en fin de semaine.",
    "Le chef de quartier est au courant et peut guider l'équipe.",
    "Prévoir des sacs de ciment supplémentaires.",
    "Passer en fin de matinée : il y a trop de monde au marché avant.",
    "Vu sur place : c'est plus étendu que sur les photos du signalement.",
    "Une partie est sur un terrain privé, à voir avec l'urbanisme.",
    "Revenir après la pluie pour vérifier l'écoulement.",
    "Un riverain propose de garder le matériel chez lui pendant les travaux.",
    "Travaux à faire avec l'entreprise partenaire.",
]


# ------------------------------------------
# Lot 8 : annonces de travaux (par icône du service)
# moment : en_cours, a_venir, terminee, annulee ; jours = (début, fin)
# comptés depuis la fin de la démonstration
# ------------------------------------------
ANNONCES = [
    {
        'icone': 'route', 'nature': 'route_fermee', 'moment': 'en_cours', 'jours': (-2, 4), 'rayon_m': 600,
        'titre': "Réfection de la chaussée : route fermée entre deux carrefours",
        'description': "La chaussée est refaite sur toute la largeur. Circulation fermée de 7 h à 18 h, "
                       "déviation par les rues parallèles. Piétons : passage maintenu côté marché.",
        'lieu': "Entre le grand carrefour et le marché",
    },
    {
        'icone': 'route', 'nature': 'travaux', 'moment': 'a_venir', 'jours': (2, 9), 'rayon_m': 400,
        'titre': "Rebouchage des nids-de-poule sur l'axe principal",
        'description': "L'équipe de la voirie rebouche les nids-de-poule signalés ces dernières semaines. "
                       "Circulation alternée, ralentissez près des engins.",
        'lieu': "Axe principal du quartier",
    },
    {
        'icone': 'gouttes', 'nature': 'coupure_eau', 'moment': 'en_cours', 'jours': (-1, 1), 'rayon_m': 1200,
        'titre': "Coupure d'eau pour remplacer une conduite principale",
        'description': "Une conduite principale est remplacée. L'eau est coupée de 6 h à 20 h ; des camions-citernes "
                       "passent devant l'école à 10 h et à 16 h. Gardez une réserve pour la journée.",
        'lieu': "Secteur du château d'eau",
    },
    {
        'icone': 'gouttes', 'nature': 'coupure_eau', 'moment': 'terminee', 'jours': (-25, -24), 'rayon_m': 900,
        'titre': "Coupure d'eau pour raccorder le nouveau réservoir",
        'description': "Raccordement du nouveau réservoir au réseau. L'eau revient dans la soirée, d'abord trouble : "
                       "laissez couler quelques minutes avant de la boire.",
        'lieu': "Autour du nouveau réservoir",
    },
    {
        'icone': 'eclair', 'nature': 'coupure_electricite', 'moment': 'a_venir', 'jours': (1, 2), 'rayon_m': 1500,
        'titre': "Coupure d'électricité pour changer un transformateur",
        'description': "Le transformateur du quartier est remplacé. Courant coupé de 8 h à 15 h. "
                       "Débranchez les appareils sensibles avant la coupure.",
        'lieu': "Poste de transformation du quartier",
    },
    {
        'icone': 'eclair', 'nature': 'travaux', 'moment': 'annulee', 'jours': (3, 5), 'rayon_m': 500,
        'titre': "Remplacement des lampadaires de la corniche",
        'description': "Les lampadaires en panne de la corniche sont remplacés par des lampes solaires.",
        'lieu': "Corniche",
        'motif_annulation': "Livraison des lampes solaires retardée : nouvelle date annoncée dès réception.",
    },
    {
        'icone': 'vagues', 'nature': 'travaux', 'moment': 'en_cours', 'jours': (-3, 6), 'rayon_m': 700,
        'titre': "Curage des caniveaux avant les grandes pluies",
        'description': "Les caniveaux sont curés rue par rue. Ne jetez rien dedans pendant les travaux ; "
                       "les déchets retirés sont enlevés le soir même.",
        'lieu': "Rues basses, près du canal",
    },
    {
        'icone': 'poubelle', 'nature': 'collecte', 'moment': 'a_venir', 'jours': (3, 4), 'rayon_m': 1000,
        'titre': "Grand nettoyage du samedi : collecte des encombrants",
        'description': "Journée de salubrité : déposez les encombrants devant chez vous avant 8 h, les camions "
                       "passent toute la matinée. Les habitants volontaires sont les bienvenus.",
        'lieu': "Tout le quartier",
    },
    {
        'icone': 'batiment', 'nature': 'travaux', 'moment': 'terminee', 'jours': (-30, -20), 'rayon_m': 300,
        'titre': "Démolition d'un bâtiment menaçant ruine",
        'description': "Démolition sécurisée d'un bâtiment déclaré dangereux. Périmètre interdit autour du chantier.",
        'lieu': "Rue derrière la mosquée",
    },
    {
        'icone': 'feuille', 'nature': 'travaux', 'moment': 'en_cours', 'jours': (-5, 10), 'rayon_m': 500,
        'titre': "Plantation d'arbres le long du boulevard",
        'description': "Des arbres sont plantés le long du boulevard. Les trottoirs sont en partie occupés ; "
                       "merci de ne pas garer de véhicule sur les fosses de plantation.",
        'lieu': "Boulevard principal",
    },
    # Lot 11 : une annonce dans chaque région de l'intérieur
    {
        'icone': 'route', 'nature': 'travaux', 'moment': 'en_cours', 'jours': (-4, 8), 'rayon_m': 800, 'region': 'Boké',
        'titre': "Boké : reprise de la chaussée abîmée par les camions",
        'description': "La chaussée est reprise sur l'axe emprunté par les camions. Circulation alternée de 7 h à 18 h ; "
                       "les poids lourds passent par la déviation.",
        'lieu': "Axe principal, à l'entrée de la ville",
    },
    {
        'icone': 'poubelle', 'nature': 'collecte', 'moment': 'a_venir', 'jours': (4, 5), 'rayon_m': 1200, 'region': 'Kindia',
        'titre': "Kindia propre : grande journée de nettoyage",
        'description': "Les habitants et les agents nettoient ensemble les abords du marché. Déposez vos encombrants "
                       "avant 8 h, les camions passent toute la matinée.",
        'lieu': "Autour du marché",
    },
    {
        'icone': 'route', 'nature': 'route_fermee', 'moment': 'a_venir', 'jours': (2, 5), 'rayon_m': 500, 'region': 'Mamou',
        'titre': "Mamou : carrefour fermé pour refaire le revêtement",
        'description': "Le revêtement du carrefour est refait. Les véhicules pour Labé, Faranah et Conakry suivent la "
                       "déviation indiquée par les agents.",
        'lieu': "Grand carrefour",
    },
    {
        'icone': 'gouttes', 'nature': 'coupure_eau', 'moment': 'en_cours', 'jours': (-1, 2), 'rayon_m': 1000, 'region': 'Labé',
        'titre': "Labé : coupure d'eau pour réparer une conduite",
        'description': "Une conduite percée est remplacée. L'eau est coupée de 7 h à 19 h ; un camion-citerne passe "
                       "devant l'école à 10 h et à 16 h.",
        'lieu': "Quartiers du centre",
    },
    {
        'icone': 'eclair', 'nature': 'travaux', 'moment': 'a_venir', 'jours': (5, 12), 'rayon_m': 700, 'region': 'Faranah',
        'titre': "Faranah : pose de lampadaires solaires",
        'description': "Des lampadaires solaires sont posés dans les rues signalées sans éclairage. Merci de laisser "
                       "l'accès libre aux équipes.",
        'lieu': "Rues autour du marché",
    },
    {
        'icone': 'gouttes', 'nature': 'travaux', 'moment': 'en_cours', 'jours': (-6, 5), 'rayon_m': 1000, 'region': 'Kankan',
        'titre': "Kankan : réparation des forages signalés",
        'description': "Les forages en panne signalés par les habitants sont réparés l'un après l'autre. Le point d'eau "
                       "le plus proche reste ouvert pendant les travaux.",
        'lieu': "Quartiers signalés pendant la mission",
    },
    {
        'icone': 'vagues', 'nature': 'travaux', 'moment': 'terminee', 'jours': (-35, -22), 'rayon_m': 900, 'region': 'Nzérékoré',
        'titre': "Nzérékoré : curage des caniveaux des quartiers bas",
        'description': "Les caniveaux signalés pendant la mission sont curés. Ne jetez rien dedans : les déchets retirés "
                       "sont enlevés le soir même.",
        'lieu': "Quartiers bas",
    },
]

# Délais réglés par les administrateurs des services (journal d'administration)
MOTIFS_DELAI = [
    "délai trop court pour commander les pièces",
    "l'équipe est renforcée : on peut aller plus vite",
    "priorité de la saison des pluies",
]
