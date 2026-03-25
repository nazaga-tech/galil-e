"""
Modèles Galilée 2026
"""
from django.db import models
from django.utils import timezone


class ConfigPaiement(models.Model):
    """
    Configuration des liens de paiement gérée par l'admin depuis le dashboard.
    Un seul enregistrement actif à la fois (singleton).
    """
    lien_orange_money = models.URLField(
        max_length=500, blank=True, null=True,
        verbose_name="Lien de paiement Orange Money",
        help_text="Collez ici votre lien de paiement Orange Money"
    )
    lien_wave = models.URLField(
        max_length=500, blank=True, null=True,
        verbose_name="Lien de paiement Wave",
        help_text="Collez ici votre lien de paiement Wave"
    )
    montant = models.PositiveIntegerField(
        default=5000,
        verbose_name="Montant de l'inscription (FCFA)"
    )
    actif = models.BooleanField(default=True, verbose_name="Configuration active")
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuration paiement"
        verbose_name_plural = "Configuration paiement"

    def __str__(self):
        return f"Config paiement — {self.montant} FCFA"

    @classmethod
    def get_config(cls):
        """Retourne la configuration active, ou une config par défaut."""
        config = cls.objects.filter(actif=True).first()
        if not config:
            config = cls.objects.first()
        return config


class Participant(models.Model):
    """
    Modèle représentant un participant inscrit à Galilée 2026.
    """
    nom = models.CharField(max_length=100, verbose_name="Nom")
    prenom = models.CharField(max_length=100, verbose_name="Prénom")
    contact = models.CharField(max_length=20, verbose_name="Numéro de téléphone")
    allergies = models.TextField(
        blank=True, null=True,
        verbose_name="Allergies alimentaires",
        help_text="Laissez vide si aucune allergie"
    )

    QUARTIERS = [
        ('Attécoubé Centre', 'Attécoubé Centre'),
        ('Williamsville', 'Williamsville'),
        ('New Koumassi', 'New Koumassi'),
        ('Santé', 'Santé'),
        ('Adjamé', 'Adjamé'),
        ('Plateau', 'Plateau'),
        ('Cocody', 'Cocody'),
        ('Yopougon', 'Yopougon'),
        ('Abobo', 'Abobo'),
        ('Marcory', 'Marcory'),
        ('Koumassi', 'Koumassi'),
        ('Port-Bouët', 'Port-Bouët'),
        ('Treichville', 'Treichville'),
        ('Bingerville', 'Bingerville'),
        ("Autre commune d'Abidjan", "Autre commune d'Abidjan"),
        ("Hors d'Abidjan", "Hors d'Abidjan"),
    ]
    quartier = models.CharField(
        max_length=60, choices=QUARTIERS, verbose_name="Quartier de résidence"
    )

    date_inscription = models.DateTimeField(
        default=timezone.now, verbose_name="Date d'inscription"
    )
    numero_recu = models.CharField(
        max_length=20, unique=True, blank=True,
        verbose_name="Numéro de reçu"
    )

    class Meta:
        verbose_name = "Participant"
        verbose_name_plural = "Participants"
        ordering = ['-date_inscription']

    def __str__(self):
        return f"{self.prenom} {self.nom}"

    def save(self, *args, **kwargs):
        if not self.numero_recu:
            import random
            while True:
                num = f"GAL-2026-{random.randint(1000, 9999)}"
                if not Participant.objects.filter(numero_recu=num).exists():
                    self.numero_recu = num
                    break
        super().save(*args, **kwargs)

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}"

    @property
    def paiement(self):
        return self.paiement_set.first()

    @property
    def statut_paiement(self):
        p = self.paiement
        return p.statut if p else 'en_attente'


class Paiement(models.Model):
    """
    Paiement d'un participant via lien Orange Money ou Wave.
    Le participant effectue le dépôt puis saisit son numéro de transaction.
    L'admin valide depuis le dashboard.
    """
    MODES = [
        ('orange_money', 'Orange Money'),
        ('wave', 'Wave'),
    ]

    STATUTS = [
        ('en_attente', 'En attente de validation'),
        ('valide', 'Validé'),
        ('rejete', 'Rejeté'),
    ]

    participant = models.ForeignKey(
        Participant, on_delete=models.CASCADE,
        related_name='paiement_set', verbose_name="Participant"
    )
    mode = models.CharField(
        max_length=20, choices=MODES, verbose_name="Mode de paiement"
    )
    montant = models.DecimalField(
        max_digits=10, decimal_places=0,
        default=5000, verbose_name="Montant (FCFA)"
    )
    # Numéro de transaction saisi par le participant après son dépôt
    numero_transaction = models.CharField(
        max_length=100,
        verbose_name="Numéro de transaction",
        help_text="Numéro reçu par SMS après le paiement"
    )
    statut = models.CharField(
        max_length=20, choices=STATUTS,
        default='en_attente', verbose_name="Statut"
    )
    date_paiement = models.DateTimeField(
        default=timezone.now, verbose_name="Date du paiement"
    )
    date_validation = models.DateTimeField(
        blank=True, null=True, verbose_name="Date de validation"
    )
    note_admin = models.TextField(
        blank=True, null=True,
        verbose_name="Note de l'admin",
        help_text="Commentaire interne (non visible par le participant)"
    )

    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ['-date_paiement']

    def __str__(self):
        return f"Paiement {self.participant} — {self.get_statut_display()}"

    def get_mode_display_icon(self):
        return '🟠' if self.mode == 'orange_money' else '🌊'
