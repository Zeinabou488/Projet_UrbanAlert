# ==========================================
# MODULE : LOCALISATION
# Régions administratives, communes et quartiers de Guinée
# ==========================================

from django.db import models


# ==========================
# TABLE REGION
# Les 8 régions administratives (Conakry et les 7 régions de l'intérieur)
# ==========================

class Region(models.Model):

    # Nom de la région (ex: Conakry, Kankan...)
    nom = models.CharField(max_length=60, unique=True)

    # Position du chef-lieu : c'est là que la carte de l'accueil clignote
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)

    # Ordre d'affichage (Conakry d'abord, puis d'ouest en est)
    ordre = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "Région"
        verbose_name_plural = "Régions"
        ordering = ['ordre', 'nom']

    def __str__(self):
        return self.nom


# ==========================
# TABLE COMMUNE
# Les 5 communes de Conakry et les 33 communes urbaines
# (chefs-lieux de préfecture) des autres régions
# ==========================

class Commune(models.Model):

    # Région d'appartenance (relation N,1)
    region = models.ForeignKey(
        Region,
        on_delete=models.PROTECT,
        related_name='communes'
    )

    # Nom de la commune (ex: Kaloum, Siguiri...)
    nom = models.CharField(
        max_length=100,
        unique=True
    )

    # Description optionnelle de la commune
    description = models.TextField(
        blank=True,
        null=True
    )

    # Centre de la commune : cadrage de la carte, commune la plus proche
    # d'un repère, contrôle « repère trop loin de la commune choisie »
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)

    class Meta:
        verbose_name = "Commune"
        verbose_name_plural = "Communes"
        ordering = ['region__ordre', 'nom']

    def __str__(self):
        return self.nom


# ==========================
# TABLE QUARTIER
# Chaque quartier appartient à une commune
# ==========================

class Quartier(models.Model):

    # Commune d'appartenance (relation N,1)
    commune = models.ForeignKey(
        Commune,
        on_delete=models.CASCADE,
        related_name='quartiers'
    )

    # Nom du quartier
    nom = models.CharField(
        max_length=100
    )

    class Meta:
        verbose_name = "Quartier"
        verbose_name_plural = "Quartiers"
        ordering = ['commune__region__ordre', 'commune__nom', 'nom']
        # Un quartier doit être unique dans sa commune
        unique_together = ('commune', 'nom')

    def __str__(self):
        return f"{self.nom} ({self.commune.nom})"
