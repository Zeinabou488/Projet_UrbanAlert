# ==========================================
# API : EXPORT OPEN311 GEOREPORT V2 (lot 8, question Q26)
# Le format standard des signalements urbains, pour que d'autres outils
# (villes, chercheurs, journalistes) lisent les données d'UrbanAlert.
# Lecture seule, en JSON : on ne crée pas de signalement par ce chemin.
# - discovery.json : ce que propose ce point d'accès ;
# - services.json : les types de problèmes (group = la catégorie) ;
# - requests.json : les signalements publics (filtres de la norme :
#   service_request_id, service_code, start_date, end_date, status) ;
# - requests/<id>.json : un signalement.
# Seulement les signalements publiés (ni rejetés ni sensibles), sans
# aucune donnée de compte. Norme : http://wiki.open311.org/GeoReport_v2
# ==========================================

from datetime import timedelta

from django.http import JsonResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from signalements.models import STATUTS_CLOS, Signalement, SousCategorie

from .outils import api

JOURS_PAR_DEFAUT = 90      # la norme : 90 derniers jours sans dates
RESULTATS_MAX = 1000       # la norme : 1 000 résultats au plus
MISE_A_JOUR = '2026-12-23T00:00:00Z'


def json_open311(donnees, statut=200):
    return JsonResponse(donnees, status=statut, safe=False, json_dumps_params={'ensure_ascii': False})


def erreur_open311(code, description):
    """Erreurs au format de la norme : une liste de {code, description}."""
    return json_open311([{'code': code, 'description': description}], statut=code)


def date_open311(valeur):
    return valeur.isoformat(timespec='seconds') if valeur else None


@api('GET')
def decouverte(request):
    base = request.build_absolute_uri('/api/open311/v2/')
    return json_open311({
        'changeset': MISE_A_JOUR,
        'contact': "UrbanAlert, plateforme citoyenne de Guinée",
        'key_service': "Aucune clé : export public en lecture seule.",
        'endpoints': [{
            'specification': 'http://wiki.open311.org/GeoReport_v2',
            'url': base,
            'changeset': MISE_A_JOUR,
            'type': 'production',
            'formats': ['application/json'],
        }],
    })


@api('GET')
def services(request):
    types = SousCategorie.objects.filter(active=True, sensible=False).select_related('categorie')
    return json_open311([
        {
            'service_code': str(sc.pk),
            'service_name': sc.nom,
            'description': sc.description or '',
            'metadata': False,
            'type': 'realtime',
            'keywords': sc.categorie.nom.lower(),
            'group': sc.categorie.nom,
        }
        for sc in types
    ])


def demande(s, request):
    photo = next(iter(s.photos.all()), None)
    commune = s.quartier.commune
    region = commune.region.nom if commune.region.nom != commune.nom else ''
    adresse = ', '.join(filter(None, [s.adresse_manuelle, s.quartier.nom, commune.nom, region, 'Guinée']))
    clos = s.statut.code in STATUTS_CLOS
    return {
        'service_request_id': str(s.pk),
        'status': 'closed' if clos else 'open',
        'status_notes': s.statut.nom_statut,
        'service_name': s.sous_categorie.nom,
        'service_code': str(s.sous_categorie_id),
        'description': s.description or s.titre,
        'agency_responsible': s.sous_categorie.categorie.service or s.sous_categorie.categorie.nom,
        'service_notice': '',
        'requested_datetime': date_open311(s.date_creation),
        'updated_datetime': date_open311(s.date_modification),
        'expected_datetime': None if clos else date_open311(s.date_echeance),
        'address': adresse,
        'address_id': '',
        'zipcode': '',
        'lat': float(s.latitude) if s.latitude is not None else None,
        'long': float(s.longitude) if s.longitude is not None else None,
        'media_url': request.build_absolute_uri(photo.fichier.url) if photo else '',
    }


def publics():
    return Signalement.objects.publics().select_related(
        'statut', 'sous_categorie__categorie', 'quartier__commune__region',
    ).prefetch_related('photos')


@api('GET')
def demandes(request):
    g = request.GET
    resultats = publics()
    ids = [i for i in (g.get('service_request_id') or '').split(',') if i.strip()]
    if ids:
        if not all(i.strip().isdigit() for i in ids):
            return erreur_open311(400, "service_request_id : identifiants numériques séparés par des virgules.")
        resultats = resultats.filter(pk__in=[int(i) for i in ids[:RESULTATS_MAX]])
    else:
        codes = [c for c in (g.get('service_code') or '').split(',') if c.strip()]
        if codes:
            if not all(c.strip().isdigit() for c in codes):
                return erreur_open311(400, "service_code : codes numériques séparés par des virgules.")
            resultats = resultats.filter(sous_categorie_id__in=[int(c) for c in codes])
        debut, fin = g.get('start_date'), g.get('end_date')
        debut = parse_datetime(debut) if debut else None
        fin = parse_datetime(fin) if fin else None
        if (g.get('start_date') and debut is None) or (g.get('end_date') and fin is None):
            return erreur_open311(400, "start_date et end_date : dates ISO 8601 (ex. 2026-12-01T00:00:00Z).")
        if debut is None and fin is None:
            debut = timezone.now() - timedelta(days=JOURS_PAR_DEFAUT)
        if debut is not None:
            resultats = resultats.filter(date_creation__gte=debut)
        if fin is not None:
            resultats = resultats.filter(date_creation__lte=fin)
        statut = g.get('status')
        if statut == 'open':
            resultats = resultats.exclude(statut__code__in=STATUTS_CLOS)
        elif statut == 'closed':
            resultats = resultats.filter(statut__code__in=STATUTS_CLOS)
        elif statut:
            return erreur_open311(400, "status : open ou closed.")
    resultats = resultats.order_by('-date_creation', '-id')[:RESULTATS_MAX]
    return json_open311([demande(s, request) for s in resultats])


@api('GET')
def une_demande(request, pk):
    s = publics().filter(pk=pk).first()
    if s is None:
        return erreur_open311(404, "Aucun signalement public ne porte ce numéro.")
    return json_open311([demande(s, request)])
