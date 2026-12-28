# ==========================================
# API : MISSIONS ET SIGNALEURS CERTIFIÉS (lot 5)
# Public : liste et fiche des missions. Citoyen : prendre une place,
# ses missions (formulaire « Signaler »), demande de certification et
# attestation PDF. Services : publier, suivre, valider les signalements
# de mission, clôturer. Administrateur général : décider des certifications.
# ==========================================

from django.db.models import Count, Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from missions.attestation import generer_attestation
from missions.models import (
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
from moderation.services import journaliser_admin
from missions.services import (
    CHARTE,
    DUREE_MAX_JOURS,
    ETAT_OUVERTE,
    FIABILITE_CERTIFICATION,
    FIABILITE_MISSIONS,
    LIBELLES_ETAT,
    VERSION_CHARTE,
    certification_de,
    cloturer,
    conditions_certification,
    conditions_participation,
    creer_mission,
    decider_certification,
    decider_contribution,
    demander_certification,
    est_certifie,
    etat_mission,
    fiabilite_actuelle,
    missions_du_citoyen,
    participer,
    peut_gerer_mission,
    points_verses,
    quitter,
    statut_certification,
    trouver_par_code,
)
from points.services import gagne_des_points
from remuneration.models import Reglages
from signalements.models import Signalement

from . import serialiseurs as ser
from .outils import RequeteInvalide, api, booleen, donnees, erreur
from .serialiseurs import date_iso

MISSIONS_TERMINEES_MAX = 30


def missions_annotees(qs=None):
    qs = Mission.objects.all() if qs is None else qs
    return qs.select_related('categorie').prefetch_related('sous_categories').annotate(
        nb_validees=Count('contributions', filter=Q(contributions__etat=ContributionMission.VALIDEE), distinct=True),
        nb_a_valider=Count('contributions', filter=Q(contributions__etat=ContributionMission.A_VALIDER), distinct=True),
        nb_participants=Count('participations', distinct=True),
    )


def resume_mission(m, mes_places=()):
    """Une mission dans une liste (comptes annotés par missions_annotees)."""
    validees = m.nb_validees
    etat = etat_mission(m, validees)
    return {
        'id': m.pk,
        'code': m.code,
        'titre': m.titre,
        'extrait': m.description[:220],
        'service': ser.categorie(m.categorie),
        'zone': {'lat': float(m.latitude), 'lng': float(m.longitude), 'rayon_m': m.rayon_m},
        'sous_categories': [{'id': sc.pk, 'nom': sc.nom} for sc in m.sous_categories.all()],
        'bonus': m.bonus,
        'places': m.places,
        'participants': m.nb_participants,
        'places_restantes': max(0, m.places - m.nb_participants),
        'objectif': m.objectif,
        'validees': validees,
        'progression': min(100, round(validees * 100 / m.objectif)),
        'date_creation': date_iso(m.date_creation),
        'date_limite': date_iso(m.date_limite),
        'date_cloture': date_iso(m.date_cloture),
        'reservee_certifies': m.reservee_certifies,
        'etat': etat,
        'etat_libelle': LIBELLES_ETAT[etat],
        'ma_participation': m.pk in mes_places,
    }


def mes_places(utilisateur):
    if not utilisateur.is_authenticated:
        return set()
    return set(Participation.objects.filter(utilisateur=utilisateur).values_list('mission_id', flat=True))


def regles_missions():
    return {
        'fiabilite_missions': FIABILITE_MISSIONS,
        'fiabilite_certification': FIABILITE_CERTIFICATION,
        'bonus_min': BONUS_MIN, 'bonus_max': BONUS_MAX,
        'rayon_min_m': RAYON_MIN_M, 'rayon_max_m': RAYON_MAX_M,
        'places_max': PLACES_MAX, 'objectif_max': OBJECTIF_MAX,
        'duree_max_jours': DUREE_MAX_JOURS, 'description_max': DESCRIPTION_MAX,
        'valeur_point': Reglages.charger().valeur_point,
    }


# ------------------------------------------
# Public et citoyens
# ------------------------------------------

@api('GET')
def missions(request):
    """?etat=ouvertes (défaut) ou terminees."""
    voulu = request.GET.get('etat', 'ouvertes')
    places = mes_places(request.user)
    toutes = [resume_mission(m, places) for m in missions_annotees().order_by('date_limite', 'id')]
    if voulu == 'terminees':
        liste = [m for m in toutes if m['etat'] != ETAT_OUVERTE]
        liste.sort(key=lambda m: m['date_cloture'] or m['date_limite'], reverse=True)
        liste = liste[:MISSIONS_TERMINEES_MAX]
    else:
        voulu = 'ouvertes'
        liste = [m for m in toutes if m['etat'] == ETAT_OUVERTE]
    return JsonResponse({
        'etat': voulu,
        'missions': liste,
        'compteurs': {
            'ouvertes': sum(m['etat'] == ETAT_OUVERTE for m in toutes),
            'terminees': sum(m['etat'] != ETAT_OUVERTE for m in toutes),
        },
        'regles': regles_missions(),
        'certification': statut_certification(request.user)
        if request.user.is_authenticated and gagne_des_points(request.user) else None,
    })


def point_mission(s):
    return {
        'id': s.pk, 'titre': s.titre, 'statut': s.statut.code, 'urgence': s.urgence_active,
        'categorie_id': s.sous_categorie.categorie_id, 'couleur': s.sous_categorie.categorie.couleur,
        'commune': s.quartier.commune.nom, 'quartier': s.quartier.nom, 'nb_votes': 0,
        'date_creation': date_iso(s.date_creation), 'lat': float(s.latitude), 'lng': float(s.longitude),
    }


def reponse_mission(request, mission, **extra):
    m = missions_annotees(Mission.objects.filter(pk=mission.pk)).get()
    places = mes_places(request.user)
    resume = resume_mission(m, places)
    utilisateur = request.user
    conditions = conditions_participation(m, utilisateur, resume['etat'], m.nb_participants)
    # Signalements validés, publics et non sensibles : sur la carte de la mission
    publics = (
        Signalement.objects.publics()
        .filter(contribution_mission__mission=m, contribution_mission__etat=ContributionMission.VALIDEE)
        .exclude(latitude=None)
        .select_related('statut', 'sous_categorie__categorie', 'quartier__commune__region')
    )
    mes_envois = []
    if m.pk in places:
        mes_envois = [
            {
                'id': c.signalement_id,
                'titre': c.signalement.titre,
                'etat': c.etat,
                'etat_libelle': c.get_etat_display(),
                'bonus': c.bonus,
                'motif_refus': c.motif_refus,
                'date': date_iso(c.date_rattachement),
            }
            for c in m.contributions.filter(signalement__utilisateur=utilisateur)
            .select_related('signalement').order_by('-date_rattachement')
        ]
    return JsonResponse({
        'mission': resume | {
            'description': m.description,
            'bilan': m.bilan,
            'createur': m.categorie.service or m.categorie.nom,
        },
        'conditions': conditions,
        'peut_participer': m.pk not in places and all(c['rempli'] for c in conditions),
        'peut_quitter': m.pk in places and not mes_envois,
        'mes_envois': mes_envois,
        'signalements': [point_mission(s) for s in publics],
        'regles': regles_missions(),
        **extra,
    })


@api('GET')
def mission(request, code):
    m = trouver_par_code(code)
    if m is None:
        return erreur("Aucune mission ne porte ce code.", 404, 'introuvable')
    return reponse_mission(request, m)


@api('POST', acces='connecte')
def participation(request, code):
    m = trouver_par_code(code)
    if m is None:
        return erreur("Aucune mission ne porte ce code.", 404, 'introuvable')
    if booleen(donnees(request).get('participer', True), 'participer'):
        participer(m.pk, request.user)
        message = f"Vous participez à la mission « {m.titre} ». Signalez dans la zone pour gagner le bonus."
    else:
        quitter(m.pk, request.user)
        message = "Vous avez libéré votre place."
    return reponse_mission(request, m, message=message)


@api('GET', acces='connecte')
def mes_missions(request):
    """Missions ouvertes où le citoyen a une place : proposées dans le formulaire « Signaler »."""
    return JsonResponse({
        'missions': [
            {
                'id': m.pk, 'code': m.code, 'titre': m.titre, 'bonus': m.bonus,
                'categorie_id': m.categorie_id,
                'service': m.categorie.service or m.categorie.nom,
                'sous_categories': [sc.pk for sc in m.sous_categories.all()],
                'zone': {'lat': float(m.latitude), 'lng': float(m.longitude), 'rayon_m': m.rayon_m},
                'date_limite': date_iso(m.date_limite),
            }
            for m in missions_du_citoyen(request.user)
        ],
    })


# ------------------------------------------
# Certification (citoyen)
# ------------------------------------------

def reponse_certification(utilisateur, **extra):
    c = certification_de(utilisateur)
    statut = statut_certification(utilisateur)
    conditions = conditions_certification(utilisateur)
    return JsonResponse({
        'statut': statut,
        'conditions': conditions,
        'peut_demander': statut not in ('demandee', 'certifie', 'suspendue') and all(x['rempli'] for x in conditions),
        'charte': CHARTE,
        'version_charte': VERSION_CHARTE,
        'motivation_max': MOTIVATION_MAX,
        'fiabilite': fiabilite_actuelle(utilisateur),
        'fiabilite_minimum': FIABILITE_CERTIFICATION,
        'demande': {
            'date': date_iso(c.date_demande),
            'motivation': c.motivation,
            'motif': c.motif,
            'date_decision': date_iso(c.date_decision),
            'numero': c.numero,
            'certifie_le': date_iso(c.certifie_le),
        } if c else None,
        'attestation': est_certifie(utilisateur),
        **extra,
    })


@api('GET', 'POST', acces='connecte')
def certification(request):
    if request.method == 'POST':
        corps = donnees(request)
        demander_certification(
            request.user, booleen(corps.get('charte'), 'charte'), corps.get('motivation', ''),
        )
        return reponse_certification(
            request.user, message="Demande envoyée : l'administration va l'examiner. Vous serez prévenu.",
        )
    return reponse_certification(request.user)


@api('GET', acces='connecte')
def attestation(request):
    if not est_certifie(request.user):
        return erreur("L'attestation est réservée aux signaleurs certifiés.", 403, 'interdit')
    contenu = generer_attestation(request.user, request.user.certification)
    reponse = HttpResponse(contenu, content_type='application/pdf')
    reponse['Content-Disposition'] = 'attachment; filename="attestation_urbanalert.pdf"'
    return reponse


# ------------------------------------------
# Gestion : missions des services
# ------------------------------------------

@api('GET', 'POST', acces='gestionnaire')
def gestion_missions(request):
    if request.method == 'POST':
        m = creer_mission(donnees(request), request.user)
        journaliser_admin(
            request.user, 'mission_gestion', f"Mission « {m.titre} » ({m.code})",
            f"Mission publiée : {m.bonus} points par signalement validé", m.categorie_id,
        )
        return JsonResponse({
            'id': m.pk, 'code': m.code,
            'message': f"Mission publiée. Code à communiquer aux habitants : {m.code}.",
        }, status=201)
    utilisateur = request.user
    qs = Mission.objects.all()
    if not utilisateur.est_administrateur:
        qs = qs.filter(categorie_id=utilisateur.service_id)
    places = set()
    liste = []
    for m in missions_annotees(qs).order_by('-date_creation', '-id'):
        resume = resume_mission(m, places)
        resume['a_valider'] = m.nb_a_valider
        liste.append(resume)
    return JsonResponse({
        'missions': liste,
        'regles': regles_missions(),
        'peut_choisir_service': utilisateur.est_administrateur,
        'service': ser.service_de(utilisateur),
    })


def contribution_gestion(c, utilisateur, identite):
    s = c.signalement
    return {
        'id': c.pk,
        'etat': c.etat,
        'etat_libelle': c.get_etat_display(),
        'bonus': c.bonus,
        'date': date_iso(c.date_rattachement),
        'date_decision': date_iso(c.date_decision),
        'decidee_par': c.decidee_par.username if c.decidee_par_id else None,
        'motif_refus': c.motif_refus,
        'signalement': {
            'id': s.pk,
            'titre': s.titre,
            'statut': ser.statut(s.statut),
            'sous_categorie': s.sous_categorie.nom,
            'quartier': s.quartier.nom,
            'commune': s.quartier.commune.nom,
            'position': {'lat': float(s.latitude), 'lng': float(s.longitude)} if s.latitude is not None else None,
            'photo': ser.premiere_photo(s),
            'retire': s.date_suppression is not None,
            # Anonymat : l'auteur d'un signalement anonyme n'est montré qu'à l'administrateur général
            'auteur': ser.auteur(s, identite),
        },
    }


def reponse_gestion_mission(request, pk, **extra):
    utilisateur = request.user
    m = get_object_or_404(missions_annotees(), pk=pk)
    identite = utilisateur.est_administrateur
    resume = resume_mission(m)
    contributions = (
        m.contributions.select_related(
            'decidee_par', 'signalement__statut', 'signalement__sous_categorie__categorie',
            'signalement__quartier__commune__region', 'signalement__utilisateur',
        ).prefetch_related('signalement__photos')
    )
    # Signalements non anonymes par participant (un envoi anonyme ne dit pas qui l'a fait)
    par_auteur = {}
    for c in contributions:
        s = c.signalement
        if s.utilisateur_id and (not s.est_anonyme or identite):
            compte = par_auteur.setdefault(s.utilisateur_id, {'envoyes': 0, 'validees': 0})
            compte['envoyes'] += 1
            compte['validees'] += c.etat == ContributionMission.VALIDEE
    participants = []
    for p in m.participations.select_related('utilisateur', 'utilisateur__role'):
        u = p.utilisateur
        participants.append({
            **ser.utilisateur_public(u),
            'inscrit_le': date_iso(p.date_inscription),
            'fiabilite': ser.fiabilite_de(u)['pourcentage'],
            **par_auteur.get(u.pk, {'envoyes': 0, 'validees': 0}),
        })
    verses = points_verses(m)
    valeur = Reglages.charger().valeur_point
    return JsonResponse({
        'mission': resume | {
            'description': m.description,
            'bilan': m.bilan,
            'createur': m.creee_par.username if m.creee_par_id else None,
            'cloturee_par': m.cloturee_par.username if m.cloturee_par_id else None,
            'a_valider': m.nb_a_valider,
            'refusees': m.contributions.filter(etat=ContributionMission.REFUSEE).count(),
        },
        'peut_gerer': peut_gerer_mission(utilisateur, m),
        'participants': participants,
        'contributions': [contribution_gestion(c, utilisateur, identite) for c in contributions],
        'paiement': {
            'points_verses': verses,
            'budget_points': m.bonus * m.objectif,
            'valeur_point': valeur,
            'gnf_verses': verses * valeur,
            'gnf_budget': m.bonus * m.objectif * valeur,
        },
        **extra,
    })


@api('GET', acces='gestionnaire')
def gestion_mission(request, pk):
    return reponse_gestion_mission(request, pk)


@api('POST', acces='gestionnaire')
def gestion_mission_cloture(request, pk):
    mission = cloturer(pk, donnees(request).get('bilan', ''), request.user)
    journaliser_admin(
        request.user, 'mission_gestion', f"Mission « {mission.titre} » ({mission.code})",
        f"Mission clôturée : {mission.bilan}" if getattr(mission, 'bilan', '') else "Mission clôturée",
        mission.categorie_id,
    )
    n = mission.participations.count()
    message = "Mission clôturée" + (
        " : les participants sont prévenus." if n > 1 else " : le participant est prévenu." if n else "."
    )
    return reponse_gestion_mission(request, pk, message=message)


@api('POST', acces='gestionnaire')
def gestion_contribution(request, pk):
    corps = donnees(request)
    decision = corps.get('decision')
    c = decider_contribution(pk, decision, corps.get('motif', ''), request.user)
    message = (
        f"Signalement validé pour la mission : +{c.bonus} points pour son auteur."
        if decision == 'valider' else "Signalement refusé pour la mission : son auteur est prévenu."
    )
    return JsonResponse({'id': c.pk, 'etat': c.etat, 'message': message})


# ------------------------------------------
# Gestion : certifications (administrateur général)
# ------------------------------------------

ETATS_CERTIFICATION = {
    'demandee': [Certification.DEMANDEE],
    'certifie': [Certification.CERTIFIE],
    'autres': [Certification.REFUSEE, Certification.RETIREE],
}


def certification_gestion(c):
    u = c.utilisateur
    return {
        'id': c.pk,
        'etat': c.etat,
        'etat_libelle': c.get_etat_display(),
        'statut': statut_certification(u),
        'numero': c.numero,
        'motivation': c.motivation,
        'motif': c.motif,
        'date_demande': date_iso(c.date_demande),
        'date_decision': date_iso(c.date_decision),
        'certifie_le': date_iso(c.certifie_le),
        'decidee_par': c.decidee_par.username if c.decidee_par_id else None,
        'citoyen': {
            'id': u.pk,
            'username': u.username,
            'initiales': ser.initiales(u.username),
            'photo': ser.url_fichier(u.photo_profil),
            'niveau': ser.niveau_de(u),
            'fiabilite': ser.fiabilite_de(u),
            'points': u.points,
            'email_verifie': u.email_verifie,
            'telephone_verifie': u.telephone_verifie,
            'est_actif': u.is_active,
            'date_creation': date_iso(u.date_creation),
            'rejetes': u.nb_juges - u.nb_resolus,
        },
    }


def reponse_certifications(request, **extra):
    etat = request.GET.get('etat', 'demandee')
    if etat not in ETATS_CERTIFICATION:
        etat = 'demandee'
    elements = (
        Certification.objects.filter(etat__in=ETATS_CERTIFICATION[etat])
        .select_related('utilisateur', 'utilisateur__role', 'decidee_par')
    )
    elements = elements.order_by('date_demande') if etat == 'demandee' else elements.order_by('-date_decision')
    return JsonResponse({
        'etat': etat,
        'compteurs': {code: Certification.objects.filter(etat__in=etats).count() for code, etats in ETATS_CERTIFICATION.items()},
        'certifications': [certification_gestion(c) for c in elements[:100]],
        'fiabilite_minimum': FIABILITE_CERTIFICATION,
        **extra,
    })


@api('GET', acces='administrateur')
def gestion_certifications(request):
    return reponse_certifications(request)


@api('POST', acces='administrateur')
def gestion_certification(request, pk):
    corps = donnees(request)
    decision = corps.get('decision')
    if decision not in ('certifier', 'refuser', 'retirer'):
        raise RequeteInvalide("Décision attendue : certifier, refuser ou retirer.")
    c = decider_certification(pk, decision, corps.get('motif', ''), request.user)
    libelles = {'certifier': "Signaleur certifié", 'refuser': "Demande refusée", 'retirer': "Certification retirée"}
    motif = (corps.get('motif') or '').strip()
    journaliser_admin(
        request.user, 'certification', f"Certification de {c.utilisateur.username}",
        libelles[decision] + (f" : {motif}" if motif else ''),
    )
    messages = {
        'certifier': f"{c.utilisateur.username} est signaleur certifié (attestation {c.numero}).",
        'refuser': f"Demande de {c.utilisateur.username} refusée.",
        'retirer': f"Certification de {c.utilisateur.username} retirée.",
    }
    return reponse_certifications(request, message=messages[decision])
