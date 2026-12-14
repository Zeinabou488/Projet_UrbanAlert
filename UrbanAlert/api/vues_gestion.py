# ==========================================
# API : ESPACE DE GESTION
# Modérateurs : tableau de bord, traitement des signalements,
# statistiques, rapports PDF.
# Administrateurs : en plus, gestion des comptes.
# ==========================================

from datetime import timedelta

from django.core.files.base import ContentFile
from django.db.models import Avg, Count, F, Q
from django.db.models.functions import TruncDate, TruncMonth
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import formats, timezone

from interactions.models import Commentaire
from localisation.models import Commune
from moderation.models import ActionModeration
from moderation.services import ActionRefusee, changer_statut, moderer
from rapports.models import RapportPDF
from rapports.pdf_generator import generer_pdf_rapport
from signalements.forms import FiltreSignalementForm
from signalements.models import (
    STATUT_EN_ATTENTE,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    CategorieProbleme,
    Signalement,
    StatutSignalement,
    compter_signalements,
    taux_resolution,
)
from utilisateurs.forms import ModifierUtilisateurForm
from utilisateurs.models import Utilisateur
from . import serialiseurs as ser
from .outils import api, donnees, erreur, erreurs_formulaire, paginer
from .vues_publiques import avec_details


SIGNALEMENTS_PAR_PAGE = 20
UTILISATEURS_PAR_PAGE = 25
DUREES_RAPPORT = {'hebdomadaire': 7, 'mensuel': 30}


def compteurs_statuts(signalements):
    return signalements.aggregate(
        total=Count('id'),
        en_attente=Count('id', filter=Signalement.filtre_statut(STATUT_EN_ATTENTE)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        rejetes=Count('id', filter=Signalement.filtre_statut(STATUT_REJETE)),
    )


def actions_possibles(signalement):
    """Ce que le modérateur peut faire sur ce signalement (workflow)."""
    statuts = {s.code: s for s in StatutSignalement.objects.all()}
    return {
        'statuts_proposes': [
            ser.statut(statuts[code]) for code in signalement.statuts_proposes if code in statuts
        ],
        'note_obligatoire': signalement.note_obligatoire,
        'rejet_possible': signalement.peut_passer_a(STATUT_REJETE),
    }


# ==========================================
# TABLEAU DE BORD
# ==========================================

@api('GET', acces='moderateur')
def tableau_de_bord(request):
    aujourd_hui = timezone.localdate()
    compteurs = compteurs_statuts(Signalement.objects.all())
    urgences = Signalement.objects.urgences_ouvertes()

    # Signalements reçus chaque jour sur les 14 derniers jours
    debut = aujourd_hui - timedelta(days=13)
    par_jour = dict(
        Signalement.objects.filter(date_creation__date__gte=debut)
        .annotate(jour=TruncDate('date_creation'))
        .values_list('jour')
        .annotate(nb=Count('id'))
    )
    quatorze_jours = [
        {'date': (debut + timedelta(days=i)).isoformat(), 'nb': par_jour.get(debut + timedelta(days=i), 0)}
        for i in range(14)
    ]

    par_commune = Commune.objects.annotate(
        nb=compter_signalements('quartiers__signalements')
    ).order_by('-nb', 'nom')

    return JsonResponse({
        'compteurs': {
            **compteurs,
            'aujourd_hui': Signalement.objects.filter(date_creation__date=aujourd_hui).count(),
            'urgences': urgences.count(),
            'taux_resolution': taux_resolution(
                compteurs['resolus'], compteurs['total'] - compteurs['rejetes']
            ),
            'utilisateurs_actifs': Utilisateur.objects.filter(is_active=True).count(),
            'a_traiter': compteurs['en_attente'],
        },
        'quatorze_jours': quatorze_jours,
        'urgences': [
            ser.resume_signalement(s, gestion=True)
            for s in avec_details(urgences).order_by('-date_creation')[:5]
        ],
        'derniers': [
            ser.resume_signalement(s, gestion=True)
            for s in avec_details(Signalement.objects.all()).order_by('-date_creation')[:8]
        ],
        'par_commune': [{'id': c.pk, 'nom': c.nom, 'nb': c.nb} for c in par_commune],
        'journal': [action(a) for a in ActionModeration.objects.select_related('admin')[:6]],
    })


def action(a):
    return {
        'id': a.pk,
        'type': a.type_action,
        'libelle': a.get_type_action_display(),
        'signalement_id': a.signalement_id,
        'signalement_numero': a.signalement_numero,
        'signalement_titre': a.signalement_titre,
        'motif': a.motif or '',
        'par': a.admin.username if a.admin_id else None,
        'date': ser.date_iso(a.date_action),
    }


# ==========================================
# TRAITEMENT DES SIGNALEMENTS
# ==========================================

@api('GET', acces='moderateur')
def signalements(request):
    form = FiltreSignalementForm(request.GET)
    if not form.is_valid():
        return erreurs_formulaire(form, "Un des filtres est invalide.")
    resultats = form.filtrer(Signalement.objects.all())
    resultats = form.ordonner(
        avec_details(resultats), par_defaut=('-est_urgence', '-date_creation')
    )
    page, pagination = paginer(request, resultats, SIGNALEMENTS_PAR_PAGE)
    return JsonResponse({
        'resultats': [
            {**ser.resume_signalement(s, gestion=True), 'actions': actions_possibles(s)}
            for s in page
        ],
        'pagination': pagination,
        'compteurs': compteurs_statuts(Signalement.objects.all()),
    })


def charger(pk):
    return get_object_or_404(avec_details(Signalement.objects.all()), pk=pk)


def detail_gestion(request, signalement):
    journal = ActionModeration.objects.filter(signalement=signalement).select_related('admin')
    utilisateur = signalement.utilisateur
    return JsonResponse({
        **ser.detail_signalement(signalement, request.user, gestion=True),
        'contact': (
            {'username': utilisateur.username, 'email': utilisateur.email,
             'telephone': utilisateur.telephone or ''}
            if utilisateur else None
        ),
        'actions': actions_possibles(signalement),
        'journal': [action(a) for a in journal],
    })


@api('GET', acces='moderateur')
def signalement(request, pk):
    return detail_gestion(request, charger(pk))


@api('POST', acces='moderateur')
def statut(request, pk):
    signalement = charger(pk)
    corps = donnees(request)
    try:
        changer_statut(signalement, str(corps.get('statut', '')), str(corps.get('note', '')), request.user)
    except ActionRefusee as e:
        return erreur(str(e), 400, 'workflow')
    return detail_gestion(request, charger(pk))


@api('POST', acces='moderateur')
def moderation(request, pk):
    signalement = charger(pk)
    corps = donnees(request)
    action_demandee = str(corps.get('action', ''))
    try:
        moderer(signalement, action_demandee, str(corps.get('motif', '')), request.user)
    except ActionRefusee as e:
        return erreur(str(e), 400, 'workflow')
    if action_demandee == 'suppression':
        return JsonResponse({'supprime': True})
    return detail_gestion(request, charger(pk))


@api('POST', acces='moderateur')
def masquer_commentaire(request, pk):
    """Masque (ou rétablit) un commentaire inapproprié."""
    commentaire = get_object_or_404(Commentaire, pk=pk)
    commentaire.est_modere = bool(donnees(request).get('masque', True))
    commentaire.save(update_fields=['est_modere'])
    return JsonResponse(ser.commentaire(commentaire, request.user, gestion=True))


# ==========================================
# STATISTIQUES
# ==========================================

@api('GET', acces='moderateur')
def statistiques(request):
    tous = Signalement.objects.all()
    compteurs = compteurs_statuts(tous)

    par_categorie = CategorieProbleme.objects.annotate(
        nb=compter_signalements('sous_categories__signalements')
    ).order_by('-nb', 'nom')

    communes = Commune.objects.annotate(
        nb=compter_signalements('quartiers__signalements'),
        resolus=compter_signalements('quartiers__signalements', statut__code=STATUT_RESOLU),
        rejetes=compter_signalements('quartiers__signalements', statut__code=STATUT_REJETE),
    ).order_by('-nb', 'nom')

    mensuel = (
        tous.annotate(mois=TruncMonth('date_creation'))
        .values('mois')
        .annotate(nb=Count('id'), resolus=Count('id', filter=Q(statut__code=STATUT_RESOLU)))
        .order_by('mois')
    )

    delai = tous.filter(date_resolution__isnull=False).aggregate(
        moyen=Avg(F('date_resolution') - F('date_creation'))
    )['moyen']

    top = avec_details(tous).order_by('-nb_votes', '-date_creation')[:8]

    return JsonResponse({
        'compteurs': {
            **compteurs,
            'taux_resolution': taux_resolution(
                compteurs['resolus'], compteurs['total'] - compteurs['rejetes']
            ),
            'delai_moyen_jours': round(delai.total_seconds() / 86400, 1) if delai else None,
            'urgences': Signalement.objects.urgences_ouvertes().count(),
        },
        'par_categorie': [{**ser.categorie(c), 'nb': c.nb} for c in par_categorie],
        'par_commune': [
            {
                'id': c.pk, 'nom': c.nom, 'nb': c.nb, 'resolus': c.resolus,
                'taux_resolution': taux_resolution(c.resolus, c.nb - c.rejetes),
            }
            for c in communes
        ],
        'par_priorite': [
            {**ser.priorite(code), 'nb': tous.filter(priorite=code).count()}
            for code, _ in Signalement.PRIORITE_CHOICES
        ],
        'mensuel': [
            {
                'mois': m['mois'].date().isoformat()[:7],
                'libelle': formats.date_format(m['mois'], 'F Y'),
                'nb': m['nb'],
                'resolus': m['resolus'],
            }
            for m in mensuel if m['mois']
        ],
        'plus_confirmes': [ser.resume_signalement(s, gestion=True) for s in top],
    })


# ==========================================
# RAPPORTS PDF
# ==========================================

def rapport(r):
    return {
        'id': r.pk,
        'type': r.type_rapport,
        'libelle': r.get_type_rapport_display(),
        'periode_debut': r.periode_debut.isoformat(),
        'periode_fin': r.periode_fin.isoformat(),
        'genere_par': r.genere_par.username if r.genere_par_id else None,
        'date_generation': ser.date_iso(r.date_generation),
        'disponible': bool(r.fichier_pdf),
    }


@api('GET', 'POST', acces='moderateur')
def rapports(request):
    if request.method == 'GET':
        liste = RapportPDF.objects.select_related('genere_par')
        return JsonResponse({'resultats': [rapport(r) for r in liste]})

    type_rapport = str(donnees(request).get('type_rapport', ''))
    if type_rapport not in DUREES_RAPPORT:
        return erreur("Type de rapport inconnu.", 400, champs={'type_rapport': ["Choisissez hebdomadaire ou mensuel."]})

    fin = timezone.localdate()
    debut = fin - timedelta(days=DUREES_RAPPORT[type_rapport])
    contenu = generer_pdf_rapport(type_rapport, debut, fin)
    nouveau = RapportPDF(
        type_rapport=type_rapport, periode_debut=debut, periode_fin=fin, genere_par=request.user
    )
    nouveau.fichier_pdf.save(f"rapport_{type_rapport}_{debut}_{fin}.pdf", ContentFile(contenu))
    return JsonResponse(rapport(nouveau), status=201)


@api('GET', acces='moderateur')
def telecharger_rapport(request, pk):
    """PDF archivé (stockage privé, jamais servi par /media/)."""
    r = get_object_or_404(RapportPDF, pk=pk)
    if not r.fichier_pdf:
        return erreur("Le fichier PDF de ce rapport est introuvable.", 404, 'introuvable')
    return FileResponse(
        r.fichier_pdf.open('rb'),
        content_type='application/pdf',
        as_attachment=True,
        filename=f"rapport_{r.type_rapport}_{r.periode_debut}.pdf",
    )


# ==========================================
# COMPTES UTILISATEURS (administrateurs)
# ==========================================

def peut_gerer(demandeur, cible):
    """
    Un superutilisateur ne peut être modifié ou désactivé que par un
    autre superutilisateur.
    """
    return not cible.is_superuser or demandeur.is_superuser


@api('GET', acces='administrateur')
def utilisateurs(request):
    liste = Utilisateur.objects.select_related('role').annotate(
        nb_signalements=Count(
            'signalements', filter=Q(signalements__date_suppression__isnull=True)
        )
    ).order_by('-date_creation')

    recherche = request.GET.get('recherche', '').strip()
    if recherche:
        liste = liste.filter(Q(username__icontains=recherche) | Q(email__icontains=recherche))
    role = request.GET.get('role', '')
    if role == 'Citoyen':
        liste = liste.filter(Q(role__isnull=True, is_superuser=False) | Q(role__nom='Citoyen'))
    elif role == 'Administrateur':
        liste = liste.filter(Q(role__nom='Administrateur') | Q(is_superuser=True))
    elif role:
        liste = liste.filter(role__nom=role)
    actif = request.GET.get('actif', '')
    if actif in ('1', '0'):
        liste = liste.filter(is_active=actif == '1')

    page, pagination = paginer(request, liste, UTILISATEURS_PAR_PAGE)
    return JsonResponse({
        'resultats': [ser.utilisateur_gestion(u) for u in page],
        'pagination': pagination,
        'compteurs': {
            'total': Utilisateur.objects.count(),
            'actifs': Utilisateur.objects.filter(is_active=True).count(),
            'non_confirmes': Utilisateur.objects.filter(email_verifie=False).count(),
        },
    })


@api('GET', 'POST', acces='administrateur')
def utilisateur(request, pk):
    cible = get_object_or_404(
        Utilisateur.objects.select_related('role').annotate(
            nb_signalements=Count(
                'signalements', filter=Q(signalements__date_suppression__isnull=True)
            )
        ),
        pk=pk,
    )
    if request.method == 'GET':
        return JsonResponse(ser.utilisateur_gestion(cible))

    if not peut_gerer(request.user, cible):
        return erreur("Seul un superutilisateur peut modifier ce compte.", 403, 'interdit')
    form = ModifierUtilisateurForm(request.POST, request.FILES, instance=cible)
    if not form.is_valid():
        return erreurs_formulaire(form)
    form.save()
    cible.refresh_from_db()
    cible.nb_signalements = Signalement.objects.filter(utilisateur=cible).count()
    return JsonResponse(ser.utilisateur_gestion(cible))


@api('POST', acces='administrateur')
def activation_compte(request, pk):
    """Désactive ou réactive un compte (jamais de suppression définitive)."""
    cible = get_object_or_404(Utilisateur, pk=pk)
    actif = bool(donnees(request).get('actif'))
    if cible == request.user and not actif:
        return erreur("Vous ne pouvez pas désactiver votre propre compte.", 400, 'soi_meme')
    if not peut_gerer(request.user, cible):
        return erreur("Seul un superutilisateur peut gérer ce compte.", 403, 'interdit')
    cible.is_active = actif
    cible.save(update_fields=['is_active'])
    cible.nb_signalements = Signalement.objects.filter(utilisateur=cible).count()
    return JsonResponse(ser.utilisateur_gestion(cible))
