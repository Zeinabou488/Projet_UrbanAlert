from django.contrib import admin
from .models import ActionModeration


@admin.register(ActionModeration)
class ActionModerationAdmin(admin.ModelAdmin):
    list_display = ['signalement_numero', 'signalement_titre', 'admin', 'type_action', 'date_action']
    search_fields = ['signalement_titre', 'motif']
    list_filter = ['type_action']
    readonly_fields = ['date_action']
