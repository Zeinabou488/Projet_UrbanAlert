# ==========================================
# OUTILS COMMUNS DE L'API
# Réponses JSON, contrôle d'accès, erreurs de formulaire, pagination.
# ==========================================

import json
import re
from functools import wraps

from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse, JsonResponse, StreamingHttpResponse
from django.views.decorators.cache import never_cache

from moderation.services import ActionInterdite, ActionRefusee


class RequeteInvalide(Exception):
    """Corps de requête illisible : réponse 400."""


def erreur(message, statut=400, code=None, champs=None):
    """
    Format unique des erreurs :
    {"erreur": "message lisible", "code": "...", "champs": {"titre": ["..."]}}
    """
    corps = {'erreur': message}
    if code:
        corps['code'] = code
    if champs:
        corps['champs'] = champs
    return JsonResponse(corps, status=statut)


def erreurs_formulaire(form, message="Certains champs sont à corriger."):
    """Transforme les erreurs d'un formulaire Django en réponse 400."""
    champs = {
        nom: [str(e) for e in erreurs]
        for nom, erreurs in form.errors.items()
        if nom != '__all__'
    }
    generales = form.non_field_errors()
    return erreur(
        generales[0] if generales else message,
        400,
        'formulaire',
        champs or None,
    )


def donnees(request):
    """Données envoyées : JSON ou formulaire multipart (photos)."""
    if request.content_type == 'application/json':
        try:
            contenu = json.loads(request.body or b'{}')
        except ValueError:
            raise RequeteInvalide("Le corps de la requête n'est pas du JSON valide.")
        if not isinstance(contenu, dict):
            raise RequeteInvalide("Le corps de la requête doit être un objet JSON.")
        return contenu
    return request.POST


VRAI = {True, 1, '1', 'true', 'True', 'on', 'oui'}
FAUX = {False, 0, '0', 'false', 'False', 'off', 'non', ''}


def booleen(valeur, champ):
    """
    Lecture stricte d'un booléen envoyé par l'interface. Avant, « false »
    (texte) était lu comme vrai par bool('false') : masquer un commentaire
    ou désactiver un compte pouvait faire l'inverse de ce qui était demandé.
    """
    if valeur in VRAI:
        return True
    if valeur in FAUX or valeur is None:
        return False
    raise RequeteInvalide(f"Valeur invalide pour « {champ} » : vrai ou faux attendu.")


ACCES = {
    None: None,
    'connecte': lambda u: True,
    'gestionnaire': lambda u: u.est_gestionnaire,
    'responsable': lambda u: u.est_responsable,
    'administrateur': lambda u: u.est_administrateur,
}

MESSAGES_INTERDIT = {
    'gestionnaire': "Accès réservé aux agents des services et à l'administration.",
    'responsable': "Accès réservé aux administrateurs des services et à l'administration.",
    'administrateur': "Accès réservé à l'administrateur général.",
}


def api(*methodes, acces=None, provisoire=False):
    """
    Décorateur des vues de l'API :
    - méthodes HTTP autorisées
    - accès : None (public), 'connecte', 'gestionnaire' (membre d'un
      service ou administrateur), 'responsable' (administrateur d'un
      service ou administrateur général) ou 'administrateur'
    - mot de passe provisoire (lot 6) : un compte connecté qui ne l'a pas
      encore changé n'accède qu'aux vues marquées provisoire=True
    - erreurs 404, corps illisibles, règles métier (400) et actions hors
      du service de l'agent (403) renvoyées en JSON
    - jamais mis en cache (données personnelles)
    """
    test = ACCES[acces]

    def decorateur(vue):
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if request.method not in methodes:
                return erreur("Méthode non autorisée.", 405)
            if test is not None:
                if not request.user.is_authenticated:
                    return erreur("Connectez-vous pour continuer.", 401, 'non_connecte')
                if getattr(request.user, 'mot_de_passe_provisoire', False) and not provisoire:
                    return erreur(
                        "Choisissez votre mot de passe pour continuer.", 403, 'mot_de_passe_provisoire'
                    )
                if not test(request.user):
                    return erreur(MESSAGES_INTERDIT[acces], 403, 'interdit')
            try:
                return vue(request, *args, **kwargs)
            except RequeteInvalide as e:
                return erreur(str(e), 400)
            except ActionRefusee as e:
                return erreur(str(e), 400, 'workflow')
            except ActionInterdite as e:
                return erreur(str(e), 403, 'hors_service')
            except Http404:
                return erreur("Cette ressource n'existe pas ou n'est plus disponible.", 404, 'introuvable')
        return never_cache(enveloppe)
    return decorateur


def paginer(request, elements, par_page):
    """Page demandée (?page=) et informations de pagination."""
    page = Paginator(elements, par_page).get_page(request.GET.get('page'))
    return page, {
        'page': page.number,
        'pages': page.paginator.num_pages,
        'total': page.paginator.count,
        'par_page': par_page,
    }


def echec_csrf(request, reason=''):
    """
    Jeton CSRF absent ou périmé (réglage CSRF_FAILURE_VIEW) : réponse
    JSON pour l'API, page Django habituelle pour l'administration.
    """
    if not request.path.startswith('/api/'):
        from django.views.csrf import csrf_failure
        return csrf_failure(request, reason)
    return erreur(
        "Votre session a expiré. Rechargez la page puis recommencez.",
        403,
        'csrf',
    )


def route_inconnue(request, chemin=''):
    return erreur("Cette adresse de l'API n'existe pas.", 404, 'introuvable')


# ------------------------------------------
# Fichiers privés lus par morceaux (vidéos)
# ------------------------------------------

PLAGE = re.compile(r'bytes=(\d*)-(\d*)')
MORCEAU = 64 * 1024


def lire_plage(chemin, debut, longueur):
    with open(chemin, 'rb') as fichier:
        fichier.seek(debut)
        while longueur > 0:
            donnees_lues = fichier.read(min(MORCEAU, longueur))
            if not donnees_lues:
                return
            longueur -= len(donnees_lues)
            yield donnees_lues


def servir_fichier(request, champ_fichier, type_mime):
    """
    Sert un fichier (stocké hors de /media/) après contrôle des droits par
    la vue. Gère l'en-tête Range : un lecteur vidéo demande des morceaux
    pour démarrer vite et pour avancer dans la vidéo (Safari l'exige).
    """
    chemin = champ_fichier.path
    taille = champ_fichier.size
    plage = PLAGE.fullmatch(request.headers.get('Range', '').strip())
    if plage and (plage[1] or plage[2]):
        if plage[1]:
            debut = int(plage[1])
            fin = min(int(plage[2]), taille - 1) if plage[2] else taille - 1
        else:
            debut, fin = max(taille - int(plage[2]), 0), taille - 1
        if debut >= taille or debut > fin:
            reponse = HttpResponse(status=416)
            reponse['Content-Range'] = f'bytes */{taille}'
            return reponse
        reponse = StreamingHttpResponse(lire_plage(chemin, debut, fin - debut + 1), status=206, content_type=type_mime)
        reponse['Content-Range'] = f'bytes {debut}-{fin}/{taille}'
        reponse['Content-Length'] = str(fin - debut + 1)
    else:
        reponse = FileResponse(open(chemin, 'rb'), content_type=type_mime)
        reponse['Content-Length'] = str(taille)
    reponse['Accept-Ranges'] = 'bytes'
    reponse['X-Content-Type-Options'] = 'nosniff'
    return reponse
