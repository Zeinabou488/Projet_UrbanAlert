# ==========================================
# POINTS, FIABILITÉ, NIVEAUX ET BADGES
#
# Règles (validées par Ibrahima le 16 puis le 19 décembre 2026) :
#
# - ON NE RETIRE JAMAIS DE POINTS : un rejet ou un doublon ne coûte rien,
#   un signalement retiré du site (faux, abusif) ne coûte rien non plus ;
#   seuls les points que CE signalement avait rapportés sont annulés
#   (et rétablis s'il est remis en ligne).
# - Problème résolu (photo de fin de travaux exigée) : faible 10, moyenne 25,
#   élevée 50, +25 si urgence ; × 1,5 si le quartier était peu couvert
#   (moins de signalements que la moyenne de la ville sur les 30 jours
#   précédant l'envoi). Une seule fois par signalement.
# - Signalement jugé exemplaire par le service : +5 à la résolution.
# - Les 5 premiers citoyens qui ont confirmé (« Moi aussi je l'ai vu ») un
#   problème avant sa résolution : +1 chacun quand il est résolu. Un
#   soutien ajouté par un doublon ne compte pas.
# - Série : un problème résolu chaque semaine pendant 4 semaines de suite :
#   +20 (une fois par bloc de 4 semaines).
# - Lot 3 (validé le 19 décembre 2026) : réparation vérifiée, photo à
#   l'appui, +3 quand la résolution est confirmée ; faux « résolu »
#   démasqué (contestation confirmée par le service) : +10.
# - Lot 4 bis : signalement décisif (responsable du dégât identifié) : +10.
# - Lot 5 (22 décembre 2026) : signalement validé pour une mission : le
#   bonus de la mission, disponible tout de suite ; signaleur certifié :
#   × 1,5 sur les problèmes résolus, sans cumul avec le quartier peu couvert.
# - Niveaux selon le nombre de signalements résolus (et la fiabilité pour
#   les deux derniers), bonus à chaque nouveau niveau.
# - Fiabilité : résolus ÷ (résolus + rejetés hors doublons + retirés),
#   affichée à partir de 5 signalements jugés.
# - Seuls les citoyens gagnent des points (pas les services ni
#   l'administration) ; un signalement anonyme compte aussi, sans être
#   révélé.
#
# ajuster(signalement) est la porte d'entrée après chaque changement d'un
# signalement : elle compare ce que chaque gain devrait valoir à ce qui a
# déjà été compté, et écrit la différence. L'appeler deux fois ne compte
# rien deux fois.
# ==========================================

from datetime import timedelta

from django.db import transaction
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import ExtractHour
from django.utils import timezone

from .models import BadgeObtenu, BaremePoints, MouvementPoints

# --- Barème ---
# Lot 8 : les montants sont réglés par l'administrateur général (modèle
# BaremePoints, une version datée par changement). Un gain vaut le barème en
# vigueur à sa date : changer le barème ne touche pas les points déjà gagnés.
# Ces règles-ci restent fixes :
CONFIRMATIONS_RECOMPENSEES = 5
SEMAINES_SERIE = 4
# Lot 5 : signaleur certifié × 1,5 sur les problèmes résolus (sans cumul avec
# le quartier peu couvert) ; bonus de mission fixé par chaque mission
MULTIPLICATEUR_CERTIFIE = 1.5
BONUS_MISSION_MIN, BONUS_MISSION_MAX = 1, 50
# Quartier peu couvert : × 1,5 (arrondi au point supérieur à partir de ,5)
QUARTIER_PEU_COUVERT_JOURS = 30

# --- Fiabilité ---
FIABILITE_MINIMUM_JUGES = 5

# --- Niveaux : (signalements résolus, fiabilité minimum en %, code, nom, bonus) ---
NIVEAUX = [
    (0, None, 'habitant', 'Habitant', 0),
    (20, None, 'vigilant', 'Vigilant', 5),
    (40, None, 'sentinelle', 'Sentinelle', 10),
    (80, 90, 'gardien', 'Gardien du quartier', 25),
    (150, 95, 'pilier', 'Pilier de la ville', 50),
]

# --- Avantages de chaque niveau : (texte, à venir) ---
AVANTAGES = {
    'habitant': [("Des points à chaque problème résolu grâce à vous", False)],
    'vigilant': [("Votre niveau affiché à côté de votre nom", False)],
    'sentinelle': [
        ("Vérifier n'importe quelle réparation, même sans l'avoir signalée", False),
        ("Signaler un doublon aux services", True),
    ],
    'gardien': [
        ("Badge « signaleur vérifié » à côté de votre nom", False),
        ("Devenir signaleur certifié (fiabilité de 95 %) : missions réservées, points × 1,5, attestation", False),
        ("Vos signalements en tête de file des services", True),
    ],
    'pilier': [
        ("Ambassadeur de votre quartier", False),
        ("Masquer un commentaire abusif", True),
    ],
}
RANG_SIGNALEUR_VERIFIE = 4  # Gardien du quartier et au-delà
# Codes des niveaux « signaleur vérifié » (lot 6 : en tête de la file des services)
NIVEAUX_VERIFIES = tuple(n[2] for n in NIVEAUX[RANG_SIGNALEUR_VERIFIE - 1:])
RANG_VERIFICATEUR = 3       # Sentinelle et au-delà : vérifie toute réparation

# --- Classement ---
PERIODES = ('tout', 'mois')

# --- Badges : (code, nom, description, mesure, seuil) ; seuil None = toutes les communes d'une région ---
BADGES = [
    ('premier_resolu', 'Premier problème résolu', 'Votre premier signalement résolu par un service', 'resolus', 1),
    ('dix_resolus', '10 problèmes résolus', 'Dix de vos signalements résolus', 'resolus', 10),
    ('oeil_de_lynx', 'Œil de lynx', 'Dix signalements jugés exemplaires par les services', 'exemplaires', 10),
    ('toutes_communes', 'Toutes les communes', "Un problème résolu dans chacune des communes d'une même région", 'communes', None),
    ('leve_tot', 'Lève-tôt', 'Un problème signalé avant 7 h, puis résolu', 'leve_tot', 1),
    ('pompier', 'Pompier', 'Cinq urgences résolues', 'urgences', 5),
    ('fidele', 'Fidèle', 'Douze semaines de suite avec un problème résolu', 'serie', 12),
    ('verificateur', 'Vérificateur', 'Vingt réparations vérifiées, photo à l\'appui', 'verifications', 20),
]


# ==========================================
# CALCULS
# ==========================================

def gagne_des_points(utilisateur):
    """Seuls les citoyens : les services et l'administration ne se notent pas eux-mêmes."""
    return (
        utilisateur is not None and utilisateur.is_active
        and not utilisateur.is_superuser and not utilisateur.est_gestionnaire
    )


def fiabilite(resolus, juges):
    """Part de signalements fondés, en %, ou None s'il y en a trop peu pour juger."""
    if juges < FIABILITE_MINIMUM_JUGES:
        return None
    return round(resolus * 100 / juges)


def niveau(resolus, fiabilite_pct=None):
    """
    Niveau atteint, le suivant et la progression vers lui (0 à 100).
    Un niveau exige un nombre de signalements résolus et, pour les deux
    derniers, une fiabilité minimum.
    """
    rang = 0
    for i, (seuil, fia_min, _, _, _) in enumerate(NIVEAUX):
        if resolus >= seuil and (fia_min is None or (fiabilite_pct or 0) >= fia_min):
            rang = i
        else:
            break
    actuel = NIVEAUX[rang]
    suivant = NIVEAUX[rang + 1] if rang + 1 < len(NIVEAUX) else None
    progression = 100
    if suivant:
        etendue = suivant[0] - actuel[0]
        progression = max(0, min(100, round((resolus - actuel[0]) * 100 / etendue)))
    return {
        'code': actuel[2],
        'nom': actuel[3],
        'rang': rang + 1,
        # Gardien du quartier et au-delà : « signaleur vérifié »
        'verifie': rang + 1 >= RANG_SIGNALEUR_VERIFIE,
        'progression': progression,
        'suivant': {
            'nom': suivant[3],
            'seuil': suivant[0],
            'manque': max(0, suivant[0] - resolus),
            'fiabilite': suivant[1],
        } if suivant else None,
    }


def niveau_de(utilisateur):
    return niveau(utilisateur.nb_resolus, fiabilite(utilisateur.nb_resolus, utilisateur.nb_juges))


def bareme_au(moment=None):
    """Montants du barème en vigueur à ce moment (maintenant par défaut)."""
    moment = moment or timezone.now()
    version = BaremePoints.objects.filter(en_vigueur_le__lte=moment).first()
    if version is None:
        version = BaremePoints.objects.order_by('en_vigueur_le', 'id').first()
    if version is None:
        return {nom: defaut for nom, _, defaut in BaremePoints.CHAMPS}
    return version.valeurs()


def moment_du_gain(signalement):
    """Date qui fixe le barème d'un gain lié à ce signalement : sa résolution, sinon maintenant."""
    return signalement.date_resolution or timezone.now()


def multiplier(points):
    """× 1,5, arrondi au point supérieur à partir de ,5 (25 → 38)."""
    return (points * 3 + 1) // 2


def bareme(signalement):
    """
    Points de résolution d'un signalement, selon sa gravité, son quartier et
    son auteur (signaleur certifié à l'envoi) : × 1,5 une seule fois, même si
    le quartier était aussi peu couvert.
    """
    b = bareme_au(moment_du_gain(signalement))
    points = b.get(signalement.priorite, b['moyen']) + (b['urgence'] if signalement.est_urgence else 0)
    return multiplier(points) if signalement.quartier_peu_couvert or signalement.auteur_certifie else points


def quartier_peu_couvert(quartier_id, date):
    """
    Le quartier a-t-il reçu moins de signalements que la moyenne des
    quartiers de sa région pendant les 30 jours précédant `date` ?
    (Lot 11 : chaque région se compare à elle-même, pas à Conakry.)
    """
    from localisation.models import Quartier
    from signalements.models import Signalement

    debut = date - timedelta(days=QUARTIER_PEU_COUVERT_JOURS)
    region = Quartier.objects.values_list('commune__region', flat=True).get(pk=quartier_id)
    recents = Signalement.tous.filter(
        date_creation__gte=debut, date_creation__lt=date, quartier__commune__region=region,
    )
    total = recents.count()
    if not total:
        return False
    moyenne = total / (Quartier.objects.filter(commune__region=region).count() or 1)
    return recents.filter(quartier_id=quartier_id).count() < moyenne


def semaines(dates):
    """Numéro de semaine (lundi) de chaque date : deux semaines qui se suivent diffèrent de 1."""
    return sorted({(timezone.localtime(d).date().toordinal() - 1) // 7 for d in dates})


def series(numeros):
    """Longueurs des suites de semaines consécutives ([3, 4, 5, 9] → [3, 1])."""
    longueurs, longueur, precedent = [], 0, None
    for n in numeros:
        if precedent is not None and n == precedent + 1:
            longueur += 1
        else:
            if longueur:
                longueurs.append(longueur)
            longueur = 1
        precedent = n
    if longueur:
        longueurs.append(longueur)
    return longueurs


def communes_d_une_region(resolus):
    """
    Lot 11 : (communes couvertes, communes de la région) pour la région où il
    en manque le moins. Sans problème résolu : la première région.
    """
    from localisation.models import Commune

    totaux = dict(Commune.objects.values_list('region').annotate(nb=Count('id')).order_by('region__ordre'))
    couvertes = dict(
        resolus.values_list('quartier__commune__region')
        .annotate(nb=Count('quartier__commune', distinct=True)).order_by()
    )
    if not couvertes:
        return 0, next(iter(totaux.values()), 1)
    region = min(couvertes, key=lambda r: (totaux[r] - couvertes[r], -couvertes[r]))
    return couvertes[region], totaux[region]


def mesures(utilisateur):
    """Ce qui sert aux badges et à la page « Mes points »."""
    from interactions.models import Verification
    from signalements.models import STATUT_RESOLU, Signalement

    resolus = Signalement.objects.filter(utilisateur=utilisateur, statut__code=STATUT_RESOLU)
    numeros = semaines(resolus.exclude(date_resolution=None).values_list('date_resolution', flat=True))
    longueurs = series(numeros)
    # Série en cours : la dernière suite, si elle touche cette semaine ou la précédente
    cette_semaine = semaines([timezone.now()])[0]
    en_cours = longueurs[-1] if numeros and numeros[-1] >= cette_semaine - 1 else 0
    communes, communes_total = communes_d_une_region(resolus)
    return {
        'resolus': resolus.count(),
        'exemplaires': resolus.filter(est_exemplaire=True).count(),
        'communes': communes,
        'communes_total': communes_total,
        'leve_tot': int(resolus.annotate(heure=ExtractHour('date_creation')).filter(heure__lt=7).exists()),
        'urgences': resolus.filter(est_urgence=True).count(),
        'serie': max(longueurs, default=0),
        'series_completes': sum(n // SEMAINES_SERIE for n in longueurs),
        'serie_en_cours': en_cours,
        'verifications': Verification.objects.filter(
            utilisateur=utilisateur, reponse=Verification.OUI, etat=Verification.RETENUE,
        ).exclude(photo='').count(),
    }


def catalogue_badges(utilisateur, valeurs=None):
    """Tous les badges, obtenus ou non, avec la progression vers chacun."""
    valeurs = valeurs or mesures(utilisateur)
    obtenus = dict(BadgeObtenu.objects.filter(utilisateur=utilisateur).values_list('code', 'date'))
    resultat = []
    for code, nom, description, mesure, seuil in BADGES:
        seuil = seuil or max(1, valeurs['communes_total'])
        resultat.append({
            'code': code,
            'nom': nom,
            'description': description,
            'obtenu': code in obtenus,
            'date': obtenus[code].isoformat() if code in obtenus else None,
            'valeur': min(valeurs[mesure], seuil),
            'seuil': seuil,
        })
    return resultat


def regles():
    """Barème en vigueur et niveaux, tels que les pages les expliquent."""
    return {
        'bareme': {
            **bareme_au(), 'confirmations': CONFIRMATIONS_RECOMPENSEES,
            'semaines_serie': SEMAINES_SERIE, 'quartier_peu_couvert': 1.5,
            'certifie': MULTIPLICATEUR_CERTIFIE,
            'mission_min': BONUS_MISSION_MIN, 'mission_max': BONUS_MISSION_MAX,
        },
        'niveaux': [
            {
                'code': code, 'nom': nom, 'resolus': seuil, 'fiabilite': fia, 'bonus': bonus,
                'avantages': [{'texte': texte, 'a_venir': a_venir} for texte, a_venir in AVANTAGES[code]],
            }
            for seuil, fia, code, nom, bonus in NIVEAUX
        ],
        'fiabilite_minimum': FIABILITE_MINIMUM_JUGES,
    }


def citoyens():
    """Comptes qui gagnent des points (même règle que gagne_des_points, en requête)."""
    from utilisateurs.models import ROLE_ADMINISTRATEUR, Utilisateur

    return (
        Utilisateur.objects.filter(is_active=True, is_superuser=False, service__isnull=True)
        .exclude(role__nom=ROLE_ADMINISTRATEUR)
    )


def classement(periode='tout', region=None, commune=None, quartier=None, service=None):
    """
    Citoyens classés par points gagnés sur la période et dans la zone ou le
    service choisis : [{'utilisateur', 'points', 'resolus', 'rang'}], rang
    partagé en cas d'égalité. Les bonus de niveau et de série n'ont pas de
    lieu : ils ne comptent que dans le classement de tout le pays.
    """
    mouvements = MouvementPoints.objects.filter(utilisateur__in=citoyens())
    if periode == 'mois':
        debut = timezone.localtime().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        mouvements = mouvements.filter(date__gte=debut)
    if quartier:
        mouvements = mouvements.filter(signalement__quartier_id=quartier)
    elif commune:
        mouvements = mouvements.filter(signalement__quartier__commune_id=commune)
    elif region:
        mouvements = mouvements.filter(signalement__quartier__commune__region_id=region)
    if service:
        mouvements = mouvements.filter(signalement__sous_categorie__categorie_id=service)
    lignes = list(
        mouvements.values('utilisateur').order_by()
        .annotate(total=Sum('points'), resolus=Count('id', filter=Q(motif=MouvementPoints.RESOLUTION)))
        .filter(total__gt=0)
        .order_by('-total', 'utilisateur__date_creation')
    )
    resultat, rang, precedent = [], 0, None
    for i, l in enumerate(lignes, start=1):
        if l['total'] != precedent:
            rang, precedent = i, l['total']
        resultat.append({'utilisateur': l['utilisateur'], 'points': l['total'], 'resolus': l['resolus'], 'rang': rang})
    return resultat


# ==========================================
# ÉCRITURE DES MOUVEMENTS
# ==========================================

def disponible_des_maintenant(signalement, nature):
    """
    Lot 4 : des points sont payables tout de suite s'ils ne dépendent
    d'aucune réparation (bonus de niveau, de série), si la réparation est
    déjà confirmée par les habitants, ou pour un faux « résolu » démasqué
    (le service a tranché), pour un signalement décisif (le service a
    confirmé l'identification du responsable) ou pour un signalement validé
    pour une mission (lot 5). Sinon, ils restent « en attente ».
    """
    return (
        signalement is None
        or nature in (MouvementPoints.FAUX_RESOLU, MouvementPoints.DECISIF, MouvementPoints.MISSION)
        or signalement.date_confirmation is not None
    )


def liberer(signalement, quand=None):
    """Réparation confirmée : les points en attente de ce signalement deviennent disponibles."""
    return MouvementPoints.objects.filter(signalement=signalement, disponible_le=None).update(
        disponible_le=quand or timezone.now(),
    )


def ecrire(utilisateur_id, signalement, nature, motif, points, libelle):
    """Une ligne d'historique et le total du compte (dans la transaction de l'appelant)."""
    from utilisateurs.models import Utilisateur

    maintenant = timezone.now()
    disponible = disponible_des_maintenant(signalement, nature)
    if points < 0 and signalement is not None:
        # Une reprise (signalement retiré) compte tout de suite, et les gains
        # en attente qu'elle annule aussi : rien ne reste bloqué « en attente »
        disponible = True
        MouvementPoints.objects.filter(
            utilisateur_id=utilisateur_id, signalement=signalement, nature=nature, disponible_le=None,
        ).update(disponible_le=maintenant)
    mouvement = MouvementPoints.objects.create(
        utilisateur_id=utilisateur_id, signalement=signalement, nature=nature,
        motif=motif, points=points, libelle=libelle[:200],
        disponible_le=maintenant if disponible else None,
    )
    Utilisateur.objects.filter(pk=utilisateur_id).update(points=F('points') + points)
    return mouvement


def verrouiller(*ids):
    """Verrou sur les comptes : deux actions simultanées ne comptent pas double."""
    from utilisateurs.models import Utilisateur

    list(Utilisateur.objects.select_for_update().filter(pk__in=ids).order_by('pk').values_list('pk', flat=True))


def gain_unique(auteur_id, signalement, nature, motif_gain, montant, merite, libelle_gain):
    """
    Gain versé une seule fois par signalement (résolution, exemplaire) :
    figé une fois versé (rouvrir ou changer la priorité ne le change pas),
    annulé si le signalement est retiré du site, rétabli s'il revient.
    Retourne la liste des mouvements écrits.
    """
    lignes = MouvementPoints.objects.filter(utilisateur_id=auteur_id, signalement=signalement, nature=nature)
    deja = lignes.aggregate(total=Sum('points'))['total'] or 0
    premier = lignes.filter(motif=motif_gain).order_by('date', 'id').first()
    retire = signalement.date_suppression is not None
    titre = f"« {signalement.titre[:80]} »"
    mouvements = []

    if premier is None and deja < 0:
        # Ancienne pénalité de retrait (règle d'avant le 19 décembre 2026) : rendue
        mouvements.append(ecrire(
            auteur_id, signalement, nature, MouvementPoints.CORRECTION, -deja,
            f"Fin des pénalités : un retrait ne coûte plus de points ({titre})",
        ))
        deja = 0

    if retire:
        attendu = 0
    elif premier:
        attendu = premier.points
    else:
        attendu = montant if merite else 0
    ecart = attendu - deja
    if not ecart:
        return mouvements

    if retire and ecart < 0:
        motif, libelle = MouvementPoints.RETRAIT, f"Signalement retiré du site, ses points sont annulés : {titre}"
    elif retire:
        motif, libelle = MouvementPoints.CORRECTION, f"Fin des pénalités : un retrait ne coûte plus de points ({titre})"
    elif premier is None:
        motif, libelle = motif_gain, libelle_gain
    elif ecart > 0:
        motif, libelle = MouvementPoints.RESTAURATION, f"Signalement remis en ligne : {titre}"
    else:
        motif, libelle = MouvementPoints.CORRECTION, f"Correction : {titre}"
    mouvements.append(ecrire(auteur_id, signalement, nature, motif, ecart, libelle))
    return mouvements


def libelle_resolution(signalement):
    details = [signalement.get_priorite_display().lower()]
    if signalement.est_urgence:
        details.append('urgence')
    if signalement.quartier_peu_couvert and signalement.auteur_certifie:
        details.append('quartier peu couvert et signaleur certifié × 1,5, sans cumul')
    elif signalement.quartier_peu_couvert:
        details.append('quartier peu couvert × 1,5')
    elif signalement.auteur_certifie:
        details.append('signaleur certifié × 1,5')
    return f"Problème résolu ({', '.join(details)}) : « {signalement.titre[:80]} »"


def confirmateurs_eligibles(signalement, limite=CONFIRMATIONS_RECOMPENSEES, deja=()):
    """
    Les premiers citoyens qui ont confirmé le problème avant sa résolution
    (hors soutiens venus d'un doublon et hors auteur), à la suite de `deja`.
    """
    from interactions.models import Vote

    elus = list(deja)
    if not signalement.date_resolution or len(elus) >= limite:
        return elus
    votes = (
        Vote.objects.filter(signalement=signalement, par_doublon=False, date_vote__lte=signalement.date_resolution)
        .exclude(utilisateur_id=signalement.utilisateur_id)
        .select_related('utilisateur', 'utilisateur__role').order_by('date_vote', 'id')
    )
    for vote in votes:
        if len(elus) >= limite:
            break
        if vote.utilisateur_id not in elus and gagne_des_points(vote.utilisateur):
            elus.append(vote.utilisateur_id)
    return elus


def aligner(signalement, nature, attendus, libelle_gain):
    """
    Met les points d'une nature (pour ce signalement) au montant attendu de
    chaque compte {id: points} et écrit les différences. Un compte absent de
    `attendus` mais déjà payé garde ses points (rien n'est jamais retiré),
    sauf si le signalement est retiré du site.
    """
    lignes = (
        MouvementPoints.objects.filter(signalement=signalement, nature=nature)
        .values('utilisateur').order_by()
        .annotate(total=Sum('points'), gains=Sum('points', filter=Q(motif=nature)))
    )
    totaux = {l['utilisateur']: (l['total'], l['gains'] or 0) for l in lignes}
    retire = signalement.date_suppression is not None
    cibles = {uid: 0 for uid in totaux} if retire else {
        uid: max(attendus.get(uid, 0), gains) for uid, (_, gains) in totaux.items()
    } | {uid: v for uid, v in attendus.items() if uid not in totaux}

    titre = f"« {signalement.titre[:80]} »"
    mouvements = []
    if cibles:
        verrouiller(*cibles)
    for uid, cible in cibles.items():
        deja, gains = totaux.get(uid, (0, 0))
        ecart = cible - deja
        if not ecart:
            continue
        if ecart < 0:
            motif, libelle = MouvementPoints.RETRAIT, f"Signalement retiré du site, points annulés : {titre}"
        elif deja < gains:
            motif, libelle = MouvementPoints.RESTAURATION, f"Signalement remis en ligne : {titre}"
        else:
            motif, libelle = nature, libelle_gain
        mouvements.append(ecrire(uid, signalement, nature, motif, ecart, libelle))
    return mouvements


def verifications(signalement):
    """
    +3 par réparation vérifiée photo à l'appui (réponse « oui » retenue :
    résolution confirmée), +10 par faux « résolu » démasqué (réponse « non »
    retenue : contestation confirmée).
    """
    from interactions.models import Verification

    retenues = Verification.objects.filter(
        signalement=signalement, etat=Verification.RETENUE,
    ).select_related('utilisateur', 'utilisateur__role')
    verifiees, faux = {}, {}
    for v in retenues:
        if not gagne_des_points(v.utilisateur):
            continue
        b = bareme_au(v.date_decision or v.date)
        if v.reponse == Verification.OUI and v.photo:
            verifiees[v.utilisateur_id] = verifiees.get(v.utilisateur_id, 0) + b['verification']
        elif v.reponse == Verification.NON:
            faux[v.utilisateur_id] = faux.get(v.utilisateur_id, 0) + b['faux_resolu']
    titre = f"« {signalement.titre[:80]} »"
    return (
        aligner(signalement, MouvementPoints.VERIFICATION, verifiees,
                f"Réparation vérifiée, photo à l'appui : {titre}")
        + aligner(signalement, MouvementPoints.FAUX_RESOLU, faux,
                  f"Faux « résolu » démasqué, le problème est rouvert : {titre}")
    )


def confirmations(signalement):
    """
    +1 pour chacun des 5 premiers citoyens qui ont confirmé le problème avant
    sa résolution. Versé une fois, gardé même si le problème est rouvert ;
    annulé si le signalement est retiré du site.
    """
    from interactions.models import Vote
    from signalements.models import STATUT_RESOLU

    lignes = (
        MouvementPoints.objects.filter(signalement=signalement, nature=MouvementPoints.CONFIRMATION)
        .values('utilisateur').order_by()
        .annotate(total=Sum('points'), gains=Count('id', filter=Q(motif=MouvementPoints.CONFIRMATION)))
    )
    totaux = {l['utilisateur']: l['total'] for l in lignes}
    recompenses = [l['utilisateur'] for l in lignes if l['gains']]
    retire = signalement.date_suppression is not None

    if retire:
        attendus = {uid: 0 for uid in totaux}
    else:
        elus = list(recompenses)
        if signalement.statut.code == STATUT_RESOLU and signalement.date_resolution and len(elus) < CONFIRMATIONS_RECOMPENSEES:
            votes = (
                Vote.objects.filter(signalement=signalement, par_doublon=False, date_vote__lte=signalement.date_resolution)
                .exclude(utilisateur_id=signalement.utilisateur_id)
                .select_related('utilisateur', 'utilisateur__role').order_by('date_vote', 'id')
            )
            for vote in votes:
                if len(elus) >= CONFIRMATIONS_RECOMPENSEES:
                    break
                if vote.utilisateur_id not in elus and gagne_des_points(vote.utilisateur):
                    elus.append(vote.utilisateur_id)
        montant = bareme_au(moment_du_gain(signalement))['confirmation']
        attendus = {uid: montant for uid in elus}

    mouvements = []
    titre = f"« {signalement.titre[:80]} »"
    if attendus:
        verrouiller(*attendus)
    for uid, attendu in attendus.items():
        ecart = attendu - totaux.get(uid, 0)
        if not ecart:
            continue
        if retire:
            motif, libelle = MouvementPoints.RETRAIT, f"Signalement retiré du site, confirmation annulée : {titre}"
        elif uid in recompenses:
            motif, libelle = MouvementPoints.RESTAURATION, f"Signalement remis en ligne : {titre}"
        else:
            motif, libelle = MouvementPoints.CONFIRMATION, f"Vous l'aviez confirmé, il est résolu : {titre}"
        mouvements.append(ecrire(uid, signalement, MouvementPoints.CONFIRMATION, motif, ecart, libelle))
    return mouvements


def signalement_decisif(signalement):
    """Le service a confirmé que ce signalement a permis d'identifier le responsable."""
    from signalements.models import STATUT_REJETE, CauseDegat

    return (
        signalement.statut.code != STATUT_REJETE
        and CauseDegat.objects.filter(signalement=signalement, responsable_identifie=True).exists()
    )


def mission_validee(signalement):
    """Lot 5 : la contribution validée de ce signalement à une mission, ou None."""
    from missions.models import ContributionMission

    return (
        ContributionMission.objects.select_related('mission')
        .filter(signalement=signalement, etat=ContributionMission.VALIDEE).first()
    )


def ajuster(signalement, notifier_auteur=True):
    """
    Met les points liés à ce signalement en accord avec son état : auteur
    (résolution, exemplaire), 5 premiers qui l'ont confirmé, puis niveau,
    séries et badges de chacun. Retourne les mouvements écrits.
    """
    from signalements.models import STATUT_RESOLU

    auteur = signalement.utilisateur
    resolu = signalement.statut.code == STATUT_RESOLU
    b = bareme_au(moment_du_gain(signalement))
    mouvements = []
    with transaction.atomic():
        if gagne_des_points(auteur):
            verrouiller(auteur.pk)
            mouvements += gain_unique(
                auteur.pk, signalement, MouvementPoints.RESOLUTION, MouvementPoints.RESOLUTION,
                bareme(signalement), resolu, libelle_resolution(signalement),
            )
            mouvements += gain_unique(
                auteur.pk, signalement, MouvementPoints.EXEMPLAIRE, MouvementPoints.EXEMPLAIRE,
                b['exemplaire'], resolu and signalement.est_exemplaire,
                f"Signalement jugé exemplaire par le service : « {signalement.titre[:80]} »",
            )
            # Lot 4 bis : le signalement a permis d'identifier le responsable du dégât
            mouvements += gain_unique(
                auteur.pk, signalement, MouvementPoints.DECISIF, MouvementPoints.DECISIF,
                b['decisif'], signalement_decisif(signalement),
                f"Signalement décisif, le responsable a été identifié : « {signalement.titre[:80]} »",
            )
            # Lot 5 : signalement validé pour une mission (bonus de la mission)
            mission = mission_validee(signalement)
            mouvements += gain_unique(
                auteur.pk, signalement, MouvementPoints.MISSION, MouvementPoints.MISSION,
                mission.bonus if mission else 0, mission is not None,
                f"Signalement validé pour la mission « {mission.mission.titre[:60] if mission else ''} » : "
                f"« {signalement.titre[:60]} »",
            )
        mouvements += confirmations(signalement)
        mouvements += verifications(signalement)

        # Niveau, séries et badges : l'auteur (sa fiabilité bouge aussi avec
        # un rejet ou un retrait) et ceux dont les points ont changé
        concernes = {m.utilisateur_id for m in mouvements}
        if gagne_des_points(auteur):
            concernes.add(auteur.pk)
        bilans = {uid: ajuster_utilisateur(uid) for uid in concernes}

        if notifier_auteur:
            prevenir(signalement, mouvements, bilans)
    return mouvements


def ajuster_utilisateur(utilisateur_id):
    """
    Statistiques recopiées sur le compte (résolus, jugés, niveau), bonus de
    niveau, bonus de série et badges. Rien n'est jamais retiré.
    Retourne {'mouvements': [...], 'niveau': nouveau niveau ou None, 'badges': [...]}.
    """
    from signalements.models import STATUT_REJETE, STATUT_RESOLU, Signalement
    from utilisateurs.models import Utilisateur

    bilan = {'mouvements': [], 'niveau': None, 'badges': []}
    with transaction.atomic():
        verrouiller(utilisateur_id)
        utilisateur = Utilisateur.objects.select_related('role').get(pk=utilisateur_id)
        if not gagne_des_points(utilisateur):
            return bilan

        compte = Signalement.tous.filter(utilisateur=utilisateur).aggregate(
            resolus=Count('id', filter=Q(date_suppression__isnull=True, statut__code=STATUT_RESOLU)),
            rejetes=Count('id', filter=Q(
                date_suppression__isnull=True, statut__code=STATUT_REJETE, doublon_de__isnull=True,
            )),
            retires=Count('id', filter=Q(date_suppression__isnull=False)),
        )
        juges = compte['resolus'] + compte['rejetes'] + compte['retires']
        n = niveau(compte['resolus'], fiabilite(compte['resolus'], juges))
        Utilisateur.objects.filter(pk=utilisateur_id).update(
            nb_resolus=compte['resolus'], nb_juges=juges, niveau=n['code'],
        )

        # Bonus de niveau : un par niveau atteint (niveaux franchis d'un coup compris)
        donnes = MouvementPoints.objects.filter(utilisateur_id=utilisateur_id, motif=MouvementPoints.NIVEAU).count()
        nouveaux = NIVEAUX[donnes + 1:n['rang']]
        for seuil, _, code, nom, bonus in nouveaux:
            bilan['mouvements'].append(ecrire(
                utilisateur_id, None, MouvementPoints.NIVEAU, MouvementPoints.NIVEAU, bonus,
                f"Nouveau niveau : {nom} ({seuil} problèmes résolus)",
            ))
        if nouveaux:
            bilan['niveau'] = n

        # Séries de 4 semaines
        valeurs = mesures(utilisateur)
        versees = MouvementPoints.objects.filter(utilisateur_id=utilisateur_id, motif=MouvementPoints.SERIE).count()
        for _ in range(valeurs['series_completes'] - versees):
            bilan['mouvements'].append(ecrire(
                utilisateur_id, None, MouvementPoints.SERIE, MouvementPoints.SERIE, bareme_au()['serie'],
                f"{SEMAINES_SERIE} semaines de suite avec un problème résolu",
            ))

        # Badges
        for badge in catalogue_badges(utilisateur, valeurs):
            if not badge['obtenu'] and badge['valeur'] >= badge['seuil']:
                BadgeObtenu.objects.get_or_create(utilisateur_id=utilisateur_id, code=badge['code'])
                bilan['badges'].append(badge['nom'])
    return bilan


# ==========================================
# NOTIFICATIONS
# ==========================================

def prevenir(signalement, mouvements, bilans):
    """Une notification par personne (dans le site, pas d'email)."""
    from notifications.models import Notification
    from notifications.services import notifier
    from utilisateurs.models import Utilisateur

    par_personne = {}
    for m in mouvements:
        par_personne.setdefault(m.utilisateur_id, []).append(m)
    for uid, bilan in bilans.items():
        par_personne.setdefault(uid, [])
        par_personne[uid] += bilan['mouvements']

    lien_signalement = None if signalement.date_suppression else signalement
    for uid, lignes in par_personne.items():
        bilan = bilans.get(uid, {'niveau': None, 'badges': []})
        if not lignes and not bilan['badges']:
            continue
        personne = Utilisateur.objects.get(pk=uid)
        total = sum(m.points for m in lignes)
        n = niveau_de(personne)
        if bilan['niveau']:
            titre = f"Nouveau niveau : {bilan['niveau']['nom']}"
        elif total > 0:
            titre = f"+{total} point{'s' if total > 1 else ''}"
        elif total < 0:
            titre = f"{total} points"
        else:
            titre = f"Nouveau badge : {bilan['badges'][0]}"
        phrases = [f"{m.libelle} ({m.points:+d})." for m in lignes]
        if bilan['badges']:
            phrases.append(f"Badge{'s' if len(bilan['badges']) > 1 else ''} obtenu{'s' if len(bilan['badges']) > 1 else ''} : {', '.join(bilan['badges'])}.")
        phrases.append(f"Vous avez {personne.points} points, niveau « {n['nom']} ».")
        notifier(
            [personne], Notification.POINTS, titre, message=' '.join(phrases),
            signalement=lien_signalement if any(m.signalement_id for m in lignes) else None,
            lien='/profil#points', email=False,
        )


# ==========================================
# RECALCUL (données existantes, démonstration)
# ==========================================

def calculer_quartiers_peu_couverts(signalements):
    """Fixe une fois pour toutes « quartier peu couvert » des signalements pas encore calculés."""
    from signalements.models import Signalement

    nombre = 0
    for s in signalements.filter(quartier_peu_couvert=None).only('pk', 'quartier_id', 'date_creation'):
        Signalement.tous.filter(pk=s.pk).update(
            quartier_peu_couvert=quartier_peu_couvert(s.quartier_id, s.date_creation)
        )
        nombre += 1
    return nombre


def recalculer_tout(signalements=None, depuis_zero=False):
    """
    Met à jour les points de tous les signalements, puis le niveau, les
    séries et les badges de chaque citoyen concerné.
    depuis_zero : efface l'historique et recompte tout (données de test
    seulement : l'historique est la base de la rémunération).
    """
    from signalements.models import Signalement
    from utilisateurs.models import Utilisateur

    if signalements is None:
        # Y compris la corbeille : les gains d'un signalement retiré sont annulés
        signalements = Signalement.tous.all()
    if depuis_zero:
        # Lignes de ces signalements, bonus et badges de leurs auteurs ; les
        # points gagnés ailleurs par les votants sont gardés
        auteurs = Utilisateur.objects.filter(pk__in=signalements.values('utilisateur'))
        votants = Utilisateur.objects.filter(pk__in=signalements.values('votes__utilisateur'))
        MouvementPoints.objects.filter(signalement__in=signalements).delete()
        MouvementPoints.objects.filter(utilisateur__in=auteurs, signalement=None).delete()
        BadgeObtenu.objects.filter(utilisateur__in=auteurs).delete()
        for compte in (auteurs | votants).distinct():
            total = MouvementPoints.objects.filter(utilisateur=compte).aggregate(total=Sum('points'))['total'] or 0
            Utilisateur.objects.filter(pk=compte.pk).update(points=total)

    calculer_quartiers_peu_couverts(signalements)
    crees = 0
    for s in signalements.select_related('utilisateur', 'utilisateur__role', 'statut').order_by('date_creation').iterator():
        crees += len(ajuster(s, notifier_auteur=False))
    # Comptes sans mouvement récent : statistiques et badges à jour quand même
    for uid in signalements.exclude(utilisateur=None).values_list('utilisateur', flat=True).distinct():
        crees += len(ajuster_utilisateur(uid)['mouvements'])
    return crees
