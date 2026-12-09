# ==========================================
# COMMANDE : NETTOYER LES DONNÉES EXISTANTES
# Applique aux données déjà en base les règles ajoutées après coup
# (audit, section 1). Sans option, elle AFFICHE seulement ce qu'elle
# ferait ; avec --appliquer, elle modifie réellement les données.
#
#   python manage.py nettoyer_donnees              # simulation
#   python manage.py nettoyer_donnees --appliquer  # exécution
# ==========================================

from django.core.management.base import BaseCommand
from django.db.models import Count, F
from django.db.models.functions import Lower
from PIL import Image

from interactions.models import Vote
from signalements.models import PhotoSignalement
from utilisateurs.models import Utilisateur
from UrbanAlert.images import reduire_image

# Mêmes limites que pour les nouveaux envois
DIMENSION_PHOTO_SIGNALEMENT = 1600
DIMENSION_PHOTO_PROFIL = 400
POIDS_MAX_SANS_RECOMPRESSION = 500 * 1024  # 500 Ko


class Command(BaseCommand):
    help = (
        "Met les données existantes en conformité : supprime les votes d'un "
        "auteur sur son propre signalement, réduit les photos trop lourdes et "
        "efface leurs métadonnées (position GPS). Simulation par défaut."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--appliquer', action='store_true',
            help="Effectue réellement les modifications (sinon : simulation).",
        )

    def handle(self, *args, appliquer=False, **options):
        self.appliquer = appliquer
        if not appliquer:
            self.stdout.write(self.style.WARNING(
                "SIMULATION : rien n'est modifié. Ajoutez --appliquer pour exécuter.\n"
            ))
        self.auto_votes()
        self.photos()
        self.emails_en_double()

    # ------------------------------------------------------------------
    def auto_votes(self):
        votes = Vote.objects.filter(utilisateur=F('signalement__utilisateur'))
        nombre = votes.count()
        self.stdout.write(f"Votes d'un auteur sur son propre signalement : {nombre}")
        if nombre and self.appliquer:
            votes.delete()
            self.stdout.write(self.style.SUCCESS(f"  {nombre} vote(s) supprimé(s)."))

    # ------------------------------------------------------------------
    def photos(self):
        fichiers = [
            (photo.fichier, DIMENSION_PHOTO_SIGNALEMENT)
            for photo in PhotoSignalement.objects.all()
        ] + [
            (u.photo_profil, DIMENSION_PHOTO_PROFIL)
            for u in Utilisateur.objects.exclude(photo_profil='')
        ]

        gain_total = 0
        self.stdout.write("Photos à réduire ou à débarrasser de leurs métadonnées :")
        for champ, dimension_max in fichiers:
            gain_total += self.traiter_photo(champ, dimension_max)
        self.stdout.write(f"  Gain d'espace : {gain_total / 1024 / 1024:.1f} Mo")

    def traiter_photo(self, champ, dimension_max):
        try:
            chemin = champ.path
            with Image.open(chemin) as image:
                format_origine = image.format
                a_des_metadonnees = bool(image.getexif()) or 'exif' in image.info
                trop_grande = max(image.size) > dimension_max
                image.load()
                if format_origine not in ('JPEG', 'PNG'):
                    return 0
                poids_avant = champ.size
                if not (a_des_metadonnees or trop_grande
                        or poids_avant > POIDS_MAX_SANS_RECOMPRESSION):
                    return 0
                # Même format qu'avant : le nom du fichier (et la base) ne change pas
                contenu = reduire_image(image, format_origine, dimension_max)
        except (FileNotFoundError, OSError) as erreur:
            self.stdout.write(self.style.ERROR(f"  {champ.name} : illisible ({erreur})"))
            return 0

        # Inutile de réécrire un petit fichier sans métadonnées s'il ne s'allège pas
        if len(contenu) >= poids_avant and not a_des_metadonnees:
            return 0

        raisons = []
        if trop_grande:
            raisons.append('trop grande')
        if a_des_metadonnees:
            raisons.append('métadonnées')
        if poids_avant > POIDS_MAX_SANS_RECOMPRESSION:
            raisons.append('trop lourde')
        self.stdout.write(
            f"  {champ.name} : {poids_avant / 1024:.0f} Ko -> {len(contenu) / 1024:.0f} Ko"
            f" ({', '.join(raisons)})"
        )
        if self.appliquer:
            with open(chemin, 'wb') as sortie:
                sortie.write(contenu)
        return max(poids_avant - len(contenu), 0)

    # ------------------------------------------------------------------
    def emails_en_double(self):
        doublons = (
            Utilisateur.objects.annotate(email_min=Lower('email'))
            .values('email_min').annotate(nb=Count('id')).filter(nb__gt=1)
        )
        for doublon in doublons:
            comptes = Utilisateur.objects.filter(email__iexact=doublon['email_min'])
            noms = ', '.join(comptes.values_list('username', flat=True))
            self.stdout.write(self.style.WARNING(
                f"Email partagé par plusieurs comptes ({noms}) : à corriger à la main "
                f"depuis le tableau de bord (Utilisateurs → Modifier)."
            ))
