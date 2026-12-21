# ==========================================
# RÉMUNÉRATION DES CITOYENS (lot 4, SIMULÉE EN LOCAL)
# Les points disponibles (réparation confirmée) se changent en francs
# guinéens : crédit téléphonique, Orange Money, MTN MoMo ou don à la
# cagnotte d'un quartier. Aucun argent réel n'est versé : chaque paiement
# validé reçoit une référence « SIM-… ». Règles : services.py.
# ==========================================

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Reglages(models.Model):
    """Réglages de la rémunération : une seule ligne, modifiée par l'administrateur général."""

    valeur_point = models.PositiveIntegerField(
        default=10, validators=[MinValueValidator(1), MaxValueValidator(1000)],
        help_text="Francs guinéens (GNF) pour 1 point",
    )
    seuil_points = models.PositiveIntegerField(
        default=500, validators=[MinValueValidator(50), MaxValueValidator(100_000)],
        help_text="Points disponibles minimum pour une demande (et minimum demandé)",
    )
    budget_mensuel = models.PositiveIntegerField(
        default=1_000_000, validators=[MaxValueValidator(1_000_000_000)],
        help_text="Enveloppe du mois en GNF ; épuisée, les demandes attendent le mois suivant",
    )
    fiabilite_minimum = models.PositiveSmallIntegerField(
        default=80, validators=[MaxValueValidator(100)],
        help_text="Fiabilité exigée (%) pour demander et recevoir un paiement",
    )
    modifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "réglages de la rémunération"
        verbose_name_plural = "réglages de la rémunération"

    def __str__(self):
        return f"1 point = {self.valeur_point} GNF, seuil {self.seuil_points} points"

    @classmethod
    def charger(cls):
        reglages, _ = cls.objects.get_or_create(pk=1)
        return reglages


class DemandePaiement(models.Model):
    """Points disponibles qu'un citoyen demande à recevoir (paiement simulé)."""

    CREDIT = 'credit'
    ORANGE_MONEY = 'orange_money'
    MTN_MOMO = 'mtn_momo'
    CAGNOTTE = 'cagnotte'
    MOYENS = [
        (CREDIT, 'Crédit téléphonique'),
        (ORANGE_MONEY, 'Orange Money'),
        (MTN_MOMO, 'MTN MoMo'),
        (CAGNOTTE, 'Don à la cagnotte du quartier'),
    ]

    EN_ATTENTE = 'en_attente'
    PAYEE = 'payee'
    REFUSEE = 'refusee'
    ANNULEE = 'annulee'   # retirée par le citoyen avant la décision
    ETATS = [
        (EN_ATTENTE, 'En attente de validation'),
        (PAYEE, 'Payée (simulé)'),
        (REFUSEE, 'Refusée'),
        (ANNULEE, 'Annulée'),
    ]

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='demandes_paiement',
    )
    points = models.PositiveIntegerField()
    # Valeur du point et montant fixés au moment de la demande
    valeur_point = models.PositiveIntegerField()
    montant = models.PositiveIntegerField(help_text="GNF")
    moyen = models.CharField(max_length=15, choices=MOYENS)
    # Numéro vérifié du compte (crédit, Orange Money, MTN MoMo)
    telephone = models.CharField(max_length=9, blank=True, default='')
    # Quartier qui reçoit le don (cagnotte)
    quartier = models.ForeignKey(
        'localisation.Quartier', on_delete=models.PROTECT, null=True, blank=True, related_name='dons',
    )
    etat = models.CharField(max_length=10, choices=ETATS, default=EN_ATTENTE)
    date_demande = models.DateTimeField(auto_now_add=True)
    traitee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
    )
    date_traitement = models.DateTimeField(null=True, blank=True)
    motif_refus = models.TextField(blank=True, default='')
    # Référence de l'opération simulée (ex. : SIM-OM-202612-00042)
    reference = models.CharField(max_length=30, blank=True, default='')

    class Meta:
        ordering = ['-date_demande', '-id']
        verbose_name = "demande de paiement"
        verbose_name_plural = "demandes de paiement"
        indexes = [models.Index(fields=['etat', 'date_traitement'])]
        constraints = [
            # Une seule demande en attente à la fois par citoyen
            models.UniqueConstraint(
                fields=['utilisateur'], condition=models.Q(etat='en_attente'),
                name='une_demande_en_attente_par_citoyen',
            ),
            models.CheckConstraint(
                condition=models.Q(montant=models.F('points') * models.F('valeur_point')),
                name='montant_egal_points_fois_valeur',
            ),
        ]

    def __str__(self):
        return f"{self.utilisateur} : {self.points} points ({self.get_etat_display()})"
