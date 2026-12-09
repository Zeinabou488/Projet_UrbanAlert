"""
Crée les 4 statuts du workflow s'ils n'existent pas encore.

Sans eux, soumettre un signalement plantait (statut initial vide)
tant que la fixture categories_statuts.json n'avait pas été chargée.
Ils sont créés dans le même ordre que la fixture, qui peut donc
toujours être chargée ensuite sans conflit.
"""

from django.db import migrations

STATUTS = [
    ('en_attente', 'En attente', 1, 'warning'),
    ('en_cours', 'En cours', 2, 'primary'),
    ('resolu', 'Résolu', 3, 'success'),
    ('rejete', 'Rejeté', 4, 'danger'),
]


def creer_statuts(apps, schema_editor):
    StatutSignalement = apps.get_model('signalements', 'StatutSignalement')
    for code, nom, ordre, couleur in STATUTS:
        StatutSignalement.objects.get_or_create(
            code=code,
            defaults={'nom_statut': nom, 'ordre': ordre, 'couleur': couleur},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('signalements', '0002_initial'),
    ]

    operations = [
        migrations.RunPython(creer_statuts, migrations.RunPython.noop),
    ]
