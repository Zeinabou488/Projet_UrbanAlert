from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('titre', 'destinataire', 'type', 'lue', 'date_creation')
    list_filter = ('type', 'lue')
    search_fields = ('titre', 'destinataire__username')
    raw_id_fields = ('destinataire', 'signalement')
