# ==========================================
# SERVICES : COMPTES UTILISATEURS
# Activation par email, protection de la connexion contre le
# brute-force, liens de réinitialisation du mot de passe.
# ==========================================

import secrets
import unicodedata

from django.contrib.auth import authenticate
from django.core import signing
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
CHEMIN_NOUVEL_EMAIL = '/compte/email/{jeton}'

# Lien de confirmation d'une nouvelle adresse : valable 3 jours
SEL_NOUVEL_EMAIL = 'urbanalert.nouvel-email'
DUREE_LIEN_NOUVEL_EMAIL = 3 * 24 * 3600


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


def envoyer_confirmation_nouvel_email(request, utilisateur):
    """
    Envoie à la NOUVELLE adresse un lien signé (compte + adresse).
    Tant que le lien n'est pas ouvert, l'ancienne adresse reste celle
    du compte (connexion, mot de passe oublié, notifications).
    """
    jeton = signing.dumps(
        {'u': utilisateur.pk, 'e': utilisateur.nouvel_email}, salt=SEL_NOUVEL_EMAIL
    )
    contexte = {
        'utilisateur': utilisateur,
        'nouvel_email': utilisateur.nouvel_email,
        'lien': request.build_absolute_uri(CHEMIN_NOUVEL_EMAIL.format(jeton=jeton)),
    }
    send_mail(
        subject="UrbanAlert — Confirmez votre nouvelle adresse email",
        message=render_to_string('utilisateurs/emails/nouvel_email.txt', contexte),
        from_email=None,
        recipient_list=[utilisateur.nouvel_email],
    )


class LienInvalide(Exception):
    """Lien de confirmation périmé, déjà utilisé ou falsifié."""


def confirmer_nouvel_email(jeton):
    """Remplace l'adresse du compte par la nouvelle si le lien est valide."""
    try:
        contenu = signing.loads(jeton, salt=SEL_NOUVEL_EMAIL, max_age=DUREE_LIEN_NOUVEL_EMAIL)
    except signing.BadSignature:
        raise LienInvalide("Ce lien de confirmation est invalide ou a expiré.")
    utilisateur = Utilisateur.objects.filter(pk=contenu.get('u'), is_active=True).first()
    adresse = str(contenu.get('e', ''))
    if utilisateur is None or not adresse or utilisateur.nouvel_email.lower() != adresse.lower():
        raise LienInvalide(
            "Ce lien ne correspond plus à une demande en cours : il a déjà servi "
            "ou une autre adresse a été demandée depuis."
        )
    if Utilisateur.objects.filter(email__iexact=adresse).exclude(pk=utilisateur.pk).exists():
        raise LienInvalide("Cette adresse est déjà utilisée par un autre compte.")
    utilisateur.email = adresse
    utilisateur.nouvel_email = ''
    utilisateur.email_verifie = True
    utilisateur.save(update_fields=['email', 'nouvel_email', 'email_verifie'])
    return utilisateur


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



# ==========================================
# VÉRIFICATION DU TÉLÉPHONE (lot 4, rémunération)
# En local, aucun SMS n'est envoyé : le code est affiché à l'écran
# (« SMS simulé »). Une passerelle SMS le remplacera en production.
# ==========================================

DUREE_CODE_TELEPHONE = 10 * 60      # secondes
ESSAIS_CODE_TELEPHONE = 5
DELAI_RENVOI_CODE = 60              # secondes entre deux envois


class VerificationRefusee(Exception):
    """Vérification du téléphone impossible ; le message est affiché tel quel."""


def normaliser_telephone(numero):
    """« +224 620 00 00 00 » → « 620000000 » (9 chiffres), ou None s'il est invalide."""
    from django.core.exceptions import ValidationError

    from .models import valider_telephone

    numero = (numero or '').replace(' ', '').replace('-', '').replace('.', '')
    try:
        valider_telephone(numero)
    except ValidationError:
        return None
    return numero[-9:]


def empreinte_code(utilisateur_id, telephone, code):
    from django.utils.crypto import salted_hmac

    return salted_hmac('urbanalert.code-telephone', f'{utilisateur_id}:{telephone}:{code}').hexdigest()


def envoyer_code_telephone(utilisateur, numero):
    """
    Prépare un code à 6 chiffres pour ce numéro et le renvoie : c'est le
    « SMS simulé » affiché à l'utilisateur en local.
    """
    import secrets
    from datetime import timedelta

    from django.db import transaction
    from django.utils import timezone

    from .models import CodeTelephone

    telephone = normaliser_telephone(numero)
    if not telephone:
        raise VerificationRefusee("Numéro invalide. Exemple : 620000000 ou +224620000000.")
    if Utilisateur.objects.filter(telephone=telephone, telephone_verifie=True).exclude(pk=utilisateur.pk).exists():
        raise VerificationRefusee("Ce numéro est déjà vérifié sur un autre compte : un numéro, un seul compte.")
    maintenant = timezone.now()
    with transaction.atomic():
        precedent = CodeTelephone.objects.select_for_update().filter(utilisateur=utilisateur).first()
        if precedent and (maintenant - precedent.date_envoi).total_seconds() < DELAI_RENVOI_CODE:
            attente = DELAI_RENVOI_CODE - int((maintenant - precedent.date_envoi).total_seconds())
            raise VerificationRefusee(f"Un code vient d'être envoyé. Réessayez dans {attente} secondes.")
        code = f'{secrets.randbelow(1_000_000):06d}'
        CodeTelephone.objects.update_or_create(utilisateur=utilisateur, defaults={
            'telephone': telephone,
            'empreinte': empreinte_code(utilisateur.pk, telephone, code),
            'expire_le': maintenant + timedelta(seconds=DUREE_CODE_TELEPHONE),
            'essais': 0,
            'date_envoi': maintenant,
        })
    return telephone, code


def verifier_code_telephone(utilisateur, code):
    """Code juste : le numéro devient celui du compte, vérifié."""
    from django.db import IntegrityError, transaction
    from django.utils import timezone
    from django.utils.crypto import constant_time_compare

    from .models import CodeTelephone

    code = (code or '').strip()
    # Le refus est levé APRÈS la transaction : sinon l'essai compté (ou le
    # code effacé) serait annulé avec elle, et les essais seraient illimités
    refus = None
    with transaction.atomic():
        attendu = CodeTelephone.objects.select_for_update().filter(utilisateur=utilisateur).first()
        if attendu is None:
            refus = "Demandez d'abord un code."
        elif attendu.expire_le < timezone.now() or attendu.essais >= ESSAIS_CODE_TELEPHONE:
            attendu.delete()
            refus = "Ce code n'est plus valable : demandez-en un nouveau."
        elif not constant_time_compare(attendu.empreinte, empreinte_code(utilisateur.pk, attendu.telephone, code)):
            attendu.essais += 1
            attendu.save(update_fields=['essais'])
            restants = ESSAIS_CODE_TELEPHONE - attendu.essais
            refus = (
                f"Code incorrect. Encore {restants} essai{'s' if restants > 1 else ''}."
                if restants else "Code incorrect. Demandez un nouveau code."
            )
        else:
            utilisateur.telephone = attendu.telephone
            utilisateur.telephone_verifie = True
            try:
                with transaction.atomic():
                    utilisateur.save(update_fields=['telephone', 'telephone_verifie'])
            except IntegrityError:
                utilisateur.refresh_from_db()
                refus = "Ce numéro est déjà vérifié sur un autre compte : un numéro, un seul compte."
            else:
                attendu.delete()
    if refus:
        raise VerificationRefusee(refus)
    return utilisateur


# ==========================================
# AGENTS DES SERVICES (lot 6)
# L'administrateur de service crée ses agents : le serveur fabrique un
# identifiant lisible (prénom.nom) et un mot de passe provisoire, montré
# une seule fois à l'administrateur, que l'agent change à sa première
# connexion (Utilisateur.mot_de_passe_provisoire).
# ==========================================

# Ni 0/O, ni 1/l/i : le mot de passe se dicte et se recopie sans erreur
ALPHABET_PROVISOIRE = 'abcdefghjkmnpqrstuvwxyz23456789'


def mot_de_passe_provisoire():
    """Trois groupes de quatre caractères, par exemple « k7mp-2qxs-r9tw »."""
    return '-'.join(
        ''.join(secrets.choice(ALPHABET_PROVISOIRE) for _ in range(4)) for _ in range(3)
    )


def identifiant_libre(prenom, nom):
    """prénom.nom sans accents ni espaces ; suivi d'un chiffre s'il est pris."""
    def simplifier(texte):
        texte = unicodedata.normalize('NFKD', texte).encode('ascii', 'ignore').decode()
        return ''.join(c for c in texte.lower() if c.isalnum())

    base = '.'.join(p for p in (simplifier(prenom), simplifier(nom)) if p)[:140] or 'agent'
    candidat, numero = base, 1
    while Utilisateur.objects.filter(username__iexact=candidat).exists():
        numero += 1
        candidat = f"{base}{numero}"
    return candidat


def donner_mot_de_passe_provisoire(utilisateur):
    """Nouveau mot de passe provisoire ; retourne le mot de passe en clair (affiché une fois)."""
    mot_de_passe = mot_de_passe_provisoire()
    utilisateur.set_password(mot_de_passe)
    utilisateur.mot_de_passe_provisoire = True
    utilisateur.save(update_fields=['password', 'mot_de_passe_provisoire'])
    return mot_de_passe
