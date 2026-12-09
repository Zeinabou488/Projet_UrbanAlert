# Règles métier (audit, section 1) — étape 1/3 : structure
# - date_modification : date de dernière modification
# - date_suppression : suppression douce (corbeille)
# - priorité « urgent » renommée « élevée » (l'urgence, c'est est_urgence)
# - suppression de l'index en double sur quartier (la clé étrangère
#   a déjà son propre index)

import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('signalements', '0003_statuts_obligatoires'),
    ]

    operations = [
        migrations.RemoveIndex(
            model_name='signalement',
            name='signalement_quartie_464dac_idx',
        ),
        migrations.AlterField(
            model_name='signalement',
            name='priorite',
            field=models.CharField(
                choices=[('faible', 'Faible'), ('moyen', 'Moyenne'), ('eleve', 'Élevée')],
                default='moyen',
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name='signalement',
            name='date_modification',
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='signalement',
            name='date_suppression',
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
