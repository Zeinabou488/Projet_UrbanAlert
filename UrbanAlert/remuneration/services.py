# ==========================================
# RÉMUNÉRATION DES CITOYENS : RÈGLES (lot 4, SIMULÉE)
# - Portefeuille : points « en attente » (réparation pas encore confirmée
#   par les habitants) et points « disponibles » (payables).
# - Demande : au moins le seuil (500 points), une seule à la fois, si
#   l'email est confirmé, le téléphone vérifié et la fiabilité suffisante.
# - Validation par l'administrateur général : payée (référence SIM-…) ou
#   refusée avec un motif ; impossible si le budget du mois est épuisé.
# - Alerte « toujours le même agent » : signalée, jamais bloquante.
# Aucun argent réel n'est versé.
# ==========================================

from datetime import datetime

from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404
from django.utils import timezone

from moderation.services import MOIS, ActionInterdite, ActionRefusee
from notifications.models import Notification
from notifications.services import administrateurs, notifier
from points.models import MouvementPoints
from points.services import fiabilite, gagne_des_points, verrouiller

from .models import DemandePaiement, Reglages

SIMULATION = "Paiement simulé : aucun argent réel n'est versé."
LIEN_PORTEFEUILLE = '/portefeuille'
LIEN_GESTION = '/gestion/paiements'

# Alerte « toujours le même agent » (Q15) : au moins 5 problèmes résolus,
# dont au moins 75 % marqués « résolu » par le même compte
ALERTE_MINIMUM_RESOLUS = 5
ALERTE_PART_MEME_AGENT = 75

PREFIXES_REFERENCE = {
    DemandePaiement.CREDIT: 'CR',
    DemandePaiement.ORANGE_MONEY: 'OM',
    DemandePaiement.MTN_MOMO: 'MM',
    DemandePaiement.CAGNOTTE: 'CG',
}
MOTIF_REFUS_MINIMUM = 5


# ------------------------------------------
# Outils
# ------------------------------------------

def gnf(montant):
    """5000 → « 5 000 GNF » (espaces insécables, connues aussi des polices de base des PDF)."""
    return f"{montant:,}".replace(',', '\u00a0') + '\u00a0GNF'


def bornes_du_mois(annee, mois):
    debut = timezone.make_aware(datetime(annee, mois, 1))
    suivant = timezone.make_aware(datetime(annee + mois // 12, mois % 12 + 1, 1))
    return debut, suivant


def mois_courant(quand=None):
    local = timezone.localtime(quand or timezone.now())
    return local.year, local.month


def nom_du_mois(annee, mois):
    return f"{MOIS[mois - 1]} {annee}"


def telephone_masque(numero):
    """620123456 → « 620 •• •• 56 »."""
    if not numero or len(numero) < 9:
        return numero or ''
    return f"{numero[:3]} •• •• {numero[-2:]}"


# ------------------------------------------
# Portefeuille
# ------------------------------------------

def points_libres(utilisateur):
    """
    Points disponibles moins les points déjà payés ou réservés par une
    demande en attente. Peut être négatif si un signalement payé a été
    retiré ensuite : les gains suivants comblent d'abord ce manque.
    """
    liberes = MouvementPoints.objects.filter(
        utilisateur=utilisateur, disponible_le__isnull=False,
    ).aggregate(total=Sum('points'))['total'] or 0
    engages = DemandePaiement.objects.filter(
        utilisateur=utilisateur, etat__in=[DemandePaiement.PAYEE, DemandePaiement.EN_ATTENTE],
    ).aggregate(total=Sum('points'))['total'] or 0
    return liberes - engages


def soldes(utilisateur, reglages=None):
    reglages = reglages or Reglages.charger()
    points = MouvementPoints.objects.filter(utilisateur=utilisateur).aggregate(
        gagnes=Sum('points'),
        en_attente=Sum('points', filter=Q(disponible_le=None)),
    )
    demandes = DemandePaiement.objects.filter(utilisateur=utilisateur).aggregate(
        payes=Sum('points', filter=Q(etat=DemandePaiement.PAYEE)),
        verse=Sum('montant', filter=Q(etat=DemandePaiement.PAYEE)),
        reserves=Sum('points', filter=Q(etat=DemandePaiement.EN_ATTENTE)),
    )
    disponibles = max(0, points_libres(utilisateur))
    return {
        'gagnes': points['gagnes'] or 0,
        'en_attente': max(0, points['en_attente'] or 0),
        'disponibles': disponibles,
        'disponibles_gnf': disponibles * reglages.valeur_point,
        'reserves': demandes['reserves'] or 0,
        'payes': demandes['payes'] or 0,
        'verse_gnf': demandes['verse'] or 0,
    }


def demande_en_attente(utilisateur):
    return DemandePaiement.objects.filter(utilisateur=utilisateur, etat=DemandePaiement.EN_ATTENTE).first()


def fiabilite_insuffisante(utilisateur, reglages):
    """Pourcentage s'il est sous le minimum, sinon None (pas encore mesurée : pas de blocage)."""
    pct = fiabilite(utilisateur.nb_resolus, utilisateur.nb_juges)
    if pct is not None and pct < reglages.fiabilite_minimum:
        return pct
    return None


def conditions(utilisateur, reglages, solde, en_cours):
    """Conditions d'une demande (Q13), chacune remplie ou non, avec son explication."""
    pct = fiabilite(utilisateur.nb_resolus, utilisateur.nb_juges)
    if pct is None:
        detail_fiabilite = (
            f"Pas encore mesurée ({utilisateur.nb_juges} signalement"
            f"{'s' if utilisateur.nb_juges > 1 else ''} jugé{'s' if utilisateur.nb_juges > 1 else ''}) : "
            "elle ne bloque pas encore."
        )
    else:
        detail_fiabilite = f"{pct} % ({utilisateur.nb_resolus} résolus sur {utilisateur.nb_juges} jugés)."
    return [
        {
            'code': 'email', 'rempli': bool(utilisateur.email_verifie),
            'libelle': "Adresse email confirmée",
            'detail': utilisateur.email if utilisateur.email_verifie else "Cliquez sur le lien reçu par email.",
        },
        {
            'code': 'telephone', 'rempli': bool(utilisateur.telephone_verifie),
            'libelle': "Numéro de téléphone vérifié",
            'detail': (
                telephone_masque(utilisateur.telephone) if utilisateur.telephone_verifie
                else "Un numéro vérifié par compte : c'est lui qui reçoit les paiements."
            ),
        },
        {
            'code': 'fiabilite', 'rempli': pct is None or pct >= reglages.fiabilite_minimum,
            'libelle': f"Fiabilité d'au moins {reglages.fiabilite_minimum} %",
            'detail': detail_fiabilite,
        },
        {
            'code': 'seuil', 'rempli': solde['disponibles'] >= reglages.seuil_points,
            'libelle': f"Au moins {reglages.seuil_points} points disponibles",
            'detail': f"Vous en avez {solde['disponibles']}.",
        },
        {
            'code': 'une_demande', 'rempli': en_cours is None,
            'libelle': "Aucune demande déjà en attente",
            'detail': "Une seule demande à la fois." if en_cours else '',
        },
    ]


# ------------------------------------------
# Budget du mois
# ------------------------------------------

def budget_du_mois(reglages=None, quand=None):
    reglages = reglages or Reglages.charger()
    annee, mois = mois_courant(quand)
    debut, suivant = bornes_du_mois(annee, mois)
    verse = DemandePaiement.objects.filter(
        etat=DemandePaiement.PAYEE, date_traitement__gte=debut, date_traitement__lt=suivant,
    ).aggregate(total=Sum('montant'))['total'] or 0
    attente = DemandePaiement.objects.filter(etat=DemandePaiement.EN_ATTENTE).aggregate(
        total=Sum('montant'), nombre=Count('id'),
    )
    return {
        'mois': nom_du_mois(annee, mois),
        'budget': reglages.budget_mensuel,
        'verse': verse,
        'reste': max(0, reglages.budget_mensuel - verse),
        'en_attente': attente['total'] or 0,
        'demandes_en_attente': attente['nombre'],
    }


# ------------------------------------------
# Demandes (citoyen)
# ------------------------------------------

def demander(utilisateur, points, moyen, quartier=None):
    """Nouvelle demande de paiement ; les administrateurs sont prévenus."""
    if not gagne_des_points(utilisateur):
        raise ActionInterdite("Seuls les citoyens reçoivent des paiements.")
    libelles = dict(DemandePaiement.MOYENS)
    if moyen not in libelles:
        raise ActionRefusee("Choisissez un moyen de paiement.")
    if moyen == DemandePaiement.CAGNOTTE and quartier is None:
        raise ActionRefusee("Choisissez le quartier dont la cagnotte recevra le don.")

    with transaction.atomic():
        verrouiller(utilisateur.pk)
        utilisateur.refresh_from_db()
        reglages = Reglages.charger()
        solde = soldes(utilisateur, reglages)
        en_cours = demande_en_attente(utilisateur)
        for condition in conditions(utilisateur, reglages, solde, en_cours):
            if not condition['rempli'] and condition['code'] != 'seuil':
                raise ActionRefusee(f"Condition non remplie : {condition['libelle'][0].lower()}{condition['libelle'][1:]}.")
        if points < reglages.seuil_points:
            raise ActionRefusee(f"Une demande porte sur au moins {reglages.seuil_points} points.")
        if points > solde['disponibles']:
            raise ActionRefusee(
                f"Vous avez {solde['disponibles']} points disponibles : impossible d'en demander {points}."
            )
        montant = points * reglages.valeur_point
        demande = DemandePaiement.objects.create(
            utilisateur=utilisateur, points=points, valeur_point=reglages.valeur_point, montant=montant,
            moyen=moyen,
            telephone='' if moyen == DemandePaiement.CAGNOTTE else utilisateur.telephone,
            quartier=quartier if moyen == DemandePaiement.CAGNOTTE else None,
        )
        destination = f"cagnotte de {quartier.nom}" if quartier and moyen == DemandePaiement.CAGNOTTE else libelles[moyen]
        notifier(
            administrateurs(), Notification.PAIEMENT,
            f"Demande de paiement de {utilisateur.username} : {gnf(montant)}",
            message=f"{points} points, {destination}. À valider ou refuser.",
            lien=LIEN_GESTION, email=False,
        )
    return demande


def annuler(utilisateur, pk):
    """Le citoyen retire sa demande tant qu'elle n'est pas traitée."""
    with transaction.atomic():
        demande = get_object_or_404(DemandePaiement.objects.select_for_update(), pk=pk, utilisateur=utilisateur)
        if demande.etat != DemandePaiement.EN_ATTENTE:
            raise ActionRefusee("Cette demande a déjà été traitée.")
        demande.etat = DemandePaiement.ANNULEE
        demande.date_traitement = timezone.now()
        demande.save(update_fields=['etat', 'date_traitement'])
    return demande


# ------------------------------------------
# Validation (administrateur général, Q14)
# ------------------------------------------

def alerte_meme_agent(utilisateur):
    """
    Q15 : presque tous ses problèmes résolus l'ont été par le même agent.
    Simple signal pour l'administrateur : rien n'est bloqué.
    """
    from signalements.models import STATUT_RESOLU, HistoriqueStatut, Signalement
    from utilisateurs.models import Utilisateur

    dernier_agent = Subquery(
        HistoriqueStatut.objects.filter(signalement=OuterRef('pk'), nouveau_statut__code=STATUT_RESOLU)
        .order_by('-date_changement', '-id').values('admin')[:1]
    )
    resolus = Signalement.objects.filter(utilisateur=utilisateur, statut__code=STATUT_RESOLU)
    total = resolus.count()
    if total < ALERTE_MINIMUM_RESOLUS:
        return None
    premier = (
        resolus.annotate(agent=dernier_agent).exclude(agent=None)
        .values('agent').annotate(nombre=Count('id')).order_by('-nombre').first()
    )
    if not premier:
        return None
    part = round(premier['nombre'] * 100 / total)
    if part < ALERTE_PART_MEME_AGENT:
        return None
    agent = Utilisateur.objects.filter(pk=premier['agent']).select_related('service').first()
    nom = agent.username if agent else 'compte supprimé'
    service = f", {agent.service.nom}" if agent and agent.service_id else ''
    return {
        'code': 'meme_agent',
        'texte': f"{premier['nombre']} de ses {total} problèmes résolus l'ont été par le même agent ({nom}{service}).",
        'part': part,
    }


def blocages(demande, reglages=None, budget=None):
    """Ce qui empêche de payer cette demande maintenant (liste vide : elle peut être payée)."""
    reglages = reglages or Reglages.charger()
    budget = budget or budget_du_mois(reglages)
    citoyen = demande.utilisateur
    raisons = []
    if not citoyen.is_active:
        raisons.append("Le compte de ce citoyen est désactivé.")
    pct = fiabilite_insuffisante(citoyen, reglages)
    if pct is not None:
        raisons.append(
            f"Sa fiabilité est tombée à {pct} % (minimum {reglages.fiabilite_minimum} %) : "
            "la demande ne peut qu'être refusée."
        )
    if demande.moyen != DemandePaiement.CAGNOTTE and (
        not citoyen.telephone_verifie or citoyen.telephone != demande.telephone
    ):
        raisons.append("Le numéro de la demande n'est plus le numéro vérifié du compte.")
    if points_libres(citoyen) < 0:
        raisons.append("Ses points disponibles ne couvrent plus la demande (signalement retiré entre-temps).")
    if demande.montant > budget['reste']:
        raisons.append(
            f"Budget de {budget['mois']} épuisé (reste {gnf(budget['reste'])}) : "
            "la demande attendra le mois prochain."
        )
    return raisons


def valider(pk, admin):
    """Paiement simulé : la demande reçoit une référence SIM-…, le citoyen est prévenu."""
    if not admin.est_administrateur:
        raise ActionInterdite("Seul l'administrateur général valide les paiements.")
    with transaction.atomic():
        demande = get_object_or_404(DemandePaiement.objects.select_for_update(), pk=pk)
        if demande.etat != DemandePaiement.EN_ATTENTE:
            raise ActionRefusee("Cette demande a déjà été traitée.")
        verrouiller(demande.utilisateur_id)
        demande.utilisateur.refresh_from_db()
        raisons = blocages(demande)
        if raisons:
            raise ActionRefusee(raisons[0])
        maintenant = timezone.now()
        local = timezone.localtime(maintenant)
        demande.etat = DemandePaiement.PAYEE
        demande.traitee_par = admin
        demande.date_traitement = maintenant
        demande.reference = f"SIM-{PREFIXES_REFERENCE[demande.moyen]}-{local:%Y%m}-{demande.pk:05d}"
        demande.save(update_fields=['etat', 'traitee_par', 'date_traitement', 'reference'])
        if demande.moyen == DemandePaiement.CAGNOTTE:
            message = f"{gnf(demande.montant)} versés à la cagnotte de {demande.quartier.nom}. Merci pour le quartier !"
        else:
            message = (
                f"{gnf(demande.montant)} envoyés par {demande.get_moyen_display()} "
                f"au {telephone_masque(demande.telephone)}."
            )
        notifier(
            [demande.utilisateur], Notification.PAIEMENT, "Votre paiement a été effectué (simulé)",
            message=f"{message} Référence {demande.reference}. {SIMULATION}",
            lien=LIEN_PORTEFEUILLE,
        )
    return demande


def refuser(pk, admin, motif):
    if not admin.est_administrateur:
        raise ActionInterdite("Seul l'administrateur général traite les paiements.")
    motif = (motif or '').strip()
    if len(motif) < MOTIF_REFUS_MINIMUM:
        raise ActionRefusee("Expliquez le refus au citoyen (quelques mots au moins).")
    with transaction.atomic():
        demande = get_object_or_404(DemandePaiement.objects.select_for_update(), pk=pk)
        if demande.etat != DemandePaiement.EN_ATTENTE:
            raise ActionRefusee("Cette demande a déjà été traitée.")
        demande.etat = DemandePaiement.REFUSEE
        demande.traitee_par = admin
        demande.date_traitement = timezone.now()
        demande.motif_refus = motif[:500]
        demande.save(update_fields=['etat', 'traitee_par', 'date_traitement', 'motif_refus'])
        notifier(
            [demande.utilisateur], Notification.PAIEMENT, "Demande de paiement refusée",
            message=f"Motif : {demande.motif_refus} Vos {demande.points} points redeviennent disponibles.",
            lien=LIEN_PORTEFEUILLE,
        )
    return demande


def modifier_reglages(admin, valeurs):
    """valeurs : {champ: entier} parmi valeur_point, seuil_points, budget_mensuel, fiabilite_minimum."""
    from django.core.exceptions import ValidationError

    if not admin.est_administrateur:
        raise ActionInterdite("Seul l'administrateur général règle la rémunération.")
    reglages = Reglages.charger()
    for champ, valeur in valeurs.items():
        setattr(reglages, champ, valeur)
    reglages.modifie_par = admin
    try:
        reglages.full_clean()
    except ValidationError as e:
        champ, messages = next(iter(e.message_dict.items()))
        raise ActionRefusee(f"{Reglages._meta.get_field(champ).help_text} : {messages[0]}")
    reglages.save()
    return reglages


# ------------------------------------------
# Transparence
# ------------------------------------------

def bilan_public(nb_mois=12):
    """Total versé chaque mois (dont dons aux cagnottes) et cagnottes des quartiers."""
    annee, mois = mois_courant()
    for _ in range(nb_mois - 1):
        annee, mois = (annee, mois - 1) if mois > 1 else (annee - 1, 12)
    debut, _ = bornes_du_mois(annee, mois)
    payees = DemandePaiement.objects.filter(etat=DemandePaiement.PAYEE)
    lignes = {
        (timezone.localtime(l['m']).year, timezone.localtime(l['m']).month): l
        for l in payees.filter(date_traitement__gte=debut)
        .annotate(m=TruncMonth('date_traitement')).values('m')
        .annotate(
            total=Sum('montant'), nombre=Count('id'), citoyens=Count('utilisateur', distinct=True),
            dons=Sum('montant', filter=Q(moyen=DemandePaiement.CAGNOTTE)),
        )
    }
    par_mois = []
    for _ in range(nb_mois):
        l = lignes.get((annee, mois), {})
        par_mois.append({
            'mois': f"{annee}-{mois:02d}", 'libelle': nom_du_mois(annee, mois),
            'total': l.get('total') or 0, 'dons': l.get('dons') or 0,
            'paiements': l.get('nombre') or 0, 'citoyens': l.get('citoyens') or 0,
        })
        annee, mois = (annee, mois + 1) if mois < 12 else (annee + 1, 1)
    totaux = payees.aggregate(
        total=Sum('montant'), dons=Sum('montant', filter=Q(moyen=DemandePaiement.CAGNOTTE)),
        citoyens=Count('utilisateur', distinct=True),
    )
    cagnottes = (
        payees.filter(moyen=DemandePaiement.CAGNOTTE)
        .values('quartier__nom', 'quartier__commune__nom')
        .annotate(total=Sum('montant'), dons=Count('id')).order_by('-total', 'quartier__nom')[:5]
    )
    return {
        'simulation': True,
        'valeur_point': Reglages.charger().valeur_point,
        'total': totaux['total'] or 0,
        'dons': totaux['dons'] or 0,
        'citoyens': totaux['citoyens'],
        'par_mois': par_mois,
        'cagnottes': [
            {'quartier': c['quartier__nom'], 'commune': c['quartier__commune__nom'],
             'total': c['total'], 'dons': c['dons']}
            for c in cagnottes
        ],
    }
