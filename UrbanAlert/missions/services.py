# ==========================================
# SERVICES : MISSIONS ET SIGNALEURS CERTIFIÉS (lot 5)
#
# Missions
# - Publiées par un agent pour son service, ou par l'administrateur
#   général pour n'importe quel service.
# - Ouvertes à tous les citoyens fiables (fiabilité d'au moins 80 %, ou
#   pas encore mesurée), ou réservées aux signaleurs certifiés : le service
#   choisit pour chaque mission.
# - Un signalement est rattaché à une mission à l'envoi (bouton « Signaler
#   pour cette mission », proposition dans la zone ou code court) si son
#   auteur y a une place, si la mission est ouverte, si le type est accepté
#   et si le repère est dans la zone.
# - L'agent valide ou refuse chaque signalement de mission ; la validation
#   donne le bonus, disponible tout de suite. Au-delà de l'objectif, plus
#   de validation (le budget de la mission est borné).
#
# Signaleurs certifiés
# - Demande possible au niveau Gardien du quartier avec une fiabilité
#   d'au moins 95 %, charte acceptée ; décision de l'administrateur général.
# - Si la fiabilité repasse sous 95 %, la certification est suspendue (ses
#   avantages aussi) jusqu'à ce qu'elle remonte.
# ==========================================

import secrets
from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone

from localisation.zones import dans_guinee
from moderation.services import ActionInterdite, ActionRefusee, journaliser
from notifications.models import Notification
from notifications.services import administrateurs, notifier
from points.services import ajuster as ajuster_points
from points.services import fiabilite, gagne_des_points, niveau_de
from signalements.models import STATUT_REJETE, CategorieProbleme, SousCategorie

from .models import (
    BONUS_MAX,
    BONUS_MIN,
    DESCRIPTION_MAX,
    MOTIVATION_MAX,
    OBJECTIF_MAX,
    PLACES_MAX,
    RAYON_MAX_M,
    RAYON_MIN_M,
    Certification,
    ContributionMission,
    Mission,
    Participation,
)

ALPHABET_CODE = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'  # ni 0/O, ni 1/I/L : se dicte sans erreur
LONGUEUR_CODE = 5
TITRE_MIN = 5
TITRE_MAX = 120
DESCRIPTION_MIN = 20
DUREE_MAX_JOURS = 180
FIABILITE_MISSIONS = 80        # missions ouvertes à tous les citoyens fiables
FIABILITE_CERTIFICATION = 95
RANG_CERTIFICATION = 4         # Gardien du quartier
DELAI_NOUVELLE_DEMANDE_JOURS = 30
MOTIF_MIN = 5
VERSION_CHARTE = 1
CHARTE = [
    "Je signale seulement ce que j'ai vu moi-même, sur place.",
    "Mes photos et mes vidéos sont prises sur le lieu du problème, sans montrer le visage des passants.",
    "Je ne publie jamais de plaque, de nom ni d'accusation : ces informations ne vont qu'au service.",
    "Je ne me mets pas en danger pour signaler : circulation, inondation, câble tombé.",
    "Je reste respectueux envers les agents et les habitants, dans mes signalements comme dans mes commentaires.",
    "J'accepte que le service vérifie mes signalements de mission, et que ma certification soit retirée en cas d'abus.",
]

ETAT_OUVERTE = 'ouverte'
ETAT_COMPLETE = 'complete'      # objectif atteint
ETAT_TERMINEE = 'terminee'      # date limite passée
ETAT_CLOTUREE = 'cloturee'      # clôturée par le service
LIBELLES_ETAT = {
    ETAT_OUVERTE: 'Ouverte',
    ETAT_COMPLETE: 'Objectif atteint',
    ETAT_TERMINEE: 'Date limite passée',
    ETAT_CLOTUREE: 'Clôturée',
}


# ==========================================
# OUTILS
# ==========================================

def nom_du_service(categorie):
    return categorie.service or categorie.nom


def nouveau_code():
    for _ in range(20):
        code = ''.join(secrets.choice(ALPHABET_CODE) for _ in range(LONGUEUR_CODE))
        if not Mission.objects.filter(code=code).exists():
            return code
    raise ActionRefusee("Impossible de créer un code de mission. Réessayez.")


def normaliser_code(code):
    """« k7m-pa » → « K7MPA » : on tolère minuscules, espaces et tirets."""
    return ''.join(c for c in str(code or '').upper() if c.isalnum())[:LONGUEUR_CODE + 3]


def trouver_par_code(code):
    code = normaliser_code(code)
    if not code:
        return None
    return Mission.objects.select_related('categorie').filter(code=code).first()


def distance_m(lat1, lng1, lat2, lng2):
    from signalements.services import distance_m as calcul
    return calcul(float(lat1), float(lng1), float(lat2), float(lng2))


def dans_la_zone(mission, latitude, longitude):
    if latitude is None or longitude is None:
        return False
    return distance_m(mission.latitude, mission.longitude, latitude, longitude) <= mission.rayon_m


def accepte(mission, sous_categorie):
    """Le type de problème entre-t-il dans la mission ?"""
    if sous_categorie is None or sous_categorie.categorie_id != mission.categorie_id:
        return False
    acceptes = [sc.pk for sc in mission.sous_categories.all()]
    return not acceptes or sous_categorie.pk in acceptes


def compteurs(mission):
    """Signalements de la mission par état, et participants."""
    lignes = dict(
        mission.contributions.values('etat').order_by().annotate(n=Count('id')).values_list('etat', 'n')
    )
    return {
        'participants': mission.participations.count(),
        'a_valider': lignes.get(ContributionMission.A_VALIDER, 0),
        'validees': lignes.get(ContributionMission.VALIDEE, 0),
        'refusees': lignes.get(ContributionMission.REFUSEE, 0),
    }


def etat_mission(mission, validees=None, maintenant=None):
    maintenant = maintenant or timezone.now()
    if mission.date_cloture:
        return ETAT_CLOTUREE
    if validees is None:
        validees = mission.contributions.filter(etat=ContributionMission.VALIDEE).count()
    if validees >= mission.objectif:
        return ETAT_COMPLETE
    if maintenant > mission.date_limite:
        return ETAT_TERMINEE
    return ETAT_OUVERTE


def missions_ouvertes(maintenant=None):
    """Missions qui acceptent encore des signalements (objectif vérifié à part)."""
    maintenant = maintenant or timezone.now()
    return Mission.objects.filter(date_cloture__isnull=True, date_limite__gte=maintenant)


def peut_gerer_mission(utilisateur, mission):
    """
    L'administrateur du service de la mission, ou l'administrateur général
    (lot 6, question Q18 : les missions ne sont pas confiées aux agents).
    """
    return utilisateur.is_authenticated and (
        utilisateur.est_administrateur
        or (utilisateur.est_admin_service and utilisateur.service_id == mission.categorie_id)
    )


def verifier_droits_mission(utilisateur, mission):
    if not peut_gerer_mission(utilisateur, mission):
        raise ActionInterdite(
            f"Cette mission est menée par « {nom_du_service(mission.categorie)} » : "
            "vous pouvez la consulter, mais pas la gérer."
        )


# ==========================================
# SIGNALEURS CERTIFIÉS
# ==========================================

def fiabilite_actuelle(utilisateur):
    return fiabilite(utilisateur.nb_resolus, utilisateur.nb_juges)


def certification_de(utilisateur):
    if not utilisateur.is_authenticated:
        return None
    try:
        return utilisateur.certification
    except Certification.DoesNotExist:
        return None


def est_certifie(utilisateur):
    """Certifié par l'administrateur ET fiabilité toujours d'au moins 95 %."""
    if utilisateur is None or not utilisateur.is_authenticated or not gagne_des_points(utilisateur):
        return False
    c = certification_de(utilisateur)
    return (
        c is not None and c.etat == Certification.CERTIFIE
        and (fiabilite_actuelle(utilisateur) or 0) >= FIABILITE_CERTIFICATION
    )


def statut_certification(utilisateur):
    """'aucune', 'demandee', 'certifie', 'suspendue', 'refusee' ou 'retiree'."""
    c = certification_de(utilisateur)
    if c is None:
        return 'aucune'
    if c.etat == Certification.CERTIFIE and not est_certifie(utilisateur):
        return 'suspendue'
    return c.etat


def conditions_certification(utilisateur):
    """Ce qu'il faut pour demander la certification, et où en est le citoyen."""
    n = niveau_de(utilisateur)
    taux = fiabilite_actuelle(utilisateur)
    c = certification_de(utilisateur)
    attente = None
    if c is not None and c.etat in (Certification.REFUSEE, Certification.RETIREE) and c.date_decision:
        reprise = c.date_decision + timedelta(days=DELAI_NOUVELLE_DEMANDE_JOURS)
        if reprise > timezone.now():
            attente = reprise
    liste = [
        {
            'code': 'citoyen', 'rempli': gagne_des_points(utilisateur),
            'libelle': "Compte de citoyen (les comptes des services ne sont pas certifiés)",
        },
        {
            'code': 'niveau', 'rempli': n['rang'] >= RANG_CERTIFICATION,
            'libelle': f"Niveau Gardien du quartier (80 problèmes résolus) : vous êtes « {n['nom']} »",
        },
        {
            'code': 'fiabilite', 'rempli': (taux or 0) >= FIABILITE_CERTIFICATION,
            'libelle': (
                f"Fiabilité d'au moins {FIABILITE_CERTIFICATION} % : "
                + (f"la vôtre est de {taux} %" if taux is not None else "pas encore mesurée")
            ),
        },
    ]
    if attente:
        liste.append({
            'code': 'delai', 'rempli': False,
            'libelle': f"Nouvelle demande possible à partir du {timezone.localtime(attente):%d/%m/%Y}",
        })
    return liste


def demander_certification(utilisateur, charte, motivation=''):
    if not gagne_des_points(utilisateur):
        raise ActionInterdite("La certification est réservée aux citoyens.")
    if not charte:
        raise ActionRefusee("Lisez et acceptez la charte du signaleur certifié pour envoyer votre demande.")
    motivation = (motivation or '').strip()
    if len(motivation) > MOTIVATION_MAX:
        raise ActionRefusee(f"Votre message : {MOTIVATION_MAX} caractères au plus.")
    with transaction.atomic():
        c = Certification.objects.select_for_update().filter(utilisateur=utilisateur).first()
        if c is not None and c.etat == Certification.DEMANDEE:
            raise ActionRefusee("Votre demande est déjà envoyée : l'administration va l'examiner.")
        if c is not None and c.etat == Certification.CERTIFIE:
            raise ActionRefusee("Vous êtes déjà signaleur certifié.")
        manquantes = [x['libelle'] for x in conditions_certification(utilisateur) if not x['rempli']]
        if manquantes:
            raise ActionRefusee("Il vous manque encore : " + ' ; '.join(manquantes) + '.')
        maintenant = timezone.now()
        c = c or Certification(utilisateur=utilisateur)
        c.etat = Certification.DEMANDEE
        c.version_charte = VERSION_CHARTE
        c.charte_acceptee_le = maintenant
        c.motivation = motivation
        c.date_demande = maintenant
        c.decidee_par = None
        c.date_decision = None
        c.motif = ''
        c.save()
        notifier(
            administrateurs(), Notification.CERTIFICATION,
            f"Demande de certification : {utilisateur.username}",
            message=(
                f"{utilisateur.username} ({niveau_de(utilisateur)['nom']}, fiabilité "
                f"{fiabilite_actuelle(utilisateur)} %) demande à devenir signaleur certifié."
            ),
            lien='/gestion/certifications', email=False,
        )
    return c


def numero_suivant(annee):
    prefixe = f"UA-CERT-{annee}-"
    derniers = Certification.objects.filter(numero__startswith=prefixe).values_list('numero', flat=True)
    rang = max((int(n.rsplit('-', 1)[1]) for n in derniers), default=0) + 1
    return f"{prefixe}{rang:04d}"


DECISIONS_CERTIFICATION = ('certifier', 'refuser', 'retirer')


def decider_certification(certification_id, decision, motif, admin):
    """L'administrateur général certifie, refuse (motif) ou retire (motif)."""
    if not admin.est_administrateur:
        raise ActionInterdite("Seul l'administrateur général décide des certifications.")
    if decision not in DECISIONS_CERTIFICATION:
        raise ActionRefusee("Décision attendue : certifier, refuser ou retirer.")
    motif = (motif or '').strip()
    if decision != 'certifier' and len(motif) < MOTIF_MIN:
        raise ActionRefusee("Expliquez votre décision au citoyen (5 caractères au moins).")
    if len(motif) > 500:
        raise ActionRefusee("Motif : 500 caractères au plus.")
    with transaction.atomic():
        c = get_object_or_404(Certification.objects.select_for_update().select_related('utilisateur'), pk=certification_id)
        citoyen = c.utilisateur
        maintenant = timezone.now()
        if decision in ('certifier', 'refuser') and c.etat != Certification.DEMANDEE:
            raise ActionRefusee("Cette demande a déjà été traitée.")
        if decision == 'retirer' and c.etat != Certification.CERTIFIE:
            raise ActionRefusee("Ce citoyen n'est pas certifié.")
        if decision == 'certifier':
            if not citoyen.is_active or not gagne_des_points(citoyen):
                raise ActionRefusee("Ce compte ne peut plus être certifié.")
            if (fiabilite_actuelle(citoyen) or 0) < FIABILITE_CERTIFICATION:
                raise ActionRefusee(
                    f"Sa fiabilité est passée sous {FIABILITE_CERTIFICATION} % depuis sa demande : refusez-la avec ce motif."
                )
            c.etat = Certification.CERTIFIE
            c.certifie_le = maintenant
            if not c.numero:
                c.numero = numero_suivant(timezone.localtime(maintenant).year)
            titre = "Vous êtes signaleur certifié"
            message = (
                "Bravo et merci : l'administration a validé votre demande. Vous avez accès aux missions "
                "réservées, vos problèmes résolus rapportent × 1,5 et votre attestation d'engagement "
                "citoyen est prête (page « Signaleur certifié »)."
            )
        elif decision == 'refuser':
            c.etat = Certification.REFUSEE
            titre = "Demande de certification refusée"
            message = f"Motif : {motif} Vous pourrez refaire une demande dans {DELAI_NOUVELLE_DEMANDE_JOURS} jours."
        else:
            c.etat = Certification.RETIREE
            c.certifie_le = None
            titre = "Certification retirée"
            message = f"Motif : {motif} Vous pourrez refaire une demande dans {DELAI_NOUVELLE_DEMANDE_JOURS} jours."
        c.decidee_par = admin
        c.date_decision = maintenant
        c.motif = '' if decision == 'certifier' else motif
        c.save()
        notifier([citoyen], Notification.CERTIFICATION, titre, message=message, lien='/certification', email=False)
    return c


# ==========================================
# MISSIONS : CRÉATION ET CLÔTURE
# ==========================================

def lire_entier(valeur, champ, minimum, maximum):
    try:
        nombre = int(str(valeur).strip())
    except (TypeError, ValueError):
        raise ActionRefusee(f"« {champ} » : un nombre entier est attendu.")
    if not minimum <= nombre <= maximum:
        raise ActionRefusee(f"« {champ} » : entre {minimum} et {maximum}.")
    return nombre


def lire_decimal(valeur, champ):
    try:
        return Decimal(str(valeur)).quantize(Decimal('0.000001'))
    except Exception:
        raise ActionRefusee(f"« {champ} » : position invalide.")


def creer_mission(valeurs, auteur):
    """
    valeurs : titre, description, categorie (administrateur seulement),
    sous_categories (liste d'identifiants), latitude, longitude, rayon_m,
    bonus, places, objectif, date_limite (date AAAA-MM-JJ), reservee_certifies.
    """
    if not auteur.est_responsable:
        raise ActionInterdite("Seuls les administrateurs des services et l'administration publient des missions.")
    if auteur.est_administrateur:
        try:
            categorie = CategorieProbleme.objects.get(pk=int(valeurs.get('categorie') or 0))
        except (CategorieProbleme.DoesNotExist, TypeError, ValueError):
            raise ActionRefusee("Choisissez le service qui mène la mission.")
    else:
        categorie = auteur.service

    titre = ' '.join(str(valeurs.get('titre') or '').split())
    if not TITRE_MIN <= len(titre) <= TITRE_MAX:
        raise ActionRefusee(f"Titre : entre {TITRE_MIN} et {TITRE_MAX} caractères.")
    description = str(valeurs.get('description') or '').strip()
    if not DESCRIPTION_MIN <= len(description) <= DESCRIPTION_MAX:
        raise ActionRefusee(
            f"Expliquez ce que vous attendez des habitants ({DESCRIPTION_MIN} à {DESCRIPTION_MAX} caractères)."
        )

    ids = valeurs.get('sous_categories') or []
    if not isinstance(ids, (list, tuple)):
        raise ActionRefusee("Types de problèmes : une liste est attendue.")
    try:
        ids = {int(i) for i in ids}
    except (TypeError, ValueError):
        raise ActionRefusee("Types de problèmes invalides.")
    sous_categories = list(SousCategorie.objects.filter(pk__in=ids, categorie=categorie))
    if len(sous_categories) != len(ids):
        raise ActionRefusee("Choisissez des types de problèmes de ce service.")

    latitude = lire_decimal(valeurs.get('latitude'), 'latitude')
    longitude = lire_decimal(valeurs.get('longitude'), 'longitude')
    if not dans_guinee(latitude, longitude):
        raise ActionRefusee("Placez le centre de la zone en Guinée.")
    rayon = lire_entier(valeurs.get('rayon_m'), 'rayon', RAYON_MIN_M, RAYON_MAX_M)
    bonus = lire_entier(valeurs.get('bonus'), 'bonus', BONUS_MIN, BONUS_MAX)
    places = lire_entier(valeurs.get('places'), 'places', 1, PLACES_MAX)
    objectif = lire_entier(valeurs.get('objectif'), 'objectif', 1, OBJECTIF_MAX)

    try:
        jour = datetime.strptime(str(valeurs.get('date_limite') or ''), '%Y-%m-%d').date()
    except ValueError:
        raise ActionRefusee("Indiquez la date limite de la mission.")
    aujourdhui = timezone.localdate()
    if jour <= aujourdhui:
        raise ActionRefusee("La date limite doit être après aujourd'hui.")
    if jour > aujourdhui + timedelta(days=DUREE_MAX_JOURS):
        raise ActionRefusee(f"Une mission dure {DUREE_MAX_JOURS} jours au plus.")
    # Jusqu'à la fin de la journée (heure de Conakry)
    date_limite = timezone.make_aware(datetime.combine(jour, time(23, 59, 59)))

    with transaction.atomic():
        mission = Mission.objects.create(
            code=nouveau_code(), titre=titre, description=description, categorie=categorie,
            latitude=latitude, longitude=longitude, rayon_m=rayon, bonus=bonus, places=places,
            objectif=objectif, date_limite=date_limite,
            reservee_certifies=bool(valeurs.get('reservee_certifies')), creee_par=auteur,
        )
        mission.sous_categories.set(sous_categories)
    return mission


def cloturer(mission_id, bilan, admin):
    bilan = (bilan or '').strip()
    if len(bilan) > DESCRIPTION_MAX:
        raise ActionRefusee(f"Bilan : {DESCRIPTION_MAX} caractères au plus.")
    with transaction.atomic():
        mission = get_object_or_404(Mission.objects.select_for_update().select_related('categorie'), pk=mission_id)
        verifier_droits_mission(admin, mission)
        if mission.date_cloture:
            raise ActionRefusee("Cette mission est déjà clôturée.")
        mission.date_cloture = timezone.now()
        mission.cloturee_par = admin
        mission.bilan = bilan
        mission.save(update_fields=['date_cloture', 'cloturee_par', 'bilan'])
        n = mission.contributions.filter(etat=ContributionMission.VALIDEE).count()
        participants = [p.utilisateur for p in mission.participations.select_related('utilisateur')]
        notifier(
            participants, Notification.MISSION, f"Mission terminée : « {mission.titre[:80]} »",
            message=(
                f"{nom_du_service(mission.categorie)} a clôturé la mission : {n} signalement"
                f"{'s' if n > 1 else ''} validé{'s' if n > 1 else ''}. Merci pour votre participation."
                + (f" Bilan : {bilan}" if bilan else '')
            ),
            lien=f'/missions/{mission.code}', email=False,
        )
    return mission


# ==========================================
# MISSIONS : PARTICIPATION
# ==========================================

def participation_de(mission, utilisateur):
    if not utilisateur.is_authenticated:
        return None
    return Participation.objects.filter(mission=mission, utilisateur=utilisateur).first()


def conditions_participation(mission, utilisateur, etat=None, nb_participants=None):
    """Conditions pour prendre une place, avec ce qui manque."""
    etat = etat or etat_mission(mission)
    if nb_participants is None:
        nb_participants = mission.participations.count()
    taux = fiabilite_actuelle(utilisateur) if utilisateur.is_authenticated else None
    liste = [
        {'code': 'connecte', 'rempli': utilisateur.is_authenticated, 'libelle': "Être connecté à son compte"},
        {
            'code': 'citoyen', 'rempli': utilisateur.is_authenticated and gagne_des_points(utilisateur),
            'libelle': "Compte de citoyen",
        },
        {'code': 'ouverte', 'rempli': etat == ETAT_OUVERTE, 'libelle': "Mission encore ouverte"},
        {'code': 'places', 'rempli': nb_participants < mission.places, 'libelle': "Une place libre"},
    ]
    if mission.reservee_certifies:
        liste.append({
            'code': 'certifie', 'rempli': utilisateur.is_authenticated and est_certifie(utilisateur),
            'libelle': "Être signaleur certifié (mission réservée)",
        })
    else:
        liste.append({
            'code': 'fiabilite', 'rempli': taux is None or taux >= FIABILITE_MISSIONS,
            'libelle': f"Fiabilité d'au moins {FIABILITE_MISSIONS} %"
                       + (f" (la vôtre : {taux} %)" if taux is not None else " (pas encore mesurée : accepté)"),
        })
    return liste


def participer(mission_id, utilisateur):
    with transaction.atomic():
        mission = Mission.objects.select_for_update().select_related('categorie').get(pk=mission_id)
        if Participation.objects.filter(mission=mission, utilisateur=utilisateur).exists():
            raise ActionRefusee("Vous participez déjà à cette mission.")
        manquantes = [c['libelle'] for c in conditions_participation(mission, utilisateur) if not c['rempli']]
        if manquantes:
            raise ActionRefusee("Impossible de rejoindre cette mission : " + ' ; '.join(manquantes).lower() + '.')
        try:
            with transaction.atomic():
                return Participation.objects.create(mission=mission, utilisateur=utilisateur)
        except IntegrityError:
            raise ActionRefusee("Vous participez déjà à cette mission.")


def quitter(mission_id, utilisateur):
    with transaction.atomic():
        mission = Mission.objects.select_for_update().get(pk=mission_id)
        p = Participation.objects.filter(mission=mission, utilisateur=utilisateur).first()
        if p is None:
            raise ActionRefusee("Vous ne participez pas à cette mission.")
        if mission.contributions.filter(signalement__utilisateur=utilisateur).exists():
            raise ActionRefusee("Vous avez déjà envoyé des signalements pour cette mission : votre place est gardée.")
        p.delete()


def missions_du_citoyen(utilisateur):
    """Missions ouvertes où le citoyen a une place (pour le formulaire « Signaler »)."""
    if not utilisateur.is_authenticated:
        return []
    missions = (
        missions_ouvertes().filter(participations__utilisateur=utilisateur)
        .select_related('categorie').prefetch_related('sous_categories')
        .annotate(nb_validees=Count('contributions', filter=Q(contributions__etat=ContributionMission.VALIDEE)))
    )
    return [m for m in missions if m.nb_validees < m.objectif]


def verifier_rattachement(mission, utilisateur, sous_categorie, latitude, longitude):
    """Message d'erreur si ce signalement ne peut pas entrer dans la mission, sinon None."""
    if mission is None:
        return "Aucune mission ne porte ce code. Vérifiez-le."
    if utilisateur is None or not utilisateur.is_authenticated:
        return "Connectez-vous pour envoyer un signalement de mission."
    if not Participation.objects.filter(mission=mission, utilisateur=utilisateur).exists():
        return f"Rejoignez d'abord la mission « {mission.titre} » (page Missions)."
    etat = etat_mission(mission)
    if etat != ETAT_OUVERTE:
        return f"La mission « {mission.titre} » n'accepte plus de signalements ({LIBELLES_ETAT[etat].lower()})."
    if not accepte(mission, sous_categorie):
        return f"La mission « {mission.titre} » n'accepte pas ce type de problème."
    if latitude is None or longitude is None:
        return "Placez le repère sur la carte : un signalement de mission doit être dans la zone."
    if not dans_la_zone(mission, latitude, longitude):
        return f"Ce repère est en dehors de la zone de la mission « {mission.titre} »."
    return None


# ==========================================
# MISSIONS : VALIDATION DES SIGNALEMENTS
# ==========================================

def decider_contribution(contribution_id, decision, motif, admin):
    """L'agent valide (bonus, disponible tout de suite) ou refuse (motif) un signalement de mission."""
    if decision not in ('valider', 'refuser'):
        raise ActionRefusee("Décision attendue : valider ou refuser.")
    motif = (motif or '').strip()
    if decision == 'refuser' and len(motif) < MOTIF_MIN:
        raise ActionRefusee("Expliquez au citoyen pourquoi ce signalement ne compte pas (5 caractères au moins).")
    if len(motif) > 500:
        raise ActionRefusee("Motif : 500 caractères au plus.")
    with transaction.atomic():
        contribution = get_object_or_404(
            ContributionMission.objects.select_for_update(of=('self',))
            .select_related('mission__categorie', 'signalement__statut', 'signalement__utilisateur'),
            pk=contribution_id,
        )
        mission = Mission.objects.select_for_update().select_related('categorie').get(pk=contribution.mission_id)
        verifier_droits_mission(admin, mission)
        signalement = contribution.signalement
        if contribution.etat != ContributionMission.A_VALIDER:
            raise ActionRefusee("Ce signalement a déjà été examiné pour la mission.")
        if decision == 'valider':
            if signalement.date_suppression is not None or signalement.statut.code == STATUT_REJETE:
                raise ActionRefusee("Ce signalement a été rejeté ou retiré : refusez-le pour la mission.")
            validees = mission.contributions.filter(etat=ContributionMission.VALIDEE).count()
            if validees >= mission.objectif:
                raise ActionRefusee(
                    f"L'objectif de la mission ({mission.objectif} signalements) est atteint : "
                    "plus de bonus possible. Refusez ce signalement ou clôturez la mission."
                )
            contribution.etat = ContributionMission.VALIDEE
            contribution.motif_refus = ''
            journal = f"Validé pour la mission « {mission.titre} » ({mission.code}) : +{contribution.bonus} points"
        else:
            contribution.etat = ContributionMission.REFUSEE
            contribution.motif_refus = motif
            journal = f"Refusé pour la mission « {mission.titre} » ({mission.code}) : {motif}"
        contribution.decidee_par = admin
        contribution.date_decision = timezone.now()
        contribution.save(update_fields=['etat', 'motif_refus', 'decidee_par', 'date_decision'])
        journaliser(signalement, admin, 'mission', journal)

        if decision == 'valider':
            # Le bonus (et sa notification « +N points ») passe par les règles des points
            ajuster_points(signalement)
        else:
            notifier(
                [signalement.utilisateur], Notification.MISSION,
                f"Signalement non retenu pour la mission « {mission.titre[:80]} »",
                message=f"Motif : {motif} Votre signalement reste traité par le service comme les autres.",
                signalement=signalement, email=False,
            )
    return contribution


def bonus_valide(signalement):
    """Bonus de mission mérité par ce signalement (0 s'il n'est pas validé)."""
    c = ContributionMission.objects.filter(signalement=signalement, etat=ContributionMission.VALIDEE).first()
    return c.bonus if c else 0


def points_verses(mission):
    """Points de bonus versés par une mission (lignes de l'historique)."""
    from points.models import MouvementPoints

    return MouvementPoints.objects.filter(
        nature=MouvementPoints.MISSION, signalement__contribution_mission__mission=mission,
    ).aggregate(total=Sum('points'))['total'] or 0
