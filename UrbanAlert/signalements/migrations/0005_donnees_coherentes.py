# Règles métier (audit, section 1) — étape 2/3 : mise en conformité des données
# - priorité « urgent » -> « eleve »
# - coordonnées GPS hors de Conakry (ex. le n°8, placé en mer) ou
#   incomplètes : effacées, sinon la contrainte de l'étape 3 échouerait
# - date_modification des signalements existants : date du dernier
#   changement de statut, ou date de création

from decimal import Decimal

from django.db import migrations
from django.db.models import Max, OuterRef, Subquery
from django.db.models.functions import Coalesce

LATITUDE_MIN, LATITUDE_MAX = Decimal('9.40'), Decimal('9.80')
LONGITUDE_MIN, LONGITUDE_MAX = Decimal('-13.85'), Decimal('-13.40')


def dans_conakry(signalement):
    return (
        signalement.latitude is not None
        and signalement.longitude is not None
        and LATITUDE_MIN <= signalement.latitude <= LATITUDE_MAX
        and LONGITUDE_MIN <= signalement.longitude <= LONGITUDE_MAX
    )


def mettre_en_conformite(apps, schema_editor):
    Signalement = apps.get_model('signalements', 'Signalement')
    HistoriqueStatut = apps.get_model('signalements', 'HistoriqueStatut')

    Signalement.objects.filter(priorite='urgent').update(priorite='eleve')

    avec_gps = Signalement.objects.exclude(latitude__isnull=True, longitude__isnull=True)
    for signalement in avec_gps:
        if not dans_conakry(signalement):
            print(
                f"\n  Signalement n°{signalement.pk} : position GPS hors de Conakry "
                f"effacée ({signalement.latitude}, {signalement.longitude})",
                end='',
            )
            Signalement.objects.filter(pk=signalement.pk).update(
                latitude=None, longitude=None
            )

    dernier_changement = (
        HistoriqueStatut.objects.filter(signalement=OuterRef('pk'))
        .values('signalement')
        .annotate(derniere=Max('date_changement'))
        .values('derniere')
    )
    Signalement.objects.update(
        date_modification=Coalesce(Subquery(dernier_changement), 'date_creation')
    )


def annuler(apps, schema_editor):
    Signalement = apps.get_model('signalements', 'Signalement')
    Signalement.objects.filter(priorite='eleve').update(priorite='urgent')


class Migration(migrations.Migration):

    dependencies = [
        ('signalements', '0004_suivi_corbeille_priorites'),
    ]

    operations = [
        migrations.RunPython(mettre_en_conformite, annuler),
    ]
