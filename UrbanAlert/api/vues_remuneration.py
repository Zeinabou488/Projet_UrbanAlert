# ==========================================
# API : RÉMUNÉRATION DES CITOYENS (lot 4, SIMULÉE)
# Côté citoyen : portefeuille, vérification du téléphone, demandes,
# relevés PDF. Côté administrateur général : demandes à valider ou
# refuser, budget du mois et réglages.
# ==========================================

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404

from localisation.models import Quartier
from moderation.services import journaliser_admin
from points.services import gagne_des_points
from remuneration.models import DemandePaiement, Reglages
from remuneration.releve import generer_releve, mois_du_releve
from remuneration.services import (
    SIMULATION,
    alerte_meme_agent,
    annuler,
    blocages,
    budget_du_mois,
    conditions,
    demande_en_attente,
    demander,
    modifier_reglages,
    refuser,
    soldes,
    telephone_masque,
    valider,
)
from utilisateurs.services import (
    DUREE_CODE_TELEPHONE,
    VerificationRefusee,
    envoyer_code_telephone,
    verifier_code_telephone,
)
from . import serialiseurs as ser
from .outils import RequeteInvalide, api, donnees, erreur, paginer
from .serialiseurs import date_iso

DEMANDES_PAR_PAGE = 20
HISTORIQUE_CITOYEN = 30
CHAMPS_REGLAGES = ['valeur_point', 'seuil_points', 'budget_mensuel', 'fiabilite_minimum']


def entier(valeur, champ):
    try:
        nombre = int(str(valeur).strip())
    except (TypeError, ValueError):
        raise RequeteInvalide(f"« {champ} » : un nombre entier est attendu.")
    if nombre < 0:
        raise RequeteInvalide(f"« {champ} » ne peut pas être négatif.")
    return nombre


def moyens():
    return [{'code': code, 'libelle': libelle} for code, libelle in DemandePaiement.MOYENS]


def reglages_publics(reglages):
    return {
        'valeur_point': reglages.valeur_point,
        'seuil_points': reglages.seuil_points,
        'fiabilite_minimum': reglages.fiabilite_minimum,
    }


def demande(d, complet=False):
    """Une demande de paiement ; le numéro complet n'est montré qu'à l'administrateur."""
    return {
        'id': d.pk,
        'date': date_iso(d.date_demande),
        'points': d.points,
        'valeur_point': d.valeur_point,
        'montant': d.montant,
        'moyen': d.moyen,
        'moyen_libelle': d.get_moyen_display(),
        'telephone': d.telephone if complet else telephone_masque(d.telephone),
        'quartier': (
            {'id': d.quartier_id, 'nom': d.quartier.nom, 'commune': d.quartier.commune.nom}
            if d.quartier_id else None
        ),
        'etat': d.etat,
        'etat_libelle': d.get_etat_display(),
        'date_traitement': date_iso(d.date_traitement),
        'motif_refus': d.motif_refus,
        'reference': d.reference,
    }


# ------------------------------------------
# Citoyen
# ------------------------------------------

def reponse_portefeuille(utilisateur, **extra):
    reglages = Reglages.charger()
    solde = soldes(utilisateur, reglages)
    en_cours = demande_en_attente(utilisateur)
    liste = conditions(utilisateur, reglages, solde, en_cours)
    citoyen = gagne_des_points(utilisateur)
    budget = budget_du_mois(reglages)
    a_payer = en_cours.montant if en_cours else reglages.seuil_points * reglages.valeur_point
    historique = (
        DemandePaiement.objects.filter(utilisateur=utilisateur)
        .select_related('quartier__commune')[:HISTORIQUE_CITOYEN]
    )
    return JsonResponse({
        'simulation': SIMULATION,
        'citoyen': citoyen,
        'reglages': reglages_publics(reglages),
        'soldes': solde,
        'conditions': liste,
        'peut_demander': citoyen and all(c['rempli'] for c in liste),
        'telephone': {
            'numero': utilisateur.telephone or '',
            'verifie': utilisateur.telephone_verifie,
            'masque': telephone_masque(utilisateur.telephone) if utilisateur.telephone_verifie else '',
        },
        'moyens': moyens(),
        'en_cours': demande(en_cours) if en_cours else None,
        # Le budget du mois ne suffit plus : une demande attendra le mois prochain
        'budget_epuise': budget['reste'] < a_payer,
        'demandes': [demande(d) for d in historique],
        'releves': mois_du_releve(utilisateur),
        **extra,
    })


@api('GET', acces='connecte')
def portefeuille(request):
    return reponse_portefeuille(request.user)


@api('POST', acces='connecte')
def telephone_code(request):
    """« SMS simulé » : le code est renvoyé pour être affiché à l'écran (local seulement)."""
    if not gagne_des_points(request.user):
        return erreur("La vérification du téléphone sert aux paiements des citoyens.", 403, 'interdit')
    if not settings.SMS_SIMULES:
        # Pas encore de passerelle SMS : ne jamais renvoyer le code hors du poste de développement
        return erreur("L'envoi de SMS n'est pas encore disponible.", 503, 'sms_indisponible')
    try:
        telephone, code = envoyer_code_telephone(request.user, donnees(request).get('telephone'))
    except VerificationRefusee as e:
        return erreur(str(e), 400, 'telephone')
    return JsonResponse({
        'telephone': telephone,
        'code_simule': code,
        'expire_dans': DUREE_CODE_TELEPHONE,
        'message': "SMS simulé : en production, ce code arrivera par SMS au numéro indiqué.",
    })


@api('POST', acces='connecte')
def telephone_verifier(request):
    try:
        utilisateur = verifier_code_telephone(request.user, donnees(request).get('code'))
    except VerificationRefusee as e:
        return erreur(str(e), 400, 'code')
    return reponse_portefeuille(utilisateur, message="Numéro vérifié.")


@api('POST', acces='connecte')
def demandes(request):
    corps = donnees(request)
    points = entier(corps.get('points'), 'points')
    moyen = corps.get('moyen') or ''
    quartier = None
    if moyen == DemandePaiement.CAGNOTTE and corps.get('quartier'):
        quartier = get_object_or_404(Quartier, pk=entier(corps.get('quartier'), 'quartier'))
    d = demander(request.user, points, moyen, quartier)
    return reponse_portefeuille(
        request.user, message=f"Demande envoyée : {d.points} points. L'administration va la traiter.",
    )


@api('POST', acces='connecte')
def demande_annulation(request, pk):
    annuler(request.user, pk)
    return reponse_portefeuille(request.user, message="Demande annulée : vos points sont de nouveau disponibles.")


@api('GET', acces='connecte')
def releve(request):
    """Relevé PDF d'un mois (?mois=AAAA-MM), parmi les mois proposés."""
    mois = request.GET.get('mois', '')
    if mois not in {m['mois'] for m in mois_du_releve(request.user)}:
        return erreur("Aucun relevé pour ce mois.", 404, 'introuvable')
    annee, numero = (int(x) for x in mois.split('-'))
    contenu = generer_releve(request.user, annee, numero)
    reponse = HttpResponse(contenu, content_type='application/pdf')
    reponse['Content-Disposition'] = f'attachment; filename="releve_urbanalert_{mois}.pdf"'
    return reponse


# ------------------------------------------
# Administrateur général
# ------------------------------------------

ETATS_FILTRE = {
    'en_attente': [DemandePaiement.EN_ATTENTE],
    'payee': [DemandePaiement.PAYEE],
    'refusee': [DemandePaiement.REFUSEE],
    'annulee': [DemandePaiement.ANNULEE],
}


def demande_gestion(d, reglages, budget):
    citoyen = d.utilisateur
    resultat = demande(d, complet=True) | {
        'citoyen': {
            'id': citoyen.pk,
            'username': citoyen.username,
            'initiales': ser.initiales(citoyen.username),
            'photo': ser.url_fichier(citoyen.photo_profil),
            'niveau': ser.niveau_de(citoyen),
            'email_verifie': citoyen.email_verifie,
            'telephone_verifie': citoyen.telephone_verifie,
            'fiabilite': ser.fiabilite_de(citoyen),
            'est_actif': citoyen.is_active,
        },
        'traitee_par': d.traitee_par.username if d.traitee_par_id else None,
        'alertes': [],
        'blocages': [],
    }
    if d.etat == DemandePaiement.EN_ATTENTE:
        resultat['soldes'] = soldes(citoyen, reglages)
        alerte = alerte_meme_agent(citoyen)
        resultat['alertes'] = [alerte] if alerte else []
        resultat['blocages'] = blocages(d, reglages, budget)
    return resultat


def reponse_paiements(request, **extra):
    reglages = Reglages.charger()
    budget = budget_du_mois(reglages)
    etat = request.GET.get('etat', 'en_attente')
    elements = DemandePaiement.objects.select_related(
        'utilisateur', 'utilisateur__role', 'quartier__commune', 'traitee_par',
    )
    if etat in ETATS_FILTRE:
        elements = elements.filter(etat__in=ETATS_FILTRE[etat])
        if etat == 'en_attente':
            # Les plus anciennes d'abord : premières arrivées, premières servies
            elements = elements.order_by('date_demande', 'id')
    else:
        etat = 'toutes'
    page, pagination = paginer(request, elements, DEMANDES_PAR_PAGE)
    compteurs = {code: DemandePaiement.objects.filter(etat__in=etats).count() for code, etats in ETATS_FILTRE.items()}
    return JsonResponse({
        'simulation': SIMULATION,
        'etat': etat,
        'reglages': reglages_publics(reglages) | {
            'budget_mensuel': reglages.budget_mensuel,
            'modifie_par': reglages.modifie_par.username if reglages.modifie_par_id else None,
            'date_modification': date_iso(reglages.date_modification),
        },
        'budget': budget,
        'compteurs': compteurs,
        'demandes': [demande_gestion(d, reglages, budget) for d in page],
        'pagination': pagination,
        **extra,
    })


@api('GET', acces='administrateur')
def paiements(request):
    return reponse_paiements(request)


@api('POST', acces='administrateur')
def paiement(request, pk):
    corps = donnees(request)
    decision = corps.get('decision')
    if decision == 'valider':
        d = valider(pk, request.user)
        message = f"Paiement de {d.utilisateur.username} effectué (simulé) : {d.reference}."
        journaliser_admin(
            request.user, 'paiement', f"Demande de {d.utilisateur.username}",
            f"Payée (simulé) : {d.points} points, {d.montant} GNF, référence {d.reference}",
        )
    elif decision == 'refuser':
        d = refuser(pk, request.user, corps.get('motif'))
        message = f"Demande de {d.utilisateur.username} refusée."
        journaliser_admin(
            request.user, 'paiement', f"Demande de {d.utilisateur.username}",
            f"Refusée ({d.points} points) : {d.motif_refus}",
        )
    else:
        raise RequeteInvalide("Décision attendue : valider ou refuser.")
    return reponse_paiements(request, message=message)


@api('POST', acces='administrateur')
def reglages_paiements(request):
    corps = donnees(request)
    valeurs = {champ: entier(corps[champ], champ) for champ in CHAMPS_REGLAGES if champ in corps}
    if not valeurs:
        raise RequeteInvalide("Aucun réglage à modifier.")
    avant = Reglages.charger()
    anciens = {champ: getattr(avant, champ) for champ in valeurs}
    modifier_reglages(request.user, valeurs)
    changes = [f"{champ.replace('_', ' ')} {anciens[champ]} → {v}" for champ, v in valeurs.items() if anciens[champ] != v]
    if changes:
        journaliser_admin(request.user, 'reglages', "Réglages de la rémunération", ', '.join(changes).capitalize())
    return reponse_paiements(request, message="Réglages enregistrés.")
