# ==========================================
# RÉPARATION CONFIRMÉE PAR LES HABITANTS (lot 3, validé par Ibrahima
# le 19 décembre 2026)
#
# 1. Le service marque « résolu » avec sa photo de fin de travaux.
# 2. L'auteur et les 5 premiers qui avaient confirmé le problème reçoivent
#    « Est-ce vraiment réparé ? ». Les citoyens de niveau Sentinelle ou
#    plus peuvent aussi répondre, sur n'importe quel signalement résolu.
# 3. Pendant 7 jours, chacun répond une fois :
#    - « oui » (photo facultative ; avec photo : +3 points quand la
#      résolution est confirmée) ;
#    - « non », photo obligatoire : le signalement est « contesté » et
#      revient dans la file du service, qui tranche
#      (moderation.services.trancher_contestation).
# 4. La résolution est confirmée au bout des 7 jours s'il n'y a pas de
#    contestation en cours, ou plus tôt si tous les habitants invités ont
#    répondu « oui ». La confirmation servira à rendre les points
#    définitifs (lot 4, rémunération).
# 5. L'auteur peut noter le service de 1 à 5 étoiles avec un mot : la
#    moyenne est publiée sur la page Transparence.
#
# « NON » ENCADRÉ (lot 7, validé par Ibrahima le 23 décembre 2026).
# Aucun point n'est jamais retiré :
# - il faut être sur place : position du téléphone à moins de 200 m,
#   photo prise sur le moment, motif choisi ;
# - après 2 contestations refusées par les services en 90 jours, le
#   « non » suivant devient un simple avis : il ne bloque ni la
#   confirmation ni les points des autres, et le service peut le
#   transformer en contestation ;
# - après 3 refus en 90 jours : pause de 30 jours pour le « non »
#   (« oui » et signaler restent possibles).
# ==========================================

import math
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from notifications.services import administrateurs, lien_signalement, notifier, responsables_du_service
from points.services import (
    CONFIRMATIONS_RECOMPENSEES,
    RANG_VERIFICATEUR,
    ajuster as ajuster_points,
    confirmateurs_eligibles,
    gagne_des_points,
    liberer as liberer_points,
    niveau_de,
)
from signalements.models import STATUT_RESOLU, Signalement
from signalements.services import distance_m

from .models import Verification

JOURS_VERIFICATION = 7
COMMENTAIRE_MAX = 500

# Lot 7 : « non » encadré
RAYON_NON_M = 200
JOURS_FIABILITE = 90
REFUS_AVANT_AVIS = 2
REFUS_AVANT_PAUSE = 3
JOURS_PAUSE = 30

CONTESTATION = 'contestation'
AVIS = 'avis'
PAUSE = 'pause'


class ReponseRefusee(Exception):
    """Réponse impossible ; le message est affiché tel quel."""


# ------------------------------------------
# Qui peut répondre, et jusqu'à quand
# ------------------------------------------

def est_resolu(signalement):
    """
    Résolu et à faire vérifier par les habitants. Une conduite dangereuse
    (lot 4 bis) n'a rien à réparer : pas de « Est-ce vraiment réparé ? ».
    """
    return (
        signalement.statut.code == STATUT_RESOLU and signalement.date_resolution is not None
        and not signalement.sous_categorie.sans_reparation
    )


def fin_verification(signalement):
    return signalement.date_resolution + timedelta(days=JOURS_VERIFICATION)


def invites(signalement):
    """Comptes invités à vérifier : l'auteur (citoyen) puis les 5 premiers qui avaient confirmé."""
    ids = []
    if signalement.utilisateur_id and gagne_des_points(signalement.utilisateur):
        ids.append(signalement.utilisateur_id)
    return ids + confirmateurs_eligibles(signalement, CONFIRMATIONS_RECOMPENSEES)


def tour(signalement):
    """Réponses du tour de vérification en cours (dernière résolution)."""
    return Verification.objects.filter(signalement=signalement, resolution_du=signalement.date_resolution)


def raison_de_refus(signalement, utilisateur, ids_invites=None):
    """None si `utilisateur` peut répondre maintenant, sinon la raison."""
    if not est_resolu(signalement) or signalement.date_suppression:
        return "Ce signalement n'est pas marqué « résolu »."
    if signalement.date_confirmation or timezone.now() >= fin_verification(signalement):
        return "La vérification de cette réparation est terminée."
    if not gagne_des_points(utilisateur):
        return "Seuls les habitants vérifient les réparations."
    ids_invites = invites(signalement) if ids_invites is None else ids_invites
    if utilisateur.pk not in ids_invites and niveau_de(utilisateur)['rang'] < RANG_VERIFICATEUR:
        return (
            "Seuls l'auteur, les premiers habitants qui ont confirmé le problème et les "
            "citoyens de niveau Sentinelle ou plus vérifient cette réparation."
        )
    if tour(signalement).filter(utilisateur=utilisateur).exists():
        return "Vous avez déjà répondu pour cette réparation."
    return None


# ------------------------------------------
# « Non » encadré (lot 7)
# ------------------------------------------

def contestations_refusees(utilisateur, maintenant=None):
    """Dates des « non » refusés par un service ces 90 derniers jours, la plus récente d'abord."""
    maintenant = maintenant or timezone.now()
    return list(
        Verification.objects.filter(
            utilisateur=utilisateur, reponse=Verification.NON, etat=Verification.ECARTEE,
            decide_par__isnull=False, date_decision__gte=maintenant - timedelta(days=JOURS_FIABILITE),
        ).order_by('-date_decision').values_list('date_decision', flat=True)
    )


def regle_du_non(utilisateur, maintenant=None):
    """
    Ce que deviendrait un « non » de ce compte : contestation, simple avis
    ou pause (avec sa date de fin). Aucun point n'est retiré.
    """
    maintenant = maintenant or timezone.now()
    refus = contestations_refusees(utilisateur, maintenant)
    if len(refus) >= REFUS_AVANT_PAUSE:
        fin = refus[0] + timedelta(days=JOURS_PAUSE)
        if maintenant < fin:
            return {'mode': PAUSE, 'jusqu_au': fin, 'refusees': len(refus)}
    if len(refus) >= REFUS_AVANT_AVIS:
        return {'mode': AVIS, 'jusqu_au': None, 'refusees': len(refus)}
    return {'mode': CONTESTATION, 'jusqu_au': None, 'refusees': len(refus)}


def historique_des_non(utilisateur):
    """Pour le service : « 3 contestations, 1 retenue, 2 refusées »."""
    non = Verification.objects.filter(utilisateur=utilisateur, reponse=Verification.NON)
    return {
        'contestations': non.count(),
        'retenues': non.filter(etat=Verification.RETENUE).count(),
        'refusees': non.filter(etat=Verification.ECARTEE, decide_par__isnull=False).count(),
    }


def position_sur_place(signalement, latitude, longitude):
    """Distance en mètres du téléphone au signalement ; refuse au-delà de 200 m."""
    try:
        lat, lng = float(latitude), float(longitude)
    except (TypeError, ValueError):
        raise ReponseRefusee(
            "Autorisez la localisation de votre téléphone : il faut être sur place "
            f"(moins de {RAYON_NON_M} m) pour répondre « non »."
        )
    if not (math.isfinite(lat) and math.isfinite(lng) and -90 <= lat <= 90 and -180 <= lng <= 180):
        raise ReponseRefusee("Position invalide.")
    distance = distance_m(lat, lng, float(signalement.latitude), float(signalement.longitude))
    if distance > RAYON_NON_M:
        lisible = f"{round(distance)} m" if distance < 1000 else f"{distance / 1000:.1f} km".replace('.', ',')
        raise ReponseRefusee(
            f"Vous êtes à {lisible} du signalement : répondez « non » depuis l'endroit "
            f"du problème (moins de {RAYON_NON_M} m), photo à l'appui."
        )
    return round(distance)


def message_pause(fin):
    return (
        "Vos trois dernières contestations ont été refusées par les services : vous pourrez "
        f"de nouveau répondre « non » à partir du {timezone.localtime(fin):%d/%m/%Y}. "
        "Vous pouvez toujours répondre « oui » et signaler."
    )


# ------------------------------------------
# Répondre
# ------------------------------------------

def repondre(signalement, utilisateur, reponse, photo=None, commentaire='', note=None,
             motif='', latitude=None, longitude=None):
    """
    Enregistre la réponse. Un « non » (sur place, photo et motif) ouvre une
    contestation, ou devient un simple avis selon les refus précédents.
    """
    commentaire = (commentaire or '').strip()
    if reponse not in (Verification.OUI, Verification.NON):
        raise ReponseRefusee("Répondez « oui » ou « non ».")
    distance = None
    simple_avis = False
    if reponse == Verification.NON:
        regle = regle_du_non(utilisateur)
        if regle['mode'] == PAUSE:
            raise ReponseRefusee(message_pause(regle['jusqu_au']))
        if motif not in dict(Verification.MOTIFS_NON):
            raise ReponseRefusee("Choisissez ce qui ne va pas : rien n'a été fait, à moitié, revenu ou mauvais endroit.")
        if not photo:
            raise ReponseRefusee(
                "Ajoutez une photo prise aujourd'hui qui montre que le problème est toujours là."
            )
        distance = position_sur_place(signalement, latitude, longitude)
        simple_avis = regle['mode'] == AVIS
    else:
        motif = ''
    if len(commentaire) > COMMENTAIRE_MAX:
        raise ReponseRefusee(f"{COMMENTAIRE_MAX} caractères au maximum pour le commentaire.")
    if note is not None:
        if signalement.utilisateur_id != utilisateur.pk:
            raise ReponseRefusee("Seul l'auteur du signalement note le service.")
        if note not in range(1, 6):
            raise ReponseRefusee("La note va de 1 à 5 étoiles.")

    with transaction.atomic():
        signalement = (
            Signalement.objects.select_for_update(of=('self',))
            .select_related('statut', 'sous_categorie__categorie', 'utilisateur', 'utilisateur__role')
            .get(pk=signalement.pk)
        )
        raison = raison_de_refus(signalement, utilisateur)
        if raison:
            raise ReponseRefusee(raison)
        verification = Verification.objects.create(
            signalement=signalement, utilisateur=utilisateur,
            resolution_du=signalement.date_resolution, reponse=reponse,
            photo=photo or '', commentaire=commentaire, note=note,
            motif_non=motif, distance_m=distance, simple_avis=simple_avis,
        )
        if reponse == Verification.NON and simple_avis:
            transmettre_avis(signalement, verification)
        elif reponse == Verification.NON:
            ouvrir_contestation(signalement, utilisateur)
        else:
            confirmer_si_possible(signalement)
    return verification


def transmettre_avis(signalement, verification):
    """Simple avis : le service est prévenu, la vérification continue (lot 7)."""
    from moderation.services import resolu_par
    from utilisateurs.models import Utilisateur
    destinataires = responsables_du_service(signalement.sous_categorie.categorie_id)
    auteur_resolution = resolu_par(signalement)
    if auteur_resolution:
        destinataires += list(Utilisateur.objects.filter(pk=auteur_resolution, is_active=True))
    notifier(
        destinataires, Notification.CONTESTATION,
        f"Avis d'un habitant : « {signalement.titre[:80]} »",
        message=(
            f"{verification.utilisateur.username} répond que le problème est toujours là "
            f"({verification.get_motif_non_display().lower()}), photo à l'appui. Plusieurs de ses "
            "contestations ont déjà été refusées : c'est un simple avis, la vérification continue. "
            "Transformez-le en contestation si la photo vous convainc."
        ),
        signalement=signalement, lien=lien_signalement(signalement, gestion=True),
    )


def avis_en_contestation(signalement, verification_id):
    """Le service transforme un simple avis en contestation (droits vérifiés par l'appelant)."""
    if signalement.date_confirmation or not est_resolu(signalement):
        raise ReponseRefusee("La vérification de cette réparation est terminée.")
    verification = tour(signalement).filter(
        pk=verification_id, reponse=Verification.NON, simple_avis=True, etat=Verification.EN_ATTENTE,
    ).select_related('utilisateur').first()
    if verification is None:
        raise ReponseRefusee("Cet avis n'existe pas ou a déjà été traité.")
    verification.simple_avis = False
    verification.save(update_fields=['simple_avis'])
    ouvrir_contestation(signalement, verification.utilisateur)
    return verification


def ouvrir_contestation(signalement, utilisateur):
    """Le signalement revient dans la file du service (une contestation à la fois)."""
    if signalement.conteste:
        return
    signalement.conteste = True
    signalement.save(update_fields=['conteste', 'date_modification'])
    categorie = signalement.sous_categorie.categorie
    # Lot 6 : l'administrateur du service tranche (ou l'administrateur
    # général) ; celui qui avait marqué « résolu » peut le rouvrir lui-même
    from moderation.services import resolu_par
    from utilisateurs.models import Utilisateur
    destinataires = responsables_du_service(categorie.pk) + list(administrateurs())
    auteur_resolution = resolu_par(signalement)
    if auteur_resolution:
        destinataires += list(Utilisateur.objects.filter(pk=auteur_resolution, is_active=True))
    notifier(
        destinataires, Notification.CONTESTATION,
        f"Résolution contestée : « {signalement.titre[:80]} »",
        message=(
            f"Un habitant ({utilisateur.username}) répond que le problème est toujours là, "
            "photo à l'appui. Confirmez la contestation (le signalement est rouvert) ou refusez-la."
        ),
        signalement=signalement, lien=lien_signalement(signalement, gestion=True),
    )


# ------------------------------------------
# Confirmation de la résolution
# ------------------------------------------

def confirmer(signalement, quand=None):
    """Résolution confirmée : les « oui » du tour sont retenus (+3 avec photo)."""
    signalement.date_confirmation = quand or timezone.now()
    signalement.save(update_fields=['date_confirmation', 'date_modification'])
    tour(signalement).filter(reponse=Verification.OUI, etat=Verification.EN_ATTENTE).update(
        etat=Verification.RETENUE,
    )
    # Lot 7 : un simple avis resté sans suite est classé, sans compter comme un refus
    tour(signalement).filter(reponse=Verification.NON, etat=Verification.EN_ATTENTE).update(
        etat=Verification.ECARTEE, motif_decision="Réparation confirmée : avis resté sans suite.",
    )
    ajuster_points(signalement)
    # Lot 4 : les points de ce signalement deviennent payables
    liberer_points(signalement, signalement.date_confirmation)


def confirmer_si_possible(signalement, maintenant=None):
    """
    Confirme si aucune contestation n'est en cours et que les 7 jours sont
    passés, ou que tous les invités ont répondu « oui ». Retourne True si
    la résolution vient d'être confirmée.
    """
    if not est_resolu(signalement) or signalement.date_confirmation or signalement.conteste:
        return False
    maintenant = maintenant or timezone.now()
    fin = fin_verification(signalement)
    if maintenant >= fin:
        confirmer(signalement, quand=fin if maintenant - fin > timedelta(days=1) else maintenant)
        return True
    ids = invites(signalement)
    oui = set(tour(signalement).filter(reponse=Verification.OUI).values_list('utilisateur_id', flat=True))
    if ids and set(ids) <= oui:
        confirmer(signalement, quand=maintenant)
        return True
    return False


def confirmer_les_resolutions_echues(maintenant=None):
    """Résolutions sans contestation dont les 7 jours sont passés (commande quotidienne)."""
    maintenant = maintenant or timezone.now()
    echues = Signalement.objects.filter(
        statut__code=STATUT_RESOLU, date_confirmation__isnull=True, conteste=False,
        date_resolution__lte=maintenant - timedelta(days=JOURS_VERIFICATION),
    ).select_related('statut', 'utilisateur', 'utilisateur__role')
    nombre = 0
    for signalement in echues:
        with transaction.atomic():
            if confirmer_si_possible(signalement, maintenant):
                nombre += 1
    return nombre


# ------------------------------------------
# Fin d'un tour (appelé par la modération)
# ------------------------------------------

def clore_le_tour(signalement, contestation_confirmee, admin, motif):
    """
    Le service a tranché (ou a rouvert le signalement) : les « non » en
    attente sont retenus si la contestation est confirmée, écartés sinon.
    Si elle est confirmée, les « oui » du tour sont écartés (la réparation
    n'était pas faite). Retourne les comptes qui avaient contesté.
    """
    maintenant = timezone.now()
    non = tour(signalement).filter(reponse=Verification.NON, etat=Verification.EN_ATTENTE)
    contestataires = [v.utilisateur for v in non.select_related('utilisateur')]
    non.update(
        etat=Verification.RETENUE if contestation_confirmee else Verification.ECARTEE,
        decide_par=admin, date_decision=maintenant, motif_decision=motif,
    )
    if contestation_confirmee:
        tour(signalement).filter(reponse=Verification.OUI, etat=Verification.EN_ATTENTE).update(
            etat=Verification.ECARTEE,
        )
    signalement.conteste = False
    return contestataires


def abandonner_le_tour(signalement):
    """Signalement rouvert sans contestation : le tour s'arrête, les « oui » en attente sont écartés."""
    tour(signalement).filter(etat=Verification.EN_ATTENTE).update(etat=Verification.ECARTEE)
