# ==========================================
# ROUTES PRINCIPALES
# ADMIN_URL : administration Django (corbeille, référentiels) ;
#             adresse réglable dans le .env (console-django/ par défaut)
# /api/    : API JSON utilisée par l'application Angular
# /media/  : photos envoyées (en développement uniquement)
# le reste : application Angular
# ==========================================

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
import re

from django.urls import include, path, re_path

from .spa import application

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path('api/', include('api.urls')),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += [
    re_path(
        rf'^(?!api/|{re.escape(settings.ADMIN_URL)}|media/|static/)(?P<chemin>.*)$',
        application,
        name='application',
    ),
]
