# Lot 4 (rémunération) : chaque ligne de points est « en attente » ou
# « disponible ». Reprise de l'historique existant :
# - bonus sans signalement (niveau, série) et faux « résolus » : disponibles
#   à leur date ;
# - lignes d'un signalement dont la réparation est confirmée : disponibles
#   à la confirmation (ou à leur date, si elles sont plus récentes) ;
# - reprises (lignes négatives) : disponibles à leur date, avec les gains en
#   attente qu'elles annulent ;
# - le reste attend la confirmation de la réparation.

from django.db import migrations, models
from django.db.models import F, OuterRef, Q, Subquery
from django.db.models.functions import Greatest


def reprendre_historique(apps, schema_editor):
    MouvementPoints = apps.get_model('points', 'MouvementPoints')
    Signalement = apps.get_model('signalements', 'Signalement')
    lignes = MouvementPoints.objects.filter(disponible_le=None)
    lignes.filter(Q(signalement=None) | Q(nature='faux_resolu')).update(disponible_le=F('date'))
    confirmation = Subquery(Signalement.objects.filter(pk=OuterRef('signalement_id')).values('date_confirmation')[:1])
    lignes.filter(signalement__date_confirmation__isnull=False).update(
        disponible_le=Greatest(F('date'), confirmation),
    )
    for reprise in MouvementPoints.objects.filter(points__lt=0).exclude(signalement=None).order_by('date'):
        MouvementPoints.objects.filter(
            utilisateur_id=reprise.utilisateur_id, signalement_id=reprise.signalement_id,
            nature=reprise.nature, disponible_le=None, date__lte=reprise.date,
        ).update(disponible_le=reprise.date)
        if reprise.disponible_le is None:
            MouvementPoints.objects.filter(pk=reprise.pk).update(disponible_le=reprise.date)


class Migration(migrations.Migration):

    dependencies = [
        ('points', '0003_verifications_et_faux_resolus'),
        ('signalements', '0010_confirmation_et_contestation'),
    ]

    operations = [
        migrations.AddField(
            model_name='mouvementpoints',
            name='disponible_le',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(reprendre_historique, migrations.RunPython.noop),
    ]
