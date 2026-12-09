# Règles métier (audit, section 1) — étape 3/3 : contrainte en base
# Coordonnées GPS : toutes les deux vides, ou toutes les deux à Conakry.
# (isnull=False est indispensable : en SQL, une comparaison avec NULL ne
# donne ni vrai ni faux, et la base laisserait passer une seule coordonnée.)
# La base refuse désormais un point en mer ou à Paris, même si un
# formulaire oubliait de le vérifier.

from decimal import Decimal

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('signalements', '0005_donnees_coherentes'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='signalement',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(latitude__isnull=True, longitude__isnull=True)
                    | models.Q(
                        latitude__isnull=False,
                        longitude__isnull=False,
                        latitude__gte=Decimal('9.40'),
                        latitude__lte=Decimal('9.80'),
                        longitude__gte=Decimal('-13.85'),
                        longitude__lte=Decimal('-13.40'),
                    )
                ),
                name='signalement_gps_dans_conakry',
                violation_error_message='La position GPS doit se trouver à Conakry.',
            ),
        ),
    ]
