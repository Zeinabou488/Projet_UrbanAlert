# ==========================================
# SERVICES : NOTES INTERNES ET RÉPONSES TYPES (lot 6 bis)
# Notes internes : petites remarques de l'équipe sur un dossier, visibles
# seulement du service qui le traite et de l'administration.
# - Tout membre du service (et l'administrateur général) peut en écrire.
# - L'auteur corrige ou supprime sa note.
# - L'administrateur du service (ou général) peut supprimer la note d'un
#   autre, sans motif, mais pas la modifier ; l'auteur est prévenu.
# Réponses types : l'administrateur du service gère celles de son service.
# ==========================================

from django.db import transaction
from django.utils import timezone

from notifications.models import Notification
from notifications.services import lien_signalement, notifier
from .models import NoteInterne, ReponseType
from .services import ActionInterdite, ActionRefusee, nom_affiche

# Garde-fou contre les envois en rafale
NOTES_MAX_PAR_DOSSIER = 200
REPONSES_MAX_PAR_USAGE = 30


def peut_voir_notes(utilisateur, signalement):
    return utilisateur.du_service(signalement)


def peut_modifier_note(utilisateur, note):
    return note.auteur_id == utilisateur.pk and utilisateur.du_service(note.signalement)


def peut_supprimer_note(utilisateur, note):
    return peut_modifier_note(utilisateur, note) or utilisateur.responsable_de(note.signalement)


def texte_note(texte):
    texte = (texte or '').strip()
    if not texte:
        raise ActionRefusee("Écrivez votre note.")
    if len(texte) > NoteInterne.TEXTE_MAX:
        raise ActionRefusee(f"Une note ne doit pas dépasser {NoteInterne.TEXTE_MAX} caractères.")
    return texte


def ajouter_note(signalement, auteur, texte):
    if not peut_voir_notes(auteur, signalement):
        raise ActionInterdite("Seul le service qui traite ce signalement peut y ajouter une note.")
    texte = texte_note(texte)
    if signalement.notes_internes.count() >= NOTES_MAX_PAR_DOSSIER:
        raise ActionRefusee("Ce dossier a déjà trop de notes.")
    return NoteInterne.objects.create(signalement=signalement, auteur=auteur, texte=texte)


def modifier_note(note, utilisateur, texte):
    if not peut_modifier_note(utilisateur, note):
        raise ActionInterdite("Seul l'auteur d'une note peut la modifier.")
    texte = texte_note(texte)
    if texte != note.texte:
        note.texte = texte
        note.modifiee_le = timezone.now()
        note.save(update_fields=['texte', 'modifiee_le'])
    return note


def supprimer_note(note, utilisateur):
    """L'auteur, ou l'administrateur du service (l'auteur est alors prévenu)."""
    if not peut_supprimer_note(utilisateur, note):
        raise ActionInterdite("Seuls l'auteur de la note et l'administrateur du service peuvent la supprimer.")
    signalement = note.signalement
    auteur = note.auteur
    with transaction.atomic():
        note.delete()
        if auteur is not None and auteur.pk != utilisateur.pk:
            extrait = note.texte if len(note.texte) <= 120 else note.texte[:117] + '…'
            notifier(
                [auteur], Notification.NOTE, f"Note retirée : n° {signalement.pk}",
                message=f"{nom_affiche(utilisateur)} a supprimé votre note « {extrait} ».",
                signalement=signalement, lien=lien_signalement(signalement, gestion=True), sauf=utilisateur,
            )


# ------------------------------------------
# Réponses types
# ------------------------------------------

def peut_gerer_reponses(utilisateur, categorie_id):
    if utilisateur.est_administrateur:
        return True
    return utilisateur.est_admin_service and utilisateur.service_id == categorie_id


def champs_reponse(corps):
    usage = str(corps.get('usage') or '')
    titre = str(corps.get('titre') or '').strip()
    texte = str(corps.get('texte') or '').strip()
    erreurs = {}
    if usage not in dict(ReponseType.USAGES):
        erreurs['usage'] = ["Choisissez à quoi sert cette réponse."]
    if not titre:
        erreurs['titre'] = ["Donnez un titre court."]
    elif len(titre) > ReponseType.TITRE_MAX:
        erreurs['titre'] = [f"{ReponseType.TITRE_MAX} caractères au maximum."]
    if len(texte) < 10:
        erreurs['texte'] = ["Le texte doit faire au moins 10 caractères."]
    elif len(texte) > ReponseType.TEXTE_MAX:
        erreurs['texte'] = [f"{ReponseType.TEXTE_MAX} caractères au maximum."]
    return usage, titre, texte, erreurs


def enregistrer_reponse(utilisateur, categorie, corps, reponse=None):
    """Crée (reponse=None) ou modifie une réponse type. Retourne (réponse, erreurs)."""
    if not peut_gerer_reponses(utilisateur, categorie.pk):
        raise ActionInterdite("Seul l'administrateur du service gère ses réponses types.")
    usage, titre, texte, erreurs = champs_reponse(corps)
    if erreurs:
        return None, erreurs
    if reponse is None:
        existantes = ReponseType.objects.filter(categorie=categorie, usage=usage)
        if existantes.count() >= REPONSES_MAX_PAR_USAGE:
            raise ActionRefusee(f"{REPONSES_MAX_PAR_USAGE} réponses types au maximum pour cet usage.")
        derniere = existantes.order_by('-ordre').first()
        reponse = ReponseType(categorie=categorie, ordre=(derniere.ordre + 1) if derniere else 1)
    reponse.usage = usage
    reponse.titre = titre
    reponse.texte = texte
    reponse.modifiee_par = utilisateur
    reponse.save()
    return reponse, None


def supprimer_reponse(utilisateur, reponse):
    if not peut_gerer_reponses(utilisateur, reponse.categorie_id):
        raise ActionInterdite("Seul l'administrateur du service gère ses réponses types.")
    reponse.delete()
