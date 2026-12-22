# ==========================================
# LOT 6 : ADMINISTRATEURS DE SERVICE ET AGENTS
# - Nouveau rôle « Administrateur de service ». Les comptes de service
#   existants (rôle « Agent de service ») le reçoivent : ce sont eux qui
#   géraient chaque service jusqu'ici. Le rôle « Agent de service »
#   désigne désormais les agents de terrain qu'ils créent.
# ==========================================

from django.db import migrations


def appliquer(apps, schema_editor):
    Role = apps.get_model('utilisateurs', 'Role')
    Utilisateur = apps.get_model('utilisateurs', 'Utilisateur')
    administrateur_service, _ = Role.objects.get_or_create(nom='Administrateur de service')
    agent = Role.objects.filter(nom='Agent de service').first()
    if agent:
        Utilisateur.objects.filter(role=agent).update(role=administrateur_service)


def annuler(apps, schema_editor):
    Role = apps.get_model('utilisateurs', 'Role')
    Utilisateur = apps.get_model('utilisateurs', 'Utilisateur')
    agent, _ = Role.objects.get_or_create(nom='Agent de service')
    Utilisateur.objects.filter(role__nom='Administrateur de service').update(role=agent)
    Role.objects.filter(nom='Administrateur de service').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('utilisateurs', '0008_quartier_et_mot_de_passe_provisoire'),
    ]

    operations = [
        migrations.RunPython(appliquer, annuler),
    ]
