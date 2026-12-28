# ==========================================
# COMMANDE : DONNÉES DE DÉMONSTRATION
# Remplit la base de développement avec des comptes et des signalements
# réalistes, d'août à décembre 2026, pour tester l'application et ses
# statistiques. Réservée au poste de développement (DEBUG=True) : les
# mots de passe des comptes créés sont connus de tous.
#
#   python manage.py generer_demo                  # crée les données
#   python manage.py generer_demo --reinitialiser  # les recrée
#   python manage.py generer_demo --supprimer      # les retire
#
# Comptes créés :
# - un administrateur par service : « ibra » + 4 premières lettres du
#   service (ibravoir, ibraeaup, ibraelec...), mot de passe 123456789 ;
# - lot 6 : 2 ou 3 agents de terrain par service, même identifiant suivi
#   d'un chiffre (ibravoir1, ibravoir2...), même mot de passe ;
# - 52 citoyens à Conakry : ibraa à ibraz puis ibraaa à ibraaz, mot de
#   passe 1234.
# - lot 11, dans chacune des 7 autres régions : 12 à 18 citoyens
#   (ibrakank1, ibrakank2... à Kankan ; codes boke, kind, mamo, labe, fara,
#   kank, nzer) et un agent de terrain par service (ibravoirkank), mêmes
#   mots de passe. Les habitants d'une région signalent, confirment et
#   discutent dans leur région ; ses agents y traitent les dossiers.
#
# Les données suivent les règles du site : historique des statuts,
# notifications, échéances, journal de modération, photo de fin de
# travaux pour chaque signalement résolu. Les photos sont des scènes
# dessinées propres à chaque type de problème (_illustrations.py) : le
# problème avant, la même scène réparée après.
#
# Lot 4 bis : dégâts dont l'habitant a vu le véhicule (trottoir, poteau,
# panneau…), conduites dangereuses, suivi « casseur-payeur », réponses du
# service et vidéos. Les vidéos (6 secondes, un rectangle qui traverse
# l'écran) sont fabriquées avec ffmpeg s'il est installé ; sinon, la
# démonstration se fait sans vidéo.
#
# Repères pour les retrouver (et les retirer) : les comptes ont une
# adresse @demo.urbanalert.test, les signalements une photo dans
# media/signalements/demo/.
# ==========================================

import math
import random
import re
import shutil
import string
import subprocess
import tempfile
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, transaction
from django.db.models import Count, F, Q, Sum
from django.utils import timezone

from interactions.models import AlerteQuartier, Commentaire, Suivi, Verification, Vote
from interactions.verifications import (
    JOURS_FIABILITE, JOURS_PAUSE, JOURS_VERIFICATION, REFUS_AVANT_AVIS, REFUS_AVANT_PAUSE,
)
from localisation.models import Quartier
from missions.models import Certification, ContributionMission, Mission, Participation
from missions.services import dans_la_zone, nouveau_code
from moderation.models import ActionModeration, NoteInterne
from notifications.models import Notification
from notifications.services import lien_signalement
from points.models import BadgeObtenu, BaremePoints, MouvementPoints
from points.services import CONFIRMATIONS_RECOMPENSEES, NIVEAUX, fiabilite, recalculer_tout
from remuneration.models import DemandePaiement, Reglages
from remuneration.services import PREFIXES_REFERENCE, SIMULATION, gnf, telephone_masque
from signalements.models import (
    PRIORITE_ELEVEE,
    PRIORITE_FAIBLE,
    PRIORITE_MOYENNE,
    PRIORITES,
    STATUT_EN_ATTENTE,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    CategorieProbleme,
    CauseDegat,
    HistoriqueStatut,
    PhotoSignalement,
    ReponseService,
    Signalement,
    SousCategorie,
    StatutSignalement,
    VideoSignalement,
)
from moderation.resume import resume as resume_du_jour, texte as texte_du_resume
from moderation.services import nom_affiche
from travaux.models import AnnonceTravaux
from travaux.services import message_publication, motif_publication, titre_publication
from utilisateurs.models import ROLE_ADMIN_SERVICE, ROLE_ADMINISTRATEUR, ROLE_AGENT, Role, Utilisateur

from . import _textes_demo as textes
from ._illustrations import Illustrations


# Tables remplies par la commande
MODELES_GENERES = (
    Utilisateur, Signalement, HistoriqueStatut, PhotoSignalement, ActionModeration,
    Vote, Commentaire, Notification, Verification, DemandePaiement,
    CauseDegat, VideoSignalement, ReponseService, NoteInterne,
    Mission, Participation, ContributionMission, Certification,
    Suivi, AlerteQuartier, AnnonceTravaux,
)
# Lot 8 : marque des lignes de démonstration sans compte (barème)
MARQUE_DEMO = "(démonstration)"

DOMAINE_EMAIL = 'demo.urbanalert.test'
DOSSIER_PHOTOS = 'signalements/demo'
DOSSIER_VIDEOS = 'videos/demo'    # dans le dossier privé (prive/), jamais sous /media/
DUREE_VIDEO_DEMO = 6
MOT_DE_PASSE_AGENTS = '123456789'
MOT_DE_PASSE_CITOYENS = '1234'
CITOYENS = (
    [f'ibra{lettre}' for lettre in string.ascii_lowercase]
    + [f'ibraa{lettre}' for lettre in string.ascii_lowercase]
)
# Lot 11 : citoyens des autres régions, {région: [ibrakank1, ibrakank2...]}
CAPITALE = 'Conakry'
CITOYENS_REGIONS = {
    region: [f'ibra{code}{i}' for i in range(1, nombre + 1)]
    for region, (code, nombre, _) in textes.REGIONS.items()
}

# Période couverte : du 1er août à aujourd'hui (au plus tard le 31 décembre)
DEBUT = datetime(2026, 8, 1)
FIN_MAX = datetime(2026, 12, 31, 23, 59)

SUPPLEMENT_MAX = 22       # signalements en plus du minimum, par service
PART_REGION = 8           # lot 11 : Conakry reçoit 8 fois plus de signalements qu'une région moyenne
PART_ANONYMES = 0.08
PART_TRANSFERTS = 0.05    # envoyés au mauvais service, puis transférés
PART_DOUBLONS = 0.03      # problème déjà signalé par quelqu'un d'autre
PART_REJETS = 0.065
PART_ABANDONNES = 0.22    # jamais menés à terme : ils finissent en retard
PART_DIRECTS = 0.12       # résolus sans passer par « en cours »

# Rémunération simulée (lot 4)
PART_TELEPHONES_VERIFIES = 0.8
CHANCE_DEMANDE_PAR_MOIS = 0.45   # citoyen qui a assez de points disponibles
PART_REFUS_PAIEMENT = 0.07
JOURS_SANS_DECISION = 4          # demandes plus récentes : encore à traiter
CHANCE_DEMANDE_RECENTE = 0.6     # citoyen éligible aujourd'hui : une demande à traiter
# Lot 7 : seuil de demande de la démonstration (100 points = 1 000 GNF, le
# prix d'une petite recharge de crédit), posé seulement si l'administration
# n'a jamais changé les réglages. Avec 500 points, presque aucun habitant de
# la démonstration n'atteignait le seuil : les portefeuilles restaient vides.
SEUIL_DEMO = 100

# Lot 7 : compte de démonstration mis en avant (habitant très actif, téléphone vérifié)
COMPTE_VITRINE = 'ibraat'
PART_DISCUSSIONS = 0.3            # signalements avec une discussion à plusieurs voix
PART_PROFILS_MASQUES = 0.08       # habitants qui masquent leur profil public
PART_ALERTES = 0.6                # habitants abonnés à au moins un quartier
PART_SUIVEURS = 0.5               # habitants qui suivent des signalements d'autres

# Saison des pluies : plus d'inondations et de caniveaux en août-septembre
SAISON_DES_PLUIES = {8: 2.0, 9: 1.7, 10: 1.1, 11: 0.7, 12: 0.6}
CATEGORIES_PLUIE = {'Assainissement et drainage', 'Environnement et risques naturels'}

# Heures d'envoi, de 6 h à 22 h (pics le matin et en fin d'après-midi)
HEURES = range(6, 23)
POIDS_HEURES = [1, 3, 5, 5, 4, 3, 3, 2, 2, 3, 4, 5, 4, 3, 2, 1, 1]

MESSAGE_DOUBLON = (
    "Il a été regroupé avec le signalement d'origine : vous en suivez "
    "maintenant le traitement."
)


def identifiant_service(categorie):
    """« ibra » + 4 premières lettres du service (Service de la voirie → ibravoir)."""
    nom = re.sub(
        r"^service\s+(de\s+la\s+|de\s+l['’]\s*|des\s+|du\s+|de\s+)?", '',
        (categorie.service or categorie.nom).strip(), flags=re.IGNORECASE,
    )
    lettres = ''.join(
        c for c in unicodedata.normalize('NFKD', nom.lower()) if c in string.ascii_lowercase
    )
    return 'ibra' + lettres[:4]


def du_quartier(phrase, quartier):
    """
    « près du marché de {q} » avec le bon article : « du quartier Gare »,
    « d'Aviation »... Les noms propres restent tels quels (« de Bordo »).
    """
    commun = any(re.match(rf'{re.escape(n)}(\s\d+|\s.*)?$', quartier) for n in textes.NOMS_COMMUNS)
    if commun:
        return phrase.replace('de {q}', 'du quartier {q}').format(q=quartier)
    if unicodedata.normalize('NFKD', quartier)[0].upper() in 'AEIOU':
        return phrase.replace('de {q}', "d'{q}").format(q=quartier)
    return phrase.format(q=quartier)


def region_de(quartier):
    return quartier.commune.region.nom


def fabriquer_video():
    """
    Petite vidéo MP4 de démonstration (un « véhicule » qui traverse l'écran),
    sans métadonnées. None si ffmpeg n'est pas installé ou échoue.
    """
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        return None
    with tempfile.TemporaryDirectory() as dossier:
        sortie = Path(dossier) / 'demo.mp4'
        commande = [
            ffmpeg, '-loglevel', 'error', '-y',
            '-f', 'lavfi', '-i', f'color=c=0x8d9aa3:s=480x270:r=15:d={DUREE_VIDEO_DEMO}',
            '-f', 'lavfi', '-i', f'color=c=0xd2401e:s=110x46:r=15:d={DUREE_VIDEO_DEMO}',
            '-filter_complex', "[0][1]overlay=x='-110+t*100':y=170,drawbox=y=216:w=iw:h=54:color=0x5f6b73:t=fill",
            '-map_metadata', '-1', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(sortie),
        ]
        try:
            subprocess.run(commande, check=True, timeout=60, capture_output=True)
            return sortie.read_bytes()
        except (OSError, subprocess.SubprocessError):
            return None


def comptes_demo():
    return Utilisateur.objects.filter(email__endswith='@' + DOMAINE_EMAIL)


def supprimer_demo():
    """
    Retire les comptes et les signalements de démonstration, et eux seuls.
    Les fichiers photo sont effacés à part, une fois la transaction validée.
    """
    comptes = comptes_demo()
    # Signalements générés (photo de démonstration), et ceux qu'un compte de
    # démonstration a envoyés à la main en testant le site : sans cela, ils
    # resteraient en base sans auteur
    ids = list(
        Signalement.tous.filter(Q(photos__fichier__startswith=DOSSIER_PHOTOS + '/') | Q(utilisateur__in=comptes))
        .values_list('pk', flat=True).distinct()
    )
    # Le journal garde ses lignes quand un signalement disparaît : on retire
    # celles des signalements de démonstration
    ActionModeration.objects.filter(signalement_id__in=ids).delete()
    Signalement.tous.filter(pk__in=ids).delete()
    # Lot 5 : missions publiées par les agents de démonstration
    Mission.objects.filter(creee_par__in=comptes).delete()
    # Lot 8 : annonces, journal d'administration et barème de démonstration
    AnnonceTravaux.objects.filter(cree_par__in=comptes).delete()
    ActionModeration.objects.filter(admin__in=comptes, signalement__isnull=True).delete()
    ActionModeration.objects.filter(type_action='bareme', motif__contains=MARQUE_DEMO).delete()
    BaremePoints.objects.filter(motif__contains=MARQUE_DEMO).delete()
    nb_comptes = comptes.count()
    comptes.delete()
    # Les numéros repartent après le dernier signalement conservé : une
    # nouvelle génération ne saute pas des centaines de numéros
    with connection.cursor() as curseur:
        for requete in connection.ops.sequence_reset_sql(no_style(), MODELES_GENERES):
            curseur.execute(requete)
    return len(ids), nb_comptes


def attribuer_points():
    """
    Points des citoyens de démonstration (mêmes règles que le site), datés
    du jour où leur problème a été résolu.
    """
    comptes = comptes_demo()
    # Signalements de démonstration (anonymes compris : leurs soutiens gagnent des points)
    signalements = Signalement.tous.filter(
        pk__in=Signalement.tous.filter(photos__fichier__startswith=DOSSIER_PHOTOS + '/').values('pk')
    )
    nombre = recalculer_tout(signalements, depuis_zero=True)
    # Faux « résolus » démasqués : datés du jour où le service a donné raison à l'habitant
    decisions = dict(
        ((v.signalement_id, v.utilisateur_id), v.date_decision)
        for v in Verification.objects.filter(
            signalement__in=signalements, reponse=Verification.NON, etat=Verification.RETENUE,
        )
    )
    # Signalements décisifs (lot 4 bis) : datés du jour où le responsable a été identifié
    identifications = dict(
        CauseDegat.objects.filter(signalement__in=signalements, responsable_identifie=True)
        .values_list('signalement_id', 'date_identification')
    )
    # Bonus de mission (lot 5) : datés de la validation par l'agent
    validations = dict(
        ContributionMission.objects.filter(signalement__in=signalements, etat=ContributionMission.VALIDEE)
        .values_list('signalement_id', 'date_decision')
    )
    for m in MouvementPoints.objects.filter(signalement__in=signalements).select_related('signalement'):
        s = m.signalement
        if m.nature == MouvementPoints.MISSION and validations.get(s.pk):
            m.date = validations[s.pk]
        elif m.nature == MouvementPoints.DECISIF and identifications.get(s.pk):
            m.date = identifications[s.pk]
        elif m.nature == MouvementPoints.VERIFICATION and s.date_confirmation:
            m.date = s.date_confirmation
        elif m.nature == MouvementPoints.FAUX_RESOLU and (s.pk, m.utilisateur_id) in decisions:
            m.date = decisions[(s.pk, m.utilisateur_id)]
        else:
            m.date = s.date_resolution or s.date_suppression or s.date_creation
        m.save(update_fields=['date'])
    # Bonus de niveau et de série : datés du problème résolu qui les a déclenchés
    for compte in comptes:
        resolutions = list(
            Signalement.objects.filter(utilisateur=compte, statut__code=STATUT_RESOLU)
            .exclude(date_resolution=None).order_by('date_resolution').values_list('date_resolution', flat=True)
        )
        if not resolutions:
            continue
        bonus = MouvementPoints.objects.filter(utilisateur=compte, signalement=None).order_by('id')
        for rang, m in enumerate(bonus.filter(motif=MouvementPoints.NIVEAU), start=1):
            m.date = resolutions[min(NIVEAUX[rang][0], len(resolutions)) - 1]
            m.save(update_fields=['date'])
        bonus.filter(motif=MouvementPoints.SERIE).update(date=resolutions[-1])
        # Badges : le 1er et le 10e problème résolu à leur date, les autres au dernier
        for badge in BadgeObtenu.objects.filter(utilisateur=compte):
            rang = {'premier_resolu': 1, 'dix_resolus': 10}.get(badge.code, len(resolutions))
            badge.date = resolutions[min(rang, len(resolutions)) - 1]
            badge.save(update_fields=['date'])
    return nombre


def dater_disponibilites():
    """
    Points « en attente » ou « disponibles » aux dates de la démo, avec les
    règles du site : bonus et faux « résolus » tout de suite, gains d'un
    signalement à la confirmation de sa réparation, reprises tout de suite
    (avec les gains en attente qu'elles annulent).
    """
    lignes = MouvementPoints.objects.filter(utilisateur__in=comptes_demo())
    lignes.update(disponible_le=None)
    lignes.filter(
        Q(signalement=None)
        | Q(nature__in=[MouvementPoints.FAUX_RESOLU, MouvementPoints.DECISIF, MouvementPoints.MISSION])
    ).update(disponible_le=F('date'))
    for m in lignes.filter(signalement__date_confirmation__isnull=False, disponible_le=None).select_related('signalement'):
        m.disponible_le = max(m.date, m.signalement.date_confirmation)
        m.save(update_fields=['disponible_le'])
    for reprise in lignes.filter(points__lt=0).exclude(signalement=None).order_by('date'):
        lignes.filter(
            utilisateur_id=reprise.utilisateur_id, signalement_id=reprise.signalement_id,
            nature=reprise.nature, disponible_le=None,
        ).update(disponible_le=reprise.date)


def simuler_missions(generateur):
    """
    Lot 5 : les missions des services (_textes_demo.MISSIONS). Un signalement
    de démonstration envoyé dans la zone, pour un type accepté, pendant la
    mission, par un citoyen qui y a pris une place, devient un signalement de
    mission ; l'agent le valide ou le refuse dans les 40 heures (heures
    ouvrées). Une fois l'objectif atteint, la mission n'accepte plus rien. Les
    missions passées sont clôturées avec un bilan. Les signalements des trois
    derniers jours attendent la décision de l'agent. Aucun citoyen de la démo
    n'est certifié (aucun n'atteint Gardien du quartier) : la mission réservée
    aux certifiés reste sans participant.
    """
    hasard, fin = generateur.hasard, generateur.fin
    categories = {c.nom: c for c in generateur.categories}
    ids_demo = Signalement.tous.filter(photos__fichier__startswith=DOSSIER_PHOTOS + '/').values('pk')
    totaux = {'missions': 0, 'ouvertes': 0, 'participations': 0, 'contributions': 0,
              'validees': 0, 'refusees': 0, 'a_valider': 0}
    contributions, actions, notifications = [], [], []

    def avis(destinataire, signalement, titre, message, moment, lien):
        notifications.append(Notification(
            destinataire=destinataire, signalement=signalement, type=Notification.MISSION,
            titre=titre[:200], message=message, lien=lien,
            lue=hasard.random() < (0.3 if moment > fin - timedelta(days=3) else 0.9), date_creation=moment,
        ))

    for modele in textes.MISSIONS:
        categorie = categories.get(modele['service'])
        creation, limite = generateur.periode_mission(modele)
        creation += timedelta(minutes=hasard.randint(0, 50))
        if categorie is None or creation >= fin:
            continue
        agent = generateur.agents[categorie.pk]
        types = list(SousCategorie.objects.filter(categorie=categorie, nom__in=modele['types']))
        latitude, longitude = modele['centre']
        mission = Mission.objects.create(
            code=nouveau_code(), titre=modele['titre'], description=modele['description'],
            categorie=categorie, latitude=Decimal(f'{latitude:.6f}'), longitude=Decimal(f'{longitude:.6f}'),
            rayon_m=modele['rayon_m'], bonus=modele['bonus'], places=modele['places'],
            objectif=modele['objectif'], date_limite=limite, reservee_certifies=modele['certifies'],
            creee_par=agent, date_creation=creation,
        )
        mission.sous_categories.set(types)
        totaux['missions'] += 1
        fin_envois = min(limite, fin)
        candidats = [
            s for s in Signalement.tous.filter(
                pk__in=ids_demo, sous_categorie__in=types, utilisateur__isnull=False, doublon_de__isnull=True,
                latitude__isnull=False, date_creation__gt=creation + timedelta(hours=1), date_creation__lte=fin_envois,
            ).select_related('statut', 'utilisateur').order_by('date_creation', 'pk')
            if dans_la_zone(mission, s.latitude, s.longitude)
        ]
        rejets = dict(
            HistoriqueStatut.objects.filter(signalement__in=candidats, nouveau_statut__code=STATUT_REJETE)
            .values_list('signalement_id', 'date_changement')
        )

        # Places : les auteurs de signalements dans la zone, puis quelques inscrits sans envoi
        inscrits = {}
        if not mission.reservee_certifies:
            for s in candidats:
                u = s.utilisateur
                if u.pk in inscrits or len(inscrits) >= mission.places:
                    continue
                depart = max(creation, u.date_joined)
                inscrits[u.pk] = Participation(
                    mission=mission, utilisateur=u,
                    date_inscription=depart + (s.date_creation - depart) * hasard.uniform(0.1, 0.9),
                )
            voisins = generateur.habitants[generateur.region_mission(modele)]
            libres = [u for u in voisins if u.pk not in inscrits and u.date_joined < fin_envois]
            for u in hasard.sample(libres, min(len(libres), hasard.randint(1, 4), mission.places - len(inscrits))):
                depart = max(creation, u.date_joined)
                inscrits[u.pk] = Participation(
                    mission=mission, utilisateur=u,
                    date_inscription=depart + (fin_envois - depart) * hasard.uniform(0.05, 0.6),
                )
        Participation.objects.bulk_create(inscrits.values())
        totaux['participations'] += len(inscrits)

        # Signalements de mission, examinés par l'agent
        validees = 0
        for s in candidats:
            place = inscrits.get(s.utilisateur_id)
            if place is None or s.date_creation <= place.date_inscription:
                continue
            if validees >= mission.objectif:
                break  # objectif atteint : la mission n'accepte plus de signalements
            c = ContributionMission(mission=mission, signalement=s, bonus=mission.bonus, date_rattachement=s.date_creation)
            decision = heure_ouvree(s.date_creation + timedelta(hours=hasard.uniform(2, 40)))
            if s.pk in rejets:
                decision = max(decision, heure_ouvree(rejets[s.pk] + timedelta(minutes=30)))
            if decision >= fin or s.date_creation > fin - timedelta(days=3):
                totaux['a_valider'] += 1
                contributions.append(c)
                continue
            if s.pk in rejets or hasard.random() < textes.PART_REFUS_MISSION:
                c.etat = ContributionMission.REFUSEE
                c.motif_refus = textes.MOTIF_REFUS_REJETE if s.pk in rejets else hasard.choice(textes.MOTIFS_REFUS_MISSION)
                journal = f"Refusé pour la mission « {mission.titre} » ({mission.code}) : {c.motif_refus}"
                avis(
                    s.utilisateur, s, f"Signalement non retenu pour la mission « {mission.titre[:80]} »",
                    f"Motif : {c.motif_refus} Votre signalement reste traité par le service comme les autres.",
                    decision, f'/signalements/{s.pk}',
                )
                totaux['refusees'] += 1
            else:
                c.etat = ContributionMission.VALIDEE
                validees += 1
                journal = f"Validé pour la mission « {mission.titre} » ({mission.code}) : +{mission.bonus} points"
                totaux['validees'] += 1
            c.decidee_par, c.date_decision = agent, decision
            contributions.append(c)
            actions.append(ActionModeration(
                signalement=s, signalement_numero=s.pk, signalement_titre=s.titre[:200], admin=agent,
                categorie_id=s.sous_categorie.categorie_id,
                type_action='mission', motif=journal, date_action=decision,
            ))

        # Clôture d'une mission passée, avec son bilan
        cloture = heure_ouvree(limite + timedelta(hours=10))
        if limite < fin and cloture < fin:
            mission.date_cloture, mission.cloturee_par, mission.bilan = cloture, agent, modele['bilan']
            mission.save(update_fields=['date_cloture', 'cloturee_par', 'bilan'])
            for place in inscrits.values():
                avis(
                    place.utilisateur, None, f"Mission terminée : « {mission.titre[:80]} »",
                    f"{categorie.service} a clôturé la mission : {validees} signalement{'s' if validees > 1 else ''} "
                    f"validé{'s' if validees > 1 else ''}. Merci pour votre participation. Bilan : {modele['bilan']}",
                    cloture, f'/missions/{mission.code}',
                )
        elif validees < mission.objectif:
            totaux['ouvertes'] += 1
    totaux['contributions'] = len(contributions)
    ContributionMission.objects.bulk_create(contributions, batch_size=500)
    ActionModeration.objects.bulk_create(actions, batch_size=500)
    Notification.objects.bulk_create(notifications, batch_size=500)
    return totaux


def simuler_paiements(generateur):
    """
    Téléphones vérifiés pour la plupart des citoyens, puis, mois après mois,
    des demandes de paiement sur les points disponibles à ce moment-là :
    payées (simulé) ou refusées quelques jours plus tard, les plus récentes
    encore à traiter. Les réglages du site ne sont pas modifiés.
    """
    hasard, fin = generateur.hasard, generateur.fin
    reglages = Reglages.charger()
    if reglages.modifie_par_id is None and reglages.seuil_points > SEUIL_DEMO:
        # Lot 7 : réglages jamais touchés par l'administration : seuil de démonstration
        reglages.seuil_points = SEUIL_DEMO
        reglages.save(update_fields=['seuil_points'])
    admin = (
        Utilisateur.objects.filter(Q(is_superuser=True) | Q(role__nom=ROLE_ADMINISTRATEUR), is_active=True)
        .exclude(email__endswith='@' + DOMAINE_EMAIL).order_by('pk').first()
    )
    citoyens = list(Utilisateur.objects.filter(pk__in=[u.pk for u in generateur.citoyens]).order_by('date_joined'))
    for rang, u in enumerate(citoyens):
        # 62… chez Orange, 66… chez MTN
        u.telephone = f"{'66' if rang % 3 == 0 else '62'}{rang + 1:07d}"
        u.telephone_verifie = u.username == COMPTE_VITRINE or hasard.random() < PART_TELEPHONES_VERIFIES
    Utilisateur.objects.bulk_update(citoyens, ['telephone', 'telephone_verifie'])

    quartiers = {}
    for ligne in (
        Signalement.tous.filter(utilisateur__in=citoyens).values('utilisateur', 'quartier')
        .annotate(n=Count('id')).order_by('utilisateur', '-n')
    ):
        quartiers.setdefault(ligne['utilisateur'], ligne['quartier'])

    def libres(u, quand):
        """Points disponibles à cette date, moins ceux déjà payés (demandes créées dans l'ordre des dates)."""
        liberes = MouvementPoints.objects.filter(utilisateur=u, disponible_le__lte=quand).aggregate(t=Sum('points'))['t'] or 0
        engages = DemandePaiement.objects.filter(
            utilisateur=u, etat__in=[DemandePaiement.PAYEE, DemandePaiement.EN_ATTENTE],
        ).aggregate(t=Sum('points'))['t'] or 0
        return liberes - engages

    budget_utilise = {}
    notifications = []
    annee, mois = DEBUT.year, DEBUT.month + 1
    while (annee, mois) <= (fin.year, fin.month):
        debut_mois = timezone.make_aware(datetime(annee, mois, 1))
        suivant = timezone.make_aware(datetime(annee + mois // 12, mois % 12 + 1, 1))
        for u in citoyens:
            pct = fiabilite(u.nb_resolus, u.nb_juges)
            if not u.telephone_verifie or (pct is not None and pct < reglages.fiabilite_minimum):
                continue
            quand = debut_mois + (min(suivant, fin) - debut_mois) * hasard.random()
            # Une demande à la fois : la précédente doit être tranchée
            derniere = DemandePaiement.objects.filter(utilisateur=u).order_by('-date_demande').first()
            if derniere and (derniere.etat == DemandePaiement.EN_ATTENTE or derniere.date_traitement > quand):
                continue
            disponibles = libres(u, quand)
            chance = 1 if u.username == COMPTE_VITRINE else CHANCE_DEMANDE_PAR_MOIS
            if disponibles < reglages.seuil_points or hasard.random() > chance:
                continue
            points = (disponibles // 10) * 10 if hasard.random() < 0.7 else hasard.randrange(reglages.seuil_points, disponibles + 1, 10)
            tirage = hasard.random()
            if tirage < 0.15 and quartiers.get(u.pk):
                moyen = DemandePaiement.CAGNOTTE
            elif tirage < 0.3:
                moyen = DemandePaiement.CREDIT
            else:
                moyen = DemandePaiement.MTN_MOMO if u.telephone.startswith('66') else DemandePaiement.ORANGE_MONEY
            demande = DemandePaiement(
                utilisateur=u, points=points, valeur_point=reglages.valeur_point,
                montant=points * reglages.valeur_point, moyen=moyen, date_demande=quand,
                telephone='' if moyen == DemandePaiement.CAGNOTTE else u.telephone,
                quartier_id=quartiers.get(u.pk) if moyen == DemandePaiement.CAGNOTTE else None,
            )
            traitement = quand + timedelta(days=hasard.uniform(0.3, 3.5))
            cle = (timezone.localtime(traitement).year, timezone.localtime(traitement).month)
            if traitement > fin - timedelta(days=1) or quand > fin - timedelta(days=JOURS_SANS_DECISION):
                demande.save()
                continue
            if budget_utilise.get(cle, 0) + demande.montant > reglages.budget_mensuel:
                continue
            demande.traitee_par, demande.date_traitement = admin, traitement
            if hasard.random() < PART_REFUS_PAIEMENT:
                demande.etat = DemandePaiement.REFUSEE
                demande.motif_refus = hasard.choice(textes.MOTIFS_REFUS_PAIEMENT)
                demande.save()
                titre = "Demande de paiement refusée"
                message = f"Motif : {demande.motif_refus} Vos {demande.points} points redeviennent disponibles."
            else:
                demande.etat = DemandePaiement.PAYEE
                demande.save()
                demande.reference = f"SIM-{PREFIXES_REFERENCE[moyen]}-{timezone.localtime(traitement):%Y%m}-{demande.pk:05d}"
                demande.save(update_fields=['reference'])
                budget_utilise[cle] = budget_utilise.get(cle, 0) + demande.montant
                titre = "Votre paiement a été effectué (simulé)"
                if moyen == DemandePaiement.CAGNOTTE:
                    envoi = f"{gnf(demande.montant)} versés à la cagnotte de {demande.quartier.nom}."
                else:
                    envoi = f"{gnf(demande.montant)} envoyés par {demande.get_moyen_display()} au {telephone_masque(u.telephone)}."
                message = f"{envoi} Référence {demande.reference}. {SIMULATION}"
            notifications.append(Notification(
                destinataire=u, type=Notification.PAIEMENT, titre=titre, message=message,
                lien='/portefeuille', lue=traitement < fin - timedelta(days=3) or hasard.random() < 0.3,
                date_creation=traitement,
            ))
        annee, mois = (annee, mois + 1) if mois < 12 else (annee + 1, 1)

    # Demandes récentes, encore à traiter par l'administration
    for u in citoyens:
        pct = fiabilite(u.nb_resolus, u.nb_juges)
        if not u.telephone_verifie or (pct is not None and pct < reglages.fiabilite_minimum):
            continue
        quand = fin - timedelta(days=hasard.uniform(0.2, JOURS_SANS_DECISION))
        derniere = DemandePaiement.objects.filter(utilisateur=u).order_by('-date_demande').first()
        if derniere and (derniere.etat == DemandePaiement.EN_ATTENTE or derniere.date_traitement > quand):
            continue
        disponibles = libres(u, quand)
        if disponibles < reglages.seuil_points or hasard.random() > CHANCE_DEMANDE_RECENTE:
            continue
        points = (disponibles // 10) * 10
        moyen = DemandePaiement.MTN_MOMO if u.telephone.startswith('66') else DemandePaiement.ORANGE_MONEY
        DemandePaiement.objects.create(
            utilisateur=u, points=points, valeur_point=reglages.valeur_point, montant=points * reglages.valeur_point,
            moyen=moyen, telephone=u.telephone, date_demande=quand,
        )
    Notification.objects.bulk_create(notifications)
    demandes = DemandePaiement.objects.filter(utilisateur__in=citoyens)
    return {
        'telephones': sum(u.telephone_verifie for u in citoyens),
        'demandes': demandes.count(),
        'payees': demandes.filter(etat=DemandePaiement.PAYEE).count(),
        'refusees': demandes.filter(etat=DemandePaiement.REFUSEE).count(),
        'a_traiter': demandes.filter(etat=DemandePaiement.EN_ATTENTE).count(),
        'verse': demandes.filter(etat=DemandePaiement.PAYEE).aggregate(t=Sum('montant'))['t'] or 0,
    }


def simuler_citoyens(generateur):
    """
    Lot 7 : profils masqués, alertes de quartier (avec les notifications des
    nouveaux signalements arrivés depuis) et signalements suivis par d'autres
    habitants (avec les nouvelles reçues depuis le suivi).
    """
    hasard, fin = generateur.hasard, generateur.fin
    citoyens = list(Utilisateur.objects.filter(pk__in=[u.pk for u in generateur.citoyens]))
    # Les plus actifs (haut du classement) gardent un profil visible
    en_vue = {u.pk for u in sorted(citoyens, key=lambda u: -generateur.activite.get(u.pk, 0))[:5]}
    masques = [u for u in citoyens if u.pk not in en_vue and hasard.random() < PART_PROFILS_MASQUES]
    Utilisateur.objects.filter(pk__in=[u.pk for u in masques]).update(profil_public=False)

    publics = list(
        Signalement.objects.publics().select_related('quartier__commune__region', 'sous_categorie')
        .order_by('date_creation')
    )
    par_quartier = {}
    for s in publics:
        par_quartier.setdefault(s.quartier_id, []).append(s)
    # Lot 11 : chacun s'abonne aux quartiers de sa région et suit ce qui s'y passe
    quartiers = {}
    for q in Quartier.objects.select_related('commune__region'):
        quartiers.setdefault(region_de(q), []).append(q)
    frequents = {}
    for ligne in (
        Signalement.tous.filter(utilisateur__in=citoyens).values('utilisateur', 'quartier')
        .annotate(n=Count('id')).order_by('utilisateur', '-n')
    ):
        frequents.setdefault(ligne['utilisateur'], ligne['quartier'])

    # --- Alertes de quartier ---
    alertes, notifications = [], []
    for u in citoyens:
        if u.username != COMPTE_VITRINE and hasard.random() > PART_ALERTES:
            continue
        choix = []
        if frequents.get(u.pk):
            choix.append(frequents[u.pk])
        voisins = [q.pk for q in quartiers[generateur.regions[u.pk]] if q.pk not in choix]
        choix += hasard.sample(voisins, hasard.choice((0, 1, 1, 2)) + (1 if not choix else 0))
        for quartier_id in choix[:AlerteQuartier.MAXIMUM]:
            depuis = u.date_joined + timedelta(days=hasard.uniform(1, 20))
            if depuis >= fin:
                continue
            alertes.append(AlerteQuartier(utilisateur=u, quartier_id=quartier_id, date=depuis))
            # Les nouveaux signalements du quartier depuis l'abonnement (le dernier mois)
            for s in par_quartier.get(quartier_id, []):
                if s.date_creation <= max(depuis, fin - timedelta(days=30)) or s.utilisateur_id == u.pk:
                    continue
                notifications.append(Notification(
                    destinataire=u, signalement=s, type=Notification.ALERTE,
                    titre=f"Nouveau dans votre quartier ({s.quartier.nom}) : « {s.titre[:80]} »"[:200],
                    message=(
                        f"{s.sous_categorie.nom}. Si vous voyez le même problème, confirmez-le avec "
                        "« Moi aussi » au lieu d'envoyer un nouveau signalement."
                    ),
                    lien=lien_signalement(s), date_creation=s.date_creation,
                    lue=s.date_creation < fin - timedelta(days=3) and hasard.random() < 0.85,
                ))
    AlerteQuartier.objects.bulk_create(alertes)

    # --- Signalements suivis (ni les siens, ni ceux confirmés) ---
    soutiens = set(Vote.objects.values_list('utilisateur_id', 'signalement_id'))
    ouverts_ou_recents = [s for s in publics if s.date_creation > fin - timedelta(days=75)]
    suivis = []
    for u in citoyens:
        if u.username != COMPTE_VITRINE and hasard.random() > PART_SUIVEURS:
            continue
        candidats = [
            s for s in ouverts_ou_recents
            if s.utilisateur_id != u.pk and (u.pk, s.pk) not in soutiens and s.date_creation > u.date_joined
            and region_de(s.quartier) == generateur.regions[u.pk]
        ]
        for s in hasard.sample(candidats, min(len(candidats), hasard.randint(1, 4))):
            quand = s.date_creation + timedelta(hours=hasard.uniform(1, 96))
            if quand < fin:
                suivis.append(Suivi(utilisateur=u, signalement=s, date=quand))
    Suivi.objects.bulk_create(suivis)

    # Les nouvelles reçues depuis le suivi : les mêmes que l'auteur et les soutiens
    for suivi in suivis:
        deja = set()
        for n in Notification.objects.filter(
            signalement_id=suivi.signalement_id, date_creation__gt=suivi.date,
            type__in=[Notification.STATUT, Notification.REPONSE],
        ).exclude(lien__startswith='/gestion').order_by('date_creation'):
            if (n.titre, n.date_creation) in deja:
                continue
            deja.add((n.titre, n.date_creation))
            notifications.append(Notification(
                destinataire_id=suivi.utilisateur_id, signalement_id=n.signalement_id, type=n.type,
                titre=n.titre, message=n.message, lien=n.lien, date_creation=n.date_creation,
                lue=n.date_creation < fin - timedelta(days=3) and hasard.random() < 0.8,
            ))
    Notification.objects.bulk_create(notifications, batch_size=1000)
    return {
        'masques': len(masques), 'alertes': len(alertes), 'suivis': len(suivis),
        'notifications': len(notifications),
    }


def simuler_bareme(generateur):
    """
    Lot 8 : une version du barème entrée en vigueur il y a cinq semaines
    (photos de vérification et séries mieux payées). Les gains d'avant
    gardent l'ancien barème : c'est ce que montre l'historique.
    """
    quand = generateur.fin - timedelta(days=35)
    quand = quand.replace(hour=9, minute=0, second=0, microsecond=0)
    origine = {nom: defaut for nom, _, defaut in BaremePoints.CHAMPS}
    BaremePoints.objects.create(
        **{**origine, 'verification': 5, 'serie': 25}, en_vigueur_le=quand,
        motif=f"Encourager les photos de vérification et la régularité {MARQUE_DEMO}",
    )
    ActionModeration.objects.create(
        admin=None, type_action='bareme', cible="Barème des points", date_action=quand,
        motif=(
            "Réparation vérifiée, photo à l'appui : 3 → 5 ; série de 4 semaines avec un problème résolu : 20 → 25. "
            f"Motif : Encourager les photos de vérification et la régularité {MARQUE_DEMO}"
        ),
    )
    return quand


def simuler_administration(generateur):
    """
    Lot 8 : annonces de travaux (en cours, à venir, terminées, une annulée)
    avec les habitants abonnés prévenus ; journal d'administration (agents
    ajoutés, délais réglés, missions publiées et clôturées, annonces) ;
    résumé de la veille pour chaque administrateur de service.
    """
    hasard, fin = generateur.hasard, generateur.fin
    par_icone = {c.icone: c for c in generateur.categories}
    publics = list(
        Signalement.objects.publics().filter(latitude__isnull=False)
        .select_related('quartier__commune__region', 'sous_categorie')
    )
    abonnes = {}
    for a in AlerteQuartier.objects.select_related('utilisateur'):
        abonnes.setdefault(a.quartier_id, []).append(a)
    actions, notifications = [], []
    totaux = {'annonces': 0, 'en_cours': 0, 'a_venir': 0, 'annulees': 0, 'prevenus': 0, 'journal': 0, 'resumes': 0}

    def journal(admin, type_action, cible, motif, date, categorie):
        actions.append(ActionModeration(
            admin=admin, type_action=type_action, cible=cible[:200], motif=motif, date_action=date, categorie=categorie,
        ))

    # --- Agents ajoutés à l'équipe par l'administrateur du service ---
    for categorie in generateur.categories:
        chef = generateur.agents[categorie.pk]
        for i, agent in enumerate(generateur.equipes[categorie.pk]):
            journal(
                chef, 'compte', f"Agent {agent.first_name} {agent.last_name} ({agent.username})",
                "Agent ajouté à l'équipe", agent.date_joined + timedelta(hours=2 + i), categorie,
            )

    # --- Délais réglés (la valeur d'aujourd'hui est celle d'après) ---
    for categorie in generateur.categories:
        chef = generateur.agents[categorie.pk]
        types = list(categorie.sous_categories.all())
        for sc in hasard.sample(types, min(len(types), hasard.choice((0, 1, 1, 2)))):
            avant = sc.delai_jours + hasard.choice((-2, 2, 3)) if sc.delai_jours > 3 else sc.delai_jours + 2
            quand = generateur.debut + timedelta(days=hasard.uniform(10, 100), hours=hasard.uniform(8, 17))
            journal(
                chef, 'delai', f"Type de problème « {sc.nom} »",
                f"Délai {avant} → {sc.delai_jours} jours ({hasard.choice(textes.MOTIFS_DELAI)})", quand, categorie,
            )

    # --- Missions publiées et clôturées ---
    for m in Mission.objects.filter(creee_par__in=list(generateur.agents.values())).select_related('categorie'):
        journal(
            m.creee_par, 'mission_gestion', f"Mission « {m.titre} » ({m.code})",
            f"Mission publiée : {m.bonus} points par signalement validé", m.date_creation, m.categorie,
        )
        if m.date_cloture:
            journal(
                m.cloturee_par or m.creee_par, 'mission_gestion', f"Mission « {m.titre} » ({m.code})",
                f"Mission clôturée : {m.bilan}" if m.bilan else "Mission clôturée", m.date_cloture, m.categorie,
            )

    # --- Annonces de travaux ---
    for modele in textes.ANNONCES:
        categorie = par_icone.get(modele['icone'])
        if categorie is None:
            continue
        chef = generateur.agents[categorie.pk]
        region = modele.get('region', CAPITALE)
        voisins = [s for s in publics if region_de(s.quartier) == region]
        if not voisins:
            continue
        lieux = [s for s in voisins if s.sous_categorie.categorie_id == categorie.pk] or voisins
        # Hors de Conakry : l'annonce concerne le chef-lieu, dont elle porte le nom
        if region != CAPITALE:
            lieux = [s for s in lieux if s.quartier.commune.nom == region] or lieux
        # De préférence là où des habitants suivent le quartier : ils reçoivent l'annonce
        lieux = [s for s in lieux if s.quartier_id in abonnes] or lieux
        repere = hasard.choice(lieux)
        debut_j, fin_j = modele['jours']
        debut = (fin + timedelta(days=debut_j)).replace(hour=7, minute=0, second=0, microsecond=0)
        fin_annonce = (fin + timedelta(days=fin_j)).replace(hour=18, minute=0, second=0, microsecond=0)
        publiee = (debut - timedelta(days=hasard.choice((1, 2, 3)))).replace(
            hour=hasard.randint(8, 16), minute=hasard.randint(0, 59),
        )
        publiee = min(publiee, fin - timedelta(hours=3))
        annonce = AnnonceTravaux.objects.create(
            categorie=categorie, nature=modele['nature'], titre=modele['titre'], description=modele['description'],
            lieu=modele['lieu'],
            latitude=repere.latitude, longitude=repere.longitude, rayon_m=modele['rayon_m'],
            debut=debut, fin=fin_annonce, cree_par=chef, date_creation=publiee, date_modification=publiee,
        )
        annonce.quartiers.set([repere.quartier])
        totaux['annonces'] += 1
        journal(chef, 'annonce', f"Annonce : {annonce.titre}", motif_publication(annonce), publiee, categorie)
        prevenus = [a.utilisateur for a in abonnes.get(repere.quartier_id, []) if a.date < publiee]
        for u in prevenus:
            notifications.append(Notification(
                destinataire=u, type=Notification.TRAVAUX,
                titre=titre_publication(annonce), message=message_publication(annonce),
                lien=f'/travaux#annonce-{annonce.pk}', date_creation=publiee,
                lue=publiee < fin - timedelta(days=3) and hasard.random() < 0.8,
            ))
        totaux['prevenus'] += len(prevenus)
        if modele['moment'] == 'annulee':
            annulee = min(publiee + timedelta(hours=hasard.uniform(20, 40)), fin - timedelta(hours=1))
            AnnonceTravaux.objects.filter(pk=annonce.pk).update(
                annulee_le=annulee, annulee_par=chef, motif_annulation=modele['motif_annulation'],
            )
            journal(chef, 'annonce', f"Annonce : {annonce.titre}", f"Annonce annulée : {modele['motif_annulation']}", annulee, categorie)
            for u in prevenus:
                notifications.append(Notification(
                    destinataire=u, type=Notification.TRAVAUX, titre=f"Annonce annulée : « {annonce.titre} »"[:200],
                    message=f"{categorie.service or categorie.nom} annule cette annonce. Motif : {modele['motif_annulation']}",
                    lien=f'/travaux#annonce-{annonce.pk}', date_creation=annulee, lue=False,
                ))
            totaux['annulees'] += 1
        elif debut <= fin <= fin_annonce:
            totaux['en_cours'] += 1
        elif debut > fin:
            totaux['a_venir'] += 1

    # --- Résumé de la veille, reçu ce matin par chaque administrateur de service ---
    hier = timezone.localdate(fin) - timedelta(days=1)
    matin = timezone.make_aware(datetime.combine(timezone.localdate(fin), time(7, 15)))
    if matin < fin:
        for categorie in generateur.categories:
            chef = generateur.agents[categorie.pk]
            notifications.append(Notification(
                destinataire=chef, type=Notification.RESUME,
                titre=f"Résumé du {hier:%d/%m} : {categorie.service or categorie.nom}",
                message=texte_du_resume(resume_du_jour(hier, categorie.pk)),
                lien=f'/gestion/journal?du={hier.isoformat()}&au={hier.isoformat()}', date_creation=matin, lue=False,
            ))
            totaux['resumes'] += 1

    ActionModeration.objects.bulk_create(actions)
    Notification.objects.bulk_create(notifications, batch_size=1000)
    totaux['journal'] = len(actions)
    return totaux


@contextmanager
def dates_libres(*modeles):
    """
    Désactive auto_now / auto_now_add pendant la génération : les dates
    d'août à décembre sont fixées par la commande, pas par l'horloge.
    """
    champs = [
        (champ, champ.auto_now, champ.auto_now_add)
        for modele in modeles for champ in modele._meta.concrete_fields
        if getattr(champ, 'auto_now', False) or getattr(champ, 'auto_now_add', False)
    ]
    for champ, _, _ in champs:
        champ.auto_now = champ.auto_now_add = False
    try:
        yield
    finally:
        for champ, auto_now, auto_now_add in champs:
            champ.auto_now, champ.auto_now_add = auto_now, auto_now_add


def heure_ouvree(moment):
    """Les agents travaillent de 8 h à 18 h : une action de nuit passe au matin suivant."""
    local = timezone.localtime(moment)
    if 8 <= local.hour < 18:
        return moment
    jour = local.date() + timedelta(days=1 if local.hour >= 18 else 0)
    return timezone.make_aware(datetime.combine(jour, time(8, local.minute % 30)))


def libelle_priorite(priorite, urgence):
    """Même format que le journal de modifier_priorite()."""
    return f"{dict(PRIORITES).get(priorite)}{', urgent' if urgence else ''}"


@dataclass(eq=False)
class Plan:
    """Déroulé prévu d'un signalement, avant son enregistrement."""
    categorie: CategorieProbleme          # catégorie finale (après transfert)
    sous_categorie: object
    auteur: object                        # None : envoyé sans compte
    quartier: object
    latitude: Decimal
    longitude: Decimal
    titre: str
    description: str
    adresse: str
    creation: datetime
    priorite: str
    statut: str = STATUT_EN_ATTENTE
    echeance: datetime = None
    # Transfert depuis un autre service
    categorie_initiale: CategorieProbleme = None
    initiale: object = None               # sous-catégorie choisie à l'envoi
    transfert: datetime = None
    motif_transfert: str = ''
    # Traitement
    prise_en_charge: datetime = None
    note_prise_en_charge: str = None
    resolution: datetime = None
    note_resolution: str = ''
    rejet: datetime = None
    motif_rejet: str = ''
    original: 'Plan' = None               # doublon de ce signalement
    urgence: bool = False
    changement_priorite: datetime = None
    journal_priorite: str = ''
    alerte_retard: datetime = None
    votes: list = field(default_factory=list)          # (citoyen, date)
    commentaires: list = field(default_factory=list)   # (auteur, date, texte)
    # « Est-ce vraiment réparé ? » (lot 3)
    faux_resolu: datetime = None          # 1re résolution, contestée photo à l'appui
    reouverture: datetime = None          # rouvert par le service : contestation confirmée
    motif_reouverture: str = ''
    contestataire: Utilisateur = None
    conteste: bool = False                # contestation en attente sur la dernière résolution
    confirmation: datetime = None
    verifications: list = field(default_factory=list)  # champs de Verification
    # Dégâts causés par un tiers (lot 4 bis)
    cause: dict = None                    # vehicule, plaque, date_faits, recit
    suivi: dict = None                    # champs du suivi « casseur-payeur »
    identification: datetime = None       # responsable identifié : +10 pour l'auteur
    video: bool = False
    video_publique: datetime = None       # validée par l'agent : visible de tous
    reponses: list = field(default_factory=list)       # (date, texte) : réponses du service
    # Lot 6 : qui traite (un agent ou l'administrateur du service), prise en charge, sur place
    executant: Utilisateur = None
    pris_par: Utilisateur = None
    pris_le: datetime = None
    confie: bool = False                  # confié par l'administrateur (sinon « Je m'en occupe »)
    sur_place: datetime = None
    # Lot 6 bis : proposé par l'administrateur (accepté si confie), un premier
    # refus éventuel, proposition ou refus encore en attente ; notes internes
    propose_le: datetime = None
    refus_avant: Utilisateur = None       # agent qui avait refusé avant que pris_par accepte
    refus_avant_propose_le: datetime = None
    refus_avant_le: datetime = None
    motif_refus_avant: str = ''
    propose_a: Utilisateur = None         # en attente de la réponse de cet agent
    refuse_par: Utilisateur = None        # refusé : l'administrateur doit décider
    refuse_le: datetime = None
    motif_refus: str = ''
    notes: list = field(default_factory=list)          # (auteur, date, texte)
    objet: Signalement = None

    @property
    def conduite(self):
        """Conduite dangereuse : rien à réparer, rien à faire vérifier."""
        return self.sous_categorie.sans_reparation

    @property
    def depart(self):
        """Arrivée chez le service qui traite (après un éventuel transfert)."""
        return self.transfert or self.creation

    @property
    def cloture(self):
        return self.resolution or self.rejet


class Generateur:

    def __init__(self, graine, par_service):
        self.hasard = random.Random(graine)
        self.par_service = par_service
        self.debut = timezone.make_aware(DEBUT)
        self.fin = min(timezone.now() - timedelta(minutes=10), timezone.make_aware(FIN_MAX))
        if self.fin < self.debut + timedelta(days=30):
            raise CommandError("La période août-décembre 2026 n'a pas encore commencé.")

        self.categories = list(
            CategorieProbleme.objects.prefetch_related('sous_categories').order_by('ordre', 'nom')
        )
        self.statuts = {s.code: s for s in StatutSignalement.objects.all()}
        self.quartiers, self.communes = {}, {}
        for quartier in Quartier.objects.select_related('commune__region').order_by('commune__nom', 'nom'):
            self.quartiers.setdefault(quartier.commune.nom, []).append(quartier)
            communes = self.communes.setdefault(region_de(quartier), [])
            if quartier.commune.nom not in communes:
                communes.append(quartier.commune.nom)
        # Lot 11 : les régions de l'intérieur présentes dans la base
        self.interieur = [r for r in textes.REGIONS if r in self.communes]
        if not self.categories or len(self.statuts) < 4 or not self.quartiers:
            raise CommandError(
                "Catégories, statuts ou quartiers absents : lancez d'abord "
                "python manage.py migrate."
            )

        self.noms_agents = {c.pk: identifiant_service(c) for c in self.categories}
        if len(set(self.noms_agents.values())) != len(self.noms_agents):
            raise CommandError("Deux services donnent le même identifiant d'agent.")
        terrain = [
            f'{nom}{suffixe}' for nom in self.noms_agents.values()
            for suffixe in (1, 2, 3, *(code for code, _, _ in textes.REGIONS.values()))
        ]
        habitants = [*CITOYENS, *(nom for noms in CITOYENS_REGIONS.values() for nom in noms)]
        pris = Utilisateur.objects.filter(
            username__in=[*self.noms_agents.values(), *terrain, *habitants]
        ).exclude(email__endswith='@' + DOMAINE_EMAIL)
        if pris.exists():
            noms = ', '.join(pris.values_list('username', flat=True)[:10])
            raise CommandError(f"Identifiants déjà utilisés par de vrais comptes : {noms}.")

        # Part des signalements traités dans les délais, propre à chaque service
        self.profils = {c.pk: self.hasard.uniform(0.55, 0.9) for c in self.categories}
        # Lot 11 : certaines régions tiennent mieux les délais que d'autres
        self.rythmes = {CAPITALE: 1, **{r: self.hasard.uniform(0.75, 1.1) for r in textes.REGIONS}}
        # Lot 9 : une scène dessinée par type de problème, avant et réparée
        self.illustrations = Illustrations()
        self.notifications = []
        self.fichiers = []
        # Lot 4 bis
        self.video_demo = fabriquer_video()
        self.videos = []
        self.causes, self.lignes_videos, self.lignes_reponses = [], [], []
        self.lignes_notes = []

    # ------------------------------------------
    # Comptes
    # ------------------------------------------

    def creer_comptes(self):
        role_admin_service = Role.objects.filter(nom=ROLE_ADMIN_SERVICE).first()
        role_agent = Role.objects.filter(nom=ROLE_AGENT).first()
        if role_admin_service is None or role_agent is None:
            raise CommandError(
                f"Rôles « {ROLE_ADMIN_SERVICE} » ou « {ROLE_AGENT} » absents : lancez python manage.py migrate."
            )
        # Un seul calcul de hachage par mot de passe (le calcul est lent)
        mdp_agents = make_password(MOT_DE_PASSE_AGENTS)
        mdp_citoyens = make_password(MOT_DE_PASSE_CITOYENS)

        arrivee_agents = self.debut - timedelta(days=5)
        # Administrateur de chaque service (lot 6) : gardent les noms ibravoir, ibraeaup...
        self.agents = {
            categorie.pk: Utilisateur(
                username=self.noms_agents[categorie.pk],
                email=f'{self.noms_agents[categorie.pk]}@{DOMAINE_EMAIL}',
                role=role_admin_service, service=categorie, password=mdp_agents,
                email_verifie=True, recevoir_emails=False,
                date_joined=arrivee_agents, date_creation=arrivee_agents,
            )
            for categorie in self.categories
        }
        # Agents de terrain (lot 6) : ibravoir1, ibravoir2...
        # Lot 11 : ceux-là travaillent à Conakry ; un agent de plus par région
        quartiers = [q for commune in self.communes[CAPITALE] for q in self.quartiers[commune]]
        noms = [(p, n) for p in textes.PRENOMS_AGENTS for n in textes.NOMS_AGENTS]
        self.hasard.shuffle(noms)
        self.equipes = {}
        for categorie in self.categories:
            equipe = []
            postes = [(i, self.hasard.choice(quartiers)) for i in range(1, self.hasard.choice((2, 3, 3)) + 1)]
            postes += [
                (textes.REGIONS[region][0], self.hasard.choice(self.quartiers[region])) for region in self.interieur
            ]
            for suffixe, quartier in postes:
                identifiant = f'{self.noms_agents[categorie.pk]}{suffixe}'
                prenom, nom = noms.pop()
                equipe.append(Utilisateur(
                    username=identifiant, email=f'{identifiant}@{DOMAINE_EMAIL}',
                    first_name=prenom, last_name=nom,
                    role=role_agent, service=categorie, password=mdp_agents,
                    telephone=f'629{len(noms) % 1_000_000:06d}', quartier=quartier,
                    email_verifie=True, recevoir_emails=False,
                    date_joined=arrivee_agents, date_creation=arrivee_agents,
                ))
            self.equipes[categorie.pk] = equipe

        # Inscriptions étalées : une douzaine avant le 1er août, puis au fil des mois
        duree = (self.fin - self.debut).days
        citoyens, regions = [], {}
        inscrits = [(rang, nom, CAPITALE, 12) for rang, nom in enumerate(CITOYENS)]
        # Lot 11 : dans chaque région, la moitié des habitants inscrits dès le début
        for region in self.interieur:
            noms_region = CITOYENS_REGIONS[region]
            inscrits += [(rang, nom, region, len(noms_region) // 2) for rang, nom in enumerate(noms_region)]
        for rang, nom, region, premiers in inscrits:
            regions[nom] = region
            # Le compte vitrine est là dès le début : le temps de gagner des points
            if rang < premiers or nom == COMPTE_VITRINE:
                arrivee = self.debut - timedelta(days=self.hasard.uniform(1, 12))
            else:
                arrivee = self.debut + timedelta(days=self.hasard.uniform(0, duree * 0.8))
            citoyens.append(Utilisateur(
                username=nom, email=f'{nom}@{DOMAINE_EMAIL}', password=mdp_citoyens,
                email_verifie=True, recevoir_emails=False,
                date_joined=arrivee, date_creation=arrivee,
            ))
        terrain = [a for equipe in self.equipes.values() for a in equipe]
        Utilisateur.objects.bulk_create([*self.agents.values(), *terrain, *citoyens])

        self.citoyens = sorted(citoyens, key=lambda u: u.date_joined)
        # Quelques citoyens très actifs, beaucoup d'occasionnels ; lot 7 : le
        # compte vitrine parmi les plus actifs (portefeuille, badges, niveau)
        self.regions = {u.pk: regions[u.username] for u in citoyens}
        self.habitants = {}
        for u in self.citoyens:
            self.habitants.setdefault(self.regions[u.pk], []).append(u)
        capitale = [u for u in citoyens if self.regions[u.pk] == CAPITALE]
        melange = self.hasard.sample(capitale, len(capitale))
        vitrine = next((u for u in melange if u.username == COMPTE_VITRINE), None)
        if vitrine:
            melange.remove(vitrine)
            melange.insert(1, vitrine)
        self.activite = {u.pk: 1 / (rang + 1) ** 0.8 for rang, u in enumerate(melange)}
        for region in self.interieur:
            voisins = self.hasard.sample(self.habitants[region], len(self.habitants[region]))
            self.activite.update({u.pk: 1 / (rang + 1) ** 0.8 for rang, u in enumerate(voisins)})
        # Lot 7 : trois habitants qui contestent souvent (et se voient parfois
        # refuser leurs contestations) : de quoi montrer le « simple avis »
        self.contestataires = {u.pk for u in melange[6:9]}

    def citoyen(self, avant, quartier, sauf=()):
        """Un habitant de la région, inscrit avant cette date (les plus actifs plus souvent)."""
        exclus = {u.pk for u in sauf if u is not None}
        inscrits = [
            u for u in self.habitants[region_de(quartier)] if u.date_joined < avant and u.pk not in exclus
        ]
        if not inscrits:
            return None
        return self.hasard.choices(inscrits, weights=[self.activite[u.pk] for u in inscrits])[0]

    def equipe(self, plan, categorie=None):
        """Les agents du service (celui du dossier par défaut) dans la région du dossier."""
        region = region_de(plan.quartier)
        return [a for a in self.equipes[(categorie or plan.categorie).pk] if region_de(a.quartier) == region]

    # ------------------------------------------
    # Signalements : contenu
    # ------------------------------------------

    def date_creation(self, categorie):
        jours = (self.fin.date() - self.debut.date()).days + 1
        dates = [self.debut.date() + timedelta(days=i) for i in range(jours)]
        pluie = categorie.nom in CATEGORIES_PLUIE
        # De plus en plus d'habitants utilisent le site au fil des mois
        poids = [
            (1 + 0.6 * i / jours) * (SAISON_DES_PLUIES.get(jour.month, 1) if pluie else 1)
            for i, jour in enumerate(dates)
        ]
        while True:
            jour = self.hasard.choices(dates, weights=poids)[0]
            heure = self.hasard.choices(HEURES, weights=POIDS_HEURES)[0]
            moment = timezone.make_aware(datetime.combine(jour, time(heure, self.hasard.randrange(60))))
            if moment < self.fin:
                return moment

    def choisir_sous_categorie(self, categorie, quartier):
        # Pas d'érosion côtière à Kankan, pas de feux tricolores à Koubia
        commune = quartier.commune.nom
        capitale = region_de(quartier) == CAPITALE
        exclus = set()
        if not capitale and commune not in textes.COMMUNES_COTIERES:
            exclus.update(textes.TYPES_COTIERS)
        if not capitale and commune not in textes.REGIONS:
            exclus.update(textes.TYPES_GRANDES_VILLES)
        liste = [sc for sc in categorie.sous_categories.all() if sc.nom not in exclus]
        poids = [
            0.3 if sc.nom.startswith('Autre') else 0.4 if sc.sensible else 2.5 if sc.sans_reparation
            else 2 if rang < 3 or sc.nom in textes.DEGATS_TIERS else 1
            for rang, sc in enumerate(liste)
        ]
        return self.hasard.choices(liste, weights=poids)[0]

    def position(self, region=CAPITALE):
        if region != CAPITALE:
            return self.position_region(region)
        communes = [c for c in textes.POIDS_COMMUNES if c in self.quartiers] or list(self.quartiers)
        commune = self.hasard.choices(
            communes, weights=[textes.POIDS_COMMUNES.get(c, 10) for c in communes]
        )[0]
        latitude, longitude = self.hasard.choice(
            textes.REPERES_COMMUNES.get(commune, textes.REPERE_PAR_DEFAUT)
        )
        return (
            self.hasard.choice(self.quartiers[commune]),
            self.coordonnee(latitude, 0.003),
            self.coordonnee(longitude, 0.003),
        )

    def position_region(self, region):
        """Lot 11 : le chef-lieu une fois sur deux, sinon une autre commune de la région."""
        autres = [c for c in self.communes[region] if c != region]
        commune = region if not autres or self.hasard.random() < textes.PART_CHEF_LIEU else self.hasard.choice(autres)
        quartier = self.hasard.choice(self.quartiers[commune])
        latitude, longitude = self.centre_quartier(quartier)
        return quartier, self.coordonnee(latitude, 0.0012), self.coordonnee(longitude, 0.0012)

    def centre_quartier(self, quartier):
        """
        Position connue du quartier (OpenStreetMap), sinon un point autour du
        centre de la commune, toujours le même pour un quartier donné (les
        quartiers se répartissent en spirale régulière sur la ville).
        """
        commune = quartier.commune
        connue = textes.POSITIONS_QUARTIERS.get(commune.nom, {}).get(quartier.nom)
        if connue:
            return connue
        liste = self.quartiers[commune.nom]
        rang = liste.index(quartier)
        rayon = textes.RAYONS_VILLES.get(commune.nom, 1) * math.sqrt((rang + 0.5) / len(liste))
        angle = rang * math.pi * (3 - math.sqrt(5))
        latitude = float(commune.latitude) + rayon * math.cos(angle) / 111.32
        longitude = float(commune.longitude) + rayon * math.sin(angle) / (
            111.32 * math.cos(math.radians(float(commune.latitude)))
        )
        return latitude, longitude

    def coordonnee(self, valeur, ecart):
        return Decimal(f'{float(valeur) + self.hasard.uniform(-ecart, ecart):.6f}')

    def rediger(self, sous_categorie, categorie, quartier):
        if sous_categorie.nom.startswith('Autre'):
            probleme = self.hasard.choice(textes.AUTRES.get(categorie.nom, textes.AUTRES_PAR_DEFAUT))
            if region_de(quartier) != CAPITALE and quartier.commune.nom not in textes.COMMUNES_COTIERES:
                probleme = textes.AUTRES_INTERIEUR.get(probleme, probleme)
        else:
            probleme = re.sub(r'\s*\(.*\)\s*$', '', sous_categorie.nom)
        lieu = du_quartier(self.hasard.choice(textes.LIEUX), quartier.nom)
        if self.hasard.random() < 0.2:
            titre = f"{quartier.nom} : {probleme[0].lower()}{probleme[1:]}"
        else:
            titre = f"{probleme} {lieu}"
        description = ' '.join(filter(None, [
            f"{probleme} {lieu}.",
            self.hasard.choice(textes.CONSTATS).format(n=self.hasard.randint(3, 20)),
            self.hasard.choice(textes.IMPACTS.get(categorie.nom, textes.IMPACTS_PAR_DEFAUT)),
            self.hasard.choice(textes.DEMANDES),
        ]))
        if region_de(quartier) != CAPITALE:
            description = description.replace(
                textes.HOPITAL_DE_CONAKRY, f"l'hôpital régional de {region_de(quartier)}"
            )
        adresse = lieu[0].upper() + lieu[1:] if self.hasard.random() < 0.6 else None
        return titre[:200], description, adresse

    # ------------------------------------------
    # Signalements : déroulé
    # ------------------------------------------

    def planifier_tout(self):
        plans = []
        for categorie in self.categories:
            du_service = [
                self.planifier(categorie)
                for _ in range(self.par_service + self.hasard.randint(0, SUPPLEMENT_MAX))
            ]
            # Lot 11 : puis chaque région, selon son poids
            for region in self.interieur:
                poids = textes.REGIONS[region][2]
                nombre = max(1, round(self.par_service / PART_REGION * poids + self.hasard.uniform(-1, 1.5)))
                du_service += [self.planifier(categorie, region=region) for _ in range(nombre)]
            du_service += self.planifier_missions(categorie)
            for plan in du_service:
                self.planifier_interactions(plan)
            for _ in range(max(1, round(len(du_service) * PART_DOUBLONS))):
                doublon = self.planifier_doublon(categorie, du_service)
                if doublon:
                    du_service.append(doublon)
            for plan in du_service:
                self.planifier_verifications(plan)
                self.planifier_equipe(plan)
                self.planifier_discussion(plan)
            plans.extend(du_service)
        self.garantir_propositions(plans)
        self.encadrer_les_non(plans)
        return sorted(plans, key=lambda p: p.creation)

    def garantir_propositions(self, plans):
        """
        Lot 6 bis : au moins un dossier proposé (sans réponse) et un dossier
        refusé (en attente de décision), même dans une petite démonstration.
        """
        libres = sorted(
            (p for p in plans if p.statut == STATUT_EN_ATTENTE and not p.rejet and not p.pris_par
             and not p.propose_a and not p.refuse_par and self.equipe(p)),
            key=lambda p: p.depart,
        )
        if not any(p.propose_a for p in plans) and libres:
            plan = libres.pop()
            plan.propose_a = self.equipe(plan)[0]
            plan.propose_le = plan.depart + (self.fin - plan.depart) * 0.5
        if not any(p.refuse_par for p in plans) and libres:
            plan = libres.pop()
            plan.refuse_par = self.equipe(plan)[-1]
            plan.propose_le = plan.depart + (self.fin - plan.depart) * 0.3
            plan.refuse_le = plan.depart + (self.fin - plan.depart) * 0.6
            plan.motif_refus = textes.MOTIFS_REFUS[0]

    def planifier(self, categorie, envoi=None, region=CAPITALE):
        if envoi:
            sous_categorie, creation, (quartier, latitude, longitude), auteur = envoi
        else:
            quartier, latitude, longitude = self.position(region)
            sous_categorie = self.choisir_sous_categorie(categorie, quartier)
            creation = self.date_creation(categorie)
            auteur = None if self.hasard.random() < PART_ANONYMES else self.citoyen(creation, quartier)
        titre, description, adresse = self.rediger(sous_categorie, categorie, quartier)
        plan = Plan(
            categorie=categorie, sous_categorie=sous_categorie, auteur=auteur,
            quartier=quartier, latitude=latitude, longitude=longitude,
            titre=titre, description=description, adresse=adresse,
            creation=creation, priorite=sous_categorie.priorite_defaut,
        )
        self.planifier_cause(plan)
        if self.hasard.random() < PART_TRANSFERTS and not plan.conduite:
            self.planifier_transfert(plan)
        self.planifier_traitement(plan)
        self.planifier_retard(plan)
        self.planifier_suites_degat(plan)
        return plan

    # ------------------------------------------
    # Lot 5 : signalements envoyés dans la zone d'une mission
    # ------------------------------------------

    def periode_mission(self, modele):
        def jour(mois_jour, heure, minute=0, seconde=0):
            mois, j = mois_jour
            return timezone.make_aware(datetime(2027 if mois < 8 else 2026, mois, j, heure, minute, seconde))
        return jour(modele['debut'], 9), jour(modele['limite'], 23, 59, 59)

    def region_mission(self, modele):
        """Région d'une mission, d'après sa commune (Conakry si elle est inconnue)."""
        return next((r for r, communes in self.communes.items() if modele['commune'] in communes), CAPITALE)

    def planifier_missions(self, categorie):
        """
        Pour chaque mission du service (_textes_demo.MISSIONS) : quelques
        habitants signalent dans la zone, pour un type accepté, pendant la
        mission. Une mission en cours n'a reçu qu'une partie de ses envois.
        """
        hasard, plans = self.hasard, []
        for modele in textes.MISSIONS:
            if modele['service'] != categorie.nom or not modele['envois']:
                continue
            debut, limite = self.periode_mission(modele)
            depart, arrivee = debut + timedelta(hours=3), min(limite, self.fin - timedelta(hours=1))
            if arrivee <= depart:
                continue
            part = (arrivee - depart) / (limite - depart)
            types = [sc for sc in categorie.sous_categories.all() if sc.nom in modele['types']]
            inscrits = [u for u in self.habitants[self.region_mission(modele)] if u.date_joined < debut]
            equipe = hasard.sample(inscrits, min(len(inscrits), hasard.randint(4, 8)))
            for _ in range(round(modele['envois'] * part)):
                creation = depart + (arrivee - depart) * hasard.random()
                heure = hasard.choices(HEURES, weights=POIDS_HEURES)[0]
                local = timezone.localtime(creation)
                creation = min(max(timezone.make_aware(datetime.combine(local.date(), time(heure, hasard.randrange(60)))), depart), arrivee)
                auteur = hasard.choices(equipe, weights=[self.activite[u.pk] for u in equipe])[0]
                envoi = (hasard.choice(types), creation, self.position_dans(modele), auteur)
                plans.append(self.planifier(categorie, envoi))
        return plans

    def position_dans(self, modele):
        """Un point au hasard dans le cercle de la mission (85 % du rayon), dans un quartier de la commune."""
        if self.region_mission(modele) != CAPITALE:
            # Lot 11 : le quartier dont le centre est le plus près du point
            point = self.point_du_cercle(modele)
            quartier = min(
                self.quartiers[modele['commune']],
                key=lambda q: math.dist(self.centre_quartier(q), (float(point[0]), float(point[1]))),
            )
            return quartier, *point
        return self.hasard.choice(self.quartiers[modele['commune']]), *self.point_du_cercle(modele)

    def point_du_cercle(self, modele):
        latitude, longitude = modele['centre']
        distance = modele['rayon_m'] * 0.85 * math.sqrt(self.hasard.random())
        angle = self.hasard.uniform(0, 2 * math.pi)
        dlat = distance * math.cos(angle) / 111320
        dlng = distance * math.sin(angle) / (111320 * math.cos(math.radians(latitude)))
        return Decimal(f'{latitude + dlat:.6f}'), Decimal(f'{longitude + dlng:.6f}')

    # ------------------------------------------
    # Lot 4 bis : dégâts causés par un tiers, conduites dangereuses
    # ------------------------------------------

    def plaque(self):
        hasard = self.hasard
        if hasard.random() < 0.3:
            return ''          # pas eu le temps de la relever
        return f"{hasard.choice(textes.PLAQUES_LETTRES)} {hasard.randint(1000, 9999)} {hasard.choice(string.ascii_uppercase)}{hasard.choice(string.ascii_uppercase)}"

    def planifier_cause(self, plan):
        """« Je sais ce qui a causé ce dégât », ou conduite dangereuse (véhicule obligatoire)."""
        hasard = self.hasard
        if plan.conduite:
            titre, vehicules, description = hasard.choice(textes.CONDUITES)
            lieu = du_quartier(hasard.choice(textes.LIEUX), plan.quartier.nom)
            plan.titre = f"{titre} {lieu}"[:200]
            plan.description = description.format(lieu=lieu)
            vehicule, recit = hasard.choice(vehicules), ''
        elif plan.sous_categorie.nom in textes.DEGATS_TIERS and hasard.random() < textes.PART_CAUSE_CONNUE:
            vehicules, recits = textes.DEGATS_TIERS[plan.sous_categorie.nom]
            vehicule, recit = hasard.choice(vehicules), hasard.choice(recits)
        else:
            return
        faits = plan.creation - timedelta(minutes=hasard.randint(10, 60 * 30))
        plan.cause = {
            'vehicule': vehicule, 'plaque': self.plaque(), 'recit': recit,
            'date_faits': faits if hasard.random() < 0.8 else None,
        }
        # Une conduite dangereuse arrive avec une vidéo ou une photo ; un dégât, parfois avec une vidéo
        plan.video = self.video_demo is not None and hasard.random() < (0.75 if plan.conduite else 0.35)

    def planifier_suites_degat(self, plan):
        """Suivi du responsable, publication de la vidéo, réponses officielles du service."""
        hasard = self.hasard
        if plan.conduite and plan.resolution:
            plan.note_resolution = hasard.choice(textes.NOTES_CONDUITE)
        debut = plan.prise_en_charge or (plan.resolution - timedelta(hours=6) if plan.resolution else None)
        if plan.statut == STATUT_REJETE or debut is None:
            return
        fin = plan.resolution or self.fin

        if plan.cause and hasard.random() < 0.65:
            moment = heure_ouvree(debut + (fin - debut) * hasard.uniform(0.2, 0.8))
            if moment < self.fin:
                plan.identification = moment
                paye = not plan.conduite and plan.resolution is not None and hasard.random() < 0.8
                plan.suivi = {
                    'vehicule_immobilise': hasard.random() < 0.35,
                    'proces_verbal': f"PV-2026-{hasard.randint(100, 999)}" if hasard.random() < 0.6 else '',
                    'montant_prejudice': (
                        hasard.randrange(5, 120) * 100_000 if not plan.conduite and hasard.random() < 0.7 else None
                    ),
                    'reparation_payee': paye,
                    'note_suivi': hasard.choice(textes.NOTES_SUIVI) if hasard.random() < 0.6 else '',
                    'date_suivi': plan.resolution if paye else moment,
                }

        if plan.video and hasard.random() < 0.7:
            moment = heure_ouvree(debut + timedelta(hours=hasard.uniform(1, 20)))
            if moment < fin and moment < self.fin:
                plan.video_publique = moment

        if plan.identification and hasard.random() < 0.55:
            moment = plan.identification + timedelta(hours=hasard.uniform(1, 30))
            if moment < self.fin:
                plan.reponses.append((moment, hasard.choice(textes.REPONSES_DEGAT[:2])))
        elif plan.prise_en_charge and plan.prise_en_charge + timedelta(minutes=20) < self.fin:
            moment = plan.prise_en_charge + timedelta(minutes=20)
            if plan.cause and hasard.random() < 0.3:
                plan.reponses.append((moment, textes.REPONSES_DEGAT[2]))
            elif not plan.cause and hasard.random() < 0.05:
                plan.reponses.append((moment, hasard.choice(textes.REPONSES_GENERALES)))

    def planifier_transfert(self, plan):
        """Le citoyen a choisi le mauvais service, qui transfère au bon."""
        moment = heure_ouvree(plan.creation + timedelta(hours=self.hasard.uniform(2, 48)))
        if moment >= self.fin:
            return
        mauvaise = self.hasard.choice([c for c in self.categories if c.pk != plan.categorie.pk])
        liste = list(mauvaise.sous_categories.all())
        plan.initiale = next((sc for sc in liste if sc.nom.startswith('Autre')), None) or self.hasard.choice(liste)
        plan.categorie_initiale = mauvaise
        plan.transfert = moment
        plan.motif_transfert = self.hasard.choice(textes.MOTIFS_TRANSFERT).format(
            service=plan.categorie.service or plan.categorie.nom
        )

    def planifier_traitement(self, plan):
        hasard = self.hasard
        delai = timedelta(days=plan.sous_categorie.delai_jours)
        plan.echeance = plan.depart + delai

        if hasard.random() < PART_REJETS:
            prise = heure_ouvree(plan.depart + timedelta(hours=hasard.uniform(1, 24)))
            avec_prise = hasard.random() < 0.2
            moment = heure_ouvree(
                (prise if avec_prise else plan.depart) + timedelta(hours=hasard.uniform(4, 96))
            )
            if avec_prise:
                moment = heure_ouvree(max(moment, prise + timedelta(hours=1)))
            if moment < self.fin:
                if avec_prise:
                    plan.prise_en_charge = prise
                    plan.note_prise_en_charge = hasard.choice(textes.NOTES_PRISE_EN_CHARGE)
                plan.statut = STATUT_REJETE
                plan.rejet = moment
                plan.motif_rejet = hasard.choice(textes.MOTIFS_REJET)
                return

        dans_les_delais = hasard.random() < self.profils[plan.categorie.pk] * self.rythmes[region_de(plan.quartier)]
        facteur = hasard.uniform(0.15, 0.95) if dans_les_delais else hasard.uniform(1.05, 2.2)
        duree = max(delai * facteur, timedelta(hours=4))
        prise = heure_ouvree(plan.depart + duree * hasard.uniform(0.05, 0.35))
        resolution = heure_ouvree(max(plan.depart + duree, prise + timedelta(hours=1)))
        abandonne = hasard.random() < PART_ABANDONNES

        if not abandonne and resolution < self.fin:
            plan.statut = STATUT_RESOLU
            plan.resolution = resolution
            plan.note_resolution = hasard.choice(textes.NOTES_RESOLUTION)
            if hasard.random() >= PART_DIRECTS:
                plan.prise_en_charge = prise
        elif prise < self.fin and not (abandonne and hasard.random() < 0.6):
            plan.statut = STATUT_EN_COURS
            plan.prise_en_charge = prise
        if plan.prise_en_charge:
            plan.note_prise_en_charge = hasard.choice(textes.NOTES_PRISE_EN_CHARGE)
        self.planifier_priorite(plan)

    def planifier_equipe(self, plan):
        """
        Lot 6 : le plus souvent, un agent prend le dossier (« Je m'en occupe »,
        ou confié par l'administrateur), le fait avancer et dit « Je suis sur
        place » ; l'administrateur du service traite lui-même les autres et
        décide seul des rejets et des doublons.
        """
        hasard = self.hasard
        plan.executant = self.agents[plan.categorie.pk]
        equipe = self.equipe(plan)
        if plan.rejet or not equipe:
            return
        premiere = plan.prise_en_charge or plan.faux_resolu or plan.resolution
        if premiere is None:
            # Encore en attente : un agent l'a peut-être déjà pris, ou on le
            # lui a proposé (lot 6 bis), ou il l'a refusé
            if plan.statut != STATUT_EN_ATTENTE:
                return
            tirage = hasard.random()
            moment = heure_ouvree(plan.depart + timedelta(hours=hasard.uniform(1, 30)))
            if moment >= self.fin - timedelta(minutes=30):
                return
            if tirage < textes.PART_EN_ATTENTE_PRIS:
                plan.pris_par, plan.pris_le = hasard.choice(equipe), moment
                plan.confie = hasard.random() < textes.PART_CONFIES_PAR_L_ADMINISTRATEUR
                self.planifier_proposition(plan)
            elif tirage < textes.PART_EN_ATTENTE_PRIS + textes.PART_EN_ATTENTE_PROPOSES:
                plan.propose_a, plan.propose_le = hasard.choice(equipe), moment
            elif tirage < textes.PART_EN_ATTENTE_PRIS + textes.PART_EN_ATTENTE_PROPOSES + textes.PART_EN_ATTENTE_REFUSES:
                plan.refuse_par, plan.propose_le = hasard.choice(equipe), moment
                plan.refuse_le = moment + (self.fin - moment) * hasard.uniform(0.05, 0.6)
                plan.motif_refus = hasard.choice(textes.MOTIFS_REFUS)
            self.planifier_notes(plan)
            return
        if hasard.random() < textes.PART_TRAITES_PAR_L_ADMINISTRATEUR:
            return
        plan.executant = plan.pris_par = hasard.choice(equipe)
        plan.pris_le = max(plan.depart + timedelta(minutes=5), premiere - timedelta(minutes=hasard.uniform(10, 240)))
        plan.confie = hasard.random() < textes.PART_CONFIES_PAR_L_ADMINISTRATEUR
        self.planifier_proposition(plan)
        if plan.prise_en_charge and hasard.random() < textes.PART_SUR_PLACE:
            # Sur place pendant que le dossier est en cours
            borne = plan.faux_resolu or plan.resolution or self.fin
            if borne - plan.prise_en_charge > timedelta(hours=2):
                plan.sur_place = plan.prise_en_charge + (borne - plan.prise_en_charge) * hasard.uniform(0.15, 0.85)
        self.planifier_notes(plan)

    def planifier_proposition(self, plan):
        """
        Lot 6 bis : un dossier confié a d'abord été proposé par
        l'administrateur, puis accepté par l'agent ; parfois un premier agent
        l'avait refusé.
        """
        if not plan.confie:
            return
        hasard = self.hasard
        debut = max(plan.depart + timedelta(minutes=2), plan.pris_le - timedelta(minutes=hasard.uniform(15, 300)))
        autres = [a for a in self.equipe(plan) if a.pk != plan.pris_par.pk]
        if autres and hasard.random() < textes.PART_REFUS_AVANT_ACCEPTATION:
            ecart = plan.pris_le - debut
            plan.refus_avant = hasard.choice(autres)
            plan.refus_avant_propose_le = debut
            plan.refus_avant_le = debut + ecart * 0.3
            plan.motif_refus_avant = hasard.choice(textes.MOTIFS_REFUS)
            debut = debut + ecart * 0.5
        plan.propose_le = debut

    def planifier_notes(self, plan):
        """Lot 6 bis : quelques notes internes de l'équipe sur les dossiers d'un agent."""
        hasard = self.hasard
        if hasard.random() >= textes.PART_AVEC_NOTES:
            return
        depart = plan.pris_le or plan.propose_le or plan.depart
        fin = plan.cloture or self.fin
        if fin - depart < timedelta(hours=1):
            return
        auteurs = [plan.pris_par] if plan.pris_par else self.equipe(plan)
        for texte in hasard.sample(textes.NOTES_INTERNES, hasard.choice((1, 1, 2))):
            auteur = hasard.choice(auteurs) if hasard.random() < 0.8 else self.agents[plan.categorie.pk]
            plan.notes.append((auteur, depart + (fin - depart) * hasard.uniform(0.05, 0.9), texte))

    def planifier_priorite(self, plan):
        """Le service ajuste la priorité, ou déclare l'urgence, avant la clôture."""
        hasard = self.hasard
        if plan.prise_en_charge:
            moment = heure_ouvree(plan.prise_en_charge + timedelta(minutes=5))
        else:
            moment = heure_ouvree(plan.depart + timedelta(hours=hasard.uniform(1, 12)))
        if moment >= (plan.cloture or self.fin):
            return
        avant = libelle_priorite(plan.priorite, plan.urgence)
        if plan.priorite == PRIORITE_ELEVEE and hasard.random() < 0.25:
            plan.urgence = True
        elif hasard.random() < 0.08:
            plan.priorite = hasard.choice(
                [p for p in (PRIORITE_FAIBLE, PRIORITE_MOYENNE, PRIORITE_ELEVEE) if p != plan.priorite]
            )
        else:
            return
        plan.changement_priorite = moment
        plan.journal_priorite = f"{avant} → {libelle_priorite(plan.priorite, plan.urgence)}"

    def planifier_retard(self, plan):
        """Alerte de retard, comme la commande quotidienne alerter_retards (7 h)."""
        alerte = timezone.make_aware(
            datetime.combine((plan.echeance + timedelta(days=1)).date(), time(7))
        )
        if alerte < (plan.cloture or self.fin):
            plan.alerte_retard = alerte

    def planifier_doublon(self, categorie, plans):
        """Un autre citoyen signale un problème déjà signalé ; le service le rattache."""
        hasard = self.hasard
        originaux = [
            p for p in plans
            if p.statut != STATUT_REJETE and p.original is None and not p.sous_categorie.sensible
        ]
        for _ in range(20):
            if not originaux:
                return None
            original = hasard.choice(originaux)
            fenetre = ((original.resolution or self.fin) - original.creation).total_seconds() / 3600
            if fenetre < 8:
                continue
            creation = original.creation + timedelta(hours=hasard.uniform(2, min(fenetre - 4, 24 * 6)))
            marquage = heure_ouvree(creation + timedelta(hours=hasard.uniform(1, 36)))
            if marquage >= self.fin or marquage >= (original.resolution or self.fin):
                continue
            auteur = None if hasard.random() < PART_ANONYMES else self.citoyen(
                creation, original.quartier, sauf=[original.auteur],
            )
            titre, description, adresse = self.rediger(original.sous_categorie, categorie, original.quartier)
            plan = Plan(
                categorie=categorie, sous_categorie=original.sous_categorie, auteur=auteur,
                quartier=original.quartier,
                latitude=self.coordonnee(original.latitude, 0.0002),
                longitude=self.coordonnee(original.longitude, 0.0002),
                titre=titre, description=description, adresse=adresse, creation=creation,
                priorite=original.sous_categorie.priorite_defaut, statut=STATUT_REJETE,
                echeance=creation + timedelta(days=original.sous_categorie.delai_jours),
                rejet=marquage, original=original,
            )
            # Conduite dangereuse (lot 4 bis) : le doublon décrit aussi le véhicule
            if plan.conduite:
                self.planifier_cause(plan)
            # L'auteur du doublon devient un soutien du signalement d'origine
            votants = {u.pk for u, *_ in original.votes}
            if auteur and auteur.pk != getattr(original.auteur, 'pk', None) and auteur.pk not in votants:
                original.votes.append((auteur, marquage, True))  # soutien « par doublon »
            return plan
        return None

    def planifier_interactions(self, plan):
        """Soutiens et commentaires des citoyens (jamais sur un signalement rejeté ou sensible)."""
        hasard = self.hasard
        if plan.statut == STATUT_REJETE or plan.sous_categorie.sensible:
            return
        fin = plan.resolution or self.fin

        nombre = hasard.choices([0, 1, 2, 3, 5, 8, 12], weights=[30, 20, 15, 12, 12, 7, 4])[0]
        if plan.urgence or plan.priorite == PRIORITE_ELEVEE:
            nombre += hasard.randint(1, 4)
        deja = [plan.auteur]
        for _ in range(nombre):
            moment = plan.creation + timedelta(hours=hasard.expovariate(1 / 48))
            votant = self.citoyen(moment, plan.quartier, sauf=deja) if moment < fin else None
            if votant:
                deja.append(votant)
                plan.votes.append((votant, moment))

        if hasard.random() < 0.15:
            for _ in range(hasard.randint(1, 2)):
                moment = plan.creation + timedelta(hours=hasard.uniform(1, 240))
                auteur = self.citoyen(moment, plan.quartier) if moment < fin else None
                if auteur:
                    plan.commentaires.append((auteur, moment, hasard.choice(textes.COMMENTAIRES_SOUTIEN)))
        if plan.resolution and hasard.random() < 0.35:
            moment = plan.resolution + timedelta(hours=hasard.uniform(2, 72))
            auteur = (plan.auteur or self.citoyen(moment, plan.quartier)) if moment < self.fin else None
            if auteur:
                plan.commentaires.append((auteur, moment, hasard.choice(textes.COMMENTAIRES_RESOLU)))
        if plan.auteur and plan.alerte_retard and not plan.resolution and hasard.random() < 0.4:
            moment = plan.echeance + timedelta(hours=hasard.uniform(24, 120))
            if moment < self.fin:
                plan.commentaires.append((plan.auteur, moment, hasard.choice(textes.COMMENTAIRES_RETARD)))

    def planifier_discussion(self, plan):
        """
        Lot 7 : une discussion à plusieurs voix (auteur, voisins, équipe du
        service), adaptée au moment : avant la prise en charge, pendant, ou
        après la résolution. Jamais sur un signalement rejeté ou sensible.
        """
        hasard = self.hasard
        if plan.statut == STATUT_REJETE or plan.sous_categorie.sensible or hasard.random() > PART_DISCUSSIONS:
            return
        fin_ouvert = plan.prise_en_charge or plan.resolution or self.fin
        moments = {'ouvert': (plan.creation, fin_ouvert)}
        if plan.prise_en_charge:
            moments['en_cours'] = (plan.prise_en_charge, plan.resolution or self.fin)
        if plan.resolution:
            moments['resolu'] = (plan.resolution, self.fin)
        possibles = [d for d in textes.DISCUSSIONS if d[0] in moments]
        quand, messages = hasard.choice(possibles)
        debut, fin = moments[quand]
        if fin - debut < timedelta(hours=6):
            return
        equipe = plan.executant or plan.pris_par or self.agents[plan.categorie.pk]
        fin = min(fin, self.fin)
        moment = debut + (fin - debut) * hasard.uniform(0.05, 0.3)
        # Toute la discussion tient dans la période : jamais une question sans sa réponse
        ecart_max = min((fin - moment) / (len(messages) + 1), timedelta(hours=18))
        roles = {'auteur': plan.auteur, 'equipe': equipe}
        for role, texte in messages:
            if role not in roles or roles[role] is None:
                deja = [u for u in roles.values() if u is not None]
                roles[role] = self.citoyen(moment, plan.quartier, sauf=deja)
            personne = roles[role]
            if personne is not None:
                plan.commentaires.append((personne, moment, texte.format(quartier=plan.quartier.nom)))
            moment += ecart_max * hasard.uniform(0.3, 1)

    def encadrer_les_non(self, plans):
        """
        Lot 7 : les règles du site pour « Non, c'est toujours là », dans
        l'ordre des dates : après 2 contestations écartées en 90 jours, un
        « non » n'est plus qu'un simple avis ; après 3, pause de 30 jours.
        """
        reponses = sorted(
            ((v, p) for p in plans for v in p.verifications if v['reponse'] == Verification.NON),
            key=lambda x: x[0]['date'],
        )
        refus = {}
        for v, plan in reponses:
            pk = v['utilisateur'].pk
            recents = [d for d in refus.get(pk, []) if v['date'] - timedelta(days=JOURS_FIABILITE) < d <= v['date']]
            en_attente = v['etat'] == Verification.EN_ATTENTE
            if len(recents) >= REFUS_AVANT_PAUSE and v['date'] < max(recents) + timedelta(days=JOURS_PAUSE):
                # En pause : ce « non » n'aurait pas pu être envoyé
                plan.verifications.remove(v)
                if en_attente:
                    self.sans_contestation(plan)
                continue
            if len(recents) >= REFUS_AVANT_AVIS and en_attente:
                v['simple_avis'] = True
                self.sans_contestation(plan)
            if v['etat'] == Verification.ECARTEE and v.get('decide_par'):
                refus.setdefault(pk, []).append(v['date_decision'])

    def sans_contestation(self, plan):
        """Plus de contestation en attente : la réparation se confirme au bout des 7 jours."""
        plan.conteste = False
        fin_tour = plan.resolution + timedelta(days=JOURS_VERIFICATION)
        if fin_tour > self.fin:
            return
        plan.confirmation = fin_tour
        for v in plan.verifications:
            if v['resolution_du'] != plan.resolution or v['etat'] != Verification.EN_ATTENTE:
                continue
            if v['reponse'] == Verification.OUI:
                v['etat'] = Verification.RETENUE
            else:
                # Comme interactions.verifications.confirmer() : l'avis reste sans suite
                v['etat'] = Verification.ECARTEE
                v['motif_decision'] = "Réparation confirmée : avis resté sans suite."

    # ------------------------------------------
    # « Est-ce vraiment réparé ? » (lot 3)
    # ------------------------------------------

    def invites_au(self, plan, resolution):
        """Comme interactions.verifications.invites() : l'auteur puis les 5 premiers soutiens."""
        invites = [plan.auteur] if plan.auteur else []
        for votant, moment, *doublon in sorted(plan.votes, key=lambda v: v[1]):
            if len(invites) - bool(plan.auteur) >= CONFIRMATIONS_RECOMPENSEES:
                break
            if not doublon and moment <= resolution and votant not in invites:
                invites.append(votant)
        return invites

    def reponse(self, plan, utilisateur, resolution, oui, moment, **autres):
        hasard = self.hasard
        if not oui:
            # Lot 7 : un « non » a son motif et une photo prise à moins de 200 m
            autres.setdefault('motif_non', hasard.choice(list(textes.VERIFICATIONS_NON_PAR_MOTIF)))
            autres.setdefault('distance_m', round(hasard.triangular(3, 180, 25)))
            commentaire = hasard.choice(textes.VERIFICATIONS_NON_PAR_MOTIF[autres['motif_non']])
        else:
            commentaire = hasard.choice(textes.VERIFICATIONS_OUI) if hasard.random() < 0.35 else ''
        plan.verifications.append({
            'utilisateur': utilisateur, 'resolution_du': resolution, 'date': moment,
            'reponse': Verification.OUI if oui else Verification.NON,
            # Un « non » a toujours sa photo ; un « oui » une fois sur deux
            'photo': not oui or hasard.random() < 0.55,
            'commentaire': commentaire,
            **autres,
        })

    def note_de_l_auteur(self, plan):
        """De 1 à 5 : meilleure pour les services qui tiennent leurs délais."""
        moyenne = 2 + 3 * self.profils[plan.categorie.pk]
        return max(1, min(5, round(self.hasard.gauss(moyenne, 0.9))))

    def planifier_verifications(self, plan):
        """
        Réponses des habitants invités (auteur et premiers soutiens) aux
        résolutions : surtout des « oui », quelques faux « résolus »
        démasqués (rouverts par le service, puis vraiment réparés) et, sur
        les résolutions récentes, des contestations que le service doit trancher.
        """
        hasard = self.hasard
        if plan.statut != STATUT_RESOLU or not plan.resolution:
            return
        if plan.conduite:
            # Rien à faire vérifier : le traitement est confirmé à la résolution
            plan.confirmation = plan.resolution
            return

        # Faux « résolu » : marqué résolu trop tôt, un habitant conteste, le service rouvre
        if plan.prise_en_charge and plan.resolution - plan.prise_en_charge > timedelta(days=8) and hasard.random() < 0.07:
            premiere = plan.prise_en_charge + (plan.resolution - plan.prise_en_charge) * hasard.uniform(0.25, 0.45)
            invites = self.invites_au(plan, premiere)
            contestation = premiere + timedelta(hours=hasard.uniform(5, 60))
            reouverture = contestation + timedelta(hours=hasard.uniform(3, 30))
            if invites and reouverture < plan.resolution - timedelta(days=1):
                plan.faux_resolu, plan.reouverture = premiere, reouverture
                plan.contestataire = hasard.choice(invites)
                plan.motif_reouverture = hasard.choice(textes.MOTIFS_FAUX_RESOLU)
                self.reponse(
                    plan, plan.contestataire, premiere, False, contestation, etat=Verification.RETENUE,
                    motif_non=hasard.choice(['rien_fait', 'a_moitie', 'mauvais_endroit']),
                    decide_par=self.agents[plan.categorie.pk], date_decision=reouverture,
                    motif_decision=plan.motif_reouverture,
                )
                for invite in invites:
                    moment = premiere + timedelta(hours=hasard.uniform(2, 48))
                    if invite is not plan.contestataire and moment < reouverture and hasard.random() < 0.4:
                        # La réparation n'était pas faite : ce « oui » est écarté
                        self.reponse(plan, invite, premiere, True, moment, etat=Verification.ECARTEE)

        # Dernière résolution
        invites = self.invites_au(plan, plan.resolution)
        fin_tour = plan.resolution + timedelta(days=JOURS_VERIFICATION)
        recente = plan.resolution > self.fin - timedelta(days=12)
        oui = []
        ecartee = False
        for invite in invites:
            if hasard.random() > (0.75 if invite is plan.auteur else 0.5):
                continue
            moment = plan.resolution + timedelta(hours=min(hasard.expovariate(1 / 30), 24 * JOURS_VERIFICATION - 1))
            if moment >= self.fin:
                continue
            note = self.note_de_l_auteur(plan) if invite is plan.auteur and hasard.random() < 0.8 else None
            raleur = invite.pk in self.contestataires
            decision = moment + timedelta(hours=hasard.uniform(4, 48))
            if (not recente and not ecartee and not plan.faux_resolu and decision < self.fin
                    and invite.username != COMPTE_VITRINE and hasard.random() < (0.35 if raleur else 0.02)):
                # Lot 7 : contestation écartée par l'administrateur du service, motif à l'appui
                ecartee = True
                note = hasard.choice([1, 2]) if note else None
                self.reponse(
                    plan, invite, plan.resolution, False, moment, etat=Verification.ECARTEE, note=note,
                    decide_par=self.agents[plan.categorie.pk], date_decision=decision,
                    motif_decision=hasard.choice(textes.MOTIFS_CONTESTATION_ECARTEE),
                )
            elif recente and not plan.conteste and not plan.faux_resolu and hasard.random() < (0.5 if raleur else 0.08):
                plan.conteste = True
                # Un auteur qui conteste note sévèrement, quand il note
                note = hasard.choice([1, 2]) if note else None
                self.reponse(plan, invite, plan.resolution, False, moment, etat=Verification.EN_ATTENTE, note=note)
            else:
                oui.append(moment)
                self.reponse(plan, invite, plan.resolution, True, moment, etat=Verification.EN_ATTENTE, note=note)

        # Confirmée au bout de 7 jours, ou dès que tous les invités ont dit « oui »
        if not plan.conteste:
            if invites and len(oui) == len(invites):
                plan.confirmation = max(oui)
            elif fin_tour <= self.fin:
                plan.confirmation = fin_tour
        if plan.confirmation:
            for v in plan.verifications:
                if v['resolution_du'] == plan.resolution and v['reponse'] == Verification.OUI:
                    v['etat'] = Verification.RETENUE

    # ------------------------------------------
    # Enregistrement
    # ------------------------------------------

    def enregistrer(self, plans):
        for plan in plans:
            evenements = [
                plan.creation, plan.transfert, plan.prise_en_charge, plan.resolution,
                plan.rejet, plan.changement_priorite, plan.pris_le, plan.sur_place,
                plan.propose_le, plan.refuse_le,
            ]
            plan.objet = Signalement(
                titre=plan.titre, description=plan.description,
                priorite=plan.priorite, est_urgence=plan.urgence,
                est_anonyme=plan.auteur is None, utilisateur=plan.auteur,
                sous_categorie=plan.sous_categorie, quartier=plan.quartier,
                latitude=plan.latitude, longitude=plan.longitude,
                adresse_manuelle=plan.adresse, statut=self.statuts[plan.statut],
                date_creation=plan.creation, date_resolution=plan.resolution,
                date_modification=max(e for e in evenements if e),
                date_echeance=plan.echeance, retard_signale=plan.alerte_retard is not None,
                date_confirmation=plan.confirmation, conteste=plan.conteste,
                pris_en_charge_par=plan.pris_par, pris_en_charge_le=plan.pris_le,
                sur_place_le=plan.sur_place,
                # Lot 6 bis : proposition ou refus encore en attente
                propose_a=plan.propose_a, propose_le=plan.propose_le if plan.propose_a else None,
                propose_par=self.agents[plan.categorie.pk] if plan.propose_a else None,
                refuse_par=plan.refuse_par, refuse_le=plan.refuse_le, motif_refus=plan.motif_refus,
            )
        # Créés dans l'ordre chronologique : les numéros suivent les dates
        Signalement.objects.bulk_create([p.objet for p in plans], batch_size=500)
        doublons = [p for p in plans if p.original]
        for plan in doublons:
            plan.objet.doublon_de = plan.original.objet
        Signalement.objects.bulk_update([p.objet for p in doublons], ['doublon_de'])

        historiques, photos, actions, votes, commentaires = [], [], [], [], []
        for plan in plans:
            self.suites(plan, historiques, photos, actions, votes, commentaires)
        HistoriqueStatut.objects.bulk_create(historiques, batch_size=1000)
        PhotoSignalement.objects.bulk_create(photos, batch_size=1000)
        ActionModeration.objects.bulk_create(actions, batch_size=1000)
        Vote.objects.bulk_create(votes, batch_size=1000)
        Commentaire.objects.bulk_create(commentaires, batch_size=1000)
        verifications = self.enregistrer_verifications(plans)
        CauseDegat.objects.bulk_create(self.causes, batch_size=500)
        VideoSignalement.objects.bulk_create(self.lignes_videos, batch_size=500)
        ReponseService.objects.bulk_create(self.lignes_reponses, batch_size=500)
        NoteInterne.objects.bulk_create(self.lignes_notes, batch_size=500)
        Notification.objects.bulk_create(self.notifications, batch_size=1000)
        return {
            'historiques': len(historiques), 'photos': len(photos), 'actions': len(actions),
            'votes': len(votes), 'commentaires': len(commentaires),
            'notifications': len(self.notifications), 'verifications': len(verifications),
            'contestations': sum(p.conteste for p in plans),
            # Lot 7 : contestations écartées par le service, simples avis
            'ecartees': sum(
                v['reponse'] == Verification.NON and v['etat'] == Verification.ECARTEE and bool(v.get('decide_par'))
                for p in plans for v in p.verifications
            ),
            'avis': sum(bool(v.get('simple_avis')) for p in plans for v in p.verifications),
            'faux_resolus': sum(bool(p.faux_resolu) for p in plans),
            'causes': len(self.causes),
            'identifies': sum(bool(p.identification) for p in plans),
            'repares': sum(bool(p.suivi and p.suivi['reparation_payee']) for p in plans),
            'conduites': sum(p.conduite for p in plans),
            'videos': len(self.lignes_videos),
            'videos_publiques': sum(v.publique for v in self.lignes_videos),
            'reponses': len(self.lignes_reponses),
        }

    def enregistrer_verifications(self, plans):
        """Réponses « Est-ce vraiment réparé ? », avec leurs photos et leurs notifications."""
        lignes = []
        for plan in plans:
            signalement = plan.objet
            titre = plan.titre[:80]
            for rang, v in enumerate(sorted(plan.verifications, key=lambda v: v['date'])):
                v = dict(v)
                photo = ''
                if v.pop('photo'):
                    photo = f"{DOSSIER_PHOTOS}/v{signalement.pk}-{rang}.jpg"
                    # Problème toujours là : la scène du problème ; réparé : la scène réparée
                    octets = self.illustrations.image(plan.sous_categorie, plan.categorie, v['reponse'] == Verification.OUI)
                    self.fichiers.append((photo, octets))
                lignes.append(Verification(signalement=signalement, photo=photo, **v))
                if v['reponse'] == Verification.NON and v.get('simple_avis'):
                    # Lot 7 : simple avis (deux contestations écartées en 90 jours)
                    self.notifier(
                        [self.agents[plan.categorie.pk], plan.executant], Notification.CONTESTATION,
                        f"Avis d'un habitant : « {titre} »",
                        f"{v['utilisateur'].username} répond que le problème est toujours là, photo à l'appui. "
                        "Plusieurs de ses contestations ont déjà été refusées : c'est un simple avis, la "
                        "vérification continue. Transformez-le en contestation si la photo vous convainc.",
                        signalement, v['date'], gestion=True,
                    )
                elif v['reponse'] == Verification.NON:
                    self.notifier(
                        [self.agents[plan.categorie.pk], plan.executant], Notification.CONTESTATION,
                        f"Résolution contestée : « {titre} »",
                        f"Un habitant ({v['utilisateur'].username}) répond que le problème est toujours là, "
                        "photo à l'appui. Confirmez la contestation (le signalement est rouvert) ou refusez-la.",
                        signalement, v['date'], gestion=True,
                    )
                if v['reponse'] == Verification.NON and v['etat'] == Verification.ECARTEE and v.get('decide_par'):
                    # Lot 7 : contestation écartée, l'habitant reçoit le motif
                    self.notifier(
                        [v['utilisateur']], Notification.VERIFICATION,
                        f"Contestation non retenue : « {titre} »",
                        f"Le service maintient que le problème est réglé. Motif : {v['motif_decision']}",
                        signalement, v['date_decision'],
                    )
        Verification.objects.bulk_create(lignes, batch_size=1000)
        return lignes

    def suites(self, plan, historiques, photos, actions, votes, commentaires):
        """Historique, photos, journal, notifications, votes et commentaires d'un signalement."""
        signalement = plan.objet
        # agent : l'administrateur du service (rejets, transferts, contestations...) ;
        # executant : celui qui fait avancer le dossier (lot 6)
        agent = self.agents[plan.categorie.pk]
        executant = plan.executant or agent
        titre = plan.titre[:80]
        statut = self.statuts

        def historique(ancien, nouveau, admin, note, moment):
            historiques.append(HistoriqueStatut(
                signalement=signalement, ancien_statut=ancien, nouveau_statut=statut[nouveau],
                admin=admin, commentaire_admin=note or None, date_changement=moment,
            ))

        def journal(admin, type_action, motif, moment):
            actions.append(ActionModeration(
                signalement=signalement, signalement_numero=signalement.pk,
                signalement_titre=signalement.titre[:200], admin=admin,
                categorie_id=plan.categorie.pk,
                type_action=type_action, motif=motif, date_action=moment,
            ))

        def suiveurs(moment):
            """Auteur et citoyens qui soutenaient déjà le signalement à ce moment."""
            return [plan.auteur] + [u for u, quand, *_ in plan.votes if quand < moment]

        # Envoi
        historique(None, STATUT_EN_ATTENTE, None, "Signalement créé", plan.creation)
        self.photo(photos, signalement, 'avant', self.illustrations.image(plan.sous_categorie, plan.categorie, False), None, plan.creation)
        arrivee = plan.initiale or plan.sous_categorie
        categorie_arrivee = plan.categorie_initiale if plan.transfert else plan.categorie
        echeance_arrivee = plan.creation + timedelta(days=arrivee.delai_jours)
        self.notifier(
            [self.agents[categorie_arrivee.pk], *self.equipe(plan, categorie_arrivee)], Notification.NOUVEAU,
            f"Nouveau signalement : « {titre} »",
            f"{arrivee.nom} — {plan.quartier.nom}. "
            f"À traiter avant le {timezone.localtime(echeance_arrivee):%d/%m/%Y}.",
            signalement, plan.creation, gestion=True,
        )

        if plan.transfert:
            ancien_service = plan.categorie_initiale.service or plan.categorie_initiale.nom
            journal(
                self.agents[categorie_arrivee.pk], 'transfert',
                f"{plan.categorie_initiale.nom} › {plan.initiale.nom} → "
                f"{plan.categorie.nom} › {plan.sous_categorie.nom}. {plan.motif_transfert}",
                plan.transfert,
            )
            self.notifier(
                [agent, *self.equipe(plan)], Notification.TRANSFERT,
                f"Signalement transféré à votre service : « {titre} »",
                f"Transféré par {ancien_service}. {plan.motif_transfert}",
                signalement, plan.transfert, gestion=True,
            )
            self.notifier(
                [plan.auteur], Notification.TRANSFERT,
                f"Votre signalement « {titre} » est confié à "
                f"{plan.categorie.service or plan.categorie.nom}",
                plan.motif_transfert, signalement, plan.transfert,
            )

        if plan.changement_priorite:
            journal(agent, 'priorite', plan.journal_priorite, plan.changement_priorite)

        def proposition(a, moment):
            journal(agent, 'prise_en_charge', f"Proposé à {nom_affiche(a)} par {nom_affiche(agent)}", moment)
            self.notifier(
                [a], Notification.ATTRIBUTION, f"Dossier proposé : « {titre} »",
                f"{nom_affiche(agent)} vous propose le signalement n° {signalement.pk} ({plan.quartier.nom}). "
                "Acceptez-le ou refusez-le depuis sa fiche.",
                signalement, moment, gestion=True,
            )

        def refus(a, moment, motif):
            journal(a, 'prise_en_charge', f"{nom_affiche(a)} a refusé le dossier" + (f" : {motif}" if motif else ""), moment)
            self.notifier(
                [agent], Notification.ATTRIBUTION, f"Dossier refusé : « {titre} »",
                f"{nom_affiche(a)} n'a pas accepté le signalement n° {signalement.pk}"
                + (f" : « {motif} »." if motif else ".") + " Proposez-le à un autre agent ou remettez-le dans la file.",
                signalement, moment, gestion=True,
            )

        if plan.refus_avant:
            proposition(plan.refus_avant, plan.refus_avant_propose_le)
            refus(plan.refus_avant, plan.refus_avant_le, plan.motif_refus_avant)
        if plan.pris_par:
            nom = nom_affiche(plan.pris_par)
            if plan.confie:
                proposition(plan.pris_par, plan.propose_le)
                journal(plan.pris_par, 'prise_en_charge', f"{nom} a accepté le dossier", plan.pris_le)
                self.notifier(
                    [agent], Notification.ATTRIBUTION, f"Dossier accepté : « {titre} »",
                    f"{nom} s'occupe maintenant du signalement n° {signalement.pk}.",
                    signalement, plan.pris_le, gestion=True,
                )
            else:
                journal(plan.pris_par, 'prise_en_charge', f"Pris en charge par {nom}", plan.pris_le)
        if plan.propose_a:
            proposition(plan.propose_a, plan.propose_le)
        if plan.refuse_par:
            proposition(plan.refuse_par, plan.propose_le)
            refus(plan.refuse_par, plan.refuse_le, plan.motif_refus)
        for auteur_note, moment, texte_note in plan.notes:
            self.lignes_notes.append(NoteInterne(signalement=signalement, auteur=auteur_note, texte=texte_note, date=moment))

        precedent = statut[STATUT_EN_ATTENTE]
        if plan.prise_en_charge:
            historique(precedent, STATUT_EN_COURS, executant, plan.note_prise_en_charge, plan.prise_en_charge)
            self.notifier(
                suiveurs(plan.prise_en_charge), Notification.STATUT,
                f"Le signalement « {titre} » est pris en charge par "
                f"{plan.categorie.service or 'Le service concerné'}",
                plan.note_prise_en_charge or '', signalement, plan.prise_en_charge,
            )
            precedent = statut[STATUT_EN_COURS]

        if plan.sur_place:
            nom = nom_affiche(executant)
            distance = self.hasard.randint(8, 160)
            journal(executant, 'sur_place', f"{nom} est sur place (position à {distance} m du signalement)", plan.sur_place)
            self.notifier(
                [agent], Notification.SUR_PLACE, f"{nom} est sur place : « {titre} »",
                f"N° {signalement.pk}, {plan.quartier.nom}. Position vérifiée à {distance} m du signalement.",
                signalement, plan.sur_place, gestion=True,
            )
            self.notifier(
                [plan.auteur], Notification.SUR_PLACE, f"Une équipe est sur place : « {titre} »",
                f"{plan.categorie.service or 'Le service concerné'} est sur place pour traiter votre signalement.",
                signalement, plan.sur_place,
            )

        def annoncer_resolution(moment, note):
            """Invités : « Est-ce vraiment réparé ? » ; autres suiveurs : « est résolu »."""
            if plan.conduite:
                # Conduite dangereuse : rien à faire vérifier par les habitants
                self.notifier(
                    suiveurs(moment), Notification.STATUT,
                    f"Le signalement « {titre} » a été traité par {plan.categorie.service or 'le service concerné'}",
                    note, signalement, moment,
                )
                return
            invites = self.invites_au(plan, moment)
            self.notifier(
                [u for u in suiveurs(moment) if u not in invites], Notification.STATUT,
                f"Le signalement « {titre} » est résolu", note, signalement, moment,
            )
            fin = timezone.localtime(moment + timedelta(days=JOURS_VERIFICATION))
            self.notifier(
                invites, Notification.VERIFICATION,
                f"« {titre} » est résolu : est-ce vraiment réparé ?",
                f"Le service a joint une photo de fin de travaux. Répondez d'ici le {fin:%d/%m} : "
                "« oui » avec une photo rapporte 3 points ; « non », photo à l'appui, renvoie le "
                "problème au service.",
                signalement, moment,
            )

        if plan.faux_resolu:
            # Marqué résolu trop tôt : un habitant conteste, le service rouvre
            self.photo(
                photos, signalement, 'apres', self.illustrations.image(plan.sous_categorie, plan.categorie, True), executant,
                plan.faux_resolu - timedelta(minutes=2), suffixe='-1',
            )
            historique(precedent, STATUT_RESOLU, executant, plan.note_resolution, plan.faux_resolu)
            annoncer_resolution(plan.faux_resolu, plan.note_resolution)
            historique(statut[STATUT_RESOLU], STATUT_EN_COURS, agent, plan.motif_reouverture, plan.reouverture)
            journal(agent, 'contestation', f"Contestation confirmée : {plan.motif_reouverture}", plan.reouverture)
            self.notifier(
                [plan.contestataire], Notification.VERIFICATION,
                f"Contestation retenue : « {titre} » est rouvert",
                f"Merci : le service confirme que le problème n'était pas réglé. {plan.motif_reouverture}",
                signalement, plan.reouverture,
            )
            precedent = statut[STATUT_EN_COURS]

        if plan.resolution:
            if not plan.conduite:
                self.photo(
                    photos, signalement, 'apres', self.illustrations.image(plan.sous_categorie, plan.categorie, True), executant,
                    plan.resolution - timedelta(minutes=2),
                )
            historique(precedent, STATUT_RESOLU, executant, plan.note_resolution, plan.resolution)
            annoncer_resolution(plan.resolution, plan.note_resolution)

        self.suites_degat(plan, agent, journal, suiveurs)

        if plan.rejet:
            if plan.original:
                original = plan.original.objet
                motif = f"Doublon du signalement n° {original.pk} « {original.titre[:80]} »"
                journal(agent, 'doublon', motif, plan.rejet)
                historique(precedent, STATUT_REJETE, agent, motif, plan.rejet)
                self.notifier(
                    [plan.auteur], Notification.DOUBLON,
                    f"Votre signalement « {titre} » était déjà signalé",
                    MESSAGE_DOUBLON, original, plan.rejet,
                )
            else:
                journal(agent, 'rejet', plan.motif_rejet, plan.rejet)
                historique(precedent, STATUT_REJETE, agent, plan.motif_rejet, plan.rejet)
                self.notifier(
                    [plan.auteur], Notification.REJET,
                    f"Votre signalement « {titre} » n'a pas été retenu",
                    f"Motif : {plan.motif_rejet}", signalement, plan.rejet,
                )

        if plan.alerte_retard:
            jours = (plan.alerte_retard - plan.echeance).days
            self.notifier(
                [agent, plan.pris_par] if plan.pris_par else [agent, *self.equipe(plan)],
                Notification.RETARD, f"En retard : « {titre} »",
                f"Délai cible dépassé depuis {jours} jour{'s' if jours > 1 else ''} "
                f"({plan.sous_categorie.nom}, {plan.quartier.nom}).",
                signalement, plan.alerte_retard, gestion=True,
            )

        for votant, moment, *doublon in plan.votes:
            votes.append(Vote(
                utilisateur=votant, signalement=signalement, date_vote=moment, par_doublon=bool(doublon),
            ))
        for auteur, moment, texte in plan.commentaires:
            commentaires.append(Commentaire(
                utilisateur=auteur, signalement=signalement, contenu=texte, date_commentaire=moment,
            ))
            if plan.auteur and auteur.pk != plan.auteur.pk:
                self.notifier(
                    [plan.auteur], Notification.COMMENTAIRE,
                    f"Nouveau commentaire sur « {titre} »", texte[:200], signalement, moment,
                )

    def suites_degat(self, plan, agent, journal, suiveurs):
        """Lot 4 bis : cause, suivi « casseur-payeur », vidéo et réponses du service."""
        signalement = plan.objet
        titre = plan.titre[:80]
        service = plan.categorie.service or plan.categorie.nom
        if plan.cause:
            suivi = plan.suivi or {}
            cause = CauseDegat(signalement=signalement, **plan.cause)
            if plan.identification:
                cause.responsable_identifie = True
                cause.date_identification = plan.identification
                cause.identifie_par = cause.suivi_par = agent
                for champ, valeur in suivi.items():
                    setattr(cause, champ, valeur)
                etapes = ["responsable identifié"]
                if suivi['vehicule_immobilise']:
                    etapes.append("véhicule immobilisé")
                if suivi['proces_verbal']:
                    etapes.append(f"procès-verbal {suivi['proces_verbal']}")
                if suivi['montant_prejudice'] is not None:
                    etapes.append(f"préjudice {gnf(suivi['montant_prejudice'])}")
                journal(agent, 'suivi', ', '.join(etapes), plan.identification)
                if suivi['reparation_payee']:
                    journal(agent, 'suivi', ', '.join(etapes + ["réparation payée par le responsable"]), suivi['date_suivi'])
                self.notifier(
                    [plan.auteur], Notification.REMERCIEMENT,
                    "Merci : votre signalement a permis d'identifier le responsable",
                    f"{service} vous remercie : grâce à « {titre} », le responsable du dégât a été identifié. "
                    "Vous gagnez 10 points.",
                    signalement, plan.identification,
                )
            self.causes.append(cause)

        if plan.video:
            chemin = f'{DOSSIER_VIDEOS}/v{signalement.pk}.mp4'
            self.lignes_videos.append(VideoSignalement(
                signalement=signalement, fichier=chemin, type_mime='video/mp4',
                taille=len(self.video_demo), duree=float(DUREE_VIDEO_DEMO), date_upload=plan.creation,
                publique=plan.video_publique is not None,
                validee_par=agent if plan.video_publique else None, date_validation=plan.video_publique,
            ))
            self.videos.append(chemin)
            if plan.video_publique:
                journal(agent, 'video', "Vidéo validée : visible de tous", plan.video_publique)

        for moment, texte in plan.reponses:
            self.lignes_reponses.append(ReponseService(signalement=signalement, auteur=agent, texte=texte, date=moment))
            journal(agent, 'reponse', texte[:300], moment)
            self.notifier(
                suiveurs(moment), Notification.REPONSE, f"{service} a répondu : « {titre} »",
                texte[:300], signalement, moment,
            )

    def photo(self, photos, signalement, moment, octets, auteur, date, suffixe=''):
        chemin = f'{DOSSIER_PHOTOS}/s{signalement.pk}-{moment}{suffixe}.jpg'
        photos.append(PhotoSignalement(
            signalement=signalement, fichier=chemin, moment=moment,
            ajoutee_par=auteur, date_upload=date,
        ))
        self.fichiers.append((chemin, octets))

    def notifier(self, destinataires, type_notification, titre, message, signalement, moment, gestion=False):
        """Comme notifications.services.notifier(), sans email, à la date de l'action."""
        vus = set()
        for destinataire in destinataires:
            if destinataire is None or destinataire.pk in vus:
                continue
            vus.add(destinataire.pk)
            recente = moment > self.fin - timedelta(days=3)
            self.notifications.append(Notification(
                destinataire=destinataire, signalement=signalement, type=type_notification,
                titre=titre[:200], message=message,
                lien=lien_signalement(signalement, gestion=gestion),
                lue=self.hasard.random() < (0.3 if recente else 0.9),
                date_creation=moment,
            ))

    def ecrire_photos(self):
        dossier = Path(settings.MEDIA_ROOT) / DOSSIER_PHOTOS
        shutil.rmtree(dossier, ignore_errors=True)
        dossier.mkdir(parents=True, exist_ok=True)
        for chemin, octets in self.fichiers:
            (Path(settings.MEDIA_ROOT) / chemin).write_bytes(octets)
        # Vidéos : dans le dossier privé, servies seulement par la vue qui vérifie les droits
        videos = Path(settings.PRIVATE_MEDIA_ROOT) / DOSSIER_VIDEOS
        shutil.rmtree(videos, ignore_errors=True)
        if self.videos:
            videos.mkdir(parents=True, exist_ok=True)
            for chemin in self.videos:
                (Path(settings.PRIVATE_MEDIA_ROOT) / chemin).write_bytes(self.video_demo)


class Command(BaseCommand):
    help = (
        "Crée des comptes et des signalements de démonstration (août à décembre "
        "2026) dans la base de développement. Réservé à DEBUG=True."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--par-service', type=int, default=50,
            help="Nombre minimum de signalements par service (50 par défaut).",
        )
        parser.add_argument(
            '--graine', type=int, default=2026,
            help="Graine du hasard : la même graine donne les mêmes données.",
        )
        parser.add_argument(
            '--reinitialiser', action='store_true',
            help="Retire d'abord les données de démonstration existantes.",
        )
        parser.add_argument(
            '--supprimer', action='store_true',
            help="Retire les données de démonstration, sans en recréer.",
        )

    def handle(self, *args, par_service, graine, reinitialiser, supprimer, **options):
        if not settings.DEBUG:
            raise CommandError(
                "Réservé au poste de développement (DEBUG=True) : les comptes de "
                "démonstration ont des mots de passe publics, jamais en production."
            )
        if par_service < 1:
            raise CommandError("--par-service doit valoir au moins 1.")

        if supprimer:
            with transaction.atomic():
                nb_signalements, nb_comptes = supprimer_demo()
            shutil.rmtree(Path(settings.MEDIA_ROOT) / DOSSIER_PHOTOS, ignore_errors=True)
            shutil.rmtree(Path(settings.PRIVATE_MEDIA_ROOT) / DOSSIER_VIDEOS, ignore_errors=True)
            self.stdout.write(self.style.SUCCESS(
                f"{nb_signalements} signalement(s) et {nb_comptes} compte(s) de démonstration retirés."
            ))
            return
        if comptes_demo().exists() and not reinitialiser:
            raise CommandError(
                "Les données de démonstration existent déjà. Relancez avec "
                "--reinitialiser pour les recréer, ou --supprimer pour les retirer."
            )

        with transaction.atomic(), dates_libres(*MODELES_GENERES):
            if reinitialiser:
                supprimer_demo()
            generateur = Generateur(graine, par_service)
            generateur.creer_comptes()
            plans = generateur.planifier_tout()
            totaux = generateur.enregistrer(plans)
            totaux['missions'] = simuler_missions(generateur)
            totaux['bareme'] = simuler_bareme(generateur)
            totaux['points'] = attribuer_points()
            dater_disponibilites()
            totaux['paiements'] = simuler_paiements(generateur)
            totaux['citoyens'] = simuler_citoyens(generateur)
            totaux['administration'] = simuler_administration(generateur)
        generateur.ecrire_photos()
        self.bilan(generateur, plans, totaux)

    def bilan(self, generateur, plans, totaux):
        for categorie in generateur.categories:
            du_service = [p for p in plans if p.categorie.pk == categorie.pk]
            compte = {code: sum(p.statut == code for p in du_service) for code in generateur.statuts}
            retards = sum(
                p.statut not in (STATUT_RESOLU, STATUT_REJETE) and p.echeance < generateur.fin
                for p in du_service
            )
            self.stdout.write(
                f"{categorie.service or categorie.nom} ({generateur.noms_agents[categorie.pk]}) : "
                f"{len(du_service)} signalements — {compte[STATUT_RESOLU]} résolus, "
                f"{compte[STATUT_EN_COURS]} en cours, {compte[STATUT_EN_ATTENTE]} en attente, "
                f"{compte[STATUT_REJETE]} rejetés, {retards} en retard"
            )
        self.stdout.write(
            f"{totaux['historiques']} changements de statut, {totaux['photos']} photos, "
            f"{totaux['votes']} soutiens, {totaux['commentaires']} commentaires, "
            f"{totaux['notifications']} notifications, {totaux['actions']} lignes de journal, "
            f"{totaux['points']} gains de points."
        )
        self.stdout.write(
            f"Est-ce vraiment réparé ? {totaux['verifications']} réponses d'habitants, "
            f"{totaux['faux_resolus']} faux « résolus » démasqués, "
            f"{totaux['contestations']} contestations à trancher, {totaux['ecartees']} contestations écartées, "
            f"{totaux['avis']} simples avis."
        )
        self.stdout.write(
            f"Dégâts causés par un tiers : {totaux['causes']} causes déclarées, {totaux['identifies']} responsables "
            f"identifiés, {totaux['repares']} réparés aux frais du responsable, {totaux['conduites']} conduites "
            f"dangereuses, {totaux['videos']} vidéos ({totaux['videos_publiques']} publiques"
            f"{'' if generateur.video_demo else ', ffmpeg absent : aucune vidéo'}), {totaux['reponses']} réponses du service."
        )
        m = totaux['missions']
        self.stdout.write(
            f"Missions : {m['missions']} missions ({m['ouvertes']} ouvertes), {m['participations']} places prises, "
            f"{m['contributions']} signalements de mission ({m['validees']} validés, {m['refusees']} refusés, "
            f"{m['a_valider']} à valider)."
        )
        p = totaux['paiements']
        self.stdout.write(
            f"Rémunération simulée : {p['telephones']} téléphones vérifiés, {p['demandes']} demandes de paiement "
            f"({p['payees']} payées, {p['refusees']} refusées, {p['a_traiter']} à traiter), "
            f"{gnf(p['verse'])} versés (simulé), seuil de demande : {Reglages.charger().seuil_points} points."
        )
        c = totaux['citoyens']
        self.stdout.write(
            f"Citoyens (lot 7) : {c['alertes']} alertes de quartier, {c['suivis']} signalements suivis, "
            f"{c['notifications']} notifications d'alerte et de suivi, {c['masques']} profils masqués."
        )
        a = totaux['administration']
        self.stdout.write(
            f"Administration (lot 8) : {a['annonces']} annonces de travaux ({a['en_cours']} en cours, "
            f"{a['a_venir']} à venir, {a['annulees']} annulée(s)), {a['prevenus']} habitants prévenus, "
            f"{a['journal']} lignes au journal d'administration, barème modifié le {totaux['bareme']:%d/%m}, "
            f"{a['resumes']} résumés de la veille."
        )
        self.stdout.write(self.style.SUCCESS(
            f"{len(plans)} signalements du {generateur.debut:%d/%m/%Y} au {generateur.fin:%d/%m/%Y}. "
            f"Comptes : {len(generateur.agents)} administrateurs de service et "
            f"{sum(len(e) for e in generateur.equipes.values())} agents (mot de passe {MOT_DE_PASSE_AGENTS}), "
            f"{len(CITOYENS)} citoyens ibraa à ibraaz (mot de passe {MOT_DE_PASSE_CITOYENS})."
        ))
        # Lot 11 : ce qu'il y a dans chaque région
        for region in [CAPITALE, *generateur.interieur]:
            de_la_region = [p for p in plans if region_de(p.quartier) == region]
            resolus = sum(p.statut == STATUT_RESOLU for p in de_la_region)
            agents = sum(region_de(a.quartier) == region for e in generateur.equipes.values() for a in e)
            noms = [u.username for u in generateur.habitants[region]]
            exemple = 'ibraa à ibraaz' if region == CAPITALE else f'{CITOYENS_REGIONS[region][0]} à {CITOYENS_REGIONS[region][-1]}'
            self.stdout.write(
                f"Région de {region} : {len(noms)} citoyens ({exemple}), {agents} agents, "
                f"{len(de_la_region)} signalements dont {resolus} résolus."
            )
