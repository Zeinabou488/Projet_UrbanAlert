# ==========================================
# FORMULAIRES : MODULE SIGNALEMENTS
# ==========================================

from django import forms
from localisation.models import Commune, Quartier
from UrbanAlert.images import valider_et_optimiser_image
from .models import (
    CategorieProbleme,
    SousCategorie,
    Signalement,
    StatutSignalement,
    STATUT_REJETE,
    dans_conakry,
)


# ==========================================
# FORMULAIRE SOUMISSION SIGNALEMENT
# Accessible aux citoyens (connectés ou anonymes)
# ==========================================

class SignalementForm(forms.ModelForm):

    # Champ commune : non présent dans le modèle mais
    # utilisé pour filtrer les quartiers côté client
    commune = forms.ModelChoiceField(
        queryset=Commune.objects.all(),
        label="Commune",
        empty_label="-- Sélectionner une commune --",
        required=True
    )

    # Catégorie : filtre les sous-catégories côté client
    categorie = forms.ModelChoiceField(
        queryset=CategorieProbleme.objects.all(),
        label="Catégorie",
        empty_label="-- Sélectionner une catégorie --",
        required=True
    )

    # Photo principale (optionnelle)
    photo = forms.ImageField(
        required=False,
        label="Photo du problème (JPG ou PNG)",
        widget=forms.FileInput(attrs={'accept': 'image/jpeg,image/png'})
    )

    # Piège à robots (« honeypot ») : champ caché aux humains par le CSS.
    # Un robot qui remplit tous les champs le remplit aussi → refusé.
    site_web = forms.CharField(
        required=False,
        label="Ne pas remplir ce champ",
        widget=forms.TextInput(attrs={'autocomplete': 'off', 'tabindex': '-1'})
    )

    class Meta:
        model = Signalement
        fields = [
            'titre',
            'description',
            'priorite',
            'est_urgence',
            'est_anonyme',
            'sous_categorie',
            'quartier',
            'latitude',
            'longitude',
            'adresse_manuelle',
        ]
        widgets = {
            'titre': forms.TextInput(attrs={
                'placeholder': 'Titre court du problème',
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'placeholder': 'Décrivez le problème en détail...',
                'class': 'form-control',
                'rows': 4
            }),
            'priorite': forms.Select(attrs={'class': 'form-control'}),
            'sous_categorie': forms.Select(attrs={'class': 'form-control'}),
            'quartier': forms.Select(attrs={'class': 'form-control'}),
            'adresse_manuelle': forms.TextInput(attrs={
                'placeholder': 'Adresse ou repère (optionnel)',
                'class': 'form-control'
            }),
            'latitude': forms.HiddenInput(),
            'longitude': forms.HiddenInput(),
            'est_urgence': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'est_anonyme': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'titre': 'Titre',
            'description': 'Description détaillée',
            'priorite': 'Niveau de priorité',
            'est_urgence': 'Situation d\'urgence (danger immédiat)',
            'est_anonyme': 'Soumettre anonymement',
            'sous_categorie': 'Sous-catégorie',
            'quartier': 'Quartier',
            'adresse_manuelle': 'Adresse ou repère',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Initialisation : aucune sous-catégorie et aucun quartier
        # Ils seront filtrés dynamiquement via JavaScript
        self.fields['sous_categorie'].queryset = SousCategorie.objects.none()
        self.fields['quartier'].queryset = Quartier.objects.none()

        # Si des données POST sont présentes (rechargement après erreur)
        if 'categorie' in self.data:
            try:
                cat_id = int(self.data.get('categorie'))
                self.fields['sous_categorie'].queryset = (
                    SousCategorie.objects.filter(categorie_id=cat_id)
                )
            except (ValueError, TypeError):
                pass

        if 'commune' in self.data:
            try:
                com_id = int(self.data.get('commune'))
                self.fields['quartier'].queryset = (
                    Quartier.objects.filter(commune_id=com_id)
                )
            except (ValueError, TypeError):
                pass

        # Ajout de la classe CSS commune
        for field_name, field in self.fields.items():
            if hasattr(field.widget, 'attrs'):
                if 'class' not in field.widget.attrs:
                    field.widget.attrs['class'] = 'form-control'

    def clean(self):
        donnees = super().clean()
        latitude, longitude = donnees.get('latitude'), donnees.get('longitude')
        self.gps_refuse = False

        # Les deux coordonnées vont ensemble
        if (latitude is None) != (longitude is None):
            self.gps_refuse = True
            raise forms.ValidationError(
                "Position GPS incomplète. Cliquez à nouveau sur la carte "
                "ou utilisez « Ma position »."
            )
        # Le service ne couvre que Conakry (le n°8 avait été placé en mer)
        if latitude is not None and not dans_conakry(latitude, longitude):
            self.gps_refuse = True
            raise forms.ValidationError(
                "La position indiquée est en dehors de Conakry. Placez le "
                "repère sur le lieu exact du problème, ou laissez la carte vide "
                "et indiquez une adresse."
            )
        return donnees

    def validate_constraints(self):
        # La position GPS a déjà été refusée par clean() avec un message
        # plus précis : on n'ajoute pas l'erreur de la contrainte en base.
        if not getattr(self, 'gps_refuse', False):
            super().validate_constraints()

    def clean_site_web(self):
        if self.cleaned_data.get('site_web'):
            raise forms.ValidationError("Envoi refusé.")
        return ''

    def clean_photo(self):
        # 5 Mo maximum (vérifié ici, côté serveur), vrai JPG/PNG uniquement,
        # image réduite à 1600 px et métadonnées (position GPS) supprimées
        return valider_et_optimiser_image(
            self.cleaned_data.get('photo'), taille_max_mo=5, dimension_max=1600
        )


# ==========================================
# FORMULAIRE FILTRAGE SIGNALEMENTS (admin)
# ==========================================

class FiltreSignalementForm(forms.Form):

    commune = forms.ModelChoiceField(
        queryset=Commune.objects.all(),
        required=False,
        empty_label="Toutes les communes",
        label="Commune",
        widget=forms.Select(attrs={'class': 'form-control form-control-sm'})
    )

    categorie = forms.ModelChoiceField(
        queryset=CategorieProbleme.objects.all(),
        required=False,
        empty_label="Toutes les catégories",
        label="Catégorie",
        widget=forms.Select(attrs={'class': 'form-control form-control-sm'})
    )

    STATUT_CHOICES = [('', 'Tous les statuts')] + StatutSignalement.STATUTS

    statut = forms.ChoiceField(
        choices=STATUT_CHOICES,
        required=False,
        label="Statut",
        widget=forms.Select(attrs={'class': 'form-control form-control-sm'})
    )

    PRIORITE_CHOICES = [('', 'Toutes les priorités')] + Signalement.PRIORITE_CHOICES

    priorite = forms.ChoiceField(
        choices=PRIORITE_CHOICES,
        required=False,
        label="Priorité",
        widget=forms.Select(attrs={'class': 'form-control form-control-sm'})
    )

    date_debut = forms.DateField(
        required=False,
        label="Du",
        widget=forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control form-control-sm'}
        )
    )

    date_fin = forms.DateField(
        required=False,
        label="Au",
        widget=forms.DateInput(
            attrs={'type': 'date', 'class': 'form-control form-control-sm'}
        )
    )

    def __init__(self, *args, public=False, **kwargs):
        super().__init__(*args, **kwargs)
        # Le public ne voit pas les signalements rejetés : on retire ce filtre
        if public:
            self.fields['statut'].choices = [
                choix for choix in self.STATUT_CHOICES if choix[0] != STATUT_REJETE
            ]

    def filtrer(self, signalements):
        """Applique les filtres saisis à une liste de signalements."""
        donnees = self.cleaned_data
        if donnees.get('commune'):
            signalements = signalements.filter(quartier__commune=donnees['commune'])
        if donnees.get('categorie'):
            signalements = signalements.filter(sous_categorie__categorie=donnees['categorie'])
        if donnees.get('statut'):
            signalements = signalements.filter(statut__code=donnees['statut'])
        if donnees.get('priorite'):
            signalements = signalements.filter(priorite=donnees['priorite'])
        if donnees.get('date_debut'):
            signalements = signalements.filter(date_creation__date__gte=donnees['date_debut'])
        if donnees.get('date_fin'):
            signalements = signalements.filter(date_creation__date__lte=donnees['date_fin'])
        return signalements
