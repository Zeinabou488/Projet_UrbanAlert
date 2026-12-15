# ==========================================
# FORMULAIRES : MODULE SIGNALEMENTS
# Validation côté serveur des données envoyées par l'application
# (l'affichage est entièrement géré par le front-end Angular).
# ==========================================

from django import forms
from django.db.models import Q

from localisation.models import Commune
from UrbanAlert.images import valider_et_optimiser_image
from .models import (
    CategorieProbleme,
    Signalement,
    SousCategorie,
    StatutSignalement,
    STATUT_REJETE,
    DESCRIPTION_LONGUEUR_MAX,
    dans_conakry,
)


PHOTOS_MAX = 4
TAILLE_MAX_PHOTO_MO = 5
DIMENSION_MAX_PHOTO = 1600


class EnvoiMultiple(forms.ClearableFileInput):
    allow_multiple_selected = True


class ChampPhotos(forms.FileField):
    """Plusieurs fichiers sous le même nom de champ (`photos`)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', EnvoiMultiple())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        fichiers = data if isinstance(data, (list, tuple)) else ([data] if data else [])
        if len(fichiers) > PHOTOS_MAX:
            raise forms.ValidationError(f"{PHOTOS_MAX} photos au maximum.")
        return [super(ChampPhotos, self).clean(f, initial) for f in fichiers]


# ==========================================
# SOUMISSION D'UN SIGNALEMENT
# Accessible aux citoyens (connectés ou anonymes)
# ==========================================

class SignalementForm(forms.ModelForm):

    # Jusqu'à 4 photos (optionnelles)
    photos = ChampPhotos(required=False)

    # Piège à robots (« honeypot ») : champ invisible pour un humain.
    # Un robot qui remplit tous les champs le remplit aussi → refusé.
    site_web = forms.CharField(required=False)

    class Meta:
        model = Signalement
        fields = [
            'titre',
            'description',
            'est_anonyme',
            'sous_categorie',
            'quartier',
            'latitude',
            'longitude',
            'adresse_manuelle',
        ]

    def clean_titre(self):
        titre = self.cleaned_data['titre'].strip()
        if len(titre) < 5:
            raise forms.ValidationError("Donnez un titre d'au moins 5 caractères.")
        return titre

    def clean_description(self):
        description = self.cleaned_data['description'].strip()
        if len(description) < 15:
            raise forms.ValidationError(
                "Décrivez le problème en quelques mots de plus (15 caractères minimum)."
            )
        if len(description) > DESCRIPTION_LONGUEUR_MAX:
            raise forms.ValidationError(
                f"Description trop longue : {DESCRIPTION_LONGUEUR_MAX} caractères au maximum "
                f"(actuellement {len(description)})."
            )
        return description

    def clean(self):
        donnees = super().clean()
        latitude, longitude = donnees.get('latitude'), donnees.get('longitude')
        self.gps_refuse = False

        # Les deux coordonnées vont ensemble
        if (latitude is None) != (longitude is None):
            self.gps_refuse = True
            raise forms.ValidationError(
                "Position GPS incomplète. Placez à nouveau le repère sur la carte."
            )
        # Le service ne couvre que Conakry
        if latitude is not None and not dans_conakry(latitude, longitude):
            self.gps_refuse = True
            raise forms.ValidationError(
                "La position indiquée est en dehors de Conakry. Placez le repère "
                "sur le lieu exact du problème, ou laissez la carte vide et "
                "indiquez une adresse."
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

    def clean_photos(self):
        # 5 Mo maximum par photo, vrai JPG/PNG/WebP uniquement, image
        # réduite à 1600 px et métadonnées (position GPS) supprimées
        return [
            valider_et_optimiser_image(photo, TAILLE_MAX_PHOTO_MO, DIMENSION_MAX_PHOTO)
            for photo in self.cleaned_data.get('photos') or []
        ]


# ==========================================
# FILTRES DES LISTES DE SIGNALEMENTS
# ==========================================

class FiltreSignalementForm(forms.Form):

    TRIS = [
        ('pertinence', 'Pertinence'),
        ('recents', 'Plus récents'),
        ('anciens', 'Plus anciens'),
        ('votes', 'Plus confirmés'),
        ('echeance', 'Échéance la plus proche'),
    ]

    commune = forms.ModelChoiceField(queryset=Commune.objects.all(), required=False)
    categorie = forms.ModelChoiceField(queryset=CategorieProbleme.objects.all(), required=False)
    statut = forms.ChoiceField(
        choices=[('', 'Tous')] + StatutSignalement.STATUTS, required=False
    )
    priorite = forms.ChoiceField(
        choices=[('', 'Toutes')] + Signalement.PRIORITE_CHOICES, required=False
    )
    urgence = forms.BooleanField(required=False)
    # Délai cible dépassé (espace de gestion)
    retard = forms.BooleanField(required=False)
    sous_categorie = forms.ModelChoiceField(queryset=SousCategorie.objects.all(), required=False)
    date_debut = forms.DateField(required=False)
    date_fin = forms.DateField(required=False)
    recherche = forms.CharField(required=False, max_length=100)
    tri = forms.ChoiceField(choices=TRIS, required=False)

    def __init__(self, *args, public=False, **kwargs):
        super().__init__(*args, **kwargs)
        # Le public ne voit pas les signalements rejetés : on retire ce filtre
        if public:
            self.fields['statut'].choices = [
                choix for choix in self.fields['statut'].choices if choix[0] != STATUT_REJETE
            ]

    def clean(self):
        donnees = super().clean()
        debut, fin = donnees.get('date_debut'), donnees.get('date_fin')
        if debut and fin and debut > fin:
            raise forms.ValidationError("La date de début doit précéder la date de fin.")
        return donnees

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
        if donnees.get('urgence'):
            signalements = signalements.urgences_ouvertes()
        if donnees.get('retard'):
            signalements = signalements.en_retard()
        if donnees.get('sous_categorie'):
            signalements = signalements.filter(sous_categorie=donnees['sous_categorie'])
        if donnees.get('date_debut'):
            signalements = signalements.filter(date_creation__date__gte=donnees['date_debut'])
        if donnees.get('date_fin'):
            signalements = signalements.filter(date_creation__date__lte=donnees['date_fin'])
        if donnees.get('recherche'):
            mot = donnees['recherche'].strip()
            signalements = signalements.filter(
                Q(titre__icontains=mot)
                | Q(description__icontains=mot)
                | Q(quartier__nom__icontains=mot)
                | Q(adresse_manuelle__icontains=mot)
            )
        return signalements

    def ordonner(self, signalements, par_defaut=('-est_urgence', '-nb_votes', '-date_creation')):
        """Tri demandé ; nécessite l'annotation nb_votes."""
        ordres = {
            'recents': ('-date_creation',),
            'anciens': ('date_creation',),
            'votes': ('-nb_votes', '-date_creation'),
            'echeance': ('date_echeance', '-date_creation'),
        }
        return signalements.order_by(*ordres.get(self.cleaned_data.get('tri'), par_defaut))
