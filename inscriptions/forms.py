"""
Formulaires Galilée 2026
"""
from django import forms
from .models import Participant, Paiement


class ParticipantForm(forms.ModelForm):
    class Meta:
        model = Participant
        fields = ['nom', 'prenom', 'contact', 'quartier', 'allergies']
        widgets = {
            'nom': forms.TextInput(attrs={'placeholder': 'Votre nom de famille', 'autocomplete': 'family-name'}),
            'prenom': forms.TextInput(attrs={'placeholder': 'Votre prénom', 'autocomplete': 'given-name'}),
            'contact': forms.TextInput(attrs={'placeholder': '07 00 00 00 00', 'maxlength': '13'}),
            'quartier': forms.Select(),
            'allergies': forms.Textarea(attrs={
                'placeholder': 'Ex : Allergie aux noix… Laissez vide si aucune allergie',
                'rows': 3,
            }),
        }
        labels = {
            'nom': 'Nom',
            'prenom': 'Prénom',
            'contact': 'Numéro de téléphone',
            'quartier': 'Quartier de résidence',
            'allergies': 'Allergies alimentaires',
        }

    def clean_contact(self):
        contact = self.cleaned_data.get('contact', '').strip()
        digits = contact.replace(' ', '').replace('-', '')
        if not digits.isdigit() or len(digits) < 8 or len(digits) > 12:
            raise forms.ValidationError("Veuillez entrer un numéro de téléphone valide.")
        return contact

    def clean_nom(self):
        nom = self.cleaned_data.get('nom', '').strip()
        if len(nom) < 2:
            raise forms.ValidationError("Le nom doit contenir au moins 2 caractères.")
        return nom.upper()

    def clean_prenom(self):
        prenom = self.cleaned_data.get('prenom', '').strip()
        if len(prenom) < 2:
            raise forms.ValidationError("Le prénom doit contenir au moins 2 caractères.")
        return prenom.capitalize()


class PaiementForm(forms.Form):
    """
    Étape 2 : le participant choisit Orange Money ou Wave,
    clique sur le lien de paiement fourni par l'admin,
    effectue le dépôt, puis saisit son numéro de transaction.
    """
    MODE_CHOICES = [
        ('orange_money', '🟠 Orange Money'),
        ('wave', '🌊 Wave'),
    ]

    mode = forms.ChoiceField(
        choices=MODE_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'payment-radio'}),
        label="Mode de paiement",
        error_messages={'required': 'Veuillez sélectionner un mode de paiement.'}
    )
    numero_transaction = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'placeholder': 'Ex : CI2026XXXXXXXXXX',
            'autocomplete': 'off',
        }),
        label="Numéro de transaction",
        error_messages={'required': 'Veuillez saisir votre numéro de transaction.'}
    )

    def clean_numero_transaction(self):
        num = self.cleaned_data.get('numero_transaction', '').strip()
        if len(num) < 4:
            raise forms.ValidationError("Le numéro de transaction semble invalide.")
        return num


class ConfigPaiementForm(forms.Form):
    """
    Formulaire admin pour configurer les liens de paiement depuis le dashboard.
    """
    lien_orange_money = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={
            'placeholder': 'https://payement.orange.ci/...',
        }),
        label="Lien de paiement Orange Money",
    )
    lien_wave = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={
            'placeholder': 'https://pay.wave.com/m/...',
        }),
        label="Lien de paiement Wave",
    )
    montant = forms.IntegerField(
        min_value=100,
        widget=forms.NumberInput(attrs={'placeholder': '5000'}),
        label="Montant de l'inscription (FCFA)",
    )


class AdminSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Rechercher un participant…',
            'autocomplete': 'off',
        })
    )
    statut = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Tous les statuts'),
            ('valide', 'Validés'),
            ('en_attente', 'En attente'),
            ('rejete', 'Rejetés'),
        ],
    )
    mode = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Tous les modes'),
            ('orange_money', 'Orange Money'),
            ('wave', 'Wave'),
        ],
    )
