# ==========================================
# SERVICES : PRISE EN CHARGE ET « JE SUIS SUR PLACE » (lot 6)
# - Un seul membre du service s'occupe d'un signalement à la fois. Un
#   agent prend un dossier libre (« Je m'en occupe ») ou rend le sien ;
#   l'administrateur du service le confie à qui il veut, le reprend ou le
#   libère.
# - « Je suis sur place » : la position du téléphone doit être à moins de
#   200 m du signalement (question Q19). L'auteur est prévenu qu'une
#   équipe est là, l'administrateur du service aussi.
# ==========================================

import math
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from notifications.services import lien_signalement, notifier, responsables_du_service
from signalements.models import STATUT_EN_ATTENTE, STATUT_EN_COURS
from signalements.services import distance_m
from .services import (
    ActionInterdite,
    ActionRefusee,
    changer_statut,
    journaliser,
    nom_affiche,
    nom_service,
    prendre_si_libre,
    verifier_droits,
    verrouiller,
)

RAYON_SUR_PLACE_M = 200
# L'auteur n'est pas prévenu deux fois dans la même demi-journée
AUTEUR_PREVENU_TOUTES_LES = timedelta(hours=12)


def membre_du_service(utilisateur, signalement):
    return (
        utilisateur is not None and utilisateur.is_active and utilisateur.est_membre_service
        and utilisateur.service_id == signalement.sous_categorie.categorie_id
    )


def attribuer(signalement, membre, par):
    """
    Confie le signalement à `membre` (None : le libère).
    - Un agent : le prend pour lui s'il est libre, ou rend le sien.
    - L'administrateur du service (ou général) : le confie à un membre du
      service, le reprend, le libère.
    Le dossier doit être ouvert. Celui qui le reçoit est prévenu, et celui
    à qui on le retire aussi.
    """
    verifier_droits(signalement, par, responsable=False)
    responsable = par.responsable_de(signalement)
    if membre is not None:
        if not membre_du_service(membre, signalement):
            raise ActionRefusee("Choisissez un membre actif du service qui traite ce signalement.")
        if not responsable and membre.pk != par.pk:
            raise ActionInterdite("Seul l'administrateur du service confie un dossier à un autre agent.")

    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.est_clos:
            raise ActionRefusee("Ce signalement est clos : rouvrez-le pour le confier à quelqu'un.")
        ancien = signalement.pris_en_charge_par
        if not responsable:
            if ancien is not None and ancien.pk != par.pk:
                raise ActionInterdite(f"Ce dossier est déjà pris en charge par {nom_affiche(ancien)}.")
            if membre is None and ancien is None:
                raise ActionRefusee("Ce dossier n'est pris en charge par personne.")
        if (ancien.pk if ancien else None) == (membre.pk if membre else None):
            return signalement

        signalement.pris_en_charge_par = membre
        signalement.pris_en_charge_le = timezone.now() if membre else None
        signalement.save(update_fields=['pris_en_charge_par', 'pris_en_charge_le', 'date_modification'])
        if membre is None:
            motif = f"Dossier libéré (était pris en charge par {nom_affiche(ancien)})"
        elif membre.pk == par.pk:
            motif = f"Pris en charge par {nom_affiche(par)}"
        else:
            motif = f"Confié à {nom_affiche(membre)} par {nom_affiche(par)}"
        journaliser(signalement, par, 'prise_en_charge', motif)

        titre = signalement.titre[:80]
        lien = lien_signalement(signalement, gestion=True)
        if membre is not None and membre.pk != par.pk:
            notifier(
                [membre], Notification.ATTRIBUTION, f"Dossier confié : « {titre} »",
                message=f"{nom_affiche(par)} vous confie le signalement n° {signalement.pk}.",
                signalement=signalement, lien=lien, sauf=par,
            )
        if ancien is not None and ancien.pk not in (par.pk, membre.pk if membre else None):
            notifier(
                [ancien], Notification.ATTRIBUTION, f"Dossier retiré : « {titre} »",
                message=(
                    f"{nom_affiche(par)} a confié ce signalement à {nom_affiche(membre)}."
                    if membre else f"{nom_affiche(par)} a remis ce signalement dans la file du service."
                ),
                signalement=signalement, lien=lien, sauf=par,
            )
    return signalement


def lire_position(latitude, longitude):
    try:
        lat, lng = float(latitude), float(longitude)
    except (TypeError, ValueError):
        raise ActionRefusee("Position introuvable : autorisez la localisation sur votre téléphone.")
    if not (math.isfinite(lat) and math.isfinite(lng) and -90 <= lat <= 90 and -180 <= lng <= 180):
        raise ActionRefusee("Position invalide.")
    return lat, lng


def distance_lisible(metres):
    if metres < 1000:
        return f"{round(metres)} m"
    return f"{metres / 1000:.1f} km".replace('.', ',')


def sur_place(signalement, par, latitude, longitude):
    """
    « Je suis sur place » : position vérifiée à moins de 200 m.
    - Un agent prend le dossier s'il est libre.
    - En attente : le signalement passe en cours, et ses suiveurs le
      savent (« Une équipe du service est sur place »).
    - Déjà en cours : l'auteur est prévenu (au plus une fois par 12 h).
    - L'administrateur du service est prévenu.
    Retourne la distance en mètres.
    """
    verifier_droits(signalement, par, responsable=False)
    lat, lng = lire_position(latitude, longitude)
    distance = distance_m(lat, lng, float(signalement.latitude), float(signalement.longitude))
    if distance > RAYON_SUR_PLACE_M:
        raise ActionRefusee(
            f"Vous êtes à {distance_lisible(distance)} du signalement : « Je suis sur place » "
            f"n'est possible qu'à moins de {RAYON_SUR_PLACE_M} m."
        )

    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.est_clos:
            raise ActionRefusee("Ce signalement est clos.")
        prendre_si_libre(signalement, par)
        precedent = signalement.sur_place_le
        maintenant = timezone.now()
        signalement.sur_place_le = maintenant
        signalement.save(update_fields=['sur_place_le', 'date_modification'])
        journaliser(
            signalement, par, 'sur_place',
            f"{nom_affiche(par)} est sur place (position à {distance_lisible(distance)} du signalement)",
        )
        if signalement.statut.code == STATUT_EN_ATTENTE:
            changer_statut(signalement, STATUT_EN_COURS, "Une équipe du service est sur place.", par)
        elif signalement.utilisateur_id and (
            precedent is None or maintenant - precedent >= AUTEUR_PREVENU_TOUTES_LES
        ):
            notifier(
                [signalement.utilisateur], Notification.SUR_PLACE,
                f"Une équipe est sur place : « {signalement.titre[:80]} »",
                message=f"{nom_service(signalement)} est sur place pour traiter votre signalement.",
                signalement=signalement, sauf=par,
            )
        notifier(
            responsables_du_service(signalement.sous_categorie.categorie_id), Notification.SUR_PLACE,
            f"{nom_affiche(par)} est sur place : « {signalement.titre[:80]} »",
            message=(
                f"N° {signalement.pk}, {signalement.quartier.nom}. Position vérifiée à "
                f"{distance_lisible(distance)} du signalement."
            ),
            signalement=signalement, lien=lien_signalement(signalement, gestion=True), sauf=par,
        )
    return distance


def liberer_dossiers(membre, par, raison):
    """
    Remet dans la file du service les dossiers encore ouverts d'un membre
    (compte désactivé, changé de service ou de rôle). Retourne leur nombre.
    """
    from signalements.models import Signalement

    nombre = 0
    for signalement in Signalement.objects.ouverts().filter(pris_en_charge_par=membre):
        with transaction.atomic():
            signalement = verrouiller(signalement)
            if signalement.pris_en_charge_par_id != membre.pk:
                continue
            signalement.pris_en_charge_par = None
            signalement.pris_en_charge_le = None
            signalement.save(update_fields=['pris_en_charge_par', 'pris_en_charge_le', 'date_modification'])
            journaliser(
                signalement, par, 'prise_en_charge',
                f"Dossier libéré (était pris en charge par {nom_affiche(membre)}) : {raison}",
            )
            nombre += 1
    return nombre
