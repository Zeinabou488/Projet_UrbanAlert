"""
Lot 4 bis : nouveau type de signalement « Conduite dangereuse », traité par
le Service de la sécurité publique. Rien à réparer : le véhicule doit être
décrit, une vidéo est conseillée, et « résolu » demande une note du service.
"""

from django.db import migrations


NOM = "Conduite dangereuse (trottoir, contresens, vitesse…)"
DESCRIPTION = (
    "Un véhicule qui roule sur le trottoir, à contresens, beaucoup trop vite ou "
    "qui met les piétons en danger. Filmez-le si vous le pouvez sans risque : "
    "la plaque reste visible du service seulement."
)
CATEGORIE = "Sécurité et tranquillité publique"


def ajouter(apps, schema_editor):
    CategorieProbleme = apps.get_model('signalements', 'CategorieProbleme')
    SousCategorie = apps.get_model('signalements', 'SousCategorie')
    categorie = CategorieProbleme.objects.filter(nom=CATEGORIE).first()
    if categorie is None:
        return  # base sans le référentiel (ne devrait pas arriver)
    SousCategorie.objects.update_or_create(
        categorie=categorie, nom=NOM,
        defaults={
            'description': DESCRIPTION,
            'delai_jours': 15,
            'priorite_defaut': 'moyen',
            'sensible': False,
            'sans_reparation': True,
            'ordre': 7,
        },
    )


def retirer(apps, schema_editor):
    SousCategorie = apps.get_model('signalements', 'SousCategorie')
    SousCategorie.objects.filter(nom=NOM, signalements__isnull=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('signalements', '0011_degats_causes_par_un_tiers'),
    ]

    operations = [
        migrations.RunPython(ajouter, retirer),
    ]
