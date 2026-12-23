# ==========================================
# POINTS DES CITOYENS
# Chaque gain ou perte de points est une ligne de cet historique, jamais
# modifiée ni effacée : c'est la base d'une future rémunération. Le total
# est recopié dans Utilisateur.points pour l'afficher sans tout recompter.
# ==========================================

from django.conf import settings
from django.db import models


class MouvementPoints(models.Model):

    # --- Motif : pourquoi la ligne a été écrite ---
    RESOLUTION = 'resolution'      # problème résolu : points selon la gravité
    CONFIRMATION = 'confirmation'  # l'un des 5 premiers à confirmer un problème résolu
    EXEMPLAIRE = 'exemplaire'      # signalement jugé exemplaire par le service
    SERIE = 'serie'                # 4 semaines de suite avec un problème résolu
    NIVEAU = 'niveau'              # bonus de passage de niveau
    RETRAIT = 'retrait'            # signalement retiré (faux, abusif) : ses gains sont annulés
    RESTAURATION = 'restauration'  # signalement remis en ligne : ses gains sont rétablis
    CORRECTION = 'correction'      # changement de règle (ex. : fin des pénalités)
    VERIFICATION = 'verification'  # réparation vérifiée, photo à l'appui (résolution confirmée)
    FAUX_RESOLU = 'faux_resolu'    # contestation confirmée : le problème n'était pas réglé
    DECISIF = 'decisif'            # le signalement a permis d'identifier le responsable du dégât
    MISSION = 'mission'            # lot 5 : signalement validé pour une mission (bonus de la mission)
    MOTIFS = [
        (RESOLUTION, 'Problème résolu'),
        (CONFIRMATION, 'Confirmation'),
        (EXEMPLAIRE, 'Signalement exemplaire'),
        (SERIE, 'Série de 4 semaines'),
        (NIVEAU, 'Nouveau niveau'),
        (RETRAIT, 'Signalement retiré'),
        (RESTAURATION, 'Signalement remis en ligne'),
        (CORRECTION, 'Correction'),
        (VERIFICATION, 'Réparation vérifiée'),
        (FAUX_RESOLU, 'Faux « résolu » démasqué'),
        (DECISIF, 'Signalement décisif'),
        (MISSION, 'Mission'),
    ]
    # --- Nature : quel gain la ligne concerne (un retrait annule une nature précise) ---
    NATURES = [
        (RESOLUTION, 'Résolution'),
        (CONFIRMATION, 'Confirmation'),
        (EXEMPLAIRE, 'Exemplaire'),
        (SERIE, 'Série'),
        (NIVEAU, 'Niveau'),
        (VERIFICATION, 'Vérification'),
        (FAUX_RESOLU, 'Faux « résolu »'),
        (DECISIF, 'Signalement décisif'),
        (MISSION, 'Mission'),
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
    nature = models.CharField(max_length=20, choices=NATURES, default=RESOLUTION)
    points = models.IntegerField()
    libelle = models.CharField(max_length=200)
    date = models.DateTimeField(auto_now_add=True)
    # Lot 4 (rémunération) : date à laquelle ces points deviennent
    # disponibles pour un paiement. Vide = « en attente » : les points
    # liés à un signalement attendent que les habitants aient confirmé la
    # réparation. Une fois remplie, elle ne change plus.
    disponible_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date', '-id']
        verbose_name = "mouvement de points"
        verbose_name_plural = "mouvements de points"
        indexes = [models.Index(fields=['utilisateur', '-date'])]

    def __str__(self):
        return f"{self.utilisateur} {self.points:+d} ({self.get_motif_display()})"


class BadgeObtenu(models.Model):
    """Badge gagné par un citoyen (jamais retiré). Le catalogue est dans services.BADGES."""

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='badges',
    )
    code = models.CharField(max_length=30)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'id']
        verbose_name = "badge obtenu"
        verbose_name_plural = "badges obtenus"
        constraints = [
            models.UniqueConstraint(fields=['utilisateur', 'code'], name='badge_unique_par_compte'),
        ]

    def __str__(self):
        return f"{self.utilisateur} : {self.code}"


class BaremePoints(models.Model):
    """
    Lot 8 : barème des points réglé par l'administrateur général.
    Chaque changement crée une nouvelle version datée, jamais modifiée :
    un gain vaut toujours le barème en vigueur à la date de ce gain, donc
    changer le barème ne touche pas les points déjà gagnés (choix
    d'Ibrahima du 23 décembre 2026). La première version reprend les
    valeurs d'origine (en vigueur depuis le début).
    """

    # Champs réglables : (nom, libellé, valeur d'origine)
    CHAMPS = [
        ('faible', "Problème résolu, gravité faible", 10),
        ('moyen', "Problème résolu, gravité moyenne", 25),
        ('eleve', "Problème résolu, gravité élevée", 50),
        ('urgence', "En plus si c'était une urgence", 25),
        ('exemplaire', "Signalement jugé exemplaire", 5),
        ('confirmation', "Chacun des 5 premiers qui ont confirmé", 1),
        ('verification', "Réparation vérifiée, photo à l'appui", 3),
        ('faux_resolu', "Faux « résolu » démasqué", 10),
        ('decisif', "Signalement décisif (responsable du dégât identifié)", 10),
        ('serie', "Série de 4 semaines avec un problème résolu", 20),
    ]
    MINIMUM, MAXIMUM = 0, 500

    faible = models.PositiveSmallIntegerField(default=10)
    moyen = models.PositiveSmallIntegerField(default=25)
    eleve = models.PositiveSmallIntegerField(default=50)
    urgence = models.PositiveSmallIntegerField(default=25)
    exemplaire = models.PositiveSmallIntegerField(default=5)
    confirmation = models.PositiveSmallIntegerField(default=1)
    verification = models.PositiveSmallIntegerField(default=3)
    faux_resolu = models.PositiveSmallIntegerField(default=10)
    decisif = models.PositiveSmallIntegerField(default=10)
    serie = models.PositiveSmallIntegerField(default=20)

    en_vigueur_le = models.DateTimeField(db_index=True)
    motif = models.CharField(max_length=300, blank=True)
    modifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )

    class Meta:
        verbose_name = "Version du barème des points"
        verbose_name_plural = "Versions du barème des points"
        ordering = ['-en_vigueur_le', '-id']

    def __str__(self):
        return f"Barème du {self.en_vigueur_le:%d/%m/%Y}"

    def valeurs(self):
        return {nom: getattr(self, nom) for nom, _, _ in self.CHAMPS}
