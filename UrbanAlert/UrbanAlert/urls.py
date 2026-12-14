# ==========================================
# ROUTES PRINCIPALES
# /admin/  : administration Django (corbeille, référentiels)
# /api/    : API JSON utilisée par l'application Angular
# /media/  : photos envoyées (en développement uniquement)
# le reste : application Angular
# ==========================================

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path

from .spa import application

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

urlpatterns += [
    re_path(r'^(?!api/|admin/|media/|static/)(?P<chemin>.*)$', application, name='application'),
]
