# ==========================================
# ANNONCES DE TRAVAUX (lot 8)
# Un service annonce des travaux, une coupure d'eau ou d'électricité, une
# route fermée… sur une zone (cercle) et une période. Les habitants les
# voient sur la carte et la page « Travaux annoncés », et le formulaire
# « Signaler » les montre avant l'envoi : « des travaux sont annoncés
# ici ». Publiées directement par l'administrateur du service (Q18) ou
# par l'administrateur général ; jamais effacées, seulement annulées.
# ==========================================

from django.conf import settings
from django.core.validators import MaxLengthValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

TITRE_MIN, TITRE_MAX = 8, 120
DESCRIPTION_MIN, DESCRIPTION_MAX = 20, 1000
RAYON_MIN_M, RAYON_MAX_M = 50, 3000
DUREE_MAX_JOURS = 90


class AnnonceTravaux(models.Model):
    TRAVAUX = 'travaux'
    COUPURE_EAU = 'coupure_eau'
    COUPURE_ELECTRICITE = 'coupure_electricite'
    ROUTE_FERMEE = 'route_fermee'
    COLLECTE = 'collecte'
    AUTRE = 'autre'
    NATURES = [
        (TRAVAUX, "Travaux"),
        (COUPURE_EAU, "Coupure d'eau"),
        (COUPURE_ELECTRICITE, "Coupure d'électricité"),
        (ROUTE_FERMEE, "Route fermée ou déviation"),
        (COLLECTE, "Collecte ou nettoyage"),
        (AUTRE, "Autre"),
    ]

    categorie = models.ForeignKey(
        'signalements.CategorieProbleme', on_delete=models.PROTECT, related_name='annonces',
    )
    nature = models.CharField(max_length=20, choices=NATURES, default=TRAVAUX)
    titre = models.CharField(max_length=TITRE_MAX)
    description = models.TextField(validators=[MaxLengthValidator(DESCRIPTION_MAX)])
    # Zone : un cercle, comme les missions
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    rayon_m = models.PositiveIntegerField(
        validators=[MinValueValidator(RAYON_MIN_M), MaxValueValidator(RAYON_MAX_M)],
    )
    lieu = models.CharField(max_length=200, blank=True, help_text="Repère lisible : rue, carrefour, marché…")
    # Quartiers prévenus (alertes de quartier) et types de problèmes concernés
    quartiers = models.ManyToManyField('localisation.Quartier', blank=True, related_name='annonces')
    sous_categories = models.ManyToManyField('signalements.SousCategorie', blank=True, related_name='annonces')
    debut = models.DateTimeField()
    fin = models.DateTimeField()

    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='annonces_publiees',
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    annulee_le = models.DateTimeField(null=True, blank=True)
    annulee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    motif_annulation = models.TextField(blank=True, default='')

    class Meta:
        verbose_name = "Annonce de travaux"
        verbose_name_plural = "Annonces de travaux"
        ordering = ['debut', 'id']
        constraints = [
            models.CheckConstraint(condition=models.Q(fin__gt=models.F('debut')), name='annonce_fin_apres_debut'),
            models.CheckConstraint(
                condition=models.Q(rayon_m__gte=RAYON_MIN_M, rayon_m__lte=RAYON_MAX_M), name='annonce_rayon_borne',
            ),
        ]

    def __str__(self):
        return f"{self.get_nature_display()} : {self.titre}"

    @property
    def etat(self):
        maintenant = timezone.now()
        if self.annulee_le:
            return 'annulee'
        if self.fin < maintenant:
            return 'terminee'
        if self.debut > maintenant:
            return 'a_venir'
        return 'en_cours'
