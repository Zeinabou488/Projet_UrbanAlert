

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('notifications', '0009_alerte_de_quartier'),
    ]

    operations = [
        migrations.AlterField(
            model_name='notification',
            name='type',
            field=models.CharField(choices=[('nouveau', 'Nouveau signalement'), ('statut', 'Changement de statut'), ('rejet', 'Signalement rejeté'), ('suppression', 'Signalement supprimé'), ('transfert', 'Transfert de service'), ('doublon', 'Doublon'), ('commentaire', 'Nouveau commentaire'), ('retard', 'Retard'), ('points', 'Points'), ('verification', "Vérification d'une réparation"), ('contestation', 'Contestation'), ('paiement', 'Paiement'), ('reponse', 'Réponse du service'), ('remerciement', 'Remerciement du service'), ('mission', 'Mission'), ('certification', 'Signaleur certifié'), ('attribution', 'Dossier attribué'), ('sur_place', 'Équipe sur place'), ('note', 'Note interne retirée'), ('alerte', 'Alerte de quartier'), ('travaux', 'Travaux annoncés'), ('resume', 'Résumé du jour')], max_length=15),
        ),
    ]
