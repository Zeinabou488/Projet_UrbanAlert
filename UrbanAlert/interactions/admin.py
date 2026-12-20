from django.contrib import admin
from .models import Commentaire, Verification, Vote


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ['utilisateur', 'signalement', 'date_vote']
    readonly_fields = ['date_vote']


@admin.register(Commentaire)
class CommentaireAdmin(admin.ModelAdmin):
    list_display = ['utilisateur', 'signalement', 'date_commentaire', 'est_modere']
    list_filter = ['est_modere']
    readonly_fields = ['date_commentaire']
    actions = ['moderer_commentaires']

    def moderer_commentaires(self, request, queryset):
        queryset.update(est_modere=True)
    moderer_commentaires.short_description = "Modérer les commentaires sélectionnés"


@admin.register(Verification)
class VerificationAdmin(admin.ModelAdmin):
    """Réponses « Est-ce vraiment réparé ? » : lecture seule (elles fondent des points)."""
    list_display = ['signalement', 'utilisateur', 'reponse', 'etat', 'note', 'date']
    list_filter = ['reponse', 'etat']
    search_fields = ['signalement__titre', 'utilisateur__username']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
