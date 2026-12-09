# ==========================================
# VUES : MODULE UTILISATEURS
# Inscription (avec confirmation de l'email), connexion
# (protégée contre le brute-force), déconnexion, profil,
# mot de passe oublié.
# ==========================================

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.shortcuts import render, redirect
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_bytes, force_str
from django.utils.http import (
    url_has_allowed_host_and_scheme,
    urlsafe_base64_decode,
    urlsafe_base64_encode,
)
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from UrbanAlert.limitation import adresse_ip, compter, limite_atteinte, reinitialiser
from .forms import InscriptionForm, ConnexionForm, ProfilForm, RenvoiActivationForm
from .models import Utilisateur


# ==========================================
# RÉGLAGES DE SÉCURITÉ
# ==========================================

# Connexion : 5 échecs pour un même compte depuis une même IP,
# ou 20 échecs depuis une même IP, bloquent pendant 15 minutes
ECHECS_MAX_COMPTE = 5
ECHECS_MAX_IP = 20
DUREE_BLOCAGE = 15 * 60

# Emails (activation, mot de passe oublié) : 5 par heure et par IP
EMAILS_MAX_PAR_HEURE = 5


class JetonActivation(PasswordResetTokenGenerator):
    """
    Jeton du lien d'activation. Il dépend de email_verifie :
    une fois le compte confirmé, le lien devient inutilisable.
    """

    def _make_hash_value(self, user, timestamp):
        return f'{user.pk}{timestamp}{user.email_verifie}{user.email}'


jeton_activation = JetonActivation()


def envoyer_email_activation(request, utilisateur):
    """Envoie le lien de confirmation de l'adresse email."""
    uid = urlsafe_base64_encode(force_bytes(utilisateur.pk))
    jeton = jeton_activation.make_token(utilisateur)
    lien = request.build_absolute_uri(
        reverse('activer_compte', kwargs={'uidb64': uid, 'jeton': jeton})
    )
    contexte = {'utilisateur': utilisateur, 'lien': lien}
    send_mail(
        subject="UrbanAlert — Confirmez votre adresse email",
        message=render_to_string('utilisateurs/emails/activation.txt', contexte),
        from_email=None,
        recipient_list=[utilisateur.email],
    )


def emails_limites(request):
    """True si cette IP a déjà demandé trop d'emails dans l'heure."""
    ip = adresse_ip(request)
    if limite_atteinte('emails', ip, EMAILS_MAX_PAR_HEURE):
        return True
    compter('emails', ip, 3600)
    return False


# ==========================================
# INSCRIPTION UTILISATEUR
# ==========================================

@never_cache
def inscription_view(request):
    """
    Crée le compte puis envoie un email de confirmation.
    La connexion n'est possible qu'après avoir cliqué sur le lien.
    """

    if request.method == 'POST':
        form = InscriptionForm(request.POST, request.FILES)

        if form.is_valid():
            utilisateur = form.save(commit=False)
            utilisateur.email_verifie = False
            utilisateur.save()

            envoyer_email_activation(request, utilisateur)
            messages.success(
                request,
                "Compte créé ! Un lien de confirmation vient d'être envoyé à "
                f"{utilisateur.email}. Cliquez dessus pour pouvoir vous connecter."
            )
            return redirect('connexion')
    else:
        form = InscriptionForm()

    return render(request, 'utilisateurs/inscription.html', {'form': form})


# ==========================================
# ACTIVATION DU COMPTE (lien reçu par email)
# ==========================================

@never_cache
def activer_compte_view(request, uidb64, jeton):

    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        utilisateur = Utilisateur.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, Utilisateur.DoesNotExist):
        utilisateur = None

    if utilisateur is not None and jeton_activation.check_token(utilisateur, jeton):
        utilisateur.email_verifie = True
        utilisateur.save(update_fields=['email_verifie'])
        messages.success(request, "Adresse email confirmée. Vous pouvez vous connecter.")
    else:
        messages.error(
            request,
            "Ce lien de confirmation est invalide ou a expiré. "
            "Vous pouvez en demander un nouveau."
        )
        return redirect('renvoyer_activation')

    return redirect('connexion')


@never_cache
def renvoyer_activation_view(request):
    """Renvoie le lien d'activation (sans révéler si l'email existe)."""

    if request.method == 'POST':
        form = RenvoiActivationForm(request.POST)
        if form.is_valid():
            if emails_limites(request):
                messages.error(request, "Trop de demandes. Réessayez dans une heure.")
                return redirect('renvoyer_activation')

            for utilisateur in Utilisateur.objects.filter(
                email__iexact=form.cleaned_data['email'],
                email_verifie=False,
                is_active=True,
            ):
                envoyer_email_activation(request, utilisateur)

            messages.success(
                request,
                "Si un compte non confirmé correspond à cette adresse, "
                "un nouveau lien vient d'être envoyé."
            )
            return redirect('connexion')
    else:
        form = RenvoiActivationForm()

    return render(request, 'utilisateurs/renvoyer_activation.html', {'form': form})


# ==========================================
# CONNEXION UTILISATEUR
# ==========================================

@never_cache
def connexion_view(request):
    """
    Connexion protégée contre le brute-force : après trop d'échecs,
    les tentatives sont bloquées pendant 15 minutes.
    """

    if request.method == 'POST':
        form = ConnexionForm(request.POST)

        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']

            ip = adresse_ip(request)
            cle_compte = f'{username.lower()}|{ip}'

            if (limite_atteinte('connexion_compte', cle_compte, ECHECS_MAX_COMPTE)
                    or limite_atteinte('connexion_ip', ip, ECHECS_MAX_IP)):
                form.add_error(
                    None,
                    "Trop de tentatives de connexion. Réessayez dans 15 minutes."
                )
                return render(
                    request, 'utilisateurs/connexion.html', {'form': form}, status=429
                )

            utilisateur = authenticate(request, username=username, password=password)

            if utilisateur is None:
                compter('connexion_compte', cle_compte, DUREE_BLOCAGE)
                compter('connexion_ip', ip, DUREE_BLOCAGE)
                form.add_error(None, "Nom utilisateur ou mot de passe incorrect.")

            elif not utilisateur.email_verifie and not utilisateur.is_superuser:
                form.add_error(
                    None,
                    "Votre adresse email n'est pas encore confirmée. "
                    "Cliquez sur le lien reçu par email."
                )
                return render(request, 'utilisateurs/connexion.html', {
                    'form': form,
                    'proposer_renvoi': True,
                })

            else:
                reinitialiser('connexion_compte', cle_compte)
                login(request, utilisateur)

                # Retour vers la page demandée (?next=...) si elle est sûre
                suivant = request.POST.get('next') or request.GET.get('next')
                if suivant and url_has_allowed_host_and_scheme(
                    suivant,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(suivant)

                if utilisateur.est_moderateur:
                    return redirect('dashboard_admin')
                return redirect('accueil')
    else:
        form = ConnexionForm()

    return render(request, 'utilisateurs/connexion.html', {'form': form})


# ==========================================
# DECONNEXION UTILISATEUR
# ==========================================

@require_POST
def deconnexion_view(request):
    """
    Déconnexion uniquement en POST (formulaire avec jeton CSRF) :
    un simple lien ou une image piégée ne peut plus déconnecter quelqu'un.
    """
    logout(request)
    return redirect('accueil')


# ==========================================
# PROFIL UTILISATEUR
# ==========================================

@login_required(login_url='connexion')
def profil_view(request):
    """
    Espace personnel : modifier les infos du profil.
    """

    if request.method == 'POST':
        form = ProfilForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour avec succès.")
            return redirect('profil')
    else:
        form = ProfilForm(instance=request.user)

    return render(request, 'utilisateurs/profil.html', {'form': form})


# ==========================================
# CHANGEMENT DE MOT DE PASSE
# ==========================================

@login_required(login_url='connexion')
def changer_mot_de_passe_view(request):
    """
    Permet au citoyen connecté de changer son mot de passe.
    Met à jour la session pour éviter la déconnexion.
    """

    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            # Maintenir la session active après le changement
            update_session_auth_hash(request, user)
            messages.success(request, "Mot de passe modifié avec succès.")
            return redirect('profil')
    else:
        form = PasswordChangeForm(request.user)

    return render(request, 'utilisateurs/changer_mot_de_passe.html', {'form': form})


# ==========================================
# MOT DE PASSE OUBLIÉ
# Vues fournies par Django, avec nos gabarits en français.
# ==========================================

class MotDePasseOublieView(auth_views.PasswordResetView):
    template_name = 'utilisateurs/mot_de_passe_oublie.html'
    email_template_name = 'utilisateurs/emails/reinitialisation.txt'
    subject_template_name = 'utilisateurs/emails/reinitialisation_sujet.txt'
    success_url = reverse_lazy('mot_de_passe_oublie_envoye')

    def form_valid(self, form):
        # Limite l'envoi d'emails (évite de bombarder une boîte mail)
        if emails_limites(self.request):
            messages.error(self.request, "Trop de demandes. Réessayez dans une heure.")
            return redirect('mot_de_passe_oublie')
        return super().form_valid(form)


class MotDePasseOublieEnvoyeView(auth_views.PasswordResetDoneView):
    template_name = 'utilisateurs/mot_de_passe_oublie_envoye.html'


class ReinitialiserMotDePasseView(auth_views.PasswordResetConfirmView):
    template_name = 'utilisateurs/reinitialiser_mot_de_passe.html'
    success_url = reverse_lazy('mot_de_passe_reinitialise')


class MotDePasseReinitialiseView(auth_views.PasswordResetCompleteView):
    template_name = 'utilisateurs/mot_de_passe_reinitialise.html'
