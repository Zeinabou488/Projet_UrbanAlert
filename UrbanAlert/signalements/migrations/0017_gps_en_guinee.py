# Lot 11 : le service couvre les 8 régions de Guinée.
# La base refuse toujours un point en mer ou à Paris : le rectangle de Conakry
# devient celui qui contient tout le pays. Les formulaires contrôlent en plus
# le vrai contour (localisation/zones.py).

from decimal import Decimal

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('signalements', '0016_type_de_probleme_actif'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='signalement',
            name='signalement_gps_dans_conakry',
        ),
        migrations.AddConstraint(
            model_name='signalement',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(latitude__isnull=True, longitude__isnull=True)
                    | models.Q(
                        latitude__isnull=False,
                        longitude__isnull=False,
                        latitude__gte=Decimal('7.15'),
                        latitude__lte=Decimal('12.75'),
                        longitude__gte=Decimal('-15.15'),
                        longitude__lte=Decimal('-7.60'),
                    )
                ),
                name='signalement_gps_en_guinee',
                violation_error_message='La position GPS doit se trouver en Guinée.',
            ),
        ),
    ]
