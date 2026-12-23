# ==========================================
# SERVICES : PRISE EN CHARGE ET « JE SUIS SUR PLACE » (lots 6 et 6 bis)
# - Un seul agent s'occupe d'un signalement à la fois. Un agent prend un
#   dossier libre (« Je m'en occupe ») ou rend le sien.
# - L'administrateur du service ne prend jamais un dossier pour lui : il le
#   propose à un de ses agents, qui l'accepte (le dossier devient le sien)
#   ou le refuse. Il est prévenu de la réponse ; un dossier libre refusé
#   attend sa décision (le proposer à un autre agent, ou le remettre dans
#   la file). Il peut aussi annuler une proposition ou remettre un dossier
#   dans la file.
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
    raison_blocage,
    verifier_droits,
    verrouiller,
)

RAYON_SUR_PLACE_M = 200
# L'auteur n'est pas prévenu deux fois dans la même demi-journée
AUTEUR_PREVENU_TOUTES_LES = timedelta(hours=12)


def agent_du_service(utilisateur, signalement):
    """Agent actif du service qui traite le signalement (pas son administrateur)."""
    return (
        utilisateur is not None and utilisateur.is_active and utilisateur.est_agent
        and utilisateur.service_id == signalement.sous_categorie.categorie_id
    )


CHAMPS_PRISE = ['pris_en_charge_par', 'pris_en_charge_le', 'date_modification']
CHAMPS_PROPOSITION = [
    'propose_a', 'propose_par', 'propose_le', 'refuse_par', 'refuse_le', 'motif_refus', 'date_modification',
]


def titre_court(signalement):
    return signalement.titre[:80]


def attribuer(signalement, membre, par):
    """
    « Je m'en occupe » (membre = par) ou rendre / remettre dans la file
    (membre = None). Pour confier un dossier à un agent, l'administrateur du
    service passe par proposer().
    - Un agent prend un dossier libre, ou rend le sien.
    - L'administrateur du service (ou général) ne prend pas de dossier ; il
      remet un dossier dans la file : il le retire à son agent, annule une
      proposition ou classe un refus.
    """
    verifier_droits(signalement, par, responsable=False)
    responsable = par.responsable_de(signalement)
    if membre is not None and membre.pk != par.pk:
        raise ActionInterdite(
            "Pour confier un dossier à un agent, proposez-le-lui : il l'accepte ou le refuse."
        )
    if membre is not None and not par.est_agent:
        raise ActionInterdite(
            "L'administrateur du service ne prend pas de dossier lui-même : il le confie à un de ses agents."
        )

    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.est_clos:
            raise ActionRefusee("Ce signalement est clos.")
        ancien = signalement.pris_en_charge_par
        if membre is not None:
            # Agent : « Je m'en occupe »
            if ancien is not None and ancien.pk == par.pk:
                return signalement
            if not par.peut_traiter(signalement):
                raise ActionInterdite(raison_blocage(signalement, par))
            signalement.pris_en_charge_par = par
            signalement.pris_en_charge_le = timezone.now()
            signalement.save(update_fields=CHAMPS_PRISE)
            journaliser(signalement, par, 'prise_en_charge', f"Pris en charge par {nom_affiche(par)}")
            return signalement

        # Rendre (agent) ou remettre dans la file (administrateur)
        en_attente = signalement.propose_a_id or signalement.refuse_par_id
        if not responsable:
            if ancien is None or ancien.pk != par.pk:
                raise ActionInterdite("Vous ne pouvez rendre que vos propres dossiers.")
        elif ancien is None and not en_attente:
            raise ActionRefusee("Ce dossier est déjà dans la file : personne ne s'en occupe.")
        propose = signalement.propose_a
        signalement.pris_en_charge_par = None
        signalement.pris_en_charge_le = None
        if responsable:
            signalement.oublier_proposition()
        signalement.save(update_fields=sorted(set(CHAMPS_PRISE + CHAMPS_PROPOSITION)))
        if ancien is not None:
            motif = f"Dossier libéré (était pris en charge par {nom_affiche(ancien)})"
        elif propose is not None:
            motif = f"Proposition à {nom_affiche(propose)} annulée : dossier remis dans la file"
        else:
            motif = "Dossier remis dans la file après un refus"
        journaliser(signalement, par, 'prise_en_charge', motif)
        lien = lien_signalement(signalement, gestion=True)
        if ancien is not None and ancien.pk != par.pk:
            notifier(
                [ancien], Notification.ATTRIBUTION, f"Dossier retiré : « {titre_court(signalement)} »",
                message=f"{nom_affiche(par)} a remis ce signalement dans la file du service.",
                signalement=signalement, lien=lien, sauf=par,
            )
        if propose is not None and (ancien is None or propose.pk != ancien.pk):
            notifier(
                [propose], Notification.ATTRIBUTION, f"Proposition annulée : « {titre_court(signalement)} »",
                message=f"{nom_affiche(par)} ne vous propose plus le signalement n° {signalement.pk}.",
                signalement=signalement, lien=lien, sauf=par,
            )
    return signalement


def proposer(signalement, agent, par, prevenir=True):
    """
    L'administrateur du service propose le dossier à un de ses agents.
    L'agent est prévenu (sauf prevenir=False : une action groupée envoie
    une seule notification pour tous les dossiers). Un dossier déjà pris
    par un agent reste le sien jusqu'à ce que l'autre accepte.
    """
    verifier_droits(signalement, par, responsable=True)
    if not agent_du_service(agent, signalement):
        raise ActionRefusee("Choisissez un agent actif du service qui traite ce signalement.")
    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.est_clos:
            raise ActionRefusee("Ce signalement est clos : rouvrez-le pour le confier à un agent.")
        if signalement.pris_en_charge_par_id == agent.pk:
            raise ActionRefusee(f"{nom_affiche(agent)} s'occupe déjà de ce dossier.")
        if signalement.propose_a_id == agent.pk:
            return signalement
        ancien_propose = signalement.propose_a
        signalement.oublier_proposition()
        signalement.propose_a = agent
        signalement.propose_par = par
        signalement.propose_le = timezone.now()
        signalement.save(update_fields=CHAMPS_PROPOSITION)
        journaliser(
            signalement, par, 'prise_en_charge', f"Proposé à {nom_affiche(agent)} par {nom_affiche(par)}",
        )
        lien = lien_signalement(signalement, gestion=True)
        if ancien_propose is not None:
            notifier(
                [ancien_propose], Notification.ATTRIBUTION,
                f"Proposition annulée : « {titre_court(signalement)} »",
                message=f"{nom_affiche(par)} a proposé ce signalement à {nom_affiche(agent)}.",
                signalement=signalement, lien=lien, sauf=par,
            )
        if prevenir:
            notifier(
                [agent], Notification.ATTRIBUTION, f"Dossier proposé : « {titre_court(signalement)} »",
                message=(
                    f"{nom_affiche(par)} vous propose le signalement n° {signalement.pk} "
                    f"({signalement.quartier.nom}). Acceptez-le ou refusez-le depuis sa fiche."
                ),
                signalement=signalement, lien=lien, sauf=par,
            )
    return signalement


def repondre(signalement, agent, accepte, motif='', prevenir=True):
    """
    L'agent accepte (le dossier devient le sien) ou refuse le dossier qu'on
    lui propose ; motif facultatif. Celui qui l'a proposé est prévenu, et
    l'agent qui avait le dossier aussi s'il le perd. Retourne le signalement.
    """
    motif = (motif or '').strip()
    if len(motif) > 300:
        raise ActionRefusee("Le motif ne doit pas dépasser 300 caractères.")
    with transaction.atomic():
        signalement = verrouiller(signalement)
        if signalement.propose_a_id != agent.pk:
            raise ActionRefusee("Ce dossier ne vous est pas (ou plus) proposé.")
        if not agent_du_service(agent, signalement):
            raise ActionInterdite("Seul un agent du service peut accepter ce dossier.")
        propose_par = signalement.propose_par
        ancien = signalement.pris_en_charge_par
        lien = lien_signalement(signalement, gestion=True)
        if accepte:
            signalement.oublier_proposition()
            signalement.pris_en_charge_par = agent
            signalement.pris_en_charge_le = timezone.now()
            signalement.save(update_fields=sorted(set(CHAMPS_PRISE + CHAMPS_PROPOSITION)))
            journaliser(signalement, agent, 'prise_en_charge', f"{nom_affiche(agent)} a accepté le dossier")
            if prevenir:
                notifier(
                    [propose_par], Notification.ATTRIBUTION,
                    f"Dossier accepté : « {titre_court(signalement)} »",
                    message=f"{nom_affiche(agent)} s'occupe maintenant du signalement n° {signalement.pk}.",
                    signalement=signalement, lien=lien, sauf=agent,
                )
            if ancien is not None and ancien.pk != agent.pk:
                notifier(
                    [ancien], Notification.ATTRIBUTION, f"Dossier retiré : « {titre_court(signalement)} »",
                    message=f"Ce signalement est maintenant confié à {nom_affiche(agent)}.",
                    signalement=signalement, lien=lien, sauf=agent,
                )
        else:
            signalement.oublier_proposition()
            if ancien is None:
                # Dossier libre : il attend la décision de l'administrateur
                signalement.refuse_par = agent
                signalement.refuse_le = timezone.now()
                signalement.motif_refus = motif
            signalement.save(update_fields=CHAMPS_PROPOSITION)
            journaliser(
                signalement, agent, 'prise_en_charge',
                f"{nom_affiche(agent)} a refusé le dossier" + (f" : {motif}" if motif else ""),
            )
            if prevenir:
                notifier(
                    [propose_par] + responsables_du_service(signalement.sous_categorie.categorie_id),
                    Notification.ATTRIBUTION, f"Dossier refusé : « {titre_court(signalement)} »",
                    message=(
                        f"{nom_affiche(agent)} n'a pas accepté le signalement n° {signalement.pk}"
                        + (f" : « {motif} »." if motif else ".")
                        + (" Proposez-le à un autre agent ou remettez-le dans la file." if ancien is None else "")
                    ),
                    signalement=signalement, lien=lien, sauf=agent,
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
    # Revue des droits (lot 7) : l'administrateur confie, l'agent se déplace
    if not par.est_agent:
        raise ActionInterdite("« Je suis sur place » est réservé aux agents du service.")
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

    # Les propositions qui lui étaient faites retournent à l'administrateur
    for signalement in Signalement.objects.filter(propose_a=membre):
        with transaction.atomic():
            signalement = verrouiller(signalement)
            if signalement.propose_a_id == membre.pk:
                signalement.oublier_proposition()
                signalement.save(update_fields=CHAMPS_PROPOSITION)
                journaliser(
                    signalement, par, 'prise_en_charge',
                    f"Proposition à {nom_affiche(membre)} annulée : {raison}",
                )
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
