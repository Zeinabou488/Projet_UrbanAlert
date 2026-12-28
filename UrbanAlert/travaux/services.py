# ==========================================
# ANNONCES DE TRAVAUX : RÈGLES (lot 8)
# - publiées par l'administrateur du service (pour son service) ou par
#   l'administrateur général (pour le service choisi) ; jamais par un agent ;
# - zone en Guinée, rayon de 50 m à 3 km, 90 jours au plus, fin après
#   le début, début pas plus d'un jour dans le passé ;
# - les habitants abonnés aux quartiers concernés (alertes de quartier)
#   sont prévenus à la publication ;
# - jamais effacées : annulées avec un motif, que les abonnés reçoivent ;
# - « Signaler » montre les annonces en cours (ou qui commencent dans les
#   3 jours) dont la zone contient le point choisi.
# ==========================================

from datetime import datetime, timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from localisation.models import Quartier
from localisation.zones import dans_guinee
from missions.services import distance_m, lire_decimal, lire_entier
from moderation.services import ActionInterdite, ActionRefusee, journaliser_admin
from notifications.models import Notification
from notifications.services import notifier
from signalements.models import CategorieProbleme, SousCategorie

from .models import (
    DESCRIPTION_MAX, DESCRIPTION_MIN, DUREE_MAX_JOURS, RAYON_MAX_M, RAYON_MIN_M, TITRE_MAX, TITRE_MIN,
    AnnonceTravaux,
)

JOURS_AVANT_DEBUT = 3      # « Signaler » montre aussi les travaux qui commencent bientôt
QUARTIERS_MAX = 15


def nom_du_service(categorie):
    return categorie.service or categorie.nom


def peut_gerer(utilisateur, annonce=None, categorie_id=None):
    """L'administrateur général gère tout ; l'administrateur de service, son service."""
    if not utilisateur.is_authenticated or not utilisateur.est_responsable:
        return False
    if utilisateur.est_administrateur:
        return True
    cible = annonce.categorie_id if annonce is not None else categorie_id
    return cible == utilisateur.service_id


def lire_moment(valeur, champ):
    """Date et heure (AAAA-MM-JJTHH:MM, heure de Conakry) ou date seule (AAAA-MM-JJ)."""
    texte = str(valeur or '').strip()
    moment = parse_datetime(texte) if 'T' in texte else None
    if moment is None:
        try:
            moment = datetime.strptime(texte, '%Y-%m-%d')
        except ValueError:
            raise ActionRefusee(f"Indiquez la date {champ}.")
    if timezone.is_naive(moment):
        moment = timezone.make_aware(moment)
    return moment


def lire_valeurs(valeurs, utilisateur, annonce=None):
    """Contrôle tous les champs ; retourne (champs, quartiers, sous_categories)."""
    if utilisateur.est_administrateur:
        try:
            categorie = CategorieProbleme.objects.get(pk=int(valeurs.get('categorie') or 0))
        except (CategorieProbleme.DoesNotExist, TypeError, ValueError):
            if annonce is None:
                raise ActionRefusee("Choisissez le service qui annonce les travaux.")
            categorie = annonce.categorie
    else:
        categorie = utilisateur.service

    nature = str(valeurs.get('nature') or AnnonceTravaux.TRAVAUX)
    if nature not in dict(AnnonceTravaux.NATURES):
        raise ActionRefusee("Nature inconnue.")
    titre = ' '.join(str(valeurs.get('titre') or '').split())
    if not TITRE_MIN <= len(titre) <= TITRE_MAX:
        raise ActionRefusee(f"Titre : entre {TITRE_MIN} et {TITRE_MAX} caractères.")
    description = str(valeurs.get('description') or '').strip()
    if not DESCRIPTION_MIN <= len(description) <= DESCRIPTION_MAX:
        raise ActionRefusee(
            f"Expliquez aux habitants ce qui se passe et ce qui change pour eux "
            f"({DESCRIPTION_MIN} à {DESCRIPTION_MAX} caractères)."
        )
    lieu = ' '.join(str(valeurs.get('lieu') or '').split())[:200]

    latitude = lire_decimal(valeurs.get('latitude'), 'latitude')
    longitude = lire_decimal(valeurs.get('longitude'), 'longitude')
    if not dans_guinee(latitude, longitude):
        raise ActionRefusee("Placez le centre de la zone en Guinée.")
    rayon = lire_entier(valeurs.get('rayon_m'), 'rayon', RAYON_MIN_M, RAYON_MAX_M)

    debut = lire_moment(valeurs.get('debut'), 'de début')
    fin = lire_moment(valeurs.get('fin'), 'de fin')
    if len(str(valeurs.get('fin') or '').strip()) == 10:
        fin = fin.replace(hour=23, minute=59, second=59)
    if fin <= debut:
        raise ActionRefusee("La fin doit venir après le début.")
    if fin - debut > timedelta(days=DUREE_MAX_JOURS):
        raise ActionRefusee(f"Une annonce couvre {DUREE_MAX_JOURS} jours au plus : publiez-en une autre ensuite.")
    if annonce is None and debut < timezone.now() - timedelta(days=1):
        raise ActionRefusee("Le début ne peut pas être passé de plus d'un jour.")
    if fin < timezone.now():
        raise ActionRefusee("Ces travaux seraient déjà terminés : vérifiez la date de fin.")

    ids_quartiers = lire_ids(valeurs.get('quartiers'), "Quartiers")
    if len(ids_quartiers) > QUARTIERS_MAX:
        raise ActionRefusee(f"{QUARTIERS_MAX} quartiers au plus.")
    quartiers = list(Quartier.objects.filter(pk__in=ids_quartiers))
    if len(quartiers) != len(ids_quartiers):
        raise ActionRefusee("Quartier inconnu.")
    ids_types = lire_ids(valeurs.get('sous_categories'), "Types de problèmes")
    sous_categories = list(SousCategorie.objects.filter(pk__in=ids_types, categorie=categorie))
    if len(sous_categories) != len(ids_types):
        raise ActionRefusee("Choisissez des types de problèmes de ce service.")

    champs = {
        'categorie': categorie, 'nature': nature, 'titre': titre, 'description': description, 'lieu': lieu,
        'latitude': latitude, 'longitude': longitude, 'rayon_m': rayon, 'debut': debut, 'fin': fin,
    }
    return champs, quartiers, sous_categories


def lire_ids(valeur, champ):
    valeur = valeur or []
    if not isinstance(valeur, (list, tuple)):
        raise ActionRefusee(f"{champ} : une liste est attendue.")
    try:
        return {int(i) for i in valeur}
    except (TypeError, ValueError):
        raise ActionRefusee(f"{champ} : identifiants invalides.")


def periode(annonce):
    debut, fin = timezone.localtime(annonce.debut), timezone.localtime(annonce.fin)
    return f"du {debut:%d/%m à %Hh%M} au {fin:%d/%m à %Hh%M}".replace('h00', 'h')


def nature(annonce):
    """« coupure d'eau », « travaux »… : se place au milieu d'une phrase."""
    libelle = annonce.get_nature_display()
    return libelle[:1].lower() + libelle[1:]


# Textes de la publication (partagés avec les données de démonstration)
def motif_publication(annonce):
    return f"Annonce publiée ({nature(annonce)}), {periode(annonce)}"


def titre_publication(annonce):
    return f"Nouvelle annonce ({nature(annonce)}) : « {annonce.titre} »"[:200]


def message_publication(annonce):
    return (
        f"{nom_du_service(annonce.categorie)} annonce : {annonce.titre}, {periode(annonce)}"
        + (f" ({annonce.lieu})" if annonce.lieu else '') + ". " + annonce.description[:300]
    )


def prevenir_les_quartiers(annonce, titre, message, sauf=None):
    """Habitants abonnés aux quartiers concernés (alertes de quartier, lot 7)."""
    from interactions.models import AlerteQuartier

    abonnes = {
        a.utilisateur for a in AlerteQuartier.objects.filter(
            quartier__in=annonce.quartiers.all(), utilisateur__is_active=True,
        ).select_related('utilisateur')
    }
    if abonnes:
        notifier(
            list(abonnes), Notification.TRAVAUX, titre[:200], message=message,
            lien=f'/travaux#annonce-{annonce.pk}', sauf=sauf, email=False,
        )
    return len(abonnes)


def publier(valeurs, utilisateur):
    if not utilisateur.est_responsable:
        raise ActionInterdite("Les annonces de travaux sont publiées par l'administrateur du service.")
    champs, quartiers, sous_categories = lire_valeurs(valeurs, utilisateur)
    with transaction.atomic():
        annonce = AnnonceTravaux.objects.create(**champs, cree_par=utilisateur)
        annonce.quartiers.set(quartiers)
        annonce.sous_categories.set(sous_categories)
        journaliser_admin(
            utilisateur, 'annonce', f"Annonce : {annonce.titre}",
            motif_publication(annonce), annonce.categorie,
        )
    prevenus = prevenir_les_quartiers(
        annonce,
        titre_publication(annonce), message_publication(annonce), sauf=utilisateur,
    )
    return annonce, prevenus


def annonce_geree(pk, utilisateur, verrou=False):
    qs = AnnonceTravaux.objects.select_related('categorie')
    if verrou:
        qs = qs.select_for_update(of=('self',))
    annonce = get_object_or_404(qs, pk=pk)
    if not peut_gerer(utilisateur, annonce):
        raise ActionInterdite(
            f"Cette annonce est publiée par « {nom_du_service(annonce.categorie)} » : "
            "vous pouvez la consulter, mais pas la modifier."
        )
    return annonce


def modifier(pk, valeurs, utilisateur):
    with transaction.atomic():
        annonce = annonce_geree(pk, utilisateur, verrou=True)
        if annonce.annulee_le:
            raise ActionRefusee("Cette annonce est annulée : publiez-en une nouvelle.")
        champs, quartiers, sous_categories = lire_valeurs(valeurs, utilisateur, annonce)
        for nom, valeur in champs.items():
            setattr(annonce, nom, valeur)
        annonce.save()
        annonce.quartiers.set(quartiers)
        annonce.sous_categories.set(sous_categories)
        journaliser_admin(
            utilisateur, 'annonce', f"Annonce : {annonce.titre}", f"Annonce modifiée, {periode(annonce)}",
            annonce.categorie,
        )
    return annonce


def annuler(pk, motif, utilisateur):
    motif = ' '.join(str(motif or '').split())
    if len(motif) < 5:
        raise ActionRefusee("Expliquez pourquoi l'annonce est annulée : les habitants prévenus le recevront.")
    with transaction.atomic():
        annonce = annonce_geree(pk, utilisateur, verrou=True)
        if annonce.annulee_le:
            raise ActionRefusee("Cette annonce est déjà annulée.")
        annonce.annulee_le = timezone.now()
        annonce.annulee_par = utilisateur
        annonce.motif_annulation = motif[:DESCRIPTION_MAX]
        annonce.save(update_fields=['annulee_le', 'annulee_par', 'motif_annulation', 'date_modification'])
        journaliser_admin(utilisateur, 'annonce', f"Annonce : {annonce.titre}", f"Annonce annulée : {motif}", annonce.categorie)
    prevenir_les_quartiers(
        annonce, f"Annonce annulée : « {annonce.titre} »",
        f"{nom_du_service(annonce.categorie)} annule cette annonce. Motif : {motif}", sauf=utilisateur,
    )
    return annonce


def publiques(maintenant=None):
    """En cours et à venir, ni annulées ni terminées."""
    maintenant = maintenant or timezone.now()
    return AnnonceTravaux.objects.filter(annulee_le__isnull=True, fin__gte=maintenant)


def au_point(latitude, longitude, sous_categorie=None, maintenant=None):
    """
    Annonces qui couvrent ce point : en cours ou qui commencent dans les
    3 jours ; pour un type de problème donné, seulement celles de son
    service qui le concernent (toutes les siennes si l'annonce n'en précise pas).
    """
    maintenant = maintenant or timezone.now()
    candidates = (
        publiques(maintenant).filter(debut__lte=maintenant + timedelta(days=JOURS_AVANT_DEBUT))
        .select_related('categorie').prefetch_related('sous_categories', 'quartiers__commune')
    )
    if sous_categorie is not None:
        candidates = candidates.filter(categorie_id=sous_categorie.categorie_id)
    trouvees = []
    for a in candidates:
        if distance_m(a.latitude, a.longitude, latitude, longitude) > a.rayon_m:
            continue
        types = [sc.pk for sc in a.sous_categories.all()]
        if sous_categorie is not None and types and sous_categorie.pk not in types:
            continue
        trouvees.append(a)
    return trouvees
