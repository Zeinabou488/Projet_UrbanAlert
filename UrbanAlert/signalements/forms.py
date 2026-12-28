# ==========================================
# FORMULAIRES : MODULE SIGNALEMENTS
# Validation côté serveur des données envoyées par l'application
# (l'affichage est entièrement géré par le front-end Angular).
# ==========================================

import math
from datetime import timedelta

from django import forms
from django.db.models import Case, IntegerField, Q, Value, When
from django.utils import timezone

from localisation.models import Commune, Quartier, Region
from localisation.zones import COMMUNE_RAYON_KM, commune_la_plus_proche, dans_guinee, distance_km
from UrbanAlert.images import valider_et_optimiser_image
from UrbanAlert.videos import valider_video
from .models import (
    CauseDegat,
    CategorieProbleme,
    Signalement,
    SousCategorie,
    StatutSignalement,
    STATUT_REJETE,
    DESCRIPTION_LONGUEUR_MAX,
)


PHOTOS_MAX = 4
TAILLE_MAX_PHOTO_MO = 5
DIMENSION_MAX_PHOTO = 1600

# Lot 4 bis : « Je sais ce qui a causé ce dégât »
PLAQUE_MAX = 20
RECIT_MAX = 500
FAITS_JOURS_MAX = 90       # au-delà, le dégât se signale sans la cause
FAITS_AVANCE_MAX = timedelta(minutes=10)  # horloge du téléphone un peu en avance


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

    # Lot 4 bis : vidéo (60 s, 45 Mo) et cause du dégât (véhicule)
    video = forms.FileField(required=False)
    cause_connue = forms.BooleanField(required=False)
    cause_vehicule = forms.ChoiceField(choices=[('', '')] + CauseDegat.VEHICULES, required=False)
    cause_plaque = forms.CharField(required=False, max_length=40)
    cause_date = forms.DateTimeField(required=False)
    cause_recit = forms.CharField(required=False, max_length=RECIT_MAX + 50)
    # Lot 5 : code de la mission pour laquelle ce signalement est envoyé
    mission = forms.CharField(required=False, max_length=20)

    def __init__(self, *args, utilisateur=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.utilisateur = utilisateur
        # Lot 8 : un type de problème retiré par l'administration n'est plus proposé
        self.fields['sous_categorie'].queryset = SousCategorie.objects.filter(active=True)
        self.fields['sous_categorie'].error_messages['invalid_choice'] = (
            "Ce type de problème n'est plus proposé : choisissez-en un autre."
        )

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
        # Lot 11 : le service couvre les 8 régions de Guinée
        if latitude is not None and not dans_guinee(latitude, longitude):
            self.gps_refuse = True
            raise forms.ValidationError(
                "La position indiquée est en dehors de la Guinée. Placez le repère "
                "sur le lieu exact du problème, ou laissez la carte vide et "
                "indiquez une adresse."
            )
        self.verifier_commune(donnees)
        self.verifier_cause(donnees)
        self.verifier_mission(donnees)
        return donnees

    def verifier_commune(self, donnees):
        """
        Lot 11 : le repère et la commune choisie vont ensemble. Avec tout le
        pays, une commune mal choisie enverrait l'équipe à 500 km.
        """
        latitude, longitude, quartier = (
            donnees.get('latitude'), donnees.get('longitude'), donnees.get('quartier')
        )
        if latitude is None or quartier is None:
            return
        commune = quartier.commune
        ecart = distance_km(latitude, longitude, commune.latitude, commune.longitude)
        if ecart <= COMMUNE_RAYON_KM:
            return
        self.gps_refuse = True
        proche = commune_la_plus_proche(latitude, longitude)
        raise forms.ValidationError(
            f"Le repère est à {round(ecart)} km de {commune.nom}. Choisissez la commune "
            f"du repère (la plus proche est {proche.nom}), ou replacez-le sur la carte."
        )

    def verifier_mission(self, donnees):
        """
        Lot 5 : un signalement de mission vient d'un participant, pour une
        mission ouverte, d'un type accepté, avec un repère dans la zone.
        """
        from missions.services import trouver_par_code, verifier_rattachement

        code = (donnees.get('mission') or '').strip()
        donnees['mission'] = None
        if not code:
            return
        mission = trouver_par_code(code)
        probleme = verifier_rattachement(
            mission, self.utilisateur, donnees.get('sous_categorie'),
            donnees.get('latitude'), donnees.get('longitude'),
        )
        if probleme:
            self.add_error('mission', probleme)
        else:
            donnees['mission'] = mission

    def verifier_cause(self, donnees):
        """
        « Je sais ce qui a causé ce dégât » (obligatoire pour une conduite
        dangereuse) : type de véhicule exigé, date des faits plausible. Une
        conduite dangereuse demande aussi une vidéo ou une photo.
        """
        sous_categorie = donnees.get('sous_categorie')
        sans_reparation = bool(sous_categorie and sous_categorie.sans_reparation)
        donnees['cause_connue'] = connue = donnees.get('cause_connue') or sans_reparation
        if not connue:
            return
        if not donnees.get('cause_vehicule'):
            self.add_error('cause_vehicule', "Indiquez le type de véhicule.")
        date = donnees.get('cause_date')
        if date:
            maintenant = timezone.now()
            if date > maintenant + FAITS_AVANCE_MAX:
                self.add_error('cause_date', "La date des faits ne peut pas être dans le futur.")
            elif date < maintenant - timedelta(days=FAITS_JOURS_MAX):
                self.add_error(
                    'cause_date',
                    f"Les faits datent de plus de {FAITS_JOURS_MAX} jours : signalez le dégât "
                    "sans indiquer sa cause.",
                )
        if sans_reparation and not donnees.get('video') and not donnees.get('photos'):
            self.add_error(
                'video', "Ajoutez une vidéo ou une photo du véhicule : sans elle, le service ne peut rien vérifier.",
            )

    def clean_cause_plaque(self):
        # Majuscules, espaces simples ; lettres, chiffres, espaces et tirets seulement
        plaque = ' '.join((self.cleaned_data.get('cause_plaque') or '').upper().split())
        if len(plaque) > PLAQUE_MAX or any(not (c.isalnum() or c in ' -') for c in plaque):
            raise forms.ValidationError("Plaque invalide : lettres, chiffres et tirets seulement.")
        return plaque

    def clean_cause_recit(self):
        recit = (self.cleaned_data.get('cause_recit') or '').strip()
        if len(recit) > RECIT_MAX:
            raise forms.ValidationError(f"{RECIT_MAX} caractères au plus.")
        return recit

    def clean_video(self):
        video = self.cleaned_data.get('video')
        if not video:
            return None
        fichier, type_mime, taille, duree = valider_video(video)
        return {'fichier': fichier, 'type_mime': type_mime, 'taille': taille, 'duree': duree}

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

# Lot 7 : « près de moi » (Q10) et « en attente ou en cours »
RAYONS_PRES = [(100, '100 m'), (500, '500 m'), (1000, '1 km')]
STATUTS_OUVERTS = 'ouverts'


class FiltreSignalementForm(forms.Form):

    TRIS = [
        ('pertinence', 'Pertinence'),
        ('recents', 'Plus récents'),
        ('anciens', 'Plus anciens'),
        ('votes', 'Plus confirmés'),
        ('echeance', 'Échéance la plus proche'),
    ]

    # Lot 11 : une des 8 régions
    region = forms.ModelChoiceField(queryset=Region.objects.all(), required=False)
    commune = forms.ModelChoiceField(queryset=Commune.objects.all(), required=False)
    # Lot 7 : un quartier précis et « près de moi » (Q10)
    quartier = forms.ModelChoiceField(queryset=Quartier.objects.all(), required=False)
    lat = forms.FloatField(required=False, min_value=-90, max_value=90)
    lng = forms.FloatField(required=False, min_value=-180, max_value=180)
    rayon = forms.TypedChoiceField(choices=RAYONS_PRES, coerce=int, required=False, empty_value=None)
    categorie = forms.ModelChoiceField(queryset=CategorieProbleme.objects.all(), required=False)
    # Lot 7 : « ouverts » = en attente ou en cours
    statut = forms.ChoiceField(
        choices=[('', 'Tous'), (STATUTS_OUVERTS, 'En attente ou en cours')] + StatutSignalement.STATUTS, required=False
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
        # « Près de moi » : la position et le rayon vont ensemble
        pres = [donnees.get('lat'), donnees.get('lng'), donnees.get('rayon')]
        if any(v is not None for v in pres) and not all(v is not None for v in pres):
            raise forms.ValidationError("Pour « près de moi », il faut la position et le rayon.")
        return donnees

    def distances(self, signalements):
        """
        Lot 7 : {id: distance en mètres} des signalements dans le rayon de
        « près de moi » (préfiltre sur un carré, puis distance exacte).
        """
        from .services import distance_m
        d = self.cleaned_data
        lat, lng, rayon = d['lat'], d['lng'], d['rayon']
        delta_lat = rayon / 111_000
        delta_lng = rayon / (111_000 * max(math.cos(math.radians(lat)), 0.1))
        candidats = signalements.filter(
            latitude__gte=lat - delta_lat, latitude__lte=lat + delta_lat,
            longitude__gte=lng - delta_lng, longitude__lte=lng + delta_lng,
        ).values_list('pk', 'latitude', 'longitude')
        resultat = {}
        for pk, la, lo in candidats:
            ecart = distance_m(lat, lng, float(la), float(lo))
            if ecart <= rayon:
                resultat[pk] = round(ecart)
        return resultat

    def filtrer(self, signalements):
        """Applique les filtres saisis à une liste de signalements."""
        donnees = self.cleaned_data
        if donnees.get('region'):
            signalements = signalements.filter(quartier__commune__region=donnees['region'])
        if donnees.get('commune'):
            signalements = signalements.filter(quartier__commune=donnees['commune'])
        if donnees.get('quartier'):
            signalements = signalements.filter(quartier=donnees['quartier'])
        if donnees.get('rayon'):
            self.ecarts = self.distances(signalements)
            signalements = signalements.filter(pk__in=self.ecarts)
        if donnees.get('categorie'):
            signalements = signalements.filter(sous_categorie__categorie=donnees['categorie'])
        if donnees.get('statut') == STATUTS_OUVERTS:
            signalements = signalements.ouverts()
        elif donnees.get('statut'):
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
        # Lot 7 : « près de moi » sans tri choisi : du plus proche au plus loin
        ecarts = getattr(self, 'ecarts', None)
        if ecarts and not self.cleaned_data.get('tri'):
            rangs = sorted(ecarts, key=ecarts.get)
            return signalements.order_by(
                Case(*[When(pk=pk, then=Value(i)) for i, pk in enumerate(rangs)], output_field=IntegerField()),
                '-date_creation',
            )
        ordres = {
            'recents': ('-date_creation',),
            'anciens': ('date_creation',),
            'votes': ('-nb_votes', '-date_creation'),
            'echeance': ('date_echeance', '-date_creation'),
        }
        return signalements.order_by(*ordres.get(self.cleaned_data.get('tri'), par_defaut))
