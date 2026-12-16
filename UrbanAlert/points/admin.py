from django.contrib import admin

from .models import MouvementPoints


@admin.register(MouvementPoints)
class MouvementPointsAdmin(admin.ModelAdmin):
    """Historique en lecture seule : il sert de preuve pour une rémunération."""
    list_display = ('date', 'utilisateur', 'points', 'motif', 'libelle')
    list_filter = ('motif',)
    search_fields = ('utilisateur__username', 'libelle')
    readonly_fields = ('date', 'utilisateur', 'signalement', 'motif', 'points', 'libelle')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
