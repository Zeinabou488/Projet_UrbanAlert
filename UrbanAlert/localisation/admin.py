# ==========================================
# ADMIN : MODULE LOCALISATION
# ==========================================

from django.contrib import admin
from .models import Commune, Quartier, Region


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ['nom', 'ordre', 'latitude', 'longitude']
    search_fields = ['nom']


# Affichage des quartiers directement dans la page Commune
class QuartierInline(admin.TabularInline):
    model = Quartier
    extra = 3


@admin.register(Commune)
class CommuneAdmin(admin.ModelAdmin):
    list_display = ['nom', 'region', 'description']
    list_filter = ['region']
    search_fields = ['nom', 'region__nom']
    inlines = [QuartierInline]


@admin.register(Quartier)
class QuartierAdmin(admin.ModelAdmin):
    list_display = ['nom', 'commune']
    list_filter = ['commune__region', 'commune']
    search_fields = ['nom', 'commune__nom', 'commune__region__nom']
