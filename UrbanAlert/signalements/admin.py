# ==========================================
# ADMIN : MODULE SIGNALEMENTS
# ==========================================

from django.contrib import admin
from .models import (
    CategorieProbleme,
    SousCategorie,
    StatutSignalement,
    Signalement,
    PhotoSignalement,
    HistoriqueStatut
)


# Affichage des sous-catégories dans la page catégorie
class SousCategorieInline(admin.TabularInline):
    model = SousCategorie
    extra = 2


# Affichage des photos dans la page signalement
class PhotoInline(admin.TabularInline):
    model = PhotoSignalement
    extra = 0
    readonly_fields = ['date_upload']


# Affichage de l'historique dans la page signalement
class HistoriqueInline(admin.TabularInline):
    model = HistoriqueStatut
    extra = 0
    readonly_fields = ['date_changement']


@admin.register(CategorieProbleme)
class CategorieProblemeAdmin(admin.ModelAdmin):
    list_display = ['nom', 'service', 'ordre', 'couleur', 'icone']
    search_fields = ['nom']
    inlines = [SousCategorieInline]


@admin.register(SousCategorie)
class SousCategorieAdmin(admin.ModelAdmin):
    list_display = ['nom', 'categorie', 'delai_jours', 'priorite_defaut', 'sensible']
    list_filter = ['categorie', 'sensible', 'priorite_defaut']
    search_fields = ['nom', 'categorie__nom']


@admin.register(StatutSignalement)
class StatutSignalementAdmin(admin.ModelAdmin):
    list_display = ['nom_statut', 'code', 'ordre', 'couleur']
    ordering = ['ordre']


class CorbeilleFilter(admin.SimpleListFilter):
    title = 'corbeille'
    parameter_name = 'corbeille'

    def lookups(self, request, model_admin):
        return [('non', 'Signalements actifs'), ('oui', 'Dans la corbeille')]

    def queryset(self, request, queryset):
        if self.value() == 'oui':
            return queryset.filter(date_suppression__isnull=False)
        if self.value() == 'non':
            return queryset.filter(date_suppression__isnull=True)
        return queryset


@admin.register(Signalement)
class SignalementAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'titre', 'priorite', 'est_urgence',
        'statut', 'date_creation', 'est_anonyme', 'date_suppression'
    ]
    list_filter = [
        CorbeilleFilter,
        'statut', 'priorite', 'est_urgence',
        'est_anonyme', 'sous_categorie__categorie',
        'quartier__commune'
    ]
    search_fields = ['titre', 'description']
    readonly_fields = ['date_creation', 'date_resolution', 'date_modification', 'date_suppression']
    inlines = [PhotoInline, HistoriqueInline]
    actions = ['restaurer']

    def get_queryset(self, request):
        # L'admin voit aussi la corbeille (le manager par défaut la cache)
        return Signalement.tous.all()

    @admin.action(description="Restaurer les signalements sélectionnés (sortir de la corbeille)")
    def restaurer(self, request, queryset):
        from points.services import ajuster as ajuster_points

        a_restaurer = list(queryset.filter(date_suppression__isnull=False).select_related('utilisateur', 'statut'))
        for signalement in a_restaurer:
            signalement.date_suppression = None
            signalement.save(update_fields=['date_suppression'])
            # La pénalité du retrait est annulée, les points gagnés rendus
            ajuster_points(signalement)
        self.message_user(request, f"{len(a_restaurer)} signalement(s) restauré(s).")


@admin.register(PhotoSignalement)
class PhotoSignalementAdmin(admin.ModelAdmin):
    list_display = ['id', 'signalement', 'moment', 'date_upload']
    readonly_fields = ['date_upload']


@admin.register(HistoriqueStatut)
class HistoriqueStatutAdmin(admin.ModelAdmin):
    list_display = ['signalement', 'ancien_statut', 'nouveau_statut', 'admin', 'date_changement']
    readonly_fields = ['date_changement']
