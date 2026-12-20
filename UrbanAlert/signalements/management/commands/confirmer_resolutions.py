# ==========================================
# COMMANDE : CONFIRMER LES RÉSOLUTIONS VÉRIFIÉES PAR LES HABITANTS
# À lancer une fois par jour (tâche planifiée), par exemple à 7 h :
#   0 7 * * *  cd /chemin/UrbanAlert && ../env/bin/python manage.py confirmer_resolutions
# Une résolution est confirmée 7 jours après le passage à « résolu » si
# aucune contestation n'est en cours : les réponses « oui » avec photo
# rapportent alors 3 points. Sans risque si on la relance.
# ==========================================

from django.core.management.base import BaseCommand

from interactions.verifications import confirmer_les_resolutions_echues


class Command(BaseCommand):
    help = "Confirme les résolutions dont les 7 jours de vérification sont passés sans contestation."

    def handle(self, *args, **options):
        nombre = confirmer_les_resolutions_echues()
        self.stdout.write(self.style.SUCCESS(f"{nombre} résolution(s) confirmée(s)."))
