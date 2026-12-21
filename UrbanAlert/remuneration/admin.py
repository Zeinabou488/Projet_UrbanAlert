from django.contrib import admin

from .models import DemandePaiement, Reglages


@admin.register(Reglages)
class ReglagesAdmin(admin.ModelAdmin):
    list_display = ['valeur_point', 'seuil_points', 'budget_mensuel', 'fiabilite_minimum', 'date_modification']

    def has_add_permission(self, request):
        return not Reglages.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DemandePaiement)
class DemandePaiementAdmin(admin.ModelAdmin):
    """Lecture seule : les demandes se traitent dans l'espace de gestion (Paiements)."""
    list_display = ['utilisateur', 'points', 'montant', 'moyen', 'etat', 'date_demande', 'reference']
    list_filter = ['etat', 'moyen']
    search_fields = ['utilisateur__username', 'reference']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
