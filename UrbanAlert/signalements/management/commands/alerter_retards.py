# ==========================================
# COMMANDE : ALERTER LES SERVICES DES RETARDS
# À lancer une fois par jour (tâche planifiée), par exemple à 7 h :
#   0 7 * * *  cd /chemin/UrbanAlert && ../env/bin/python manage.py alerter_retards
# - Chaque signalement qui vient de dépasser son délai cible est signalé
#   une seule fois aux agents de son service (notification + email).
# - L'administrateur général reçoit un récapitulatif des retards par service.
# ==========================================

from django.core.management.base import BaseCommand
from django.db.models import Count
from django.utils import timezone

from notifications.models import Notification
from notifications.services import administrateurs, agents_du_service, lien_signalement, notifier
from signalements.models import CategorieProbleme, Signalement


class Command(BaseCommand):
    help = "Prévient les services des signalements dont le délai cible est dépassé."

    def add_arguments(self, parser):
        parser.add_argument(
            '--simulation', action='store_true',
            help="Affiche ce qui serait envoyé, sans rien envoyer.",
        )

    def handle(self, *args, simulation=False, **options):
        maintenant = timezone.now()
        nouveaux = (
            Signalement.objects.en_retard(maintenant).filter(retard_signale=False)
            .select_related('sous_categorie__categorie', 'quartier')
        )

        nb_nouveaux = 0
        for signalement in nouveaux:
            nb_nouveaux += 1
            jours = (maintenant - signalement.date_echeance).days
            titre = f"En retard : « {signalement.titre[:80]} »"
            if simulation:
                self.stdout.write(f"[simulation] {signalement.sous_categorie.categorie.nom} — {titre}")
                continue
            notifier(
                agents_du_service(signalement.sous_categorie.categorie_id), Notification.RETARD,
                titre,
                message=(
                    f"Délai cible dépassé depuis {jours} jour{'s' if jours > 1 else ''} "
                    f"({signalement.sous_categorie.nom}, {signalement.quartier.nom})."
                ),
                signalement=signalement, lien=lien_signalement(signalement, gestion=True),
            )
            signalement.retard_signale = True
            signalement.save(update_fields=['retard_signale'])

        par_service = dict(
            Signalement.objects.en_retard(maintenant)
            .values_list('sous_categorie__categorie').annotate(nb=Count('id')).order_by()
        )
        total = sum(par_service.values())
        if total and not simulation:
            lignes = [
                f"- {c.service or c.nom} : {par_service[c.pk]}"
                for c in CategorieProbleme.objects.all() if par_service.get(c.pk)
            ]
            notifier(
                administrateurs(), Notification.RETARD,
                f"{total} signalement{'s' if total > 1 else ''} en retard",
                message="Retards par service :\n" + "\n".join(lignes),
                lien='/gestion/signalements?retard=true',
            )

        self.stdout.write(self.style.SUCCESS(
            f"{nb_nouveaux} nouveau(x) retard(s) signalé(s) ; {total} signalement(s) en retard au total."
        ))
