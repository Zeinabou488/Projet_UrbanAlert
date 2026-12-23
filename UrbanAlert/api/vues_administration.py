# ==========================================
# API : ADMINISTRATION (lot 8)
# - barème des points daté (administrateur général) ;
# - services et types de problèmes (administrateur général) ;
# - annonces de travaux (administrateur du service, administration ; public) ;
# - journal complet et fil d'activité (administrateurs) ;
# - carte de chaleur et palmarès des quartiers (tout le monde) ;
# - export Open311 GeoReport v2 (public, lecture seule).
# ==========================================

import re

from django.db import IntegrityError, transaction
from django.db.models import Count, Max, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone

from moderation.services import journaliser_admin, nom_affiche
from points.models import BaremePoints
from points.services import CONFIRMATIONS_RECOMPENSEES, SEMAINES_SERIE, bareme_au
from signalements.models import PRIORITES, CategorieProbleme, Signalement, SousCategorie

from . import serialiseurs as ser
from .outils import RequeteInvalide, api, booleen, donnees, erreur

# ------------------------------------------
# Barème des points
# ------------------------------------------

MOTIF_MAX = 300


def version_bareme(v):
    return {
        'id': v.pk,
        'valeurs': v.valeurs(),
        'en_vigueur_le': ser.date_iso(v.en_vigueur_le),
        'motif': v.motif,
        'modifie_par': nom_affiche(v.modifie_par) if v.modifie_par_id else None,
    }


def reponse_bareme(**extra):
    maintenant = timezone.now()
    versions = list(BaremePoints.objects.select_related('modifie_par'))
    en_vigueur = next((v for v in versions if v.en_vigueur_le <= maintenant), versions[-1] if versions else None)
    return JsonResponse({
        'champs': [
            {'nom': nom, 'libelle': libelle, 'origine': defaut}
            for nom, libelle, defaut in BaremePoints.CHAMPS
        ],
        'valeurs': bareme_au(maintenant),
        'en_vigueur': version_bareme(en_vigueur) if en_vigueur else None,
        'historique': [version_bareme(v) for v in versions],
        'minimum': BaremePoints.MINIMUM,
        'maximum': BaremePoints.MAXIMUM,
        # Règles fixes, rappelées sur la page
        'fixes': {
            'confirmations': CONFIRMATIONS_RECOMPENSEES, 'semaines_serie': SEMAINES_SERIE,
            'certifie': 1.5, 'quartier_peu_couvert': 1.5,
        },
        **extra,
    })


@api('GET', 'POST', acces='administrateur')
def bareme(request):
    """
    GET : barème en vigueur et ses versions. POST : nouvelle version, en
    vigueur tout de suite ; seuls les gains à venir en profitent (les
    points déjà gagnés gardent le barème de leur date).
    """
    if request.method == 'GET':
        return reponse_bareme()
    corps = donnees(request)
    actuel = bareme_au()
    valeurs, changes = {}, []
    libelles = {nom: libelle for nom, libelle, _ in BaremePoints.CHAMPS}
    for nom in actuel:
        if nom not in corps:
            valeurs[nom] = actuel[nom]
            continue
        try:
            v = int(str(corps[nom]).strip())
        except (TypeError, ValueError):
            return erreur("Un nombre entier est attendu.", 400, champs={nom: ["Nombre entier attendu."]})
        if not BaremePoints.MINIMUM <= v <= BaremePoints.MAXIMUM:
            return erreur(
                f"Entre {BaremePoints.MINIMUM} et {BaremePoints.MAXIMUM} points.", 400,
                champs={nom: [f"Entre {BaremePoints.MINIMUM} et {BaremePoints.MAXIMUM}."]},
            )
        valeurs[nom] = v
        if v != actuel[nom]:
            changes.append(f"{libelles[nom].lower()} : {actuel[nom]} → {v}")
    if not changes:
        raise RequeteInvalide("Aucun montant n'a changé.")
    motif = ' '.join(str(corps.get('motif') or '').split())
    if len(motif) > MOTIF_MAX:
        return erreur(f"Motif : {MOTIF_MAX} caractères au plus.", 400, champs={'motif': ["Trop long."]})
    with transaction.atomic():
        BaremePoints.objects.create(**valeurs, en_vigueur_le=timezone.now(), motif=motif, modifie_par=request.user)
        journaliser_admin(
            request.user, 'bareme', "Barème des points",
            '; '.join(changes).capitalize() + (f". Motif : {motif}" if motif else ''),
        )
    return reponse_bareme(message="Nouveau barème en vigueur. Les points déjà gagnés ne changent pas.")


# ------------------------------------------
# Services et types de problèmes
# ------------------------------------------

NOM_AUTRE = "Autre (à préciser dans la description)"


def est_autre(nom):
    return nom.lower().startswith('autre')


# Icônes proposées pour un service (noms connus de l'application)
ICONES_SERVICES = [
    'route', 'gouttes', 'eclair', 'vagues', 'poubelle', 'batiment', 'feuille', 'sante', 'bouclier',
    'chantier', 'camion', 'institution', 'maison', 'sirene', 'alerte', 'megaphone', 'cle', 'boite',
    'repere', 'drapeau', 'cible', 'utilisateurs', 'flamme', 'telephone', 'calques', 'etoile',
]
COULEUR = re.compile(r'^#[0-9a-fA-F]{6}$')
NOM_MIN, NOM_MAX = 3, 100
SERVICE_MAX = 120
DESCRIPTION_SERVICE_MAX = 500
TYPES_MAX = 20


def texte(corps, champ, minimum, maximum, libelle):
    valeur = ' '.join(str(corps.get(champ) or '').split())
    if not minimum <= len(valeur) <= maximum:
        if minimum:
            raise RequeteInvalide(f"{libelle} : entre {minimum} et {maximum} caractères.")
        raise RequeteInvalide(f"{libelle} : {maximum} caractères au plus.")
    return valeur


def lire_service(corps, existant=None):
    """Champs d'un service, contrôlés ; ceux absents gardent leur valeur."""
    champs = {}
    if existant is None or 'nom' in corps:
        champs['nom'] = texte(corps, 'nom', NOM_MIN, NOM_MAX, "Nom")
        doublon = CategorieProbleme.objects.filter(nom__iexact=champs['nom'])
        if existant is not None:
            doublon = doublon.exclude(pk=existant.pk)
        if doublon.exists():
            raise RequeteInvalide("Un service porte déjà ce nom.")
    if existant is None or 'service' in corps:
        champs['service'] = texte(corps, 'service', NOM_MIN, SERVICE_MAX, "Nom du service")
    if existant is None or 'description' in corps:
        champs['description'] = texte(corps, 'description', 0, DESCRIPTION_SERVICE_MAX, "Description")
    if existant is None or 'couleur' in corps:
        couleur = str(corps.get('couleur') or '').strip()
        if not COULEUR.match(couleur):
            raise RequeteInvalide("Couleur : code #rrggbb attendu.")
        champs['couleur'] = couleur.lower()
    if existant is None or 'icone' in corps:
        icone = str(corps.get('icone') or '')
        if icone not in ICONES_SERVICES:
            raise RequeteInvalide("Choisissez une icône de la liste.")
        champs['icone'] = icone
    return champs


def lire_type(corps, categorie, existant=None):
    """Champs d'un type de problème, contrôlés ; ceux absents gardent leur valeur."""
    champs = {}
    if existant is None or 'nom' in corps:
        champs['nom'] = texte(corps, 'nom', NOM_MIN, NOM_MAX, "Nom du type")
        doublon = SousCategorie.objects.filter(categorie=categorie, nom__iexact=champs['nom'])
        if existant is not None:
            doublon = doublon.exclude(pk=existant.pk)
        if doublon.exists():
            raise RequeteInvalide(f"« {champs['nom']} » existe déjà dans ce service.")
    if existant is None or 'description' in corps:
        champs['description'] = texte(corps, 'description', 0, DESCRIPTION_SERVICE_MAX, "Description")
    if existant is None or 'delai_jours' in corps:
        try:
            jours = int(corps.get('delai_jours', 7))
        except (TypeError, ValueError):
            jours = 0
        if not 1 <= jours <= 365:
            raise RequeteInvalide("Délai : entre 1 et 365 jours.")
        champs['delai_jours'] = jours
    if existant is None or 'priorite_defaut' in corps:
        priorite = str(corps.get('priorite_defaut') or 'moyen')
        if priorite not in dict(PRIORITES):
            raise RequeteInvalide("Priorité inconnue.")
        champs['priorite_defaut'] = priorite
    for drapeau in ('sensible', 'sans_reparation', 'active'):
        if drapeau in corps:
            champs[drapeau] = booleen(corps.get(drapeau), drapeau)
    return champs


def fiche_service(c, comptes):
    """Service avec ses types, ses chiffres et son équipe."""
    signalements = comptes['signalements'].get(c.pk, {})
    return {
        **ser.categorie(c),
        'description': c.description or '',
        'ordre': c.ordre,
        'signalements': sum(v['total'] for v in signalements.values()),
        'ouverts': sum(v['ouverts'] for v in signalements.values()),
        'agents': comptes['agents'].get(c.pk, 0),
        'responsables': comptes['responsables'].get(c.pk, []),
        'supprimable': not signalements and not comptes['agents'].get(c.pk) and not comptes['responsables'].get(c.pk)
        and c.pk not in comptes['utilises'],
        'types': [
            {
                **ser.sous_categorie(sc),
                'ordre': sc.ordre,
                'signalements': signalements.get(sc.pk, {}).get('total', 0),
                'ouverts': signalements.get(sc.pk, {}).get('ouverts', 0),
            }
            for sc in c.sous_categories.all()
        ],
    }


def comptes_des_services():
    from missions.models import Mission
    from travaux.models import AnnonceTravaux
    from utilisateurs.models import ROLE_ADMIN_SERVICE, ROLE_AGENT, Utilisateur

    signalements = {}
    lignes = (
        Signalement.objects.values('sous_categorie__categorie', 'sous_categorie')
        .annotate(total=Count('id'), ouverts=Count('id', filter=Q(pk__in=Signalement.objects.ouverts().values('pk'))))
        .order_by()
    )
    for ligne in lignes:
        signalements.setdefault(ligne['sous_categorie__categorie'], {})[ligne['sous_categorie']] = ligne
    agents = dict(
        Utilisateur.objects.filter(role__nom=ROLE_AGENT, service__isnull=False, is_active=True)
        .values_list('service').annotate(n=Count('id')).order_by()
    )
    responsables = {}
    for u in Utilisateur.objects.filter(role__nom=ROLE_ADMIN_SERVICE, service__isnull=False, is_active=True):
        responsables.setdefault(u.service_id, []).append(nom_affiche(u))
    utilises = set(Mission.objects.values_list('categorie', flat=True)) | set(
        AnnonceTravaux.objects.values_list('categorie', flat=True)
    ) | set(Utilisateur.objects.filter(service__isnull=False).values_list('service', flat=True))
    return {'signalements': signalements, 'agents': agents, 'responsables': responsables, 'utilises': utilises}


def reponse_services(**extra):
    comptes = comptes_des_services()
    services = CategorieProbleme.objects.prefetch_related('sous_categories')
    return JsonResponse({
        'services': [fiche_service(c, comptes) for c in services],
        'icones': ICONES_SERVICES,
        'priorites': [ser.priorite(code) for code, _ in PRIORITES],
        'limites': {'types_max': TYPES_MAX, 'nom_max': NOM_MAX, 'service_max': SERVICE_MAX},
        **extra,
    })


@api('GET', 'POST', acces='administrateur')
def services(request):
    """
    GET : les services, leurs types, leurs chiffres. POST : nouveau service
    avec au moins un type de problème (« Autre » est ajouté s'il manque).
    """
    if request.method == 'GET':
        return reponse_services()
    corps = donnees(request)
    champs = lire_service(corps)
    types = corps.get('types') or []
    if not isinstance(types, list) or not types:
        raise RequeteInvalide("Ajoutez au moins un type de problème au service.")
    if len(types) > TYPES_MAX:
        raise RequeteInvalide(f"{TYPES_MAX} types de problèmes au plus.")
    with transaction.atomic():
        ordre = (CategorieProbleme.objects.aggregate(m=Max('ordre'))['m'] or 0) + 1
        try:
            service = CategorieProbleme.objects.create(**champs, ordre=ordre)
        except IntegrityError:
            raise RequeteInvalide("Un service porte déjà ce nom.")
        noms, avec_autre = set(), False
        for i, t in enumerate(types):
            if not isinstance(t, dict):
                raise RequeteInvalide("Type de problème illisible.")
            valeurs = lire_type(t, service)
            if valeurs['nom'].lower() in noms:
                raise RequeteInvalide(f"« {valeurs['nom']} » apparaît deux fois.")
            noms.add(valeurs['nom'].lower())
            avec_autre = avec_autre or est_autre(valeurs['nom'])
            # « Autre » toujours en dernier
            ordre = 99 if est_autre(valeurs['nom']) else i + 1
            SousCategorie.objects.create(categorie=service, ordre=ordre, **valeurs)
        if not avec_autre:
            SousCategorie.objects.create(
                categorie=service, nom=NOM_AUTRE, description="Problème qui n'entre dans aucun type de la liste.",
                ordre=99,
            )
        journaliser_admin(
            request.user, 'service', f"Service « {service.nom} »",
            f"Service créé : {service.service}, {len(noms) + (not avec_autre)} types de problèmes", service,
        )
    return reponse_services(
        message=f"Service « {service.nom} » créé. Ajoutez maintenant son administrateur dans Comptes.",
        cree=service.pk,
    )


@api('POST', acces='administrateur')
def service(request, pk):
    """Modifie le nom, le nom du service, la description, la couleur ou l'icône."""
    with transaction.atomic():
        cible = get_object_or_404(CategorieProbleme.objects.select_for_update(), pk=pk)
        corps = donnees(request)
        champs = lire_service(corps, cible)
        changes = [nom for nom, v in champs.items() if getattr(cible, nom) != v]
        if not changes:
            raise RequeteInvalide("Rien n'a changé.")
        libelles = {'nom': 'nom', 'service': 'nom du service', 'description': 'description',
                    'couleur': 'couleur', 'icone': 'icône'}
        for nom, v in champs.items():
            setattr(cible, nom, v)
        cible.save()
        journaliser_admin(
            request.user, 'service', f"Service « {cible.nom} »",
            "Modifié : " + ', '.join(libelles[c] for c in changes), cible,
        )
    return reponse_services(message="Service enregistré.")


@api('POST', acces='administrateur')
def service_suppression(request, pk):
    """Seulement un service jamais utilisé (aucun signalement, compte, mission ni annonce)."""
    with transaction.atomic():
        cible = get_object_or_404(CategorieProbleme.objects.select_for_update(), pk=pk)
        comptes = comptes_des_services()
        if comptes['signalements'].get(cible.pk) or cible.pk in comptes['utilises']:
            raise RequeteInvalide(
                "Ce service a déjà servi (signalements, comptes, missions ou annonces) : "
                "il ne peut plus être supprimé. Retirez plutôt ses types de problèmes."
            )
        nom = cible.nom
        cible.delete()
        journaliser_admin(request.user, 'service', f"Service « {nom} »", "Service supprimé (jamais utilisé)")
    return reponse_services(message=f"Service « {nom} » supprimé.")


@api('POST', acces='administrateur')
def types_du_service(request, pk):
    """Nouveau type de problème, placé avant « Autre »."""
    service = get_object_or_404(CategorieProbleme, pk=pk)
    if service.sous_categories.count() >= TYPES_MAX:
        raise RequeteInvalide(f"{TYPES_MAX} types de problèmes au plus par service.")
    valeurs = lire_type(donnees(request), service)
    with transaction.atomic():
        autre = service.sous_categories.filter(nom__istartswith='autre').first()
        dernier = service.sous_categories.exclude(pk=getattr(autre, 'pk', None)).aggregate(m=Max('ordre'))['m'] or 0
        nouveau = SousCategorie.objects.create(categorie=service, ordre=dernier + 1, **valeurs)
        if autre is not None and autre.ordre <= nouveau.ordre:
            autre.ordre = nouveau.ordre + 1
            autre.save(update_fields=['ordre'])
        journaliser_admin(
            request.user, 'sous_categorie', f"Type de problème « {nouveau.nom} »",
            f"Ajouté au service « {service.nom} » (délai {nouveau.delai_jours} jours)", service,
        )
    return reponse_services(message=f"Type « {nouveau.nom} » ajouté.")


@api('POST', acces='administrateur')
def type_de_probleme(request, pk):
    """Modifie un type ; « active » à faux le retire du formulaire sans rien effacer."""
    with transaction.atomic():
        cible = get_object_or_404(SousCategorie.objects.select_for_update(of=('self',)).select_related('categorie'), pk=pk)
        valeurs = lire_type(donnees(request), cible.categorie, cible)
        if valeurs.get('active') is False and cible.active:
            restants = cible.categorie.sous_categories.filter(active=True).exclude(pk=cible.pk).count()
            if not restants:
                raise RequeteInvalide("Un service garde au moins un type de problème proposé aux habitants.")
        changes = []
        for nom, v in valeurs.items():
            if getattr(cible, nom) != v:
                changes.append(nom)
                setattr(cible, nom, v)
        if not changes:
            raise RequeteInvalide("Rien n'a changé.")
        cible.save()
        libelles = {
            'nom': 'nom', 'description': 'description', 'delai_jours': f'délai ({cible.delai_jours} jours)',
            'priorite_defaut': 'priorité par défaut', 'sensible': 'sensible' if cible.sensible else 'plus sensible',
            'sans_reparation': 'sans réparation' if cible.sans_reparation else 'avec réparation',
            'active': 'proposé de nouveau' if cible.active else 'retiré du formulaire',
        }
        journaliser_admin(
            request.user, 'sous_categorie', f"Type de problème « {cible.nom} »",
            "Modifié : " + ', '.join(libelles[c] for c in changes), cible.categorie,
        )
    return reponse_services(message="Type de problème enregistré.")


# ------------------------------------------
# Annonces de travaux
# ------------------------------------------

def annonce(a, utilisateur=None, gestion=False):
    fiche = {
        'id': a.pk,
        'nature': a.nature,
        'nature_libelle': a.get_nature_display(),
        'titre': a.titre,
        'description': a.description,
        'lieu': a.lieu,
        'latitude': float(a.latitude),
        'longitude': float(a.longitude),
        'rayon_m': a.rayon_m,
        'debut': ser.date_iso(a.debut),
        'fin': ser.date_iso(a.fin),
        'etat': a.etat,
        'service': ser.categorie(a.categorie),
        'quartiers': [
            {'id': q.pk, 'nom': q.nom, 'commune': q.commune.nom} for q in a.quartiers.all()
        ],
        'sous_categories': [{'id': sc.pk, 'nom': sc.nom} for sc in a.sous_categories.all()],
        'annulee_le': ser.date_iso(a.annulee_le),
        'motif_annulation': a.motif_annulation,
    }
    if gestion:
        from travaux.services import peut_gerer

        fiche.update({
            'cree_par': nom_affiche(a.cree_par) if a.cree_par_id else None,
            'date_creation': ser.date_iso(a.date_creation),
            'peut_gerer': peut_gerer(utilisateur, a),
        })
    return fiche


def annonces_prechargees(qs):
    return qs.select_related('categorie', 'cree_par').prefetch_related('quartiers__commune', 'sous_categories')


@api('GET')
def travaux_publics(request):
    """Travaux en cours et à venir (carte publique, page « Travaux annoncés »)."""
    from travaux.services import publiques

    qs = publiques()
    service = request.GET.get('service')
    if service and service.isdigit():
        qs = qs.filter(categorie_id=int(service))
    return JsonResponse({'annonces': [annonce(a) for a in annonces_prechargees(qs)]})


@api('GET')
def travaux_au_point(request):
    """
    « Signaler » : annonces qui couvrent le point choisi (en cours ou qui
    commencent dans les 3 jours), pour le type de problème choisi s'il l'est.
    """
    from travaux.services import au_point

    try:
        latitude = float(request.GET.get('lat'))
        longitude = float(request.GET.get('lng'))
    except (TypeError, ValueError):
        raise RequeteInvalide("Position attendue : lat et lng.")
    sous_categorie = None
    sc = request.GET.get('sous_categorie')
    if sc and sc.isdigit():
        sous_categorie = SousCategorie.objects.filter(pk=int(sc)).first()
    return JsonResponse({'annonces': [annonce(a) for a in au_point(latitude, longitude, sous_categorie)]})


@api('GET', 'POST', acces='responsable')
def gestion_travaux(request):
    """
    GET : les annonces (toutes pour l'administration, celles du service pour
    son administrateur), en cours et à venir d'abord. POST : publier.
    """
    from travaux.models import AnnonceTravaux, DUREE_MAX_JOURS, RAYON_MAX_M, RAYON_MIN_M
    from travaux.services import publier

    utilisateur = request.user
    if request.method == 'POST':
        a, prevenus = publier(donnees(request), utilisateur)
        message = "Annonce publiée."
        if prevenus:
            message += f" {prevenus} habitant{'s' if prevenus > 1 else ''} abonné{'s' if prevenus > 1 else ''} aux quartiers concernés {'sont prévenus' if prevenus > 1 else 'est prévenu'}."
        return JsonResponse({'annonce': annonce(a, utilisateur, gestion=True), 'message': message}, status=201)
    qs = AnnonceTravaux.objects.all()
    if not utilisateur.est_administrateur:
        qs = qs.filter(categorie_id=utilisateur.service_id)
    maintenant = timezone.now()
    actives = annonces_prechargees(qs.filter(annulee_le__isnull=True, fin__gte=maintenant)).order_by('debut', 'id')
    passees = annonces_prechargees(qs.filter(Q(annulee_le__isnull=False) | Q(fin__lt=maintenant))).order_by('-fin', '-id')[:30]
    return JsonResponse({
        'actives': [annonce(a, utilisateur, gestion=True) for a in actives],
        'passees': [annonce(a, utilisateur, gestion=True) for a in passees],
        'natures': [{'code': c, 'libelle': l} for c, l in AnnonceTravaux.NATURES],
        'limites': {'rayon_min': RAYON_MIN_M, 'rayon_max': RAYON_MAX_M, 'duree_max_jours': DUREE_MAX_JOURS},
        'peut_choisir_service': utilisateur.est_administrateur,
        'service': ser.service_de(utilisateur),
    })


@api('GET', 'POST', acces='responsable')
def gestion_annonce(request, pk):
    from travaux.services import modifier

    if request.method == 'GET':
        from travaux.models import AnnonceTravaux

        a = get_object_or_404(annonces_prechargees(AnnonceTravaux.objects.all()), pk=pk)
        return JsonResponse({'annonce': annonce(a, request.user, gestion=True)})
    a = modifier(pk, donnees(request), request.user)
    a = annonces_prechargees(type(a).objects.filter(pk=a.pk)).get()
    return JsonResponse({'annonce': annonce(a, request.user, gestion=True), 'message': "Annonce enregistrée."})


@api('POST', acces='responsable')
def gestion_annonce_annulation(request, pk):
    from travaux.services import annuler

    a = annuler(pk, donnees(request).get('motif'), request.user)
    a = annonces_prechargees(type(a).objects.filter(pk=a.pk)).get()
    return JsonResponse({
        'annonce': annonce(a, request.user, gestion=True),
        'message': "Annonce annulée. Les habitants prévenus reçoivent le motif.",
    })
