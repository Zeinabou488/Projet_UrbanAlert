# ==========================================
# SERVICES : SIGNALEMENTS
# Création d'un signalement (tout ou rien), limite anti-spam et
# recherche des signalements proches (doublons).
# ==========================================

import math
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from notifications.services import agents_du_service, alerter_le_quartier, lien_signalement, notifier
from points.services import quartier_peu_couvert
from UrbanAlert.limitation import adresse_ip, compter, limite_atteinte
from .models import (
    STATUT_EN_ATTENTE,
    CauseDegat,
    HistoriqueStatut,
    PhotoSignalement,
    Signalement,
    StatutSignalement,
    VideoSignalement,
)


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
    # Le citoyen ne choisit ni la priorité ni l'urgence : priorité de
    # départ de la sous-catégorie, le service ajuste ensuite
    signalement.priorite = signalement.sous_categorie.priorite_defaut
    signalement.est_urgence = False
    signalement.fixer_echeance()
    # Quartier peu signalé ces 30 derniers jours : points de résolution × 1,5
    signalement.quartier_peu_couvert = quartier_peu_couvert(signalement.quartier_id, timezone.now())
    # Lot 5 : signaleur certifié à l'envoi : × 1,5 aussi (sans cumul)
    from missions.services import est_certifie
    signalement.auteur_certifie = est_certifie(signalement.utilisateur)
    mission = form.cleaned_data.get('mission')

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
        donnees = form.cleaned_data
        if donnees.get('video'):
            # Lot 4 bis : privée tant qu'un agent ne l'a pas validée
            VideoSignalement.objects.create(signalement=signalement, **donnees['video'])
        if donnees.get('cause_connue'):
            CauseDegat.objects.create(
                signalement=signalement,
                vehicule=donnees['cause_vehicule'],
                plaque=donnees.get('cause_plaque') or '',
                date_faits=donnees.get('cause_date'),
                recit=donnees.get('cause_recit') or '',
            )

        if mission is not None:
            # Lot 5 : envoyé pour une mission, l'agent le validera (ou non) pour le bonus
            from missions.models import ContributionMission
            ContributionMission.objects.create(mission=mission, signalement=signalement, bonus=mission.bonus)

        categorie = signalement.sous_categorie.categorie
        notifier(
            agents_du_service(categorie.pk, signalement.quartier.commune.region_id), Notification.NOUVEAU,
            f"Nouveau signalement : « {signalement.titre[:80]} »",
            message=(
                f"{signalement.sous_categorie.nom} — {signalement.quartier.nom}. "
                f"À traiter avant le {timezone.localtime(signalement.date_echeance):%d/%m/%Y}."
                + (f" Envoyé pour la mission « {mission.titre} » : à valider pour le bonus." if mission else '')
            ),
            signalement=signalement, lien=lien_signalement(signalement, gestion=True),
        )
        # Lot 7 : les habitants qui suivent ce quartier
        alerter_le_quartier(signalement, auteur=signalement.utilisateur)

    identifiant, _ = limite_signalements(request)
    compter('signalements', identifiant, 3600)
    return signalement


# ==========================================
# SIGNALEMENTS PROCHES (doublons)
# ==========================================

RAYON_DOUBLONS_M = 100
ANCIENNETE_DOUBLONS_JOURS = 90
DOUBLONS_MAX = 5


def distance_m(lat1, lng1, lat2, lng2):
    """Distance en mètres entre deux points GPS (formule de haversine)."""
    rayon_terre = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * rayon_terre * math.asin(math.sqrt(a))


def signalements_proches(latitude, longitude, categorie_id=None, rayon_m=RAYON_DOUBLONS_M):
    """
    Signalements publics encore ouverts, récents, à moins de `rayon_m`
    mètres (de la même catégorie si elle est donnée), du plus proche au
    plus loin. Proposés au citoyen avant l'envoi : il peut soutenir un
    signalement existant au lieu de créer un doublon.
    """
    # Préfiltre rapide sur un carré autour du point (index latitude/longitude)
    delta_lat = rayon_m / 111_000
    delta_lng = rayon_m / (111_000 * max(math.cos(math.radians(latitude)), 0.1))
    candidats = Signalement.objects.publics().ouverts().filter(
        latitude__gte=latitude - delta_lat, latitude__lte=latitude + delta_lat,
        longitude__gte=longitude - delta_lng, longitude__lte=longitude + delta_lng,
        date_creation__gte=timezone.now() - timedelta(days=ANCIENNETE_DOUBLONS_JOURS),
    )
    if categorie_id:
        candidats = candidats.filter(sous_categorie__categorie_id=categorie_id)

    proches = []
    for s in candidats:
        d = distance_m(latitude, longitude, float(s.latitude), float(s.longitude))
        if d <= rayon_m:
            s.distance_m = round(d)
            proches.append(s)
    proches.sort(key=lambda s: s.distance_m)
    return proches[:DOUBLONS_MAX]
