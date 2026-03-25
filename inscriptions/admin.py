from django.contrib import admin
from django.utils.html import format_html
from .models import Participant, Paiement, ConfigPaiement


@admin.register(ConfigPaiement)
class ConfigPaiementAdmin(admin.ModelAdmin):
    list_display = ['montant', 'lien_orange_court', 'lien_wave_court', 'actif', 'date_modification']
    list_editable = ['actif']

    def lien_orange_court(self, obj):
        if obj.lien_orange_money:
            return format_html('<a href="{}" target="_blank" style="color:var(--gold)">{}</a>',
                obj.lien_orange_money, obj.lien_orange_money[:40] + '…')
        return '—'
    lien_orange_court.short_description = 'Lien Orange Money'

    def lien_wave_court(self, obj):
        if obj.lien_wave:
            return format_html('<a href="{}" target="_blank" style="color:#3b82f6">{}</a>',
                obj.lien_wave, obj.lien_wave[:40] + '…')
        return '—'
    lien_wave_court.short_description = 'Lien Wave'


class PaiementInline(admin.StackedInline):
    model = Paiement
    extra = 0
    readonly_fields = ['date_paiement', 'date_validation']
    fields = ['mode', 'numero_transaction', 'montant', 'statut', 'date_paiement', 'date_validation', 'note_admin']


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ['numero_recu', 'nom_complet_display', 'contact', 'quartier', 'allergies_badge', 'statut_badge', 'date_inscription']
    list_filter = ['quartier', 'date_inscription', 'paiement_set__statut', 'paiement_set__mode']
    search_fields = ['nom', 'prenom', 'contact', 'numero_recu', 'paiement_set__numero_transaction']
    readonly_fields = ['numero_recu', 'date_inscription']
    inlines = [PaiementInline]
    ordering = ['-date_inscription']

    def nom_complet_display(self, obj):
        return format_html('<strong>{}</strong>', obj.nom_complet)
    nom_complet_display.short_description = 'Nom complet'

    def allergies_badge(self, obj):
        if obj.allergies:
            return format_html('<span style="color:#dc2626;font-weight:600">⚠ {}</span>', obj.allergies[:30])
        return format_html('<span style="color:#9ca3af">—</span>')
    allergies_badge.short_description = 'Allergies'

    def statut_badge(self, obj):
        paiement = obj.paiement_set.first()
        if not paiement:
            return format_html('<span style="color:#9ca3af">Aucun paiement</span>')
        colors = {'valide': '#16a34a', 'en_attente': '#d97706', 'rejete': '#dc2626'}
        color = colors.get(paiement.statut, '#9ca3af')
        return format_html('<span style="color:{};font-weight:600">{}</span>', color, paiement.get_statut_display())
    statut_badge.short_description = 'Statut paiement'


@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    list_display = ['participant', 'mode_display', 'numero_transaction', 'montant_display', 'statut_badge', 'date_paiement']
    list_filter = ['statut', 'mode', 'date_paiement']
    search_fields = ['participant__nom', 'participant__prenom', 'numero_transaction']
    readonly_fields = ['date_paiement', 'date_validation']
    actions = ['valider_paiements', 'rejeter_paiements']

    def mode_display(self, obj):
        return format_html('{} {}', obj.get_mode_display_icon(), obj.get_mode_display())
    mode_display.short_description = 'Mode'

    def montant_display(self, obj):
        return format_html('<strong style="color:#c9a84c">{:,} FCFA</strong>', int(obj.montant))
    montant_display.short_description = 'Montant'

    def statut_badge(self, obj):
        colors = {'valide':('#dcfce7','#16a34a'), 'en_attente':('#fef9c3','#ca8a04'), 'rejete':('#fee2e2','#dc2626')}
        bg, fg = colors.get(obj.statut, ('#f3f4f6','#6b7280'))
        return format_html('<span style="background:{};color:{};padding:3px 10px;border-radius:12px;font-weight:600;font-size:12px">{}</span>',
            bg, fg, obj.get_statut_display())
    statut_badge.short_description = 'Statut'

    def valider_paiements(self, request, queryset):
        from django.utils import timezone
        updated = queryset.filter(statut='en_attente').update(statut='valide', date_validation=timezone.now())
        self.message_user(request, f'{updated} paiement(s) validé(s).')
    valider_paiements.short_description = '✓ Valider les paiements sélectionnés'

    def rejeter_paiements(self, request, queryset):
        updated = queryset.filter(statut='en_attente').update(statut='rejete')
        self.message_user(request, f'{updated} paiement(s) rejeté(s).')
    rejeter_paiements.short_description = '✗ Rejeter les paiements sélectionnés'
