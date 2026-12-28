# ==========================================
# SERVICES : NOTIFICATIONS
# Une seule fonction, notifier(), appelée par les services métier
# (création, traitement, modération). Elle crée les notifications dans
# le site et envoie les emails une fois la transaction validée.
# ==========================================

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q
from django.template.loader import render_to_string

from .models import Notification

journal = logging.getLogger(__name__)


def lien_signalement(signalement, gestion=False):
    """Adresse du signalement dans l'application."""
    if gestion:
        return f'/gestion/signalements/{signalement.pk}'
    return f'/signalements/{signalement.pk}'


def notifier(destinataires, type_notification, titre, message='', signalement=None,
             lien='', email=True, sauf=None):
    """
    Notifie chaque destinataire (sans doublon, sans l'auteur de l'action
    `sauf`, sans les comptes désactivés).
    Les emails partent après la validation de la transaction : si
    l'action échoue, personne n'est prévenu à tort.
    """
    vus, liste = set(), []
    for utilisateur in destinataires:
        if utilisateur is None or utilisateur.pk in vus or not utilisateur.is_active:
            continue
        if sauf is not None and utilisateur.pk == sauf.pk:
            continue
        vus.add(utilisateur.pk)
        liste.append(utilisateur)
    if not liste:
        return []

    if not lien and signalement is not None:
        lien = lien_signalement(signalement)

    notifications = Notification.objects.bulk_create([
        Notification(
            destinataire=u, signalement=signalement, type=type_notification,
            titre=titre[:200], message=message, lien=lien,
        )
        for u in liste
    ])

    if email:
        adresses = [
            u for u in liste if u.recevoir_emails and u.email and u.email_verifie
        ]
        if adresses:
            transaction.on_commit(lambda: envoyer_emails(adresses, titre, message, lien))
    return notifications


def envoyer_emails(destinataires, titre, message, lien):
    """Un email par destinataire (jamais d'adresses visibles entre eux)."""
    lien_complet = f"{settings.SITE_URL.rstrip('/')}{lien}" if lien else ''
    for destinataire in destinataires:
        try:
            send_mail(
                subject=f"UrbanAlert — {titre}",
                message=render_to_string('notifications/emails/notification.txt', {
                    'destinataire': destinataire, 'titre': titre,
                    'message': message, 'lien': lien_complet,
                }),
                from_email=None,
                recipient_list=[destinataire.email],
            )
        except Exception:
            # Un serveur email en panne ne doit pas bloquer le traitement
            journal.exception("Échec de l'envoi de la notification à %s", destinataire.pk)


# ------------------------------------------
# Destinataires habituels
# ------------------------------------------

def agents_du_service(categorie_id, region_id=None):
    """
    Membres actifs d'un service : son administrateur et ses agents (lot 6).
    Lot 11 : avec une région, les agents d'une autre région sont laissés de
    côté (un agent de Kankan n'est pas prévenu d'un problème à Boké). Un agent
    sans quartier renseigné et l'administrateur du service reçoivent tout.
    """
    from utilisateurs.models import ROLE_AGENT, ROLES_SERVICE, Utilisateur
    membres = Utilisateur.objects.filter(service_id=categorie_id, role__nom__in=ROLES_SERVICE, is_active=True)
    if region_id is not None:
        membres = membres.exclude(
            Q(role__nom=ROLE_AGENT) & Q(quartier__isnull=False) & ~Q(quartier__commune__region_id=region_id)
        )
    return list(membres)


def responsables_du_service(categorie_id):
    """Administrateurs actifs d'un service (lot 6)."""
    from utilisateurs.models import ROLE_ADMIN_SERVICE, Utilisateur
    return list(Utilisateur.objects.filter(
        service_id=categorie_id, role__nom=ROLE_ADMIN_SERVICE, is_active=True
    ))


def suiveurs(signalement, avec_suivis=True):
    """
    Auteur (s'il a un compte), citoyens qui ont soutenu le signalement et,
    lot 7, ceux qui le suivent (bouton « Suivre »). notifier() retire les
    doublons.
    """
    from utilisateurs.models import Utilisateur
    personnes = list(Utilisateur.objects.filter(votes__signalement=signalement))
    if avec_suivis:
        personnes += list(Utilisateur.objects.filter(suivis__signalement=signalement))
    if signalement.utilisateur_id:
        personnes.insert(0, signalement.utilisateur)
    return personnes


def alerter_le_quartier(signalement, auteur=None):
    """
    Lot 7 : nouveau signalement public dans un quartier suivi. Notification
    dans le site seulement (pas d'email : un quartier actif en enverrait trop).
    """
    if signalement.sous_categorie.sensible:
        return []
    from utilisateurs.models import Utilisateur
    abonnes = Utilisateur.objects.filter(alertes_quartier__quartier_id=signalement.quartier_id)
    return notifier(
        abonnes, Notification.ALERTE,
        f"Nouveau dans votre quartier ({signalement.quartier.nom}) : « {signalement.titre[:80]} »",
        message=(
            f"{signalement.sous_categorie.nom}. Si vous voyez le même problème, "
            "confirmez-le avec « Moi aussi » au lieu d'envoyer un nouveau signalement."
        ),
        signalement=signalement, email=False, sauf=auteur,
    )


def administrateurs():
    from django.db.models import Q
    from utilisateurs.models import ROLE_ADMINISTRATEUR, Utilisateur
    return list(Utilisateur.objects.filter(
        Q(is_superuser=True) | Q(role__nom=ROLE_ADMINISTRATEUR), is_active=True
    ))
