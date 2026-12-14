# ==========================================
# SERVICES : COMPTES UTILISATEURS
# Activation par email, protection de la connexion contre le
# brute-force, liens de réinitialisation du mot de passe.
# ==========================================

from django.contrib.auth import authenticate
from django.contrib.auth.tokens import PasswordResetTokenGenerator, default_token_generator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from UrbanAlert.limitation import adresse_ip, compter, limite_atteinte, reinitialiser
from .models import Utilisateur


# Connexion : 5 échecs pour un même compte depuis une même IP,
# ou 20 échecs depuis une même IP, bloquent pendant 15 minutes
ECHECS_MAX_COMPTE = 5
ECHECS_MAX_IP = 20
DUREE_BLOCAGE = 15 * 60

# Emails (activation, mot de passe oublié) : 5 par heure et par IP
EMAILS_MAX_PAR_HEURE = 5

# Pages de l'application Angular qui reçoivent les liens des emails
CHEMIN_ACTIVATION = '/compte/activation/{uid}/{jeton}'
CHEMIN_REINITIALISATION = '/compte/mot-de-passe/nouveau/{uid}/{jeton}'


class JetonActivation(PasswordResetTokenGenerator):
    """
    Jeton du lien d'activation. Il dépend de email_verifie :
    une fois le compte confirmé, le lien devient inutilisable.
    """

    def _make_hash_value(self, user, timestamp):
        return f'{user.pk}{timestamp}{user.email_verifie}{user.email}'


jeton_activation = JetonActivation()


class ConnexionRefusee(Exception):
    """Connexion impossible ; `code` permet à l'interface d'adapter l'aide."""

    def __init__(self, message, code, statut_http=400):
        super().__init__(message)
        self.code = code
        self.statut_http = statut_http


# ------------------------------------------
# Liens envoyés par email
# ------------------------------------------

def encoder_uid(utilisateur):
    return urlsafe_base64_encode(force_bytes(utilisateur.pk))


def utilisateur_depuis_uid(uid):
    try:
        return Utilisateur.objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError, Utilisateur.DoesNotExist):
        return None


def emails_limites(request):
    """True si cette IP a déjà demandé trop d'emails dans l'heure."""
    ip = adresse_ip(request)
    if limite_atteinte('emails', ip, EMAILS_MAX_PAR_HEURE):
        return True
    compter('emails', ip, 3600)
    return False


def envoyer_email_activation(request, utilisateur):
    """Envoie le lien de confirmation de l'adresse email."""
    chemin = CHEMIN_ACTIVATION.format(
        uid=encoder_uid(utilisateur), jeton=jeton_activation.make_token(utilisateur)
    )
    contexte = {'utilisateur': utilisateur, 'lien': request.build_absolute_uri(chemin)}
    send_mail(
        subject="UrbanAlert — Confirmez votre adresse email",
        message=render_to_string('utilisateurs/emails/activation.txt', contexte),
        from_email=None,
        recipient_list=[utilisateur.email],
    )


def activer_compte(uid, jeton):
    """Confirme l'email si le lien est valide. Retourne True en cas de succès."""
    utilisateur = utilisateur_depuis_uid(uid)
    if utilisateur is None or not jeton_activation.check_token(utilisateur, jeton):
        return False
    utilisateur.email_verifie = True
    utilisateur.save(update_fields=['email_verifie'])
    return True


def envoyer_reinitialisation(request, email):
    """
    Envoie un lien de réinitialisation aux comptes actifs utilisant cet email.
    Ne révèle jamais si l'adresse existe.
    """
    for utilisateur in Utilisateur.objects.filter(email__iexact=email, is_active=True):
        if not utilisateur.has_usable_password():
            continue
        chemin = CHEMIN_REINITIALISATION.format(
            uid=encoder_uid(utilisateur), jeton=default_token_generator.make_token(utilisateur)
        )
        contexte = {'utilisateur': utilisateur, 'lien': request.build_absolute_uri(chemin)}
        send_mail(
            subject=render_to_string('utilisateurs/emails/reinitialisation_sujet.txt').strip(),
            message=render_to_string('utilisateurs/emails/reinitialisation.txt', contexte),
            from_email=None,
            recipient_list=[utilisateur.email],
        )


def utilisateur_pour_reinitialisation(uid, jeton):
    """Compte correspondant à un lien de réinitialisation valide, sinon None."""
    utilisateur = utilisateur_depuis_uid(uid)
    if utilisateur is None or not default_token_generator.check_token(utilisateur, jeton):
        return None
    return utilisateur


# ------------------------------------------
# Connexion protégée contre le brute-force
# ------------------------------------------

def verifier_connexion(request, username, password):
    """
    Retourne l'utilisateur si les identifiants sont bons.
    Après trop d'échecs, les tentatives sont bloquées 15 minutes.
    """
    ip = adresse_ip(request)
    cle_compte = f'{username.lower()}|{ip}'

    if (limite_atteinte('connexion_compte', cle_compte, ECHECS_MAX_COMPTE)
            or limite_atteinte('connexion_ip', ip, ECHECS_MAX_IP)):
        raise ConnexionRefusee(
            "Trop de tentatives de connexion. Réessayez dans 15 minutes.",
            'trop_de_tentatives', 429,
        )

    utilisateur = authenticate(request, username=username, password=password)

    if utilisateur is None:
        compter('connexion_compte', cle_compte, DUREE_BLOCAGE)
        compter('connexion_ip', ip, DUREE_BLOCAGE)
        raise ConnexionRefusee(
            "Nom d'utilisateur ou mot de passe incorrect.", 'identifiants'
        )

    if not utilisateur.email_verifie and not utilisateur.is_superuser:
        raise ConnexionRefusee(
            "Votre adresse email n'est pas encore confirmée. "
            "Ouvrez le lien reçu par email, ou demandez-en un nouveau.",
            'email_non_verifie', 403,
        )

    reinitialiser('connexion_compte', cle_compte)
    return utilisateur
