# ==========================================
# API : ESPACE DE GESTION
# Lot 6, question Q18 :
# - agent d'un service : tableau de bord, file de traitement et carte de
#   SA catégorie ; prend un dossier, le fait passer en cours ou résolu,
#   dit « Je suis sur place » ; lecture seule sur les autres services ;
# - administrateur d'un service : en plus, ses agents, les rejets,
#   retraits, transferts, doublons, priorités, délais, statistiques,
#   rapports, missions et contestations ;
# - administrateur général : tout, plus les comptes et les services.
# Les règles métier (droits, workflow, notifications) sont dans
# moderation/services.py.
# ==========================================

from datetime import timedelta

from django.core.files.base import ContentFile
from django.db.models import Avg, Case, Count, F, IntegerField, Q, Value, When
from django.db.models.functions import TruncDate, TruncMonth
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import formats, timezone

from interactions.models import Commentaire
from localisation.models import Commune, Region
from moderation.models import ActionModeration
from moderation.services import (
    ActionInterdite,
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
    retenir_avis,
    trancher_contestation,
)
from moderation.degats import enregistrer_suivi, masquer_reponse, publier_video, repondre as repondre_service
from moderation.notes import peut_voir_notes
from moderation.models import ReponseType
from moderation.prise_en_charge import attribuer, distance_lisible, liberer_dossiers, proposer, repondre, sur_place
from moderation.services import STATUTS_AGENT, clore_reserve_aux_agents, journaliser_admin, nom_affiche, resolu_par
from points.services import NIVEAUX_VERIFIES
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
    HistoriqueStatut,
    ReponseService,
    Signalement,
    SousCategorie,
    StatutSignalement,
    taux_resolution,
)
from signalements.dossier import generer_dossier
from UrbanAlert.images import valider_et_optimiser_image
from utilisateurs.forms import AgentForm, CreationCompteForm, ModifierUtilisateurForm
from utilisateurs.models import ROLE_ADMIN_SERVICE, ROLE_ADMINISTRATEUR, ROLE_AGENT, ROLES_SERVICE, Role, Utilisateur
from utilisateurs.services import donner_mot_de_passe_provisoire, identifiant_libre, mot_de_passe_provisoire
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
    """Catégorie d'un membre de service, ou None pour l'administrateur général."""
    return utilisateur.service if utilisateur.est_membre_service else None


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


def statuts_permis(signalement, utilisateur):
    """
    Statuts proposés à ce compte. Un agent de terrain (lot 6) : en cours et
    résolu seulement ; il ne rouvre que ce qu'il a lui-même résolu.
    """
    codes = list(signalement.statuts_proposes)
    if utilisateur.responsable_de(signalement):
        # Lot 7 : « en cours » et « résolu » reviennent à l'agent
        if clore_reserve_aux_agents(signalement, utilisateur):
            return [c for c in codes if c not in STATUTS_AGENT]
        return codes
    if signalement.statut.code == STATUT_RESOLU and resolu_par(signalement) != utilisateur.pk:
        return []
    return [c for c in codes if c in STATUTS_AGENT]


def actions_possibles(signalement, utilisateur):
    """Ce que ce compte peut faire sur ce signalement (workflow et rôle)."""
    statuts = {s.code: s for s in StatutSignalement.objects.all()}
    return {
        'statuts_proposes': [
            ser.statut(statuts[code]) for code in statuts_permis(signalement, utilisateur) if code in statuts
        ],
        'note_obligatoire': signalement.note_obligatoire,
        # Rejeter, retirer, transférer, doublon, priorité : administrateur du service (Q18)
        'rejet_possible': signalement.peut_passer_a(STATUT_REJETE) and utilisateur.responsable_de(signalement),
        'administrer': utilisateur.responsable_de(signalement),
        # Lot 7 : l'administrateur confie, l'agent passe en cours puis résolu
        'clore_par_agent': clore_reserve_aux_agents(signalement, utilisateur),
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
    # Lot 8 : aussi les actions d'administration sur son service (comptes, annonces…)
    return actions.filter(
        Q(signalement__sous_categorie__categorie_id=utilisateur.service_id) | Q(categorie_id=utilisateur.service_id)
    )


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
        'peut_agir': utilisateur.peut_traiter(s),
        # Lot 6 : qui s'occupe du dossier ; auteur « signaleur vérifié »
        'prise_en_charge': ser.prise_en_charge(s),
        'auteur_verifie': ser.auteur_verifie(s),
        # Lot 6 bis : proposé à un agent, refusé ; notes de l'équipe
        'proposition': ser.proposition(s),
        'refus': ser.refus(s),
        'pour_moi': s.propose_a_id == utilisateur.pk,
        'nb_notes': getattr(s, 'nb_notes', 0) if utilisateur.du_service(s) else 0,
    }


def avec_tete_de_file(signalements):
    """
    Lot 6 : les signalements d'un « signaleur vérifié » (Gardien du
    quartier et au-delà, jamais anonymes) passent juste après les urgences.
    """
    return signalements.annotate(auteur_verifie=Case(
        When(est_anonyme=False, utilisateur__niveau__in=NIVEAUX_VERIFIES, then=Value(1)),
        default=Value(0), output_field=IntegerField(),
    ))


def libres(signalements):
    """Dossiers ouverts que personne n'a, ni proposés à un agent, ni refusés (lot 6 bis)."""
    return signalements.ouverts().filter(
        pris_en_charge_par__isnull=True, propose_a__isnull=True, refuse_par__isnull=True,
    )


def proposes(signalements, utilisateur):
    """Proposés à cet agent ; pour l'administrateur, tous ceux qui attendent une réponse."""
    if utilisateur.est_responsable:
        return signalements.ouverts().filter(propose_a__isnull=False)
    return signalements.ouverts().filter(propose_a=utilisateur)


def filtrer_dossier(signalements, dossier, utilisateur):
    """
    Lot 6 : « Mes dossiers » (miens), « Non pris en charge » (libres, encore
    ouverts) ou les dossiers d'un membre du service (son numéro).
    Lot 6 bis : « Proposés » (en attente d'une réponse d'agent) et
    « Refusés » (en attente de la décision de l'administrateur).
    """
    if dossier == 'miens':
        return signalements.filter(pris_en_charge_par=utilisateur)
    if dossier == 'libres':
        return libres(signalements)
    if dossier == 'proposes':
        return proposes(signalements, utilisateur)
    if dossier == 'refuses':
        return signalements.ouverts().filter(refuse_par__isnull=False)
    if dossier.isdigit():
        return signalements.filter(pris_en_charge_par_id=int(dossier))
    return signalements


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
    # Lot 11 : le total de chaque région, et la région de chaque commune
    par_region = dict(
        base.values_list('quartier__commune__region').annotate(nb=Count('id')).order_by()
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
        'par_region': [
            {**ser.region(r), 'nb': par_region.get(r.pk, 0)} for r in Region.objects.all()
        ],
        'par_commune': sorted(
            [
                {'id': c.pk, 'nom': c.nom, 'region': c.region_id, 'nb': par_commune.get(c.pk, 0)}
                for c in Commune.objects.all()
            ],
            key=lambda c: (-c['nb'], c['nom']),
        ),
        'journal': [action(a) for a in journal_visible(utilisateur)[:6]],
    }
    if utilisateur.est_membre_service:
        # Lot 6 : les dossiers que ce membre a pris en charge
        miens = base.ouverts().filter(pris_en_charge_par=utilisateur)
        reponse['mes_dossiers'] = {
            'ouverts': miens.count(),
            'en_retard': miens.filter(date_echeance__lt=maintenant).count(),
            'libres': libres(base).count(),
            # Lot 6 bis : proposés à cet agent, refusés en attente de décision
            'proposes': proposes(base, utilisateur).count(),
            'refuses': base.ouverts().filter(refuse_par__isnull=False).count() if utilisateur.est_admin_service else 0,
            'liste': [
                resume(s, utilisateur)
                for s in avec_details(miens).order_by('-est_urgence', 'date_echeance')[:6]
            ],
        }
    if utilisateur.est_admin_service:
        # Lot 6 : l'équipe du service, ses dossiers ouverts et ses retards
        reponse['equipe'] = [fiche_membre(m, avec_charge=True) for m in membres_du_service(utilisateur.service_id)]
    if utilisateur.est_administrateur:
        # Vue d'ensemble des 9 services pour l'administrateur général
        mesures = indicateurs('sous_categorie__categorie', Signalement.objects.exclude(
            statut__code=STATUT_REJETE
        ))
        agents = dict(
            # Lot 6 : administrateur et agents du service
            Utilisateur.objects.filter(role__nom__in=ROLES_SERVICE, is_active=True, service__isnull=False)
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
    dossier = request.GET.get('dossier', '')
    resultats = form.filtrer(filtrer_dossier(source, dossier, utilisateur))
    resultats = form.ordonner(
        avec_notes(avec_tete_de_file(avec_details(resultats))),
        par_defaut=('-est_urgence', '-auteur_verifie', 'date_echeance', '-date_creation'),
    )
    page, pagination = paginer(request, resultats, SIGNALEMENTS_PAR_PAGE)
    return JsonResponse({
        'resultats': [
            {
                **resume(s, utilisateur),
                'actions': actions_possibles(s, utilisateur) if utilisateur.peut_traiter(s) else None,
                'peut_prendre': peut_prendre(s, utilisateur),
            }
            for s in page
        ],
        'pagination': pagination,
        # Compteurs des onglets : sur le périmètre affiché (mon service ou
        # tous) et le choix de dossiers (tous, les miens, les libres)
        'compteurs': {
            **compteurs_statuts(filtrer_dossier(source, dossier, utilisateur)),
            'miens': source.filter(pris_en_charge_par=utilisateur).ouverts().count(),
            'libres': libres(source).count(),
            'proposes': proposes(source, utilisateur).count(),
            'refuses': source.ouverts().filter(refuse_par__isnull=False).count(),
        },
        # L'administrateur du service filtre par agent et confie des dossiers
        'membres': (
            [ser.membre_service(m) for m in membres_du_service(utilisateur.service_id)]
            if utilisateur.est_admin_service else []
        ),
        'agents': agents_avec_charge(utilisateur.service_id) if utilisateur.est_admin_service else [],
    })


def avec_notes(signalements):
    """Nombre de notes internes de chaque dossier (lot 6 bis)."""
    return signalements.annotate(nb_notes=Count('notes_internes', distinct=True))


def agents_du_service_actifs(categorie_id):
    """Agents actifs d'un service, à qui l'administrateur peut confier un dossier (lot 6 bis)."""
    return membres_du_service(categorie_id).filter(role__nom=ROLE_AGENT)


def agents_avec_charge(categorie_id, region_id=None):
    """
    Lot 7 : agents actifs avec leur charge (dossiers ouverts tenus, dont en
    retard, et dossiers proposés en attente de réponse), le moins chargé
    d'abord, pour que l'administrateur confie au bon agent.
    Lot 11 : pour un dossier (region_id), les agents de sa région d'abord.
    """
    agents = list(agents_du_service_actifs(categorie_id).select_related('role', 'quartier__commune__region'))
    ouverts = Signalement.objects.ouverts()

    def par_agent(qs, champ):
        return dict(qs.values_list(champ).annotate(nb=Count('id')).order_by())

    tenus = par_agent(ouverts.filter(pris_en_charge_par__in=agents), 'pris_en_charge_par')
    retards = par_agent(ouverts.filter(pris_en_charge_par__in=agents, date_echeance__lt=timezone.now()), 'pris_en_charge_par')
    proposes = par_agent(ouverts.filter(propose_a__in=agents), 'propose_a')
    liste = [
        {
            **ser.membre_service(a),
            'dossiers_ouverts': tenus.get(a.pk, 0),
            'en_retard': retards.get(a.pk, 0),
            'proposes': proposes.get(a.pk, 0),
            'moins_charge': False,
            'region': a.quartier.commune.region.nom if a.quartier_id else None,
            'meme_region': region_id is not None and a.quartier_id is not None
            and a.quartier.commune.region_id == region_id,
        }
        for a in agents
    ]
    liste.sort(key=lambda m: (not m['meme_region'], m['dossiers_ouverts'] + m['proposes'], m['en_retard'], m['nom']))
    if liste:
        liste[0]['moins_charge'] = True
    return liste


def membres_du_service(categorie_id):
    """Membres actifs d'un service : administrateurs puis agents, par nom."""
    return (
        Utilisateur.objects.filter(service_id=categorie_id, role__nom__in=ROLES_SERVICE, is_active=True)
        .select_related('role').order_by('role__nom', 'first_name', 'last_name', 'username')
    )


def peut_prendre(s, utilisateur):
    """
    « Je m'en occupe » : un agent du service, sur un dossier ouvert et libre
    (lot 6 bis : l'administrateur du service ne prend pas de dossier, il le
    confie).
    """
    return (
        utilisateur.est_agent and not s.est_clos and utilisateur.peut_traiter(s)
        and s.pris_en_charge_par_id != utilisateur.pk
    )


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
    service ; jamais pour un service qui ne traite pas ce signalement. Un
    agent (lot 6) ne les voit que pour les dossiers qu'il a pris en charge.
    """
    if signalement.utilisateur is None:
        return False
    if signalement.est_anonyme and not utilisateur.est_administrateur:
        return False
    return utilisateur.responsable_de(signalement) or (
        utilisateur.du_service(signalement) and signalement.pris_en_charge_par_id == utilisateur.pk
    )


def detail_gestion(request, signalement, **extra):
    utilisateur = request.user
    du_service = utilisateur.du_service(signalement)
    peut_agir = utilisateur.peut_traiter(signalement)
    responsable = utilisateur.responsable_de(signalement)
    identite = utilisateur.est_administrateur
    auteur = signalement.utilisateur
    montrer_contact = contact_visible(utilisateur, signalement)
    ouvert = not signalement.est_clos
    reponse = {
        **ser.detail_signalement(signalement, utilisateur, gestion=du_service, identite=identite),
        'peut_agir': peut_agir,
        # Lot 6 : actions réservées à l'administrateur du service (Q18)
        'peut_administrer': responsable,
        'contact': (
            {'username': auteur.username, 'email': auteur.email, 'telephone': auteur.telephone or ''}
            if montrer_contact else None
        ),
        'actions': actions_possibles(signalement, utilisateur) if peut_agir else None,
        'journal': (
            [action(a) for a in ActionModeration.objects.filter(signalement=signalement).select_related('admin')]
            if du_service else []
        ),
        # Réponses des habitants à « Est-ce vraiment réparé ? » (dernier tour d'abord)
        'verifications': [
            ser.verification_gestion(v, signalement, identite)
            for v in signalement.verifications.select_related('utilisateur', 'decide_par')
            .order_by('-resolution_du', 'date', 'id')
        ] if du_service else [],
        'peut_trancher': signalement.conteste and peut_trancher(utilisateur, signalement),
        # Lot 7 : transformer un simple avis en contestation
        'peut_retenir_avis': (
            responsable and not signalement.conteste and signalement.date_confirmation is None
        ),
        # Lot 4 bis : l'administrateur général masque une réponse du service
        'peut_masquer_reponses': utilisateur.est_administrateur,
        # Lot 6 : prise en charge et « Je suis sur place »
        'prise_en_charge': ser.prise_en_charge(signalement),
        'auteur_verifie': ser.auteur_verifie(signalement),
        'peut_prendre': peut_prendre(signalement, utilisateur),
        # Agent : rendre son dossier ; administrateur : remettre dans la file
        # (retirer le dossier, annuler une proposition, classer un refus)
        'peut_liberer': ouvert and (
            signalement.pris_en_charge_par_id == utilisateur.pk if not responsable
            else bool(signalement.pris_en_charge_par_id or signalement.propose_a_id or signalement.refuse_par_id)
        ),
        # Lot 7 : réservé aux agents (l'administrateur ne se déplace pas sur les dossiers)
        'peut_sur_place': ouvert and peut_agir and utilisateur.est_agent,
        # Lot 6 bis : proposer à un agent, qui accepte ou refuse
        'proposition': ser.proposition(signalement),
        'refus': ser.refus(signalement),
        'peut_proposer': responsable and ouvert,
        'peut_repondre': ouvert and signalement.propose_a_id == utilisateur.pk,
        # Lot 7 : avec leur charge, le moins chargé d'abord
        # Lot 11 : ceux de la région du dossier en tête
        'membres': (
            agents_avec_charge(signalement.sous_categorie.categorie_id, signalement.quartier.commune.region_id)
            if responsable and ouvert else []
        ),
        # Lot 6 bis : notes de l'équipe, réponses types du service
        'notes': (
            [ser.note_interne(n, utilisateur) for n in signalement.notes_internes.select_related('auteur', 'signalement__sous_categorie')]
            if peut_voir_notes(utilisateur, signalement) else None
        ),
        'reponses_types': (
            [ser.reponse_type(r) for r in ReponseType.objects.filter(categorie_id=signalement.sous_categorie.categorie_id)]
            if peut_agir else []
        ),
        **extra,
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


# ------------------------------------------
# Lot 6 : prise en charge et « Je suis sur place »
# ------------------------------------------

def agent_demande(valeur):
    try:
        return Utilisateur.objects.select_related('role').get(pk=int(valeur))
    except (Utilisateur.DoesNotExist, TypeError, ValueError):
        raise ActionRefusee("Agent introuvable.")


@api('POST', acces='gestionnaire')
def prise_en_charge(request, pk):
    """
    {"membre": "moi"} : « Je m'en occupe » (agent) ; {"membre": null} :
    rendre son dossier (agent) ou le remettre dans la file (administrateur) ;
    {"membre": 12} : l'administrateur du service le propose à un agent, qui
    devra l'accepter (lot 6 bis).
    """
    signalement = charger(request, pk)
    valeur = donnees(request).get('membre')
    if valeur in (None, ''):
        attribuer(signalement, None, request.user)
        return detail_gestion(request, charger(request, pk))
    if valeur == 'moi':
        attribuer(signalement, request.user, request.user)
        return detail_gestion(request, charger(request, pk))
    agent = agent_demande(valeur)
    proposer(signalement, agent, request.user)
    return detail_gestion(
        request, charger(request, pk),
        message=f"Dossier proposé à {nom_affiche(agent)}, qui doit l'accepter.",
    )


@api('POST', acces='gestionnaire')
def proposition(request, pk):
    """Lot 6 bis : l'agent répond {"decision": "accepter" | "refuser", "motif": "…"}."""
    signalement = charger(request, pk)
    corps = donnees(request)
    decision = str(corps.get('decision', ''))
    if decision not in ('accepter', 'refuser'):
        raise ActionRefusee("Répondez « accepter » ou « refuser ».")
    repondre(signalement, request.user, decision == 'accepter', str(corps.get('motif') or ''))
    return detail_gestion(
        request, charger(request, pk),
        message="Dossier accepté : il est maintenant dans « Mes dossiers »." if decision == 'accepter'
        else "Dossier refusé : l'administrateur du service est prévenu.",
    )


@api('POST', acces='gestionnaire')
def presence(request, pk):
    """« Je suis sur place » : {"latitude": ..., "longitude": ...} du téléphone (moins de 200 m)."""
    signalement = charger(request, pk)
    corps = donnees(request)
    distance = sur_place(signalement, request.user, corps.get('latitude'), corps.get('longitude'))
    return detail_gestion(
        request, charger(request, pk),
        message=f"Présence enregistrée : vous êtes à {distance_lisible(distance)} du signalement.",
    )


@api('POST', acces='gestionnaire')
def contestation(request, pk):
    """Le service tranche une contestation : « confirmer » (rouvert, +10) ou « refuser »."""
    signalement = charger(request, pk)
    corps = donnees(request)
    trancher_contestation(signalement, str(corps.get('decision', '')), str(corps.get('motif', '')), request.user)
    return detail_gestion(request, charger(request, pk))


@api('POST', acces='gestionnaire')
def avis(request, pk, verification):
    """Lot 7 : le service transforme un simple avis « toujours là » en contestation."""
    signalement = charger(request, pk)
    retenir_avis(signalement, verification, request.user)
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
    if not request.user.responsable_de(signalement):
        return erreur(
            "Seul l'administrateur du service qui traite ce signalement peut établir son dossier.",
            403, 'hors_service',
        )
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


@api('GET', acces='responsable')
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


@api('POST', acces='responsable')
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

    avant = (sous_categorie.delai_jours, sous_categorie.priorite_defaut, sous_categorie.sensible)
    sous_categorie.delai_jours = jours
    sous_categorie.priorite_defaut = priorite_defaut
    if utilisateur.est_administrateur and 'sensible' in corps:
        sous_categorie.sensible = booleen(corps.get('sensible'), 'sensible')
    sous_categorie.save()
    apres = (sous_categorie.delai_jours, sous_categorie.priorite_defaut, sous_categorie.sensible)
    if avant != apres:
        details = []
        if avant[0] != apres[0]:
            details.append(f"délai {avant[0]} → {apres[0]} jours")
        if avant[1] != apres[1]:
            details.append(f"priorité par défaut {dict(PRIORITES)[avant[1]].lower()} → {dict(PRIORITES)[apres[1]].lower()}")
        if avant[2] != apres[2]:
            details.append("devenu sensible" if apres[2] else "n'est plus sensible")
        journaliser_admin(
            utilisateur, 'delai', f"Type de problème « {sous_categorie.nom} »", ', '.join(details).capitalize(),
            sous_categorie.categorie_id,
        )
    return JsonResponse(ser.sous_categorie(sous_categorie))


# ==========================================
# STATISTIQUES (du service, ou de toute la ville pour l'administrateur)
# ==========================================

@api('GET', acces='responsable')
def statistiques(request):
    utilisateur = request.user
    # Lot 9 : une période (?date_debut=&date_fin=, jours de création compris)
    form = FiltreSignalementForm(request.GET)
    if not form.is_valid():
        return erreurs_formulaire(form, "La période est invalide.")
    debut, fin = form.cleaned_data.get('date_debut'), form.cleaned_data.get('date_fin')
    periode = {}
    if debut:
        periode['date_creation__date__gte'] = debut
    if fin:
        periode['date_creation__date__lte'] = fin
    tous = perimetre(utilisateur).filter(**periode)
    compteurs = compteurs_statuts(tous)
    service = service_de(utilisateur)

    if service is not None:
        repartition = [
            {'id': s.pk, 'nom': s.nom, 'couleur': service.couleur, 'icone': service.icone,
             'service': service.service, 'nb': s.nb}
            for s in SousCategorie.objects.filter(categorie=service).annotate(
                nb=Count('signalements', filter=Q(
                    signalements__date_suppression__isnull=True,
                    **{f'signalements__{cle}': valeur for cle, valeur in periode.items()},
                ))
            ).filter(nb__gt=0).order_by('-nb', 'ordre')
        ]
    else:
        repartition = [
            {**ser.categorie(c), 'nb': c.nb}
            for c in CategorieProbleme.objects.annotate(
                nb=Count(
                    'sous_categories__signalements',
                    filter=Q(
                        sous_categories__signalements__date_suppression__isnull=True,
                        **{f'sous_categories__signalements__{cle}': valeur for cle, valeur in periode.items()},
                    ),
                )
            ).order_by('-nb', 'ordre')
        ]

    # Lot 11 : par région, puis le détail de chaque commune
    par_region = indicateurs('quartier__commune__region', tous)
    regions = [
        {
            **ser.region(r), 'nb': ligne['total'], 'resolus': ligne['resolus'],
            'taux_resolution': ligne['taux_resolution'], 'en_retard': ligne['en_retard'],
        }
        for r in Region.objects.all() for ligne in [par_region.get(r.pk, VIDE)]
    ]
    par_commune = indicateurs('quartier__commune', tous)
    communes = sorted(
        [
            {
                'id': c.pk, 'nom': c.nom, 'region': c.region_id, 'nb': par_commune.get(c.pk, VIDE)['total'],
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
        'periode': {'debut': debut.isoformat() if debut else None, 'fin': fin.isoformat() if fin else None},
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
        'par_region': regions,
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


@api('GET', 'POST', acces='responsable')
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


@api('GET', acces='responsable')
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
            'admins_service': Utilisateur.objects.filter(role__nom=ROLE_ADMIN_SERVICE, is_active=True).count(),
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
    journaliser_admin(
        request.user, 'compte', f"Compte {nouveau.username}",
        f"Compte créé : {nouveau.role.nom if nouveau.role_id else 'citoyen'}"
        + (f", {nouveau.service.service or nouveau.service.nom}" if nouveau.service_id else ''),
        nouveau.service_id,
    )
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
    avant = Utilisateur.objects.select_related('role').get(pk=pk)
    ancien_service = avant.service_id
    modifie = form.save()
    changements = []
    if avant.role_id != modifie.role_id:
        changements.append(f"rôle : {avant.role.nom if avant.role_id else 'citoyen'} → {nom_role or 'citoyen'}")
    if ancien_service != modifie.service_id:
        changements.append("service changé")
    journaliser_admin(
        request.user, 'compte', f"Compte {modifie.username}",
        "Compte modifié" + (f" ({', '.join(changements)})" if changements else ''),
        modifie.service_id or ancien_service,
    )
    if modifie.service_id != ancien_service or nom_role not in ROLES_SERVICE:
        # Lot 6 : ses dossiers ouverts retournent dans la file de l'ancien service
        liberer_dossiers(modifie, request.user, "changement de service ou de rôle")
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
    journaliser_admin(
        request.user, 'compte', f"Compte {cible.username}", "Compte réactivé" if actif else "Compte désactivé",
        cible.service_id,
    )
    if not actif:
        liberer_dossiers(cible, request.user, "compte désactivé")
    return JsonResponse(ser.utilisateur_gestion(comptes().get(pk=pk)))


# ==========================================
# ÉQUIPE D'UN SERVICE (lot 6)
# L'administrateur de service crée et gère les agents de son service ;
# l'administrateur général, ceux de n'importe quel service. Le mot de
# passe provisoire n'est montré qu'une fois, à la création ou à la
# demande d'un nouveau mot de passe.
# ==========================================

def fiche_membre(m, avec_charge=False):
    """Un membre de l'équipe ; avec_charge : ses dossiers ouverts, retards et résolus du mois."""
    fiche = {
        **ser.membre_service(m),
        'prenom': m.first_name,
        'nom_famille': m.last_name,
        'role': ser.role_de(m),
        'est_agent': m.role_id is not None and m.role.nom == ROLE_AGENT,
        'telephone': m.telephone or '',
        'email': m.email or '',
        'quartier': (
            {
                'id': m.quartier_id, 'nom': m.quartier.nom, 'commune': m.quartier.commune.nom,
                'region': m.quartier.commune.region.nom,
            }
            if m.quartier_id else None
        ),
        'est_actif': m.is_active,
        'mot_de_passe_provisoire': m.mot_de_passe_provisoire,
        'derniere_connexion': ser.date_iso(m.last_login),
        'date_creation': ser.date_iso(m.date_creation),
    }
    if avec_charge:
        maintenant = timezone.now()
        ouverts = Signalement.objects.ouverts().filter(pris_en_charge_par=m)
        fiche.update({
            'dossiers_ouverts': ouverts.count(),
            'en_retard': ouverts.filter(date_echeance__lt=maintenant).count(),
            'resolus_30_jours': HistoriqueStatut.objects.filter(
                admin=m, nouveau_statut__code=STATUT_RESOLU,
                date_changement__gte=maintenant - timedelta(days=30),
            ).count(),
        })
    return fiche


def service_de_l_equipe(request, valeur=None):
    """Administrateur de service : le sien. Administrateur général : celui qu'il choisit."""
    if request.user.est_admin_service:
        return request.user.service
    try:
        return CategorieProbleme.objects.get(pk=int(valeur))
    except (CategorieProbleme.DoesNotExist, TypeError, ValueError):
        raise ActionRefusee("Choisissez le service.")


def membres_equipe(service):
    return (
        Utilisateur.objects.filter(service=service, role__nom__in=ROLES_SERVICE)
        .select_related('role', 'quartier__commune__region')
        .order_by('-is_active', 'role__nom', 'first_name', 'last_name', 'username')
    )


@api('GET', 'POST', acces='responsable')
def equipe(request):
    if request.method == 'POST':
        return creer_agent(request)
    service = service_de_l_equipe(request, request.GET.get('service'))
    return JsonResponse({
        'service': ser.categorie(service),
        'membres': [fiche_membre(m, avec_charge=True) for m in membres_equipe(service)],
        'peut_choisir_service': request.user.est_administrateur,
    })


def creer_agent(request):
    """Nouvel agent : identifiant prénom.nom et mot de passe provisoire fabriqués ici."""
    service = service_de_l_equipe(request, request.POST.get('service'))
    form = AgentForm(request.POST, request.FILES)
    if not form.is_valid():
        return erreurs_formulaire(form)
    agent = form.save(commit=False)
    agent.username = identifiant_libre(agent.first_name, agent.last_name)
    agent.role = Role.objects.get(nom=ROLE_AGENT)
    agent.service = service
    # L'administrateur répond de l'agent : pas de confirmation par email
    agent.email_verifie = True
    mot_de_passe = mot_de_passe_provisoire()
    agent.set_password(mot_de_passe)
    agent.mot_de_passe_provisoire = True
    agent.save()
    journaliser_admin(
        request.user, 'compte', f"Agent {nom_affiche(agent)} ({agent.username})", "Agent ajouté à l'équipe", service,
    )
    return JsonResponse({
        'membre': fiche_membre(agent, avec_charge=True),
        'identifiant': agent.username,
        'mot_de_passe': mot_de_passe,
    }, status=201)


def membre_gere(request, pk):
    """
    Agent que ce compte gère : un administrateur de service gère les agents
    de son service ; l'administrateur général, tous les membres des services.
    """
    cible = get_object_or_404(
        Utilisateur.objects.select_related('role', 'quartier__commune__region'),
        pk=pk, role__nom__in=ROLES_SERVICE, service__isnull=False,
    )
    if request.user.est_administrateur:
        return cible
    if cible.service_id != request.user.service_id or cible.role.nom != ROLE_AGENT:
        raise ActionInterdite("Vous gérez seulement les agents de votre service.")
    return cible


@api('GET', 'POST', acces='responsable')
def membre(request, pk):
    cible = membre_gere(request, pk)
    if request.method == 'POST':
        form = AgentForm(request.POST, request.FILES, instance=cible)
        if not form.is_valid():
            cible.refresh_from_db()
            return erreurs_formulaire(form)
        cible = form.save()
        journaliser_admin(
            request.user, 'compte', f"Agent {nom_affiche(cible)} ({cible.username})", "Fiche de l'agent modifiée",
            cible.service_id,
        )
    return JsonResponse(fiche_membre(membre_gere(request, pk), avec_charge=True))


@api('POST', acces='responsable')
def membre_activation(request, pk):
    """Désactive (ses dossiers ouverts retournent dans la file) ou réactive un agent."""
    cible = membre_gere(request, pk)
    if cible.pk == request.user.pk:
        return erreur("Vous ne pouvez pas désactiver votre propre compte.", 400, 'soi_meme')
    actif = booleen(donnees(request).get('actif'), 'actif')
    cible.is_active = actif
    cible.save(update_fields=['is_active'])
    liberes = 0 if actif else liberer_dossiers(cible, request.user, "compte désactivé")
    journaliser_admin(
        request.user, 'compte', f"Agent {nom_affiche(cible)} ({cible.username})",
        "Agent réactivé" if actif else f"Agent désactivé ({liberes} dossier(s) remis dans la file)", cible.service_id,
    )
    return JsonResponse({
        'membre': fiche_membre(membre_gere(request, pk), avec_charge=True),
        'dossiers_liberes': liberes,
    })


@api('POST', acces='responsable')
def membre_mot_de_passe(request, pk):
    """Nouveau mot de passe provisoire (agent qui a oublié le sien) : montré une seule fois."""
    cible = membre_gere(request, pk)
    if cible.pk == request.user.pk:
        return erreur("Changez votre propre mot de passe depuis votre profil.", 400, 'soi_meme')
    if not cible.is_active:
        return erreur("Réactivez d'abord ce compte.", 400, 'inactif')
    mot_de_passe = donner_mot_de_passe_provisoire(cible)
    # Le mot de passe n'est jamais écrit au journal : seulement le fait
    journaliser_admin(
        request.user, 'compte', f"Agent {nom_affiche(cible)} ({cible.username})",
        "Nouveau mot de passe provisoire donné", cible.service_id,
    )
    return JsonResponse({
        'membre': fiche_membre(cible, avec_charge=True),
        'identifiant': cible.username,
        'mot_de_passe': mot_de_passe,
    })
