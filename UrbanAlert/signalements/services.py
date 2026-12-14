# ==========================================
# SERVICES : SIGNALEMENTS
# Création d'un signalement (tout ou rien) et limite anti-spam.
# ==========================================

from django.db import transaction

from UrbanAlert.limitation import adresse_ip, compter, limite_atteinte
from .models import STATUT_EN_ATTENTE, HistoriqueStatut, PhotoSignalement, StatutSignalement


# Anti-spam : nombre maximal de signalements par heure
SIGNALEMENTS_MAX_ANONYME = 5      # par adresse IP, sans compte
SIGNALEMENTS_MAX_CONNECTE = 20    # par compte


class SoumissionRefusee(Exception):
    """Le signalement ne peut pas être enregistré pour l'instant."""

    def __init__(self, message, statut_http=400):
        super().__init__(message)
        self.statut_http = statut_http


def limite_signalements(request):
    """Identifiant et plafond utilisés pour limiter les soumissions."""
    if request.user.is_authenticated:
        return f'compte:{request.user.pk}', SIGNALEMENTS_MAX_CONNECTE
    return f'ip:{adresse_ip(request)}', SIGNALEMENTS_MAX_ANONYME


def verifier_limite(request):
    identifiant, maximum = limite_signalements(request)
    if limite_atteinte('signalements', identifiant, maximum):
        raise SoumissionRefusee(
            "Vous avez envoyé beaucoup de signalements en peu de temps. "
            "Réessayez dans une heure.",
            429,
        )


def creer_signalement(request, form):
    """
    Enregistre un signalement validé par SignalementForm, avec sa
    première ligne d'historique et ses photos. Tout ou rien.
    """
    statut_initial = StatutSignalement.objects.filter(code=STATUT_EN_ATTENTE).first()
    if statut_initial is None:
        raise SoumissionRefusee(
            "Le service de signalement n'est pas encore configuré. "
            "Réessayez plus tard.",
            503,
        )

    signalement = form.save(commit=False)
    if request.user.is_authenticated:
        signalement.utilisateur = request.user
    else:
        signalement.est_anonyme = True
    signalement.statut = statut_initial

    with transaction.atomic():
        signalement.save()
        HistoriqueStatut.objects.create(
            signalement=signalement,
            ancien_statut=None,
            nouveau_statut=statut_initial,
            commentaire_admin="Signalement créé",
        )
        for photo in form.cleaned_data.get('photos') or []:
            PhotoSignalement.objects.create(signalement=signalement, fichier=photo)

    identifiant, _ = limite_signalements(request)
    compter('signalements', identifiant, 3600)
    return signalement
