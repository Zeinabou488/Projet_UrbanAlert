# ==========================================
# CONTRÔLE D'ACCÈS
# Décorateurs partagés par toutes les applications
# (remplacent les 3 copies de admin_requis).
#
# - moderateur_requis     : superutilisateur, rôle Administrateur
#                           ou rôle Modérateur
# - administrateur_requis : superutilisateur ou rôle Administrateur
# ==========================================

from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect


def _verifier(test, message):
    def decorateur(vue):
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path(), 'connexion')
            if not test(request.user):
                messages.error(request, message)
                return redirect('accueil')
            return vue(request, *args, **kwargs)
        return enveloppe
    return decorateur


moderateur_requis = _verifier(
    lambda u: u.est_moderateur,
    "Accès réservé aux modérateurs et administrateurs.",
)

administrateur_requis = _verifier(
    lambda u: u.est_administrateur,
    "Accès réservé aux administrateurs.",
)
