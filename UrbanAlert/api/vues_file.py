# ==========================================
# API : CONFORT DE LA FILE DE TRAITEMENT (lot 6 bis)
# - notes internes d'un dossier ;
# - réponses types du service ;
# - actions groupées sur plusieurs dossiers (prendre, rendre, proposer à un
#   agent, remettre dans la file, accepter, refuser) ;
# - export CSV de la file ou d'une sélection ;
# - feuille de tournée (page avec carte, et PDF avec codes QR).
# ==========================================

import csv
import io
from collections import OrderedDict

from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from moderation.models import NoteInterne, ReponseType
from moderation.notes import (
    ajouter_note,
    enregistrer_reponse,
    modifier_note,
    peut_gerer_reponses,
    peut_voir_notes,
    supprimer_note,
    supprimer_reponse,
)
from moderation.prise_en_charge import attribuer, proposer, repondre
from moderation.services import ActionInterdite, ActionRefusee, nom_affiche
from moderation.tournee import ARRETS_MAX, generer_feuille, ordonner
from notifications.models import Notification
from notifications.services import notifier, responsables_du_service
from signalements.forms import FiltreSignalementForm
from signalements.models import CategorieProbleme, Signalement
from . import serialiseurs as ser
from .outils import api, donnees, erreur, erreurs_formulaire
from .vues_gestion import (
    agent_demande,
    avec_tete_de_file,
    charger,
    filtrer_dossier,
    perimetre,
    resume,
)
from .vues_publiques import avec_details

ACTIONS_GROUPEES_MAX = 50
EXPORT_MAX = 5000
TRI_FILE = ('-est_urgence', '-auteur_verifie', 'date_echeance', '-date_creation')


def lire_ids(valeur, maximum):
    """Numéros de dossiers : liste JSON ou texte « 12,15,18 » ; sans doublon, dans l'ordre."""
    if valeur in (None, ''):
        return []
    morceaux = valeur if isinstance(valeur, list) else str(valeur).split(',')
    ids = []
    for m in morceaux:
        try:
            n = int(str(m).strip())
        except ValueError:
            raise ActionRefusee("Numéros de dossiers invalides.")
        if n > 0 and n not in ids:
            ids.append(n)
    if len(ids) > maximum:
        raise ActionRefusee(f"{maximum} dossiers au maximum à la fois.")
    return ids


# ------------------------------------------
# Notes internes
# ------------------------------------------

def liste_notes(signalement, utilisateur):
    return [
        ser.note_interne(n, utilisateur)
        for n in signalement.notes_internes.select_related('auteur', 'signalement__sous_categorie')
    ]


@api('POST', acces='gestionnaire')
def notes(request, pk):
    """Ajouter une note interne : {"texte": "…"} ; renvoie toutes les notes du dossier."""
    signalement = charger(request, pk)
    ajouter_note(signalement, request.user, donnees(request).get('texte'))
    return JsonResponse({'notes': liste_notes(signalement, request.user)}, status=201)


@api('POST', 'DELETE', acces='gestionnaire')
def note(request, pk):
    """POST {"texte"} : l'auteur corrige sa note. DELETE : l'auteur ou l'administrateur du service la supprime."""
    note = get_object_or_404(
        NoteInterne.objects.select_related('auteur', 'signalement__sous_categorie'), pk=pk,
    )
    signalement = note.signalement
    if not Signalement.objects.visibles_par(request.user).filter(pk=signalement.pk).exists():
        raise Http404
    if not peut_voir_notes(request.user, signalement):
        raise Http404
    if request.method == 'DELETE':
        supprimer_note(note, request.user)
    else:
        modifier_note(note, request.user, donnees(request).get('texte'))
    return JsonResponse({'notes': liste_notes(signalement, request.user)})


# ------------------------------------------
# Réponses types
# ------------------------------------------

def categorie_demandee(request, corps=None):
    """Le service d'un membre ; pour l'administrateur général, celui demandé (?service=)."""
    utilisateur = request.user
    if not utilisateur.est_administrateur:
        return utilisateur.service
    valeur = (corps or {}).get('service') or request.GET.get('service')
    try:
        return CategorieProbleme.objects.get(pk=int(valeur))
    except (CategorieProbleme.DoesNotExist, TypeError, ValueError):
        raise ActionRefusee("Choisissez un service.")


@api('GET', 'POST', acces='gestionnaire')
def reponses_types(request):
    """
    GET : réponses types du service (tous ses membres s'en servent).
    POST : l'administrateur du service en ajoute une
    ({"usage", "titre", "texte"} ; "service" pour l'administrateur général).
    """
    corps = donnees(request) if request.method == 'POST' else None
    categorie = categorie_demandee(request, corps)
    if request.method == 'POST':
        reponse, erreurs = enregistrer_reponse(request.user, categorie, corps)
        if erreurs:
            return erreur("Certains champs sont à corriger.", 400, 'formulaire', erreurs)
        return JsonResponse({'reponse': ser.reponse_type(reponse)}, status=201)
    return JsonResponse({
        'service': ser.categorie(categorie),
        'peut_modifier': peut_gerer_reponses(request.user, categorie.pk),
        'usages': [{'code': code, 'libelle': libelle} for code, libelle in ReponseType.USAGES],
        'reponses': [ser.reponse_type(r) for r in ReponseType.objects.filter(categorie=categorie)],
    })


@api('POST', 'DELETE', acces='responsable')
def reponse_type(request, pk):
    """POST : modifier ; DELETE : retirer (administrateur du service, ou général)."""
    reponse = get_object_or_404(ReponseType, pk=pk)
    if not peut_gerer_reponses(request.user, reponse.categorie_id):
        raise Http404
    if request.method == 'DELETE':
        supprimer_reponse(request.user, reponse)
        return JsonResponse({'supprime': True})
    reponse, erreurs = enregistrer_reponse(request.user, reponse.categorie, donnees(request), reponse)
    if erreurs:
        return erreur("Certains champs sont à corriger.", 400, 'formulaire', erreurs)
    return JsonResponse({'reponse': ser.reponse_type(reponse)})


# ------------------------------------------
# Actions groupées
# ------------------------------------------

# Action : (singulier, pluriel) pour le message de retour
ACTIONS = {
    'prendre': ("pris en charge", "pris en charge"),
    'rendre': ("rendu", "rendus"),
    'proposer': ("proposé", "proposés"),
    'remettre': ("remis dans la file", "remis dans la file"),
    'accepter': ("accepté", "acceptés"),
    'refuser': ("refusé", "refusés"),
}


def numeros(signalements):
    liste = ', '.join(str(s.pk) for s in signalements[:12])
    return liste + (', …' if len(signalements) > 12 else '')


@api('POST', acces='gestionnaire')
def groupe(request):
    """
    Une action sur plusieurs dossiers : {"action", "ids": [...], "membre"
    (pour proposer), "motif" (refus, facultatif)}. Chaque dossier est traité
    à part : ceux qui échouent sont listés avec la raison. Une seule
    notification par personne, pour l'ensemble des dossiers.
    """
    utilisateur = request.user
    corps = donnees(request)
    action = str(corps.get('action') or '')
    if action not in ACTIONS:
        raise ActionRefusee("Action inconnue.")
    ids = lire_ids(corps.get('ids'), ACTIONS_GROUPEES_MAX)
    if not ids:
        raise ActionRefusee("Choisissez au moins un dossier.")
    agent = agent_demande(corps.get('membre')) if action == 'proposer' else None
    motif = str(corps.get('motif') or '')

    reussis, echecs = [], []
    par_proposeur = OrderedDict()  # accepter / refuser : qui prévenir
    for pk in ids:
        try:
            signalement = charger(request, pk)
        except Http404:
            echecs.append({'id': pk, 'erreur': "Signalement introuvable."})
            continue
        try:
            if action == 'prendre':
                attribuer(signalement, utilisateur, utilisateur)
            elif action == 'rendre':
                if signalement.pris_en_charge_par_id != utilisateur.pk:
                    raise ActionRefusee("Ce n'est pas un de vos dossiers.")
                attribuer(signalement, None, utilisateur)
            elif action == 'remettre':
                if not utilisateur.responsable_de(signalement):
                    raise ActionInterdite("Seul l'administrateur du service remet un dossier dans la file.")
                attribuer(signalement, None, utilisateur)
            elif action == 'proposer':
                proposer(signalement, agent, utilisateur, prevenir=False)
            else:
                proposeur = signalement.propose_par
                repondre(signalement, utilisateur, action == 'accepter', motif, prevenir=False)
                cle = proposeur.pk if proposeur else None
                par_proposeur.setdefault(cle, (proposeur, []))[1].append(signalement)
            reussis.append(signalement)
        except (ActionRefusee, ActionInterdite) as e:
            echecs.append({'id': pk, 'erreur': str(e)})

    lien_file = '/gestion/signalements'
    if action == 'proposer' and reussis:
        notifier(
            [agent], Notification.ATTRIBUTION,
            f"{len(reussis)} dossier{'s' if len(reussis) > 1 else ''} proposé{'s' if len(reussis) > 1 else ''}",
            message=(
                f"{nom_affiche(utilisateur)} vous propose les signalements n° {numeros(reussis)}. "
                "Acceptez-les ou refusez-les depuis « Proposés » dans la file."
            ),
            lien=f'{lien_file}?dossier=proposes', sauf=utilisateur,
        )
    for proposeur, dossiers in par_proposeur.values():
        accepte = action == 'accepter'
        destinataires = [proposeur]
        if not accepte:
            destinataires += responsables_du_service(dossiers[0].sous_categorie.categorie_id)
        notifier(
            destinataires, Notification.ATTRIBUTION,
            f"{len(dossiers)} dossier{'s' if len(dossiers) > 1 else ''} "
            f"{'accepté' if accepte else 'refusé'}{'s' if len(dossiers) > 1 else ''} par {nom_affiche(utilisateur)}",
            message=(
                f"Signalements n° {numeros(dossiers)}."
                + ('' if accepte else (f" Motif : « {motif.strip()} »." if motif.strip() else '')
                   + " Proposez-les à un autre agent ou remettez-les dans la file.")
            ),
            lien=lien_file if accepte else f'{lien_file}?dossier=refuses', sauf=utilisateur,
        )

    n = len(reussis)
    if n:
        message = f"{n} dossier{'s' if n > 1 else ''} {ACTIONS[action][1 if n > 1 else 0]}"
        if action == 'proposer':
            message += f" à {nom_affiche(agent)}"
        message += '.'
    else:
        message = "Aucun dossier n'a pu être traité."
    if echecs:
        message += f" {len(echecs)} impossible{'s' if len(echecs) > 1 else ''}."
    return JsonResponse({
        'reussis': [s.pk for s in reussis],
        'echecs': echecs,
        'message': message,
    })


# ------------------------------------------
# Export CSV
# ------------------------------------------

def cellule(valeur):
    """Texte libre : neutralise les formules (=, +, -, @) pour les tableurs."""
    texte = str(valeur or '')
    if texte[:1] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + texte
    return texte


def date_csv(valeur):
    return timezone.localtime(valeur).strftime('%d/%m/%Y %H:%M') if valeur else ''


def nom_membre(u):
    return (u.get_full_name().strip() or u.username) if u else ''


COLONNES_CSV = [
    'N°', 'Titre', 'Service', 'Catégorie', 'Type de problème', 'Statut', 'Priorité', 'Urgence',
    'Région', 'Commune', 'Quartier', 'Adresse', 'Latitude', 'Longitude', 'Signalé le', 'À traiter avant le',
    'En retard', 'Pris en charge par', 'Proposé à', 'Équipe sur place le', 'Résolu le',
    'Confirmations', 'Commentaires', 'Résolution contestée', 'Fiche',
]


@api('GET', acces='gestionnaire')
def export_csv(request):
    """
    La file affichée (mêmes filtres que /gestion/signalements/), ou les
    dossiers choisis (?ids=12,15). Sans l'identité ni le contact des
    auteurs. Séparateur « ; » et encodage UTF-8 avec BOM, pour Excel.
    """
    utilisateur = request.user
    ids = lire_ids(request.GET.get('ids'), EXPORT_MAX)
    if ids:
        resultats = Signalement.objects.visibles_par(utilisateur).filter(pk__in=ids)
        resultats = avec_tete_de_file(avec_details(resultats)).order_by(*TRI_FILE)
    else:
        form = FiltreSignalementForm(request.GET)
        if not form.is_valid():
            return erreurs_formulaire(form, "Un des filtres est invalide.")
        source = (
            Signalement.objects.visibles_par(utilisateur) if request.GET.get('perimetre') == 'tous'
            else perimetre(utilisateur)
        )
        resultats = form.filtrer(filtrer_dossier(source, request.GET.get('dossier', ''), utilisateur))
        resultats = form.ordonner(avec_tete_de_file(avec_details(resultats)), par_defaut=TRI_FILE)
    if resultats.count() > EXPORT_MAX:
        raise ActionRefusee(f"Trop de signalements ({EXPORT_MAX} au maximum) : affinez les filtres.")

    tampon = io.StringIO()
    tampon.write('﻿')
    ecrivain = csv.writer(tampon, delimiter=';', lineterminator='\r\n')
    ecrivain.writerow(COLONNES_CSV)
    for s in resultats:
        categorie = s.sous_categorie.categorie
        ecrivain.writerow([
            s.pk, cellule(s.titre), cellule(categorie.service), cellule(categorie.nom), cellule(s.sous_categorie.nom),
            s.statut.nom_statut, s.get_priorite_display(), 'oui' if s.urgence_active else 'non',
            cellule(s.quartier.commune.region.nom), cellule(s.quartier.commune.nom), cellule(s.quartier.nom),
            cellule(s.adresse_manuelle),
            s.latitude if s.latitude is not None else '', s.longitude if s.longitude is not None else '',
            date_csv(s.date_creation), date_csv(s.date_echeance), 'oui' if s.en_retard else 'non',
            cellule(nom_membre(s.pris_en_charge_par)), cellule(nom_membre(s.propose_a)),
            date_csv(s.sur_place_le), date_csv(s.date_resolution),
            s.nb_votes, s.nb_commentaires, 'oui' if s.conteste else 'non',
            request.build_absolute_uri(f'/gestion/signalements/{s.pk}'),
        ])
    reponse = HttpResponse(tampon.getvalue().encode('utf-8'), content_type='text/csv; charset=utf-8')
    nom = f"signalements-{timezone.localdate().isoformat()}.csv"
    reponse['Content-Disposition'] = f'attachment; filename="{nom}"'
    return reponse


# ------------------------------------------
# Feuille de tournée
# ------------------------------------------

def dossiers_tournee(request):
    """Dossiers demandés (?ids=) que ce compte traite, rangés dans l'ordre de passage."""
    ids = lire_ids(request.GET.get('ids'), ARRETS_MAX)
    if not ids:
        raise ActionRefusee("Choisissez au moins un dossier dans la file.")
    trouves = list(avec_details(perimetre(request.user)).filter(pk__in=ids))
    if not trouves:
        raise ActionRefusee("Aucun de ces dossiers ne relève de votre service.")
    return ordonner(trouves), len(ids) - len(trouves)


def titre_service(utilisateur, arrets):
    services = {s.sous_categorie.categorie.service or s.sous_categorie.categorie.nom for s, _ in arrets}
    if len(services) == 1:
        return services.pop()
    return "Plusieurs services"


@api('GET', acces='gestionnaire')
def tournee(request):
    """Tournée pour la page avec la carte : arrêts dans l'ordre, distances à vol d'oiseau."""
    arrets, ignores = dossiers_tournee(request)
    return JsonResponse({
        'service': titre_service(request.user, arrets),
        'arrets': [
            {'rang': rang, 'distance': round(d) if d else None, **resume(s, request.user)}
            for rang, (s, d) in enumerate(arrets, start=1)
        ],
        'distance_totale': round(sum(d for _, d in arrets if d)),
        'ignores': ignores,
        'arrets_max': ARRETS_MAX,
    })


@api('GET', acces='gestionnaire')
def tournee_pdf(request):
    arrets, _ = dossiers_tournee(request)
    contenu = generer_feuille(
        arrets, titre_service(request.user, arrets), nom_membre(request.user),
        lambda s: request.build_absolute_uri(f'/gestion/signalements/{s.pk}'),
    )
    reponse = HttpResponse(contenu, content_type='application/pdf')
    reponse['Content-Disposition'] = (
        f'attachment; filename="tournee-{timezone.localdate().isoformat()}.pdf"'
    )
    return reponse
