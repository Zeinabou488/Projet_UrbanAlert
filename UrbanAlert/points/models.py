# ==========================================
# POINTS DES CITOYENS
# Chaque gain ou perte de points est une ligne de cet historique, jamais
# modifiée ni effacée : c'est la base d'une future rémunération. Le total
# est recopié dans Utilisateur.points pour l'afficher sans tout recompter.
# ==========================================

from django.conf import settings
from django.db import models


class MouvementPoints(models.Model):

    RESOLUTION = 'resolution'      # problème résolu : points selon la gravité
    RETRAIT = 'retrait'            # signalement retiré (faux, abusif) : pénalité
    RESTAURATION = 'restauration'  # signalement remis en ligne : pénalité annulée
    MOTIFS = [
        (RESOLUTION, 'Problème résolu'),
        (RETRAIT, 'Signalement retiré'),
        (RESTAURATION, 'Signalement remis en ligne'),
    ]

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='mouvements_points',
    )
    # Le signalement à l'origine du mouvement (il reste dans la corbeille
    # s'il est retiré : la ligne garde son lien)
    signalement = models.ForeignKey(
        'signalements.Signalement',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mouvements_points',
    )
    motif = models.CharField(max_length=20, choices=MOTIFS)
    points = models.IntegerField()
    libelle = models.CharField(max_length=200)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-id']
        verbose_name = "mouvement de points"
        verbose_name_plural = "mouvements de points"
        indexes = [models.Index(fields=['utilisateur', '-date'])]

    def __str__(self):
        return f"{self.utilisateur} {self.points:+d} ({self.get_motif_display()})"
