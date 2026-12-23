# ==========================================
# API : JOURNAL COMPLET ET FIL D'ACTIVITÉ (lot 8)
# Tout ce qui se passe, du plus récent au plus ancien, pour :
# - l'administrateur général : toute la plateforme (filtre par service) ;
# - l'administrateur d'un service : tout ce qui concerne son service
#   (« quel agent a pris quel signalement », statuts, réponses, notes
#   internes, nouveaux signalements, commentaires, confirmations,
#   vérifications, et les actions de l'administration sur son service).
# Quatre familles : modération, équipe, administration, habitants.
# L'auteur d'un signalement anonyme n'apparaît jamais (sauf pour
# l'administrateur général, comme ailleurs dans la gestion).
# Pagination par curseur (?avant=date ISO de la dernière ligne reçue).
# ==========================================

import csv
import io
from datetime import datetime, time, timedelta

from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from interactions.models import Commentaire, Verification, Vote
from moderation.models import ActionModeration, NoteInterne
from moderation.services import nom_affiche
from signalements.models import (
    STATUT_EN_COURS, STATUT_RESOLU, CategorieProbleme, HistoriqueStatut, Signalement,
)

from . import serialiseurs as ser
from .outils import RequeteInvalide, api
from .vues_file import cellule, date_csv

LIMITE = 50
EXPORT_MAX = 5000

FAMILLES = {
    'moderation': "Modération",
    'equipe': "Équipe",
    'administration': "Administration",
    'habitants': "Habitants",
}
# Actions du journal de modération qui relèvent du travail de l'équipe
TYPES_EQUIPE = ('prise_en_charge', 'sur_place', 'reponse', 'mission', 'suivi')


def famille_action(type_action):
    if type_action in ActionModeration.ADMINISTRATION:
        return 'administration'
    if type_action in TYPES_EQUIPE:
        return 'equipe'
    return 'moderation'


def lire_jour(valeur, champ):
    if not valeur:
        return None
    try:
        return datetime.strptime(valeur, '%Y-%m-%d').date()
    except ValueError:
        raise RequeteInvalide(f"Date « {champ} » invalide (AAAA-MM-JJ).")


class Filtres:
    """Filtres lus dans la requête, communs au fil et à l'export."""

    def __init__(self, request):
        utilisateur = request.user
        g = request.GET
        self.utilisateur = utilisateur
        self.identite = utilisateur.est_administrateur
        self.famille = g.get('famille') or ''
        if self.famille and self.famille not in FAMILLES:
            raise RequeteInvalide("Famille inconnue.")
        if utilisateur.est_administrateur:
            service = g.get('service') or ''
            self.service = int(service) if service.isdigit() else None
        else:
            self.service = utilisateur.service_id
        self.compte = (g.get('compte') or '').strip()[:150]
        numero = (g.get('numero') or '').strip().removeprefix('n°').strip().lstrip('#').strip()
        if numero and not numero.isdigit():
            raise RequeteInvalide("Numéro de signalement invalide.")
        self.numero = int(numero) if numero else None
        du, au = lire_jour(g.get('du'), 'du'), lire_jour(g.get('au'), 'au')
        self.depuis = timezone.make_aware(datetime.combine(du, time.min)) if du else None
        self.jusqua = timezone.make_aware(datetime.combine(au + timedelta(days=1), time.min)) if au else None
        avant = g.get('avant')
        if avant:
            moment = parse_datetime(avant)
            if moment is None:
                raise RequeteInvalide("Curseur invalide.")
            self.jusqua = moment if self.jusqua is None else min(self.jusqua, moment)

    def veut(self, famille):
        return not self.famille or self.famille == famille

    def periode(self, qs, champ):
        if self.depuis:
            qs = qs.filter(**{f'{champ}__gte': self.depuis})
        if self.jusqua:
            qs = qs.filter(**{f'{champ}__lt': self.jusqua})
        return qs

    def sur_signalements(self, qs, chemin='signalement'):
        """Service et numéro pour un événement lié à un signalement."""
        prefixe = f'{chemin}__' if chemin else ''
        if self.service:
            qs = qs.filter(**{f'{prefixe}sous_categorie__categorie_id': self.service})
        if self.numero:
            qs = qs.filter(**{f'{chemin}_id' if chemin else 'pk': self.numero})
        return qs


def evenement(famille, type_, libelle, texte, date, par=None, signalement=None, service=None, cible=''):
    return {
        'famille': famille,
        'type': type_,
        'libelle': libelle,
        'texte': texte,
        'par': par,
        'signalement': {'id': signalement.pk, 'titre': signalement.titre} if signalement is not None else None,
        'cible': cible,
        'service': ser.categorie(service) if service is not None else None,
        'date': date,
    }


def nom_ou_rien(utilisateur):
    return nom_affiche(utilisateur) if utilisateur is not None else None


def actions(f, n):
    qs = ActionModeration.objects.select_related('admin', 'categorie', 'signalement')
    if f.famille == 'administration':
        qs = qs.filter(type_action__in=ActionModeration.ADMINISTRATION)
    elif f.famille == 'equipe':
        qs = qs.filter(type_action__in=TYPES_EQUIPE)
    elif f.famille == 'moderation':
        qs = qs.exclude(type_action__in=ActionModeration.ADMINISTRATION + TYPES_EQUIPE)
    elif f.famille:
        return []
    if f.service:
        qs = qs.filter(Q(categorie_id=f.service) | Q(signalement__sous_categorie__categorie_id=f.service))
    if f.numero:
        qs = qs.filter(signalement_numero=f.numero)
    if f.compte:
        qs = qs.filter(admin__username__icontains=f.compte)
    qs = f.periode(qs, 'date_action').order_by('-date_action', '-id')[:n]
    resultat = []
    for a in qs:
        titre = a.signalement_titre or ''
        e = evenement(
            famille_action(a.type_action), a.type_action, a.get_type_action_display(), a.motif or '',
            a.date_action, nom_ou_rien(a.admin), service=a.categorie, cible=a.cible,
        )
        if a.signalement_numero:
            e['signalement'] = {'id': a.signalement_numero, 'titre': titre, 'existe': a.signalement_id is not None}
        resultat.append(e)
    return resultat


def statuts(f, n):
    if not f.veut('equipe'):
        return []
    qs = HistoriqueStatut.objects.filter(
        nouveau_statut__code__in=(STATUT_EN_COURS, STATUT_RESOLU),
    ).select_related('admin', 'ancien_statut', 'nouveau_statut', 'signalement__sous_categorie__categorie')
    qs = f.sur_signalements(qs)
    if f.compte:
        qs = qs.filter(admin__username__icontains=f.compte)
    qs = f.periode(qs, 'date_changement').order_by('-date_changement', '-id')[:n]
    resultat = []
    for h in qs:
        s = h.signalement
        ancien = h.ancien_statut.nom_statut if h.ancien_statut_id else '—'
        texte = f"{ancien} → {h.nouveau_statut.nom_statut}"
        if h.commentaire_admin:
            texte += f" : {h.commentaire_admin}"
        type_ = 'resolu' if h.nouveau_statut.code == STATUT_RESOLU else 'statut'
        libelle = "Résolu" if type_ == 'resolu' else (
            "Rouvert" if h.ancien_statut_id and h.ancien_statut.code == STATUT_RESOLU else "Passé en cours"
        )
        resultat.append(evenement(
            'equipe', type_, libelle, texte, h.date_changement, nom_ou_rien(h.admin), s, s.sous_categorie.categorie,
        ))
    return resultat


def notes(f, n):
    if not f.veut('equipe'):
        return []
    qs = NoteInterne.objects.select_related('auteur', 'signalement__sous_categorie__categorie')
    qs = f.sur_signalements(qs)
    if f.compte:
        qs = qs.filter(auteur__username__icontains=f.compte)
    qs = f.periode(qs, 'date').order_by('-date', '-id')[:n]
    return [
        evenement(
            'equipe', 'note', "Note interne", note.texte[:300], note.date, nom_ou_rien(note.auteur),
            note.signalement, note.signalement.sous_categorie.categorie,
        )
        for note in qs
    ]


def nouveaux(f, n):
    if not f.veut('habitants'):
        return []
    qs = Signalement.objects.select_related('utilisateur', 'sous_categorie__categorie', 'quartier')
    qs = f.sur_signalements(qs, chemin='')
    if f.compte:
        qs = qs.filter(utilisateur__username__icontains=f.compte)
        if not f.identite:
            qs = qs.filter(est_anonyme=False)
    qs = f.periode(qs, 'date_creation').order_by('-date_creation', '-id')[:n]
    resultat = []
    for s in qs:
        anonyme = s.est_anonyme and not f.identite
        par = "Anonyme" if anonyme else nom_ou_rien(s.utilisateur)
        texte = f"{s.sous_categorie.nom} à {s.quartier.nom}" + (" (urgence)" if s.est_urgence else '')
        resultat.append(evenement(
            'habitants', 'nouveau', "Nouveau signalement", texte, s.date_creation, par, s, s.sous_categorie.categorie,
        ))
    return resultat


def commentaires(f, n):
    if not f.veut('habitants'):
        return []
    qs = Commentaire.objects.select_related('utilisateur', 'signalement__sous_categorie__categorie')
    qs = f.sur_signalements(qs)
    if f.compte:
        qs = qs.filter(utilisateur__username__icontains=f.compte)
    qs = f.periode(qs, 'date_commentaire').order_by('-date_commentaire', '-id')[:n]
    return [
        evenement(
            'habitants', 'commentaire', "Commentaire masqué" if c.est_modere else "Commentaire",
            c.contenu[:200], c.date_commentaire, nom_ou_rien(c.utilisateur), c.signalement,
            c.signalement.sous_categorie.categorie,
        )
        for c in qs
    ]


def confirmations(f, n):
    if not f.veut('habitants'):
        return []
    qs = Vote.objects.filter(par_doublon=False).select_related('utilisateur', 'signalement__sous_categorie__categorie')
    qs = f.sur_signalements(qs)
    if f.compte:
        qs = qs.filter(utilisateur__username__icontains=f.compte)
    qs = f.periode(qs, 'date_vote').order_by('-date_vote', '-id')[:n]
    return [
        evenement(
            'habitants', 'confirmation', "Confirmation", "Le problème est confirmé par un habitant.",
            v.date_vote, nom_ou_rien(v.utilisateur), v.signalement, v.signalement.sous_categorie.categorie,
        )
        for v in qs
    ]


def verifications(f, n):
    if not f.veut('habitants'):
        return []
    qs = Verification.objects.select_related('utilisateur', 'signalement__sous_categorie__categorie')
    qs = f.sur_signalements(qs)
    if f.compte:
        qs = qs.filter(utilisateur__username__icontains=f.compte)
    qs = f.periode(qs, 'date').order_by('-date', '-id')[:n]
    resultat = []
    for v in qs:
        if v.reponse == Verification.OUI:
            texte = "Oui, c'est réparé" + (", avec une photo" if v.photo else '')
        else:
            texte = "Non, pas réparé" + (f" : {v.get_motif_non_display().lower()}" if v.motif_non else '')
        texte += f" ({v.get_etat_display().lower()})"
        resultat.append(evenement(
            'habitants', 'verification', "Vérification", texte, v.date, nom_ou_rien(v.utilisateur), v.signalement,
            v.signalement.sous_categorie.categorie,
        ))
    return resultat


SOURCES = (actions, statuts, notes, nouveaux, commentaires, confirmations, verifications)


def fil(f, n):
    """Les n événements les plus récents, toutes sources fusionnées."""
    tous = []
    for source in SOURCES:
        tous.extend(source(f, n))
    tous.sort(key=lambda e: e['date'], reverse=True)
    return tous[:n]


@api('GET', acces='responsable')
def journal(request):
    f = Filtres(request)
    evenements = fil(f, LIMITE + 1)
    suite = len(evenements) > LIMITE
    evenements = evenements[:LIMITE]
    for e in evenements:
        e['date'] = ser.date_iso(e['date'])
    utilisateur = request.user
    return JsonResponse({
        'evenements': evenements,
        'avant': evenements[-1]['date'] if suite and evenements else None,
        'familles': [{'code': c, 'libelle': l} for c, l in FAMILLES.items()],
        'services': [ser.categorie(c) for c in CategorieProbleme.objects.all()] if utilisateur.est_administrateur else [],
        'service': ser.service_de(utilisateur),
    })


@api('GET', acces='responsable')
def journal_export(request):
    """Le journal filtré en CSV (5 000 lignes au plus), pour Excel."""
    f = Filtres(request)
    evenements = fil(f, EXPORT_MAX + 1)
    if len(evenements) > EXPORT_MAX:
        raise RequeteInvalide(f"Plus de {EXPORT_MAX} lignes : choisissez une période plus courte.")
    tampon = io.StringIO()
    tampon.write('﻿')
    ecrivain = csv.writer(tampon, delimiter=';', lineterminator='\r\n')
    ecrivain.writerow(['Date', 'Famille', 'Action', 'Par', 'Signalement', 'Titre', 'Service', 'Cible', 'Détail'])
    for e in evenements:
        s = e['signalement'] or {}
        ecrivain.writerow([
            date_csv(e['date']), FAMILLES[e['famille']], cellule(e['libelle']), cellule(e['par'] or ''),
            s.get('id', ''), cellule(s.get('titre', '')), cellule((e['service'] or {}).get('service') or (e['service'] or {}).get('nom', '')),
            cellule(e['cible']), cellule(e['texte']),
        ])
    reponse = HttpResponse(tampon.getvalue().encode('utf-8'), content_type='text/csv; charset=utf-8')
    reponse['Content-Disposition'] = f'attachment; filename="journal-{timezone.localdate().isoformat()}.csv"'
    return reponse


@api('GET', acces='responsable')
def resume_du_jour(request):
    """Résumé d'un jour (?jour=AAAA-MM-JJ, la veille par défaut) : le service, ou la plateforme."""
    from moderation.resume import resume, texte

    jour = lire_jour(request.GET.get('jour'), 'jour') or (timezone.localdate() - timedelta(days=1))
    utilisateur = request.user
    categorie = None
    if utilisateur.est_administrateur:
        service = request.GET.get('service') or ''
        categorie = int(service) if service.isdigit() else None
    else:
        categorie = utilisateur.service_id
    chiffres = resume(jour, categorie)
    return JsonResponse({**chiffres, 'texte': texte(chiffres)})
