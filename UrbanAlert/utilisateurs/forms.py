# ==========================================
# FORMULAIRES : MODULE UTILISATEURS
# Validation côté serveur des comptes (l'affichage est géré par Angular).
# ==========================================

from django import forms
from django.contrib.auth.forms import UserCreationForm

from signalements.models import CategorieProbleme
from UrbanAlert.images import valider_et_optimiser_image
from .models import ROLES_SERVICE, Role, Utilisateur, valider_telephone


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
    """
    Modification du profil par l'utilisateur lui-même.
    Une nouvelle adresse email n'est PAS enregistrée tout de suite : elle
    est mise de côté (nouvel_email) jusqu'au clic sur le lien envoyé à
    cette adresse. `email_a_confirmer` indique s'il faut envoyer ce lien.
    """

    # Coché pour retirer la photo actuelle
    retirer_photo = forms.BooleanField(required=False)

    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'telephone', 'photo_profil', 'recevoir_emails', 'profil_public']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.email_actuel = self.instance.email
        self.email_a_confirmer = None
        # Préférence absente de l'envoi : elle reste inchangée
        if 'recevoir_emails' not in self.data:
            del self.fields['recevoir_emails']
        # Lot 7 : idem pour le profil public
        if 'profil_public' not in self.data:
            del self.fields['profil_public']

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        if self.cleaned_data.get('retirer_photo') and not self.files.get('photo_profil'):
            utilisateur.photo_profil = None
        if 'telephone' in self.changed_data:
            # Nouveau numéro : il faudra le vérifier de nouveau (lot 4)
            utilisateur.telephone_verifie = False
        demande = self.cleaned_data.get('email', '')
        if demande and demande.lower() != (self.email_actuel or '').lower():
            utilisateur.nouvel_email = demande
            utilisateur.email = self.email_actuel
            self.email_a_confirmer = demande
        if commit:
            utilisateur.save()
        return utilisateur


class ServiceAgentMixin:
    """
    Un agent ou un administrateur de service doit être rattaché à une
    catégorie ; les autres non.
    """

    def clean(self):
        donnees = super().clean()
        role = donnees.get('role')
        if role is not None and role.nom in ROLES_SERVICE:
            if not donnees.get('service'):
                self.add_error('service', "Choisissez le service de ce compte.")
        else:
            donnees['service'] = None
        return donnees


class CreationCompteForm(ServiceAgentMixin, ValidationCompteMixin, UserCreationForm):
    """
    Création d'un compte par l'administrateur général (agents de service,
    administrateurs, citoyens). L'adresse est considérée comme confirmée.
    """

    email = forms.EmailField(required=True)
    telephone = forms.CharField(required=False)
    role = forms.ModelChoiceField(queryset=Role.objects.all())
    service = forms.ModelChoiceField(queryset=CategorieProbleme.objects.all(), required=False)

    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'telephone', 'role', 'service', 'password1', 'password2']

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        utilisateur.service = self.cleaned_data.get('service')
        utilisateur.email_verifie = True
        # Lot 6 : mot de passe choisi par l'administrateur, à changer à la
        # première connexion
        utilisateur.mot_de_passe_provisoire = True
        if commit:
            utilisateur.save()
        return utilisateur


class ModifierUtilisateurForm(ServiceAgentMixin, ValidationCompteMixin, forms.ModelForm):
    """Modification d'un compte par l'administrateur général."""

    class Meta:
        model = Utilisateur
        fields = ['username', 'email', 'telephone', 'photo_profil', 'role', 'service']

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        utilisateur.service = self.cleaned_data.get('service')
        if commit:
            utilisateur.save()
        return utilisateur


class AgentForm(ValidationCompteMixin, forms.ModelForm):
    """
    Lot 6 : l'administrateur de service crée ou modifie un agent de son
    service : prénom, nom, téléphone, et s'il le souhaite email, quartier
    et photo. Pas d'affiliation. L'identifiant et le mot de passe
    provisoire sont fabriqués par le serveur (utilisateurs/services.py).
    """

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    telephone = forms.CharField(required=True)
    email = forms.EmailField(required=False)
    photo_profil = forms.ImageField(required=False)
    # Coché pour retirer la photo actuelle
    retirer_photo = forms.BooleanField(required=False)

    class Meta:
        model = Utilisateur
        fields = ['first_name', 'last_name', 'telephone', 'email', 'quartier', 'photo_profil']

    def clean_first_name(self):
        return ' '.join(self.cleaned_data['first_name'].split())

    def clean_last_name(self):
        return ' '.join(self.cleaned_data['last_name'].split())

    def save(self, commit=True):
        utilisateur = super().save(commit=False)
        if self.cleaned_data.get('retirer_photo') and not self.files.get('photo_profil'):
            utilisateur.photo_profil = None
        if commit:
            utilisateur.save()
        return utilisateur


class RenvoiActivationForm(forms.Form):
    email = forms.EmailField()
