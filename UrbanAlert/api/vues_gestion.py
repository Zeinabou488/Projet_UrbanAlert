# ==========================================
# API : ESPACE DE GESTION
# Agents d'un service : tableau de bord, file de traitement, statistiques,
# rapports et délais de LEUR catégorie ; lecture seule sur les autres.
# Administrateur général : tout, plus les comptes et les services.
# Les règles métier (droits, workflow, notifications) sont dans
# moderation/services.py.
# ==========================================

from datetime import timedelta

from django.core.files.base import ContentFile
from django.db.models import Avg, Count, F, Q
from django.db.models.functions import TruncDate, TruncMonth
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import formats, timezone

from interactions.models import Commentaire
from localisation.models import Commune
from moderation.models import ActionModeration
from moderation.services import (
    ActionRefusee,
    PHOTOS_APRES_MAX,
    changer_statut,
    marquer_doublon,
    marquer_exemplaire,
    masquer_commentaire as masquer,
    moderer,
    modifier_priorite,
    peut_trancher,
    transferer,
    trancher_contestation,
)
from moderation.degats import enregistrer_suivi, masquer_reponse, publier_video, repondre as repondre_service
from rapports.models import RapportPDF
from rapports.pdf_generator import generer_pdf_rapport
from signalements.forms import FiltreSignalementForm, TAILLE_MAX_PHOTO_MO, DIMENSION_MAX_PHOTO
from signalements.models import (
    PRIORITES,
    STATUT_EN_ATTENTE,
    STATUT_EN_COURS,
    STATUT_REJETE,
    STATUT_RESOLU,
    CategorieProbleme,
    ReponseService,
    Signalement,
    SousCategorie,
    StatutSignalement,
    taux_resolution,
)
from signalements.dossier import generer_dossier
from UrbanAlert.images import valider_et_optimiser_image
from utilisateurs.forms import CreationCompteForm, ModifierUtilisateurForm
from utilisateurs.models import ROLE_ADMINISTRATEUR, ROLE_AGENT, Utilisateur
from django.core.exceptions import ValidationError
from . import serialiseurs as ser
from .outils import api, booleen, donnees, erreur, erreurs_formulaire, paginer
from .vues_publiques import (
    VIDE,
    avec_details,
    compter_par_categorie,
    dans_la_zone,
    filtrer_categories,
    indicateurs,
    points_de_carte,
    regrouper,
    zone_demandee,
)


SIGNALEMENTS_PAR_PAGE = 20
UTILISATEURS_PAR_PAGE = 25
DUREES_RAPPORT = {'hebdomadaire': 7, 'mensuel': 30}


def perimetre(utilisateur):
    """Signalements que ce compte traite (sa catégorie, ou tout pour l'administrateur)."""
    return Signalement.objects.gerables_par(utilisateur)


def service_de(utilisateur):
    """Catégorie de l'agent, ou None pour l'administrateur général."""
    return utilisateur.service if utilisateur.est_agent else None


def compteurs_statuts(signalements):
    return signalements.aggregate(
        total=Count('id'),
        en_attente=Count('id', filter=Signalement.filtre_statut(STATUT_EN_ATTENTE)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        resolus=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        rejetes=Count('id', filter=Signalement.filtre_statut(STATUT_REJETE)),
        en_retard=Count('id', filter=Q(
            statut__code__in=(STATUT_EN_ATTENTE, STATUT_EN_COURS),
            date_echeance__lt=timezone.now(),
        )),
    )


def actions_possibles(signalement):
    """Ce que le service peut faire sur ce signalement (workflow)."""
    statuts = {s.code: s for s in StatutSignalement.objects.all()}
    return {
        'statuts_proposes': [
            ser.statut(statuts[code]) for code in signalement.statuts_proposes if code in statuts
        ],
        'note_obligatoire': signalement.note_obligatoire,
        'rejet_possible': signalement.peut_passer_a(STATUT_REJETE),
        # Conduite dangereuse (lot 4 bis) : rien à photographier, une note explique la suite donnée
        'photo_apres_requise': (
            not signalement.sous_categorie.sans_reparation
            and not signalement.photos.filter(moment='apres').exists()
        ),
        'sans_reparation': signalement.sous_categorie.sans_reparation,
        'modifiable': not signalement.est_clos,
    }


def journal_visible(utilisateur):
    actions = ActionModeration.objects.select_related('admin')
    if utilisateur.est_administrateur:
        return actions
    return actions.filter(signalement__sous_categorie__categorie_id=utilisateur.service_id)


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


def resume(s, utilisateur):
    return {
        **ser.resume_signalement(s, identite=utilisateur.est_administrateur),
        'peut_agir': utilisateur.peut_gerer(s),
    }


# ==========================================
# TABLEAU DE BORD
# ==========================================

@api('GET', acces='gestionnaire')
def tableau_de_bord(request):
    utilisateur = request.user
    base = perimetre(utilisateur)
    aujourd_hui = timezone.localdate()
    maintenant = timezone.now()
    compteurs = compteurs_statuts(base)
    urgences = base.urgences_ouvertes()

    # Signalements reçus chaque jour sur les 14 derniers jours
    debut = aujourd_hui - timedelta(days=13)
    par_jour = dict(
        base.filter(date_creation__date__gte=debut)
        .annotate(jour=TruncDate('date_creation'))
        .values_list('jour')
        .annotate(nb=Count('id'))
        .order_by()
    )
    quatorze_jours = [
        {'date': (debut + timedelta(days=i)).isoformat(), 'nb': par_jour.get(debut + timedelta(days=i), 0)}
        for i in range(14)
    ]

    par_commune = dict(
        base.values_list('quartier__commune').annotate(nb=Count('id')).order_by()
    )
    service = service_de(utilisateur)

    reponse = {
        'service': ser.categorie(service) if service else None,
        'compteurs': {
            **compteurs,
            'aujourd_hui': base.filter(date_creation__date=aujourd_hui).count(),
            'urgences': urgences.count(),
            'contestations': base.filter(conteste=True).count(),
            'echeance_7_jours': base.ouverts().filter(
                date_echeance__gte=maintenant, date_echeance__lt=maintenant + timedelta(days=7)
            ).count(),
            'taux_resolution': taux_resolution(
                compteurs['resolus'], compteurs['total'] - compteurs['rejetes']
            ),
            'a_traiter': compteurs['en_attente'],
            'utilisateurs_actifs': (
                Utilisateur.objects.filter(is_active=True).count()
                if utilisateur.est_administrateur else None
            ),
        },
        'quatorze_jours': quatorze_jours,
        'urgences': [
            resume(s, utilisateur)
            for s in avec_details(urgences).order_by('date_echeance', '-date_creation')[:5]
        ],
        'retards': [
            resume(s, utilisateur)
            for s in avec_details(base.en_retard(maintenant)).order_by('date_echeance')[:6]
        ],
        # Résolutions contestées par un habitant, photo à l'appui (lot 3)
        'contestations': [
            resume(s, utilisateur)
            for s in avec_details(base.filter(conteste=True)).order_by('date_resolution')[:6]
        ],
        'derniers': [
            resume(s, utilisateur)
            for s in avec_details(base).order_by('-date_creation')[:8]
        ],
        'par_commune': sorted(
            [{'id': c.pk, 'nom': c.nom, 'nb': par_commune.get(c.pk, 0)} for c in Commune.objects.all()],
            key=lambda c: (-c['nb'], c['nom']),
        ),
        'journal': [action(a) for a in journal_visible(utilisateur)[:6]],
    }
    if utilisateur.est_administrateur:
        # Vue d'ensemble des 9 services pour l'administrateur général
        mesures = indicateurs('sous_categorie__categorie', Signalement.objects.exclude(
            statut__code=STATUT_REJETE
        ))
        agents = dict(
            Utilisateur.objects.filter(role__nom=ROLE_AGENT, is_active=True, service__isnull=False)
            .values_list('service').annotate(nb=Count('id')).order_by()
        )
        reponse['services'] = [
            {**ser.categorie(c), **mesures.get(c.pk, VIDE), 'agents': agents.get(c.pk, 0)}
            for c in CategorieProbleme.objects.all()
        ]
    return JsonResponse(reponse)


# ==========================================
# TRAITEMENT DES SIGNALEMENTS
# ==========================================

@api('GET', acces='gestionnaire')
def signalements(request):
    """
    File de traitement. Par défaut : les signalements du service.
    ?perimetre=tous : aussi ceux des autres services, en lecture seule.
    """
    utilisateur = request.user
    form = FiltreSignalementForm(request.GET)
    if not form.is_valid():
        return erreurs_formulaire(form, "Un des filtres est invalide.")
    if request.GET.get('perimetre') == 'tous':
        source = Signalement.objects.visibles_par(utilisateur)
    else:
        source = perimetre(utilisateur)
    resultats = form.filtrer(source)
    resultats = form.ordonner(
        avec_details(resultats), par_defaut=('-est_urgence', 'date_echeance', '-date_creation')
    )
    page, pagination = paginer(request, resultats, SIGNALEMENTS_PAR_PAGE)
    return JsonResponse({
        'resultats': [
            {
                **resume(s, utilisateur),
                'actions': actions_possibles(s) if utilisateur.peut_gerer(s) else None,
            }
            for s in page
        ],
        'pagination': pagination,
        # Compteurs des onglets : sur le périmètre affiché (mon service ou tous)
        'compteurs': compteurs_statuts(source),
    })


# ==========================================
# CARTE DE GESTION
# ==========================================

def filtrer_etat(signalements, etat):
    """État choisi sur la carte de gestion (par défaut : les ouverts)."""
    if etat == 'tous':
        return signalements
    if etat in (STATUT_EN_ATTENTE, STATUT_EN_COURS, STATUT_RESOLU, STATUT_REJETE):
        return signalements.filter(statut__code=etat)
    if etat == 'retard':
        return signalements.en_retard()
    if etat == 'urgences':
        return signalements.urgences_ouvertes()
    if etat == 'contestes':
        # Résolutions contestées par un habitant, à trancher
        return signalements.filter(conteste=True)
    return signalements.ouverts()


@api('GET', acces='gestionnaire')
def carte(request):
    """
    Carte de travail des services : signalements du service (ou de tous les
    services en lecture seule avec ?perimetre=tous), dans la zone affichée.
    ?etat=ouverts|en_attente|en_cours|retard|urgences|contestes|resolu|rejete|tous,
    filtres de la file (?sous_categorie=, ?priorite=, ?commune=...) et
    ?categories=1,4 comme la carte publique. Contrairement à la carte
    publique, on y voit aussi les rejetés et les sous-catégories sensibles
    de son service, la priorité, l'échéance et le retard.
    """
    utilisateur = request.user
    form = FiltreSignalementForm(request.GET)
    if not form.is_valid():
        return erreurs_formulaire(form, "Un des filtres est invalide.")
    if request.GET.get('perimetre') == 'tous':
        source = Signalement.objects.visibles_par(utilisateur)
    else:
        source = perimetre(utilisateur)
    zone = zone_demandee(request)
    dans_zone = dans_la_zone(form.filtrer(source), zone)

    # Compteurs des puces d'état : dans la zone, avec les catégories cochées
    maintenant = timezone.now()
    compteurs = filtrer_categories(request, dans_zone).aggregate(
        tous=Count('id'),
        ouverts=Count('id', filter=~Q(statut__code__in=(STATUT_RESOLU, STATUT_REJETE))),
        en_attente=Count('id', filter=Signalement.filtre_statut(STATUT_EN_ATTENTE)),
        en_cours=Count('id', filter=Signalement.filtre_statut(STATUT_EN_COURS)),
        retard=Count('id', filter=Q(
            statut__code__in=(STATUT_EN_ATTENTE, STATUT_EN_COURS), date_echeance__lt=maintenant,
        )),
        urgences=Count('id', filter=Q(est_urgence=True) & ~Q(statut__code__in=(STATUT_RESOLU, STATUT_REJETE))),
        resolu=Count('id', filter=Signalement.filtre_statut(STATUT_RESOLU)),
        rejete=Count('id', filter=Signalement.filtre_statut(STATUT_REJETE)),
        contestes=Count('id', filter=Q(conteste=True)),
    )

    selon_etat = filtrer_etat(dans_zone, request.GET.get('etat', 'ouverts'))
    par_categorie = compter_par_categorie(selon_etat)
    ids_points, groupes, total = regrouper(filtrer_categories(request, selon_etat), zone['zoom'])
    return JsonResponse({
        'points': [ser.point_gestion(s, utilisateur) for s in points_de_carte(ids_points)],
        'groupes': groupes,
        'total': total,
        'par_categorie': par_categorie,
        'compteurs': compteurs,
    })


def charger(request, pk):
    """Signalement visible par ce compte (les autres services : lecture seule)."""
    return get_object_or_404(
        avec_details(Signalement.objects.visibles_par(request.user)), pk=pk
    )


def contact_visible(utilisateur, signalement):
    """
    Coordonnées de l'auteur : jamais celles d'un auteur anonyme pour un
    agent ; jamais pour un service qui ne traite pas ce signalement.
    """
    return (
        signalement.utilisateur is not None and utilisateur.peut_gerer(signalement)
        and (utilisateur.est_administrateur or not signalement.est_anonyme)
    )


def detail_gestion(request, signalement):
    utilisateur = request.user
    peut_gerer = utilisateur.peut_gerer(signalement)
    identite = utilisateur.est_administrateur
    auteur = signalement.utilisateur
    montrer_contact = contact_visible(utilisateur, signalement)
    reponse = {
        **ser.detail_signalement(signalement, utilisateur, gestion=peut_gerer, identite=identite),
        'peut_agir': peut_gerer,
        'contact': (
            {'username': auteur.username, 'email': auteur.email, 'telephone': auteur.telephone or ''}
            if montrer_contact else None
        ),
        'actions': actions_possibles(signalement) if peut_gerer else None,
        'journal': (
            [action(a) for a in ActionModeration.objects.filter(signalement=signalement).select_related('admin')]
            if peut_gerer else []
        ),
        # Réponses des habitants à « Est-ce vraiment réparé ? » (dernier tour d'abord)
        'verifications': [
            ser.verification_gestion(v, signalement, identite)
            for v in signalement.verifications.select_related('utilisateur', 'decide_par')
            .order_by('-resolution_du', 'date', 'id')
        ] if peut_gerer else [],
        'peut_trancher': signalement.conteste and peut_trancher(utilisateur, signalement),
        # Lot 4 bis : l'administrateur général masque une réponse du service
        'peut_masquer_reponses': utilisateur.est_administrateur,
    }
    return JsonResponse(reponse)


@api('GET', acces='gestionnaire')
def signalement(request, pk):
    return detail_gestion(request, charger(request, pk))


def photos_envoyees(request):
    """Photos « après » envoyées avec le passage à « résolu » (vérifiées et nettoyées)."""
    fichiers = request.FILES.getlist('photos')
    if len(fichiers) > PHOTOS_APRES_MAX:
        raise ActionRefusee(f"{PHOTOS_APRES_MAX} photos au maximum.")
    try:
        return [
            valider_et_optimiser_image(f, TAILLE_MAX_PHOTO_MO, DIMENSION_MAX_PHOTO) for f in fichiers
        ]
    except ValidationError as e:
        raise ActionRefusee(e.messages[0])


@api('POST', acces='gestionnaire')
def statut(request, pk):
    """Nouveau statut ; « résolu » exige une photo des travaux terminés."""
    signalement = charger(request, pk)
    corps = donnees(request)
    changer_statut(
        signalement, str(corps.get('statut', '')), str(corps.get('note', '')),
        request.user, photos_apres=photos_envoyees(request),
    )
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def contestation(request, pk):
    """Le service tranche une contestation : « confirmer » (rouvert, +10) ou « refuser »."""
    signalement = charger(request, pk)
    corps = donnees(request)
    trancher_contestation(signalement, str(corps.get('decision', '')), str(corps.get('motif', '')), request.user)
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def exemplaire(request, pk):
    """Signalement jugé exemplaire (ou plus) : +5 points pour l'auteur à la résolution."""
    signalement = charger(request, pk)
    corps = donnees(request)
    marquer_exemplaire(signalement, booleen(corps.get('exemplaire'), 'exemplaire'), request.user)
    return detail_gestion(request, charger(request, pk))


# ------------------------------------------
# Lot 4 bis : dégâts causés par un tiers
# ------------------------------------------

@api('POST', acces='gestionnaire')
def suivi(request, pk):
    """Suivi « casseur-payeur » du responsable ; l'identification rapporte +10 à l'auteur."""
    signalement = charger(request, pk)
    corps = donnees(request)
    enregistrer_suivi(signalement, {
        'responsable_identifie': booleen(corps.get('responsable_identifie'), 'responsable_identifie'),
        'vehicule_immobilise': booleen(corps.get('vehicule_immobilise'), 'vehicule_immobilise'),
        'reparation_payee': booleen(corps.get('reparation_payee'), 'reparation_payee'),
        'proces_verbal': str(corps.get('proces_verbal') or ''),
        'montant_prejudice': corps.get('montant_prejudice'),
        'note': str(corps.get('note') or ''),
    }, request.user)
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def video_publique(request, pk):
    """L'agent valide la vidéo (visible de tous) ou la retire du public."""
    signalement = charger(request, pk)
    publier_video(signalement, booleen(donnees(request).get('publique'), 'publique'), request.user)
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def reponse_service(request, pk):
    """Réponse officielle du service, visible de tous sur la fiche."""
    signalement = charger(request, pk)
    repondre_service(signalement, str(donnees(request).get('texte') or ''), request.user)
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='administrateur')
def masquage_reponse(request, pk):
    """L'administrateur général masque (ou rétablit) une réponse du service."""
    reponse = get_object_or_404(ReponseService, pk=pk)
    corps = donnees(request)
    masquer_reponse(
        reponse, booleen(corps.get('masquee', True), 'masquee'), str(corps.get('motif') or ''), request.user,
    )
    return detail_gestion(request, charger(request, reponse.signalement_id))


@api('GET', acces='gestionnaire')
def dossier(request, pk):
    """Dossier PDF du signalement, à transmettre (service concerné et administration)."""
    signalement = charger(request, pk)
    if not request.user.peut_gerer(signalement):
        return erreur("Seul le service qui traite ce signalement peut établir son dossier.", 403, 'hors_service')
    contenu = generer_dossier(
        signalement, contact_visible(request.user, signalement), request.user.est_administrateur,
    )
    reponse = HttpResponse(contenu, content_type='application/pdf')
    reponse['Content-Disposition'] = f'attachment; filename="dossier-signalement-{signalement.pk}.pdf"'
    return reponse


@api('POST', acces='gestionnaire')
def priorite(request, pk):
    signalement = charger(request, pk)
    corps = donnees(request)
    modifier_priorite(
        signalement, str(corps.get('priorite', '')),
        booleen(corps.get('urgence'), 'urgence'), request.user,
    )
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def transfert(request, pk):
    signalement = charger(request, pk)
    corps = donnees(request)
    transferer(signalement, corps.get('sous_categorie'), str(corps.get('motif', '')), request.user)
    nouveau = Signalement.objects.visibles_par(request.user).filter(pk=pk).exists()
    if not nouveau:
        return JsonResponse({'transfere': True})
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def doublon(request, pk):
    signalement = charger(request, pk)
    marquer_doublon(signalement, donnees(request).get('original'), request.user)
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def moderation(request, pk):
    signalement = charger(request, pk)
    corps = donnees(request)
    action_demandee = str(corps.get('action', ''))
    moderer(signalement, action_demandee, str(corps.get('motif', '')), request.user)
    if action_demandee == 'suppression':
        return JsonResponse({'supprime': True})
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def masquer_commentaire(request, pk):
    """Masque (ou rétablit) un commentaire ; l'action est journalisée."""
    commentaire = get_object_or_404(
        Commentaire.objects.select_related('signalement__sous_categorie', 'utilisateur'), pk=pk
    )
    corps = donnees(request)
    masquer(
        commentaire, booleen(corps.get('masque', True), 'masque'),
        str(corps.get('motif', '')), request.user,
    )
    return JsonResponse(ser.commentaire(
        commentaire, request.user, gestion=True, identite=request.user.est_administrateur
    ))


# ==========================================
# DÉLAIS CIBLES ET PRIORITÉS DE DÉPART
# L'administrateur général règle toutes les catégories, chaque service
# règle la sienne. Un changement vaut pour les signalements à venir.
# ==========================================

def categories_reglables(utilisateur):
    categories = CategorieProbleme.objects.prefetch_related('sous_categories')
    if utilisateur.est_administrateur:
        return categories
    return categories.filter(pk=utilisateur.service_id)


@api('GET', acces='gestionnaire')
def delais(request):
    ouverts = dict(
        Signalement.objects.ouverts().values_list('sous_categorie').annotate(nb=Count('id')).order_by()
    )
    retards = dict(
        Signalement.objects.en_retard().values_list('sous_categorie').annotate(nb=Count('id')).order_by()
    )
    return JsonResponse({
        'peut_changer_sensible': request.user.est_administrateur,
        'categories': [
            {
                **ser.categorie(c),
                'sous_categories': [
                    {
                        **ser.sous_categorie(s),
                        'ouverts': ouverts.get(s.pk, 0),
                        'en_retard': retards.get(s.pk, 0),
                    }
                    for s in c.sous_categories.order_by('ordre', 'nom')
                ],
            }
            for c in categories_reglables(request.user)
        ],
    })


@api('POST', acces='gestionnaire')
def delai(request, pk):
    sous_categorie = get_object_or_404(SousCategorie.objects.select_related('categorie'), pk=pk)
    utilisateur = request.user
    if not utilisateur.est_administrateur and sous_categorie.categorie_id != utilisateur.service_id:
        return erreur("Cette sous-catégorie relève d'un autre service.", 403, 'hors_service')

    corps = donnees(request)
    try:
        jours = int(corps.get('delai_jours'))
    except (TypeError, ValueError):
        jours = 0
    if not 1 <= jours <= 365:
        return erreur("Délai invalide.", 400, champs={'delai_jours': ["Entre 1 et 365 jours."]})
    priorite_defaut = str(corps.get('priorite_defaut', sous_categorie.priorite_defaut))
    if priorite_defaut not in dict(PRIORITES):
        return erreur("Priorité inconnue.", 400, champs={'priorite_defaut': ["Priorité inconnue."]})

    sous_categorie.delai_jours = jours
    sous_categorie.priorite_defaut = priorite_defaut
    if utilisateur.est_administrateur and 'sensible' in corps:
        sous_categorie.sensible = booleen(corps.get('sensible'), 'sensible')
    sous_categorie.save()
    return JsonResponse(ser.sous_categorie(sous_categorie))


# ==========================================
# STATISTIQUES (du service, ou de toute la ville pour l'administrateur)
# ==========================================

@api('GET', acces='gestionnaire')
def statistiques(request):
    utilisateur = request.user
    tous = perimetre(utilisateur)
    compteurs = compteurs_statuts(tous)
    service = service_de(utilisateur)

    if service is not None:
        repartition = [
            {'id': s.pk, 'nom': s.nom, 'couleur': service.couleur, 'icone': service.icone,
             'service': service.service, 'nb': s.nb}
            for s in SousCategorie.objects.filter(categorie=service).annotate(
                nb=Count('signalements', filter=Q(signalements__date_suppression__isnull=True))
            ).filter(nb__gt=0).order_by('-nb', 'ordre')
        ]
    else:
        repartition = [
            {**ser.categorie(c), 'nb': c.nb}
            for c in CategorieProbleme.objects.annotate(
                nb=Count(
                    'sous_categories__signalements',
                    filter=Q(sous_categories__signalements__date_suppression__isnull=True),
                )
            ).order_by('-nb', 'ordre')
        ]

    par_commune = indicateurs('quartier__commune', tous)
    communes = sorted(
        [
            {
                'id': c.pk, 'nom': c.nom, 'nb': par_commune.get(c.pk, VIDE)['total'],
                'resolus': par_commune.get(c.pk, VIDE)['resolus'],
                'taux_resolution': par_commune.get(c.pk, VIDE)['taux_resolution'],
                'en_retard': par_commune.get(c.pk, VIDE)['en_retard'],
            }
            for c in Commune.objects.all()
        ],
        key=lambda c: (-c['nb'], c['nom']),
    )

    mensuel = (
        tous.annotate(mois=TruncMonth('date_creation'))
        .values('mois')
        .annotate(nb=Count('id'), resolus=Count('id', filter=Q(statut__code=STATUT_RESOLU)))
        .order_by('mois')
    )

    resolus = tous.filter(statut__code=STATUT_RESOLU)
    delai = resolus.filter(date_resolution__isnull=False).aggregate(
        moyen=Avg(F('date_resolution') - F('date_creation'))
    )['moyen']
    avec_echeance = resolus.filter(date_echeance__isnull=False)
    dans_les_delais = avec_echeance.filter(date_resolution__lte=F('date_echeance')).count()

    top = avec_details(tous).order_by('-nb_votes', '-date_creation')[:8]

    return JsonResponse({
        'service': ser.categorie(service) if service else None,
        'compteurs': {
            **compteurs,
            'taux_resolution': taux_resolution(
                compteurs['resolus'], compteurs['total'] - compteurs['rejetes']
            ),
            'delai_moyen_jours': round(delai.total_seconds() / 86400, 1) if delai else None,
            'respect_des_delais': (
                round(dans_les_delais / avec_echeance.count() * 100) if avec_echeance.exists() else None
            ),
            'urgences': tous.urgences_ouvertes().count(),
        },
        'repartition_par': 'sous_categorie' if service else 'categorie',
        'par_categorie': repartition,
        'par_commune': communes,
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
        'plus_confirmes': [resume(s, utilisateur) for s in top],
    })


# ==========================================
# RAPPORTS PDF (du service, ou généraux pour l'administrateur)
# ==========================================

def rapport(r):
    return {
        'id': r.pk,
        'type': r.type_rapport,
        'libelle': r.get_type_rapport_display(),
        'periode_debut': r.periode_debut.isoformat(),
        'periode_fin': r.periode_fin.isoformat(),
        'service': ser.categorie(r.categorie) if r.categorie_id else None,
        'genere_par': r.genere_par.username if r.genere_par_id else None,
        'date_generation': ser.date_iso(r.date_generation),
        'disponible': bool(r.fichier_pdf),
    }


def rapports_visibles(utilisateur):
    liste = RapportPDF.objects.select_related('genere_par', 'categorie')
    if utilisateur.est_administrateur:
        return liste
    return liste.filter(categorie_id=utilisateur.service_id)


@api('GET', 'POST', acces='gestionnaire')
def rapports(request):
    if request.method == 'GET':
        return JsonResponse({'resultats': [rapport(r) for r in rapports_visibles(request.user)]})

    type_rapport = str(donnees(request).get('type_rapport', ''))
    if type_rapport not in DUREES_RAPPORT:
        return erreur("Type de rapport inconnu.", 400, champs={'type_rapport': ["Choisissez hebdomadaire ou mensuel."]})

    service = service_de(request.user)
    fin = timezone.localdate()
    debut = fin - timedelta(days=DUREES_RAPPORT[type_rapport])
    contenu = generer_pdf_rapport(type_rapport, debut, fin, categorie=service)
    nouveau = RapportPDF(
        type_rapport=type_rapport, periode_debut=debut, periode_fin=fin,
        genere_par=request.user, categorie=service,
    )
    prefixe = f"rapport_{service.pk}_" if service else "rapport_"
    nouveau.fichier_pdf.save(f"{prefixe}{type_rapport}_{debut}_{fin}.pdf", ContentFile(contenu))
    return JsonResponse(rapport(nouveau), status=201)


@api('GET', acces='gestionnaire')
def telecharger_rapport(request, pk):
    """PDF archivé (stockage privé, jamais servi par /media/)."""
    r = get_object_or_404(rapports_visibles(request.user), pk=pk)
    if not r.fichier_pdf:
        return erreur("Le fichier PDF de ce rapport est introuvable.", 404, 'introuvable')
    return FileResponse(
        r.fichier_pdf.open('rb'),
        content_type='application/pdf',
        as_attachment=True,
        filename=f"rapport_{r.type_rapport}_{r.periode_debut}.pdf",
    )


# ==========================================
# COMPTES UTILISATEURS (administrateur général)
# ==========================================

def peut_gerer_compte(demandeur, cible):
    """
    Un superutilisateur ne peut être modifié ou désactivé que par un
    autre superutilisateur.
    """
    return not cible.is_superuser or demandeur.is_superuser


def comptes():
    return Utilisateur.objects.select_related('role', 'service').annotate(
        nb_signalements=Count(
            'signalements', filter=Q(signalements__date_suppression__isnull=True)
        )
    )


@api('GET', 'POST', acces='administrateur')
def utilisateurs(request):
    if request.method == 'POST':
        return creer_compte(request)

    liste = comptes().order_by('-date_creation')
    recherche = request.GET.get('recherche', '').strip()
    if recherche:
        liste = liste.filter(Q(username__icontains=recherche) | Q(email__icontains=recherche))
    role = request.GET.get('role', '')
    if role == 'Citoyen':
        liste = liste.filter(Q(role__isnull=True, is_superuser=False) | Q(role__nom='Citoyen'))
    elif role == ROLE_ADMINISTRATEUR:
        liste = liste.filter(Q(role__nom=ROLE_ADMINISTRATEUR) | Q(is_superuser=True))
    elif role:
        liste = liste.filter(role__nom=role)
    service = request.GET.get('service', '')
    if service.isdigit():
        liste = liste.filter(service_id=int(service))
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
            'agents': Utilisateur.objects.filter(role__nom=ROLE_AGENT, is_active=True).count(),
            'non_confirmes': Utilisateur.objects.filter(email_verifie=False).count(),
        },
    })


def creer_compte(request):
    """
    L'administrateur général crée un compte (typiquement l'agent d'un
    service) avec un mot de passe initial qu'il transmet à l'agent.
    """
    form = CreationCompteForm(donnees(request))
    if not form.is_valid():
        return erreurs_formulaire(form)
    if form.cleaned_data['role'].nom == ROLE_ADMINISTRATEUR and not request.user.is_superuser:
        return erreur(
            "Seul un superutilisateur peut créer un autre administrateur.", 403, 'interdit'
        )
    nouveau = form.save()
    return JsonResponse(ser.utilisateur_gestion(comptes().get(pk=nouveau.pk)), status=201)


@api('GET', 'POST', acces='administrateur')
def utilisateur(request, pk):
    cible = get_object_or_404(comptes(), pk=pk)
    if request.method == 'GET':
        return JsonResponse(ser.utilisateur_gestion(cible))

    if not peut_gerer_compte(request.user, cible):
        return erreur("Seul un superutilisateur peut modifier ce compte.", 403, 'interdit')
    form = ModifierUtilisateurForm(request.POST, request.FILES, instance=cible)
    if not form.is_valid():
        return erreurs_formulaire(form)
    role = form.cleaned_data.get('role')
    nom_role = role.nom if role else None
    if cible.pk == request.user.pk and not cible.is_superuser and nom_role != ROLE_ADMINISTRATEUR:
        return erreur(
            "Vous ne pouvez pas retirer votre propre rôle d'administrateur.", 400, 'soi_meme'
        )
    if nom_role == ROLE_ADMINISTRATEUR and not request.user.is_superuser and cible.role_id != role.pk:
        return erreur(
            "Seul un superutilisateur peut nommer un administrateur.", 403, 'interdit'
        )
    form.save()
    return JsonResponse(ser.utilisateur_gestion(comptes().get(pk=pk)))


@api('POST', acces='administrateur')
def activation_compte(request, pk):
    """Désactive ou réactive un compte (jamais de suppression définitive)."""
    cible = get_object_or_404(Utilisateur, pk=pk)
    actif = booleen(donnees(request).get('actif'), 'actif')
    if cible == request.user and not actif:
        return erreur("Vous ne pouvez pas désactiver votre propre compte.", 400, 'soi_meme')
    if not peut_gerer_compte(request.user, cible):
        return erreur("Seul un superutilisateur peut gérer ce compte.", 403, 'interdit')
    cible.is_active = actif
    cible.save(update_fields=['is_active'])
    return JsonResponse(ser.utilisateur_gestion(comptes().get(pk=pk)))
