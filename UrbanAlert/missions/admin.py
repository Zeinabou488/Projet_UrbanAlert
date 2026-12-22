from django.contrib import admin

from .models import Certification, ContributionMission, Mission, Participation


class LectureSeuleAdmin(admin.ModelAdmin):
    """Missions et certifications se gèrent dans l'espace de gestion, qui applique les règles."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Mission)
class MissionAdmin(LectureSeuleAdmin):
    list_display = ['code', 'titre', 'categorie', 'bonus', 'places', 'objectif', 'date_limite', 'date_cloture']
    list_filter = ['categorie', 'reservee_certifies']
    search_fields = ['code', 'titre']


@admin.register(Participation)
class ParticipationAdmin(LectureSeuleAdmin):
    list_display = ['mission', 'utilisateur', 'date_inscription']
    search_fields = ['mission__code', 'utilisateur__username']


@admin.register(ContributionMission)
class ContributionMissionAdmin(LectureSeuleAdmin):
    list_display = ['mission', 'signalement', 'etat', 'bonus', 'date_decision']
    list_filter = ['etat']
    search_fields = ['mission__code']


@admin.register(Certification)
class CertificationAdmin(LectureSeuleAdmin):
    list_display = ['utilisateur', 'etat', 'numero', 'date_demande', 'date_decision']
    list_filter = ['etat']
    search_fields = ['utilisateur__username', 'numero']
