# ==========================================
# API : COMPTE UTILISATEUR
# Inscription (confirmation par email), connexion protégée contre le
# brute-force, déconnexion, profil, mots de passe.
# ==========================================

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.http import JsonResponse

from notifications.models import Notification
from points.models import MouvementPoints
from points.services import catalogue_badges, gagne_des_points, mesures, niveau_de, regles
from utilisateurs.forms import ConnexionForm, InscriptionForm, ProfilForm, RenvoiActivationForm
from utilisateurs.models import Utilisateur
from utilisateurs.services import (
    ConnexionRefusee,
    LienInvalide,
    activer_compte,
    confirmer_nouvel_email,
    emails_limites,
    envoyer_confirmation_nouvel_email,
    envoyer_email_activation,
    envoyer_reinitialisation,
    utilisateur_pour_reinitialisation,
    verifier_connexion,
)
from . import serialiseurs as ser
from .outils import api, donnees, erreur, erreurs_formulaire, paginer

NOTIFICATIONS_PAR_PAGE = 20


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
    if form.has_changed() and 'email' in form.changed_data and emails_limites(request):
        request.user.refresh_from_db()
        return erreur("Trop de demandes d'email. Réessayez dans une heure.", 429, 'limite')
    utilisateur = form.save()
    if form.email_a_confirmer:
        # L'adresse ne change qu'après le clic sur le lien reçu
        envoyer_confirmation_nouvel_email(request, utilisateur)
    return reponse_session(utilisateur, email_a_confirmer=form.email_a_confirmer or '')


@api('POST')
def confirmer_email(request):
    """Lien reçu à la nouvelle adresse : l'adresse du compte change."""
    try:
        confirmer_nouvel_email(str(donnees(request).get('jeton', '')))
    except LienInvalide as e:
        return erreur(str(e), 400, 'lien_invalide')
    if request.user.is_authenticated:
        request.user.refresh_from_db()
    return JsonResponse({'confirme': True})


# ==========================================
# NOTIFICATIONS (la cloche de l'en-tête)
# ==========================================

def notification(n):
    return {
        'id': n.pk,
        'type': n.type,
        'titre': n.titre,
        'message': n.message,
        'lien': n.lien,
        'lue': n.lue,
        'date': ser.date_iso(n.date_creation),
    }


@api('GET', acces='connecte')
def notifications(request):
    liste = request.user.notifications.all()
    if request.GET.get('non_lues') == '1':
        liste = liste.filter(lue=False)
    page, pagination = paginer(request, liste, NOTIFICATIONS_PAR_PAGE)
    return JsonResponse({
        'resultats': [notification(n) for n in page],
        'pagination': pagination,
        'non_lues': request.user.notifications.filter(lue=False).count(),
    })


@api('POST', acces='connecte')
def notification_ouverte(request, pk):
    """
    Une notification devient lue quand son destinataire l'ouvre, et
    seulement à ce moment : il n'y a pas de « tout marquer comme lu »,
    chaque notification doit être vue.
    """
    Notification.objects.filter(pk=pk, destinataire=request.user, lue=False).update(lue=True)
    return JsonResponse({'non_lues': request.user.notifications.filter(lue=False).count()})


@api('POST', acces='connecte', provisoire=True)
def changer_mot_de_passe(request):
    form = PasswordChangeForm(request.user, donnees(request))
    if not form.is_valid():
        return erreurs_formulaire(form)
    if form.cleaned_data['new_password1'] == form.cleaned_data['old_password']:
        return erreur(
            "Choisissez un mot de passe différent de l'ancien.", 400, 'formulaire',
            {'new_password1': ["Le nouveau mot de passe doit être différent de l'ancien."]},
        )
    utilisateur = form.save(commit=False)
    # Lot 6 : le mot de passe donné par l'administrateur est remplacé
    utilisateur.mot_de_passe_provisoire = False
    utilisateur.save()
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


# ==========================================
# POINTS (citoyens) : total, niveau et historique détaillé
# ==========================================

POINTS_PAR_PAGE = 20


@api('GET', acces='connecte')
def mes_points(request):
    """Total, niveau, fiabilité, badges et chaque mouvement, du plus récent au plus ancien."""
    utilisateur = request.user
    mouvements = MouvementPoints.objects.filter(utilisateur=utilisateur).select_related('signalement')
    page, pagination = paginer(request, mouvements, POINTS_PAR_PAGE)
    valeurs = mesures(utilisateur)
    return JsonResponse({
        'gagne_des_points': gagne_des_points(utilisateur),
        'points': utilisateur.points,
        'niveau': niveau_de(utilisateur),
        'resolus': utilisateur.nb_resolus,
        'fiabilite': ser.fiabilite_de(utilisateur),
        'serie': {'en_cours': valeurs['serie_en_cours'], 'record': valeurs['serie']},
        'badges': catalogue_badges(utilisateur, valeurs),
        **regles(),
        'historique': [ser.mouvement_points(m) for m in page],
        'pagination': pagination,
        # Lot 7 : le lien entre « Mes points » et « Mon portefeuille »
        'portefeuille': portefeuille_resume(utilisateur) if gagne_des_points(utilisateur) else None,
    })


def portefeuille_resume(utilisateur):
    """Points gagnés = disponibles + en attente + demandés + déjà payés (lot 7)."""
    from remuneration.models import Reglages
    from remuneration.services import soldes
    reglages = Reglages.charger()
    return {**soldes(utilisateur, reglages), 'valeur_point': reglages.valeur_point}
