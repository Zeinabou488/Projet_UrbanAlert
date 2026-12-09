# ==========================================
# URLS : MODULE UTILISATEURS
# ==========================================

from django.urls import path
from . import views

urlpatterns = [

    # Inscription
    path('inscription/', views.inscription_view, name='inscription'),

    # Connexion
    path('connexion/', views.connexion_view, name='connexion'),

    # Déconnexion
    path('deconnexion/', views.deconnexion_view, name='deconnexion'),

    # Profil personnel
    path('profil/', views.profil_view, name='profil'),

    # Changer le mot de passe
    path('profil/changer-mdp/', views.changer_mot_de_passe_view, name='changer_mot_de_passe'),

    # Confirmation de l'adresse email (lien reçu après l'inscription)
    path('activer/<uidb64>/<jeton>/', views.activer_compte_view, name='activer_compte'),
    path('activer/renvoyer/', views.renvoyer_activation_view, name='renvoyer_activation'),

    # Mot de passe oublié
    path('mot-de-passe-oublie/', views.MotDePasseOublieView.as_view(), name='mot_de_passe_oublie'),
    path('mot-de-passe-oublie/envoye/', views.MotDePasseOublieEnvoyeView.as_view(),
         name='mot_de_passe_oublie_envoye'),
    path('reinitialiser/<uidb64>/<token>/', views.ReinitialiserMotDePasseView.as_view(),
         name='password_reset_confirm'),
    path('reinitialiser/termine/', views.MotDePasseReinitialiseView.as_view(),
         name='mot_de_passe_reinitialise'),
]
