# ==========================================
# API : COMPTE UTILISATEUR
# Inscription (confirmation par email), connexion protégée contre le
# brute-force, déconnexion, profil, mots de passe.
# ==========================================

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.http import JsonResponse

from utilisateurs.forms import ConnexionForm, InscriptionForm, ProfilForm, RenvoiActivationForm
from utilisateurs.models import Utilisateur
from utilisateurs.services import (
    ConnexionRefusee,
    activer_compte,
    emails_limites,
    envoyer_email_activation,
    envoyer_reinitialisation,
    utilisateur_pour_reinitialisation,
    verifier_connexion,
)
from . import serialiseurs as ser
from .outils import api, donnees, erreur, erreurs_formulaire


def reponse_session(utilisateur, **extra):
    return JsonResponse({
        'utilisateur': ser.utilisateur_session(utilisateur) if utilisateur else None,
        **extra,
    })


@api('POST')
def connexion(request):
    form = ConnexionForm(donnees(request))
    if not form.is_valid():
        return erreurs_formulaire(form, "Indiquez votre nom d'utilisateur et votre mot de passe.")
    try:
        utilisateur = verifier_connexion(
            request, form.cleaned_data['username'], form.cleaned_data['password']
        )
    except ConnexionRefusee as e:
        return erreur(str(e), e.statut_http, e.code)
    login(request, utilisateur)
    return reponse_session(utilisateur)


@api('POST')
def deconnexion(request):
    # POST uniquement (avec jeton CSRF) : un lien piégé ne peut pas déconnecter
    logout(request)
    return reponse_session(None)


@api('POST')
def inscription(request):
    form = InscriptionForm(request.POST, request.FILES)
    if not form.is_valid():
        return erreurs_formulaire(form)
    utilisateur = form.save(commit=False)
    utilisateur.email_verifie = False
    utilisateur.save()
    envoyer_email_activation(request, utilisateur)
    return JsonResponse({'email': utilisateur.email}, status=201)


@api('POST')
def activation(request):
    corps = donnees(request)
    if activer_compte(str(corps.get('uid', '')), str(corps.get('jeton', ''))):
        return JsonResponse({'active': True})
    return erreur(
        "Ce lien de confirmation est invalide ou a expiré. Demandez-en un nouveau.",
        400, 'lien_invalide',
    )


@api('POST')
def renvoyer_activation(request):
    """Renvoie le lien d'activation sans révéler si l'email existe."""
    form = RenvoiActivationForm(donnees(request))
    if not form.is_valid():
        return erreurs_formulaire(form)
    if emails_limites(request):
        return erreur("Trop de demandes. Réessayez dans une heure.", 429, 'limite')
    for utilisateur in Utilisateur.objects.filter(
        email__iexact=form.cleaned_data['email'], email_verifie=False, is_active=True
    ):
        envoyer_email_activation(request, utilisateur)
    return JsonResponse({'envoye': True})


@api('GET', 'POST', acces='connecte')
def profil(request):
    if request.method == 'GET':
        return reponse_session(request.user)
    form = ProfilForm(request.POST, request.FILES, instance=request.user)
    if not form.is_valid():
        request.user.refresh_from_db()
        return erreurs_formulaire(form)
    utilisateur = form.save()
    return reponse_session(utilisateur)


@api('POST', acces='connecte')
def changer_mot_de_passe(request):
    form = PasswordChangeForm(request.user, donnees(request))
    if not form.is_valid():
        return erreurs_formulaire(form)
    utilisateur = form.save()
    # La session reste ouverte après le changement
    update_session_auth_hash(request, utilisateur)
    return reponse_session(utilisateur)


@api('POST')
def mot_de_passe_oublie(request):
    email = str(donnees(request).get('email', '')).strip()
    if not email:
        return erreur("Indiquez votre adresse email.", 400, champs={'email': ["Champ obligatoire."]})
    if emails_limites(request):
        return erreur("Trop de demandes. Réessayez dans une heure.", 429, 'limite')
    envoyer_reinitialisation(request, email)
    # Même réponse que l'adresse existe ou non
    return JsonResponse({'envoye': True})


@api('POST')
def reinitialiser_mot_de_passe(request):
    corps = donnees(request)
    utilisateur = utilisateur_pour_reinitialisation(
        str(corps.get('uid', '')), str(corps.get('jeton', ''))
    )
    if utilisateur is None:
        return erreur(
            "Ce lien de réinitialisation est invalide ou a déjà servi. Demandez-en un nouveau.",
            400, 'lien_invalide',
        )
    form = SetPasswordForm(utilisateur, corps)
    if not form.is_valid():
        return erreurs_formulaire(form)
    form.save()
    return JsonResponse({'reinitialise': True})
