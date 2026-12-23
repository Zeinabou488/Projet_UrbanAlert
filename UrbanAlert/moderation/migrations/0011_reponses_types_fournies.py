# ==========================================
# Réponses types fournies par le site (lot 6 bis)
# Chaque service reçoit sa propre copie : son administrateur peut la
# modifier ou la retirer sans toucher aux autres services.
# Repères remplacés à l'insertion : {numero}, {type}, {quartier},
# {commune}, {service}.
# Migration de données séparée de la création des tables.
# ==========================================

from django.db import migrations

COMMUNES = {
    'en_cours': [
        ("Intervention programmée",
         "Votre signalement a bien été reçu par le {service}. Une intervention est programmée "
         "à {quartier} ; vous recevrez une notification à chaque étape."),
        ("Équipe envoyée sur place",
         "Une équipe du service se rend à {quartier} pour constater le problème et organiser les travaux."),
        ("En attente de matériel",
         "Le problème est confirmé. Les travaux commenceront dès que le matériel nécessaire sera disponible."),
        ("Confié à une entreprise",
         "Les travaux ont été confiés à une entreprise partenaire. Le service suit le chantier jusqu'à la fin."),
    ],
    'resolu': [
        ("Travaux terminés",
         "Les travaux sont terminés à {quartier}. La photo jointe montre le résultat. Merci pour votre signalement !"),
        ("Réparation provisoire",
         "Une réparation provisoire supprime le danger. La réparation définitive est inscrite au programme du service."),
        ("Réglé avec un partenaire",
         "Le problème a été réglé avec le gestionnaire concerné. Merci pour votre signalement."),
    ],
    'rejet': [
        ("Hors du domaine public",
         "Ce problème concerne un terrain ou un bâtiment privé : il ne relève pas des services de la ville."),
        ("Informations insuffisantes",
         "Les informations et les photos ne permettent pas de situer ou de comprendre le problème. "
         "Vous pouvez le signaler à nouveau avec une photo nette et une position précise."),
        ("Introuvable sur place",
         "L'équipe s'est rendue sur place et n'a pas trouvé le problème signalé."),
        ("Déjà réglé",
         "Le problème avait déjà été réglé avant le passage de l'équipe."),
        ("Contenu inapproprié",
         "Ce signalement ne respecte pas les règles du site (propos injurieux, photo sans rapport "
         "ou informations personnelles)."),
    ],
    'reponse': [
        ("Accusé de réception",
         "Bonjour, le {service} a bien reçu ce signalement (n° {numero}). "
         "Il est inscrit dans le programme d'intervention."),
        ("Travaux prévus dans le secteur",
         "Des travaux sont prévus dans le secteur de {quartier}. Ils régleront ce problème ; "
         "la date sera publiée ici dès qu'elle sera fixée."),
        ("Appel à la prudence",
         "En attendant l'intervention, prudence aux abords de ce lieu, en particulier la nuit."),
        ("Merci aux habitants",
         "Merci aux habitants qui ont confirmé ce problème : leurs signalements aident le service "
         "à fixer les priorités."),
    ],
}

# Une note de résolution propre à chaque service, en tête de liste
PROPRES = {
    'Routes et voirie': ("Chaussée réparée", "La chaussée a été réparée à {quartier} : le passage est de nouveau sûr."),
    'Eau potable': ("Fuite réparée", "La fuite a été réparée et l'eau est rétablie à {quartier}."),
    'Électricité et éclairage public': (
        "Éclairage rétabli", "L'éclairage a été rétabli à {quartier}. Merci pour votre signalement !"),
    'Assainissement et drainage': (
        "Caniveau curé", "Le caniveau a été curé et l'eau s'écoule de nouveau à {quartier}."),
    'Déchets et salubrité': (
        "Dépôt enlevé", "Le dépôt d'ordures a été enlevé et le site nettoyé. Merci de nous aider à garder "
        "{quartier} propre."),
    'Urbanisme et domaine public': (
        "Équipement remis en état", "L'équipement public a été remis en état à {quartier}."),
    'Environnement et risques naturels': (
        "Danger écarté", "Le danger a été écarté à {quartier} (arbre élagué ou évacué, zone sécurisée)."),
    'Santé publique': (
        "Traitement effectué", "Le site a été traité et assaini à {quartier}."),
    'Sécurité et tranquillité publique': (
        "Contrôle effectué", "Une patrouille a contrôlé les lieux à {quartier} et pris les mesures nécessaires."),
}


def creer(apps, schema_editor):
    Categorie = apps.get_model('signalements', 'CategorieProbleme')
    ReponseType = apps.get_model('moderation', 'ReponseType')
    lignes = []
    for categorie in Categorie.objects.all():
        for usage, modeles in COMMUNES.items():
            liste = list(modeles)
            if usage == 'resolu' and categorie.nom in PROPRES:
                liste.insert(0, PROPRES[categorie.nom])
            for ordre, (titre, texte) in enumerate(liste, start=1):
                lignes.append(ReponseType(
                    categorie=categorie, usage=usage, titre=titre, texte=texte, fournie=True, ordre=ordre,
                ))
    ReponseType.objects.bulk_create(lignes)


def retirer(apps, schema_editor):
    apps.get_model('moderation', 'ReponseType').objects.filter(fournie=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('moderation', '0010_notes_internes_et_reponses_types'),
        ('signalements', '0015_proposition_aux_agents'),
    ]

    operations = [
        migrations.RunPython(creer, retirer),
    ]
