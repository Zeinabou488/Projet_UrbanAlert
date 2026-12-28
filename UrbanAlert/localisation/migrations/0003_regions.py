# Lot 11 : les 8 régions administratives de Guinée — étape 1/3, la structure.
# La région et le centre des communes restent facultatifs ici : l'étape 2 les
# remplit, l'étape 3 les rend obligatoires.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('localisation', '0002_quartiers_conakry'),
    ]

    operations = [
        migrations.CreateModel(
            name='Region',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom', models.CharField(max_length=60, unique=True)),
                ('latitude', models.DecimalField(decimal_places=6, max_digits=9)),
                ('longitude', models.DecimalField(decimal_places=6, max_digits=9)),
                ('ordre', models.PositiveSmallIntegerField(default=0)),
            ],
            options={
                'verbose_name': 'Région',
                'verbose_name_plural': 'Régions',
                'ordering': ['ordre', 'nom'],
            },
        ),
        migrations.AddField(
            model_name='commune',
            name='region',
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.PROTECT,
                related_name='communes', to='localisation.region',
            ),
        ),
        migrations.AddField(
            model_name='commune',
            name='latitude',
            field=models.DecimalField(decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name='commune',
            name='longitude',
            field=models.DecimalField(decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AlterModelOptions(
            name='commune',
            options={
                'ordering': ['region__ordre', 'nom'],
                'verbose_name': 'Commune', 'verbose_name_plural': 'Communes',
            },
        ),
        migrations.AlterModelOptions(
            name='quartier',
            options={
                'ordering': ['commune__region__ordre', 'commune__nom', 'nom'],
                'verbose_name': 'Quartier', 'verbose_name_plural': 'Quartiers',
            },
        ),
    ]
