# Lot 11 : les 8 régions, étape 3/3 — chaque commune a une région et un centre.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('localisation', '0004_communes_des_regions'),
    ]

    operations = [
        migrations.AlterField(
            model_name='commune',
            name='region',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='communes', to='localisation.region',
            ),
        ),
        migrations.AlterField(
            model_name='commune',
            name='latitude',
            field=models.DecimalField(decimal_places=6, max_digits=9),
        ),
        migrations.AlterField(
            model_name='commune',
            name='longitude',
            field=models.DecimalField(decimal_places=6, max_digits=9),
        ),
    ]
