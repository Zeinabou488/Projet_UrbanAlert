# Met à jour les points des citoyens à partir de l'état des signalements.
# À lancer après une migration qui change les règles (fin des pénalités et
# nouveaux gains du 19 décembre 2026 : statistiques, niveaux, badges), ou après une
# importation de données. Sans risque si on le relance : rien n'est
# compté deux fois. Aucune notification n'est envoyée.

from django.core.management.base import BaseCommand

from points.services import recalculer_tout


class Command(BaseCommand):
    help = "Calcule les points des citoyens pour les signalements existants (sans notification)."

    def handle(self, *args, **options):
        crees = recalculer_tout()
        self.stdout.write(self.style.SUCCESS(f"{crees} mouvement(s) de points enregistré(s)."))
