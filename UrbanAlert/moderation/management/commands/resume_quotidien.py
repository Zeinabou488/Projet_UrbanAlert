# ==========================================
# COMMANDE : RÉSUMÉ QUOTIDIEN DES SERVICES (lot 8)
# À lancer une fois par jour (tâche planifiée), par exemple à 7 h 15 :
#   15 7 * * *  cd /chemin/UrbanAlert && ../env/bin/python manage.py resume_quotidien
# - Chaque administrateur de service reçoit le résumé de la veille pour son
#   service (notification « Résumé du jour », lien vers le journal du jour).
# - L'administrateur général reçoit le résumé de toute la plateforme.
# - Jamais deux fois le même résumé : relancer la commande ne renvoie rien.
# ==========================================

from datetime import datetime, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from moderation.resume import resume, texte
from notifications.models import Notification
from notifications.services import administrateurs, notifier, responsables_du_service
from signalements.models import CategorieProbleme


class Command(BaseCommand):
    help = "Envoie à chaque administrateur le résumé de la veille (son service, ou toute la plateforme)."

    def add_arguments(self, parser):
        parser.add_argument('--jour', help="Jour résumé (AAAA-MM-JJ) ; la veille par défaut.")
        parser.add_argument('--simulation', action='store_true', help="Affiche les résumés sans rien envoyer.")

    def handle(self, *args, jour=None, simulation=False, **options):
        if jour:
            try:
                jour = datetime.strptime(jour, '%Y-%m-%d').date()
            except ValueError:
                raise CommandError("--jour : format AAAA-MM-JJ attendu.")
        else:
            jour = timezone.localdate() - timedelta(days=1)
        lien = f'/gestion/journal?du={jour.isoformat()}&au={jour.isoformat()}'
        envoyes = 0
        for categorie in CategorieProbleme.objects.all():
            destinataires = responsables_du_service(categorie.pk)
            if not destinataires:
                continue
            titre = f"Résumé du {jour:%d/%m} : {categorie.service or categorie.nom}"
            message = texte(resume(jour, categorie.pk))
            envoyes += self.envoyer(destinataires, titre, message, lien, simulation)
        titre = f"Résumé du {jour:%d/%m} : toute la plateforme"
        envoyes += self.envoyer(administrateurs(), titre, texte(resume(jour)), lien, simulation)
        self.stdout.write(self.style.SUCCESS(
            f"{envoyes} résumé{'s' if envoyes > 1 else ''} {'à envoyer' if simulation else 'envoyé' + ('s' if envoyes > 1 else '')}."
        ))

    def envoyer(self, destinataires, titre, message, lien, simulation):
        deja = set(Notification.objects.filter(type=Notification.RESUME, titre=titre).values_list('destinataire', flat=True))
        destinataires = [u for u in destinataires if u.pk not in deja]
        if simulation:
            for u in destinataires:
                self.stdout.write(f"[simulation] {u.username} — {titre}\n  {message}")
            return len(destinataires)
        return len(notifier(destinataires, Notification.RESUME, titre, message=message, lien=lien, email=False))
