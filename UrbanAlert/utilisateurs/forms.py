# ==========================================
# FORMULAIRES : MODULE UTILISATEURS
# Validation côté serveur des comptes (l'affichage est géré par Angular).
# ==========================================

from django import forms
from django.contrib.auth.forms import UserCreationForm

from UrbanAlert.images import valider_et_optimiser_image
from .models import Utilisateur, valider_telephone


TAILLE_MAX_PHOTO_PROFIL_MO = 2
DIMENSION_PHOTO_PROFIL = 400


class ValidationCompteMixin:
    """
    - Email unique (sans tenir compte des majuscules)
    - Téléphone au format guinéen, espaces et tirets retirés
    - Photo de profil vérifiée, allégée et sans métadonnées
    """

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip()
        doublons = Utilisateur.objects.filter(email__iexact=email)
        if self.instance.pk:
            doublons = doublons.exclude(pk=self.instance.pk)
        if email and doublons.exists():
            raise forms.ValidationError("Cette adresse email est déjà utilisée.")
        return email

    def clean_telephone(self):
        telephone = self.cleaned_data.get('telephone') or ''
        telephone = telephone.replace(' ', '').replace('-', '').replace('.', '')
        if telephone:
            valider_telephone(telephone)
        return telephone or None

    def clean_photo_profil(self):
        return valider_et_optimiser_image(
            self.cleaned_data.get('photo_profil'),
            TAILLE_MAX_PHOTO_PROFIL_MO,
            DIMENSION_PHOTO_PROFIL,
        )


class InscriptionForm(ValidationCompteMixin, UserCreationForm):
    email = forms.EmailField(required=True)
    telephone = forms.CharField(required=True)
    photo_profil = forms.ImageField(required=False)

    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'telephone', 'photo_profil', 'password1', 'password2']


class ConnexionForm(forms.Form):
    username = forms.CharField(max_length=150)
    password = forms.CharField()


class ProfilForm(ValidationCompteMixin, forms.ModelForm):
    """Modification du profil par le citoyen lui-même."""

    # Coché pour retirer la photo actuelle
    retirer_photo = forms.BooleanField(required=False)

    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'telephone', 'photo_profil']

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        if self.cleaned_data.get('retirer_photo') and not self.files.get('photo_profil'):
            utilisateur.photo_profil = None
        if commit:
            utilisateur.save()
        return utilisateur


class ModifierUtilisateurForm(ValidationCompteMixin, forms.ModelForm):
    """Modification d'un compte par un administrateur."""

    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'telephone', 'photo_profil', 'role']


class RenvoiActivationForm(forms.Form):
    email = forms.EmailField()
