# ==========================================
# POINTS ET NIVEAUX
#
# Règles (validées par Ibrahima) :
# - un citoyen gagne des points quand son signalement est RÉSOLU par le
#   service (photo de fin de travaux exigée) : seul un problème réel et
#   traité rapporte ;
# - barème selon la priorité fixée par le service : faible 10, moyenne 25,
#   élevée 50, +25 si le service l'a classé « urgence » ;
# - une seule fois par signalement : rouvert puis résolu à nouveau, il ne
#   rapporte pas deux fois ; rouvert, il garde ses points ;
# - retiré du site (faux, abusif) : −25 points, et les points déjà gagnés
#   pour ce signalement sont annulés ; remis en ligne : tout est rétabli ;
# - un rejet ou un doublon ne rapporte rien et ne coûte rien ;
# - seuls les citoyens gagnent des points (pas les agents ni les
#   administrateurs) ; un signalement anonyme compte aussi, sans que le
#   classement ne révèle lequel.
#
# ajuster() est la seule porte d'entrée : elle compare ce que le
# signalement devrait rapporter à ce qui a déjà été compté, et écrit la
# différence. L'appeler deux fois ne compte rien deux fois.
# ==========================================

from django.db import transaction
from django.db.models import F, Sum

from .models import MouvementPoints

BAREME = {'faible': 10, 'moyen': 25, 'eleve': 50}
BONUS_URGENCE = 25
PENALITE_RETRAIT = 25

# Seuils des niveaux (points minimum), du plus bas au plus haut
NIVEAUX = [
    (0, 'habitant', 'Habitant'),
    (50, 'vigilant', 'Vigilant'),
    (200, 'sentinelle', 'Sentinelle'),
    (500, 'gardien', 'Gardien du quartier'),
    (1000, 'pilier', 'Pilier de la ville'),
]


def niveau(points):
    """Niveau atteint, le suivant et la progression vers lui (0 à 100)."""
    actuel = NIVEAUX[0]
    suivant = None
    for i, palier in enumerate(NIVEAUX):
        if points >= palier[0]:
            actuel = palier
            suivant = NIVEAUX[i + 1] if i + 1 < len(NIVEAUX) else None
    progression = 100
    if suivant:
        etendue = suivant[0] - actuel[0]
        progression = max(0, min(100, round((points - actuel[0]) * 100 / etendue)))
    return {
        'code': actuel[1],
        'nom': actuel[2],
        'rang': NIVEAUX.index(actuel) + 1,
        'progression': progression,
        'suivant': {'nom': suivant[2], 'seuil': suivant[0], 'manque': suivant[0] - points} if suivant else None,
    }


def bareme(signalement):
    """Points d'un signalement résolu, selon sa gravité."""
    return BAREME.get(signalement.priorite, BAREME['moyen']) + (BONUS_URGENCE if signalement.est_urgence else 0)


def gagne_des_points(utilisateur):
    """Seuls les citoyens : les services et l'administration ne se notent pas eux-mêmes."""
    return utilisateur is not None and not utilisateur.is_superuser and not utilisateur.est_gestionnaire


def ajuster(signalement, notifier_auteur=True):
    """
    Met les points liés à ce signalement en accord avec son état.
    Retourne le mouvement créé (ou None si rien ne change).
    """
    from signalements.models import STATUT_RESOLU
    from utilisateurs.models import Utilisateur

    auteur = signalement.utilisateur
    if not gagne_des_points(auteur):
        return None

    with transaction.atomic():
        # Verrou sur le compte : deux actions simultanées ne comptent pas double
        Utilisateur.objects.select_for_update().filter(pk=auteur.pk).first()
        lignes = MouvementPoints.objects.filter(utilisateur=auteur, signalement=signalement)
        deja = lignes.aggregate(total=Sum('points'))['total'] or 0
        gain = lignes.filter(motif=MouvementPoints.RESOLUTION).first()
        resolu = signalement.statut.code == STATUT_RESOLU

        if signalement.date_suppression:
            attendu = -PENALITE_RETRAIT
        elif gain:
            attendu = gain.points
        elif resolu:
            attendu = bareme(signalement)
        else:
            attendu = 0

        ecart = attendu - deja
        if not ecart:
            return None

        titre = f"« {signalement.titre[:80]} »"
        if signalement.date_suppression:
            motif = MouvementPoints.RETRAIT
            libelle = f"Signalement retiré du site : {titre}"
        elif not gain and resolu:
            motif = MouvementPoints.RESOLUTION
            libelle = f"Problème résolu ({signalement.get_priorite_display().lower()}"
            libelle += f", urgence) : {titre}" if signalement.est_urgence else f") : {titre}"
        else:
            motif = MouvementPoints.RESTAURATION
            libelle = f"Signalement remis en ligne : {titre}"

        mouvement = MouvementPoints.objects.create(
            utilisateur=auteur, signalement=signalement, motif=motif, points=ecart, libelle=libelle,
        )
        Utilisateur.objects.filter(pk=auteur.pk).update(points=F('points') + ecart)
        auteur.refresh_from_db(fields=['points'])

        if notifier_auteur:
            prevenir(auteur, signalement, mouvement)
    return mouvement


def prevenir(auteur, signalement, mouvement):
    """Notification dans le site (pas d'email) du gain ou de la perte."""
    from notifications.models import Notification
    from notifications.services import notifier

    n = niveau(auteur.points)
    if mouvement.points > 0:
        titre = f"+{mouvement.points} points : merci pour votre signalement"
        message = f"{mouvement.libelle}. Vous avez {auteur.points} points, niveau « {n['nom']} »."
    else:
        titre = f"{mouvement.points} points"
        message = f"{mouvement.libelle}. Vous avez {auteur.points} points."
    notifier(
        [auteur], Notification.POINTS, titre, message=message,
        signalement=None if signalement.date_suppression else signalement,
        lien='/profil#points', email=False,
    )


def recalculer_tout(signalements=None):
    """Met à jour les points de tous les signalements (données existantes)."""
    from signalements.models import Signalement

    if signalements is None:
        # Y compris la corbeille : un signalement retiré coûte des points
        signalements = Signalement.tous.all()
    crees = 0
    for s in signalements.select_related('utilisateur', 'statut').iterator():
        if ajuster(s, notifier_auteur=False):
            crees += 1
    return crees
