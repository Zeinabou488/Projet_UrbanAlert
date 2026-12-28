# ==========================================
# APPLICATION ANGULAR
# Toute adresse qui n'est ni /api/, ni l'administration, ni /media/ renvoie la
# page de l'application Angular : c'est elle qui affiche la bonne page
# (/signalements/12, /gestion, ...). Ses fichiers JS/CSS sont servis
# par WhiteNoise depuis SPA_ROOT (réglage WHITENOISE_ROOT).
# ==========================================

import re

from django.conf import settings
from django.http import HttpResponse
from django.utils.html import escape
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_safe

# Lot 7 : aperçu d'un lien partagé (WhatsApp, Facebook). Leurs robots ne
# lisent pas le JavaScript : Django écrit le titre, la photo, le quartier et
# le statut du signalement dans la page, avant qu'Angular ne s'affiche.
ADRESSE_SIGNALEMENT = re.compile(r'^signalements/(\d+)/?$')
NOM_DU_SITE = 'UrbanAlert'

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
    contenu = avec_apercu(contenu, request, chemin)
    reponse = HttpResponse(contenu, content_type='text/html; charset=utf-8')
    # La page doit être relue à chaque visite pour prendre la dernière version
    reponse['Cache-Control'] = 'no-cache'
    return reponse


def apercu_du_signalement(request, pk):
    """Titre, description et photo d'un signalement public (ni rejeté, ni sensible)."""
    from api.serialiseurs import premiere_photo
    from signalements.models import Signalement

    s = (
        Signalement.objects.publics()
        .select_related('statut', 'quartier__commune__region', 'sous_categorie')
        .prefetch_related('photos').filter(pk=pk).first()
    )
    if s is None:
        return None
    photo = premiere_photo(s)
    return {
        'titre': s.titre,
        'description': (
            f"{s.statut.nom_statut} · {s.quartier.nom}, {s.quartier.commune.nom} · "
            f"{s.sous_categorie.nom}. Signalé sur UrbanAlert : confirmez-le si vous l'avez vu, "
            "ou suivez sa résolution."
        ),
        'image': request.build_absolute_uri(photo) if photo else None,
        'url': request.build_absolute_uri(f'/signalements/{s.pk}'),
    }


def avec_apercu(contenu, request, chemin):
    trouve = ADRESSE_SIGNALEMENT.match(chemin or '')
    infos = apercu_du_signalement(request, int(trouve[1])) if trouve else None
    if infos is None:
        return contenu
    balises = [
        ('property', 'og:site_name', NOM_DU_SITE),
        ('property', 'og:type', 'article'),
        ('property', 'og:title', infos['titre']),
        ('property', 'og:description', infos['description']),
        ('property', 'og:url', infos['url']),
        ('property', 'og:locale', 'fr_FR'),
        ('name', 'twitter:card', 'summary_large_image' if infos['image'] else 'summary'),
    ]
    if infos['image']:
        balises.append(('property', 'og:image', infos['image']))
    texte = contenu.decode('utf-8')
    texte = re.sub(
        r'<title>.*?</title>', f"<title>{escape(infos['titre'])} · {NOM_DU_SITE}</title>", texte, count=1,
        flags=re.S,
    )
    texte = re.sub(
        r'<meta name="description" content="[^"]*">',
        f'<meta name="description" content="{escape(infos["description"])}">', texte, count=1,
    )
    lignes = ''.join(f'  <meta {attribut}="{nom}" content="{escape(valeur)}">\n' for attribut, nom, valeur in balises)
    return texte.replace('</head>', lignes + '</head>', 1).encode('utf-8')
