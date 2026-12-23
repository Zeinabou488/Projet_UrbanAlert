# ==========================================
# LOT 6 : QUARTIER DE L'AGENT ET MOT DE PASSE PROVISOIRE
# - Secteur de l'agent de terrain (quartier, facultatif).
# - Mot de passe provisoire donné par l'administrateur du service, à
#   changer à la première connexion.
# Le passage des comptes de service au rôle « Administrateur de service »
# est dans la migration suivante : PostgreSQL refuse de créer l'index
# du quartier après une mise à jour des comptes dans la même transaction.
# ==========================================

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('localisation', '0002_quartiers_conakry'),
        ('utilisateurs', '0007_telephone_verifie'),
    ]

    operations = [
        migrations.AddField(
            model_name='utilisateur',
            name='mot_de_passe_provisoire',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='utilisateur',
            name='quartier',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='agents', to='localisation.quartier'),
        ),
    ]
