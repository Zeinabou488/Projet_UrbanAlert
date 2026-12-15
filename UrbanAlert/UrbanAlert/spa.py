# ==========================================
# APPLICATION ANGULAR
# Toute adresse qui n'est ni /api/, ni l'administration, ni /media/ renvoie la
# page de l'application Angular : c'est elle qui affiche la bonne page
# (/signalements/12, /gestion, ...). Ses fichiers JS/CSS sont servis
# par WhiteNoise depuis SPA_ROOT (réglage WHITENOISE_ROOT).
# ==========================================

from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_safe

APPLICATION_ABSENTE = (
    "L'interface d'UrbanAlert n'est pas encore construite.\n\n"
    "Dans un terminal :\n"
    "  cd frontend\n"
    "  npm install\n"
    "  npm run build\n\n"
    "puis rechargez cette page. Pour développer avec rechargement automatique,\n"
    "lancez plutôt « npm start » et ouvrez http://localhost:4200.\n"
)


@require_safe
@ensure_csrf_cookie
def application(request, chemin=''):
    try:
        contenu = (settings.SPA_ROOT / 'index.html').read_bytes()
    except FileNotFoundError:
        return HttpResponse(APPLICATION_ABSENTE, status=503, content_type='text/plain; charset=utf-8')
    reponse = HttpResponse(contenu, content_type='text/html; charset=utf-8')
    # La page doit être relue à chaque visite pour prendre la dernière version
    reponse['Cache-Control'] = 'no-cache'
    return reponse
