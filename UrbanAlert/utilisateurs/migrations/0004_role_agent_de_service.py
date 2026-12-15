# ==========================================
# RÔLE « AGENT DE SERVICE »
# Le rôle Modérateur (qui voyait tout) devient Agent de service : un
# agent ne traite que les signalements de la catégorie de son service.
# Un ancien modérateur garde son rôle renommé ; tant que l'administrateur
# ne lui a pas attribué de service, il n'a plus accès à la gestion.
# ==========================================

from django.db import migrations


def appliquer(apps, schema_editor):
    Role = apps.get_model('utilisateurs', 'Role')
    ancien = Role.objects.filter(nom='Modérateur').first()
    if ancien and not Role.objects.filter(nom='Agent de service').exists():
        ancien.nom = 'Agent de service'
        ancien.save()
    for nom in ('Citoyen', 'Agent de service', 'Administrateur'):
        Role.objects.get_or_create(nom=nom)


def annuler(apps, schema_editor):
    Role = apps.get_model('utilisateurs', 'Role')
    Role.objects.filter(nom='Agent de service').update(nom='Modérateur')


class Migration(migrations.Migration):

    dependencies = [
        ('utilisateurs', '0003_agents_de_service'),
    ]

    operations = [
        migrations.RunPython(appliquer, annuler),
    ]
