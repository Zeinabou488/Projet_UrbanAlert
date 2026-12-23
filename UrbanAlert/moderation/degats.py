# ==========================================
# SERVICES : DÉGÂTS CAUSÉS PAR UN TIERS (lot 4 bis)
# - suivi « casseur-payeur » du responsable (le site ne donne aucune
#   amende : il garde seulement la trace) ;
# - signalement décisif : +10 points et remerciement de l'auteur ;
# - vidéo publiée (ou retirée) par un agent du service ;
# - réponse officielle du service, visible de tous sur la fiche.
# Mêmes règles que le reste du traitement : seul le service concerné (ou
# l'administrateur général) agit, chaque action est journalisée.
# ==========================================

from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from notifications.services import notifier, suiveurs
from points.models import MouvementPoints
from points.services import ajuster as ajuster_points, gagne_des_points
from signalements.models import STATUT_REJETE, CauseDegat, ReponseService, VideoSignalement
from .services import ActionInterdite, ActionRefusee, journaliser, nom_service, verifier_droits, verrouiller

PROCES_VERBAL_MAX = 100
NOTE_SUIVI_MAX = 1000
MONTANT_MAX = 10 ** 12  # 1 000 milliards de GNF : au-delà, c'est une faute de frappe
REPONSE_MIN = 10
REPONSE_MAX = 1500
MOTIF_MIN = 5


def gnf(montant):
    return f"{montant:,}".replace(',', ' ') + ' GNF'


# ------------------------------------------
# Suivi « casseur-payeur »
# ------------------------------------------

def lire_montant(valeur):
    if valeur in (None, ''):
        return None
    try:
        montant = int(str(valeur).replace(' ', '').replace(' ', ''))
    except ValueError:
        raise ActionRefusee("Le montant du préjudice doit être un nombre entier de francs guinéens.")
    if montant < 0 or montant > MONTANT_MAX:
        raise ActionRefusee("Montant du préjudice invalide.")
    return montant


def enregistrer_suivi(signalement, valeurs, admin):
    """
    Le service note ce qui a été fait contre le responsable du dégât.
    `valeurs` : responsable_identifie, vehicule_immobilise, reparation_payee
    (booléens), proces_verbal, montant_prejudice, note.
    Une identification confirmée rapporte 10 points à l'auteur (une fois) et
    ne peut plus être retirée.
    """
    verifier_droits(signalement, admin)
    identifie = valeurs['responsable_identifie']
    reparation_payee = valeurs['reparation_payee']
    proces_verbal = (valeurs.get('proces_verbal') or '').strip()
    note = (valeurs.get('note') or '').strip()
    montant = lire_montant(valeurs.get('montant_prejudice'))
    if len(proces_verbal) > PROCES_VERBAL_MAX:
        raise ActionRefusee(f"Référence du procès-verbal : {PROCES_VERBAL_MAX} caractères au plus.")
    if len(note) > NOTE_SUIVI_MAX:
        raise ActionRefusee(f"Note : {NOTE_SUIVI_MAX} caractères au plus.")
    if reparation_payee and not identifie:
        raise ActionRefusee("Indiquez d'abord que le responsable est identifié.")

    with transaction.atomic():
        signalement = verrouiller(signalement)
        cause = CauseDegat.objects.select_for_update().filter(signalement=signalement).first()
        if cause is None:
            raise ActionRefusee(
                "L'auteur n'a pas indiqué ce qui a causé ce dégât : le suivi du responsable "
                "ne s'applique pas à ce signalement."
            )
        if signalement.statut.code == STATUT_REJETE:
            raise ActionRefusee("Ce signalement est rejeté : son suivi est fermé.")
        if cause.responsable_identifie and not identifie:
            raise ActionRefusee(
                "Le responsable a déjà été identifié et l'auteur remercié : "
                "cette information ne peut plus être retirée."
            )

        maintenant = timezone.now()
        vient_d_etre_identifie = identifie and not cause.responsable_identifie
        if vient_d_etre_identifie:
            cause.responsable_identifie = True
            cause.date_identification = maintenant
            cause.identifie_par = admin
        cause.vehicule_immobilise = valeurs['vehicule_immobilise']
        cause.reparation_payee = reparation_payee
        cause.proces_verbal = proces_verbal
        cause.montant_prejudice = montant
        cause.note_suivi = note
        cause.suivi_par = admin
        cause.date_suivi = maintenant
        cause.save()

        etapes = []
        if cause.responsable_identifie:
            etapes.append("responsable identifié")
        if cause.vehicule_immobilise:
            etapes.append("véhicule immobilisé")
        if cause.proces_verbal:
            etapes.append(f"procès-verbal {cause.proces_verbal}")
        if cause.montant_prejudice is not None:
            etapes.append(f"préjudice {gnf(cause.montant_prejudice)}")
        if cause.reparation_payee:
            etapes.append("réparation payée par le responsable")
        journaliser(
            signalement, admin, 'suivi',
            (', '.join(etapes) or "aucune avancée") + (f". {note}" if note else ''),
        )

        if vient_d_etre_identifie:
            # Signalement décisif : des points pour l'auteur (barème en vigueur), et un merci du service
            ajuster_points(signalement)
            auteur = signalement.utilisateur
            gagnes = 0
            if auteur is not None:
                gagnes = sum(MouvementPoints.objects.filter(
                    utilisateur=auteur, signalement=signalement, nature=MouvementPoints.DECISIF,
                ).values_list('points', flat=True))
            if auteur is not None and gagne_des_points(auteur):
                notifier(
                    [auteur], Notification.REMERCIEMENT,
                    "Merci : votre signalement a permis d'identifier le responsable",
                    message=(
                        f"{nom_service(signalement)} vous remercie : grâce à « {signalement.titre[:80]} », "
                        f"le responsable du dégât a été identifié."
                        + (f" Vous gagnez {gagnes} points." if gagnes else "")
                    ),
                    signalement=signalement, lien=f'/signalements/{signalement.pk}', sauf=admin,
                )
    return cause


# ------------------------------------------
# Vidéo : publique seulement après validation par un agent
# ------------------------------------------

def publier_video(signalement, publique, admin):
    verifier_droits(signalement, admin)
    with transaction.atomic():
        signalement = verrouiller(signalement)
        video = VideoSignalement.objects.select_for_update().filter(signalement=signalement).first()
        if video is None:
            raise ActionRefusee("Ce signalement n'a pas de vidéo.")
        if publique and signalement.sous_categorie.sensible:
            raise ActionRefusee("Ce signalement est sensible : ni lui ni sa vidéo ne sont publiés.")
        if video.publique == publique:
            return video
        video.publique = publique
        video.validee_par = admin if publique else None
        video.date_validation = timezone.now() if publique else None
        video.save()
        journaliser(
            signalement, admin, 'video',
            "Vidéo validée : visible de tous" if publique else "Vidéo retirée : visible du service seulement",
        )
    return video


# ------------------------------------------
# Réponse officielle du service
# ------------------------------------------

def repondre(signalement, texte, admin):
    """Publie une réponse du service sur la fiche ; l'auteur et les soutiens sont prévenus."""
    verifier_droits(signalement, admin)
    texte = (texte or '').strip()
    if len(texte) < REPONSE_MIN:
        raise ActionRefusee(f"Écrivez une réponse d'au moins {REPONSE_MIN} caractères.")
    if len(texte) > REPONSE_MAX:
        raise ActionRefusee(f"Réponse trop longue : {REPONSE_MAX} caractères au plus.")
    with transaction.atomic():
        signalement = verrouiller(signalement)
        reponse = ReponseService.objects.create(signalement=signalement, auteur=admin, texte=texte)
        journaliser(signalement, admin, 'reponse', texte[:300])
        notifier(
            suiveurs(signalement), Notification.REPONSE,
            f"{nom_service(signalement)} a répondu : « {signalement.titre[:80]} »",
            message=texte[:300], signalement=signalement,
            lien=f'/signalements/{signalement.pk}#reponses', sauf=admin,
        )
    return reponse


def masquer_reponse(reponse, masquee, motif, admin):
    """L'administrateur général masque (ou rétablit) une réponse du service, motif à l'appui."""
    if not admin.est_administrateur:
        raise ActionInterdite("Seul l'administrateur général masque une réponse du service.")
    motif = (motif or '').strip()
    if masquee and len(motif) < MOTIF_MIN:
        raise ActionRefusee("Indiquez pourquoi cette réponse est masquée.")
    with transaction.atomic():
        reponse = ReponseService.objects.select_for_update().get(pk=reponse.pk)
        if reponse.masquee == masquee:
            return reponse
        reponse.masquee = masquee
        reponse.masquee_par = admin if masquee else None
        reponse.motif_masquage = motif if masquee else ''
        reponse.date_masquage = timezone.now() if masquee else None
        reponse.save()
        journaliser(
            reponse.signalement, admin, 'reponse_masquee',
            (f"Réponse masquée : {motif}" if masquee else "Réponse rétablie")
            + f" (« {reponse.texte[:120]} »)",
        )
    return reponse
