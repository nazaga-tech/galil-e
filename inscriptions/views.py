"""
Vues Django — Galilée 2026
"""
import json
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.conf import settings
from django.contrib.auth.decorators import user_passes_test

from .models import Participant, Paiement, ConfigPaiement
from .forms import ParticipantForm, PaiementForm, AdminSearchForm, ConfigPaiementForm
from .pdf_service import generer_recu_pdf, generer_liste_pdf, generer_liste_excel

logger = logging.getLogger(__name__)


def is_staff(user):
    return user.is_authenticated and user.is_staff

staff_required = user_passes_test(is_staff, login_url='/admin-login/')


# ═══════════════════════════════════════════════════════════════
# PAGES PUBLIQUES
# ═══════════════════════════════════════════════════════════════

def accueil(request):
    total_inscrits = Participant.objects.count()
    total_payes = Participant.objects.filter(paiement_set__statut='valide').distinct().count()
    return render(request, 'inscriptions/accueil.html', {
        'total_inscrits': total_inscrits,
        'total_payes': total_payes,
    })


# ═══════════════════════════════════════════════════════════════
# INSCRIPTION EN 3 ÉTAPES
# ═══════════════════════════════════════════════════════════════

def inscription_etape1(request):
    """Étape 1 : informations personnelles."""
    if request.method == 'POST':
        form = ParticipantForm(request.POST)
        if form.is_valid():
            request.session['inscription_data'] = {
                'nom': form.cleaned_data['nom'],
                'prenom': form.cleaned_data['prenom'],
                'contact': form.cleaned_data['contact'],
                'quartier': form.cleaned_data['quartier'],
                'allergies': form.cleaned_data.get('allergies', ''),
            }
            return redirect('inscription_etape2')
    else:
        initial = request.session.get('inscription_data', {})
        form = ParticipantForm(initial=initial)

    return render(request, 'inscriptions/inscription_etape1.html', {'form': form})


def inscription_etape2(request):
    """
    Étape 2 : paiement.
    - Affiche les liens Orange Money et Wave configurés par l'admin
    - Le participant clique sur le lien, effectue son dépôt
    - Il saisit son numéro de transaction
    - Le reçu est généré automatiquement dès la confirmation
    """
    inscription_data = request.session.get('inscription_data')
    if not inscription_data:
        messages.warning(request, "Veuillez d'abord remplir vos informations.")
        return redirect('inscription_etape1')

    # Récupérer la config des liens de paiement
    config = ConfigPaiement.get_config()
    montant = config.montant if config else getattr(settings, 'INSCRIPTION_AMOUNT', 5000)

    if request.method == 'POST':
        form = PaiementForm(request.POST)
        if form.is_valid():
            # Créer le participant
            participant = Participant.objects.create(
                nom=inscription_data['nom'],
                prenom=inscription_data['prenom'],
                contact=inscription_data['contact'],
                quartier=inscription_data['quartier'],
                allergies=inscription_data.get('allergies', ''),
            )

            # Créer le paiement — validé automatiquement à la confirmation
            Paiement.objects.create(
                participant=participant,
                mode=form.cleaned_data['mode'],
                numero_transaction=form.cleaned_data['numero_transaction'],
                montant=montant,
                statut='en_attente',  # l'admin validera manuellement
                date_paiement=timezone.now(),
            )

            # Nettoyer la session
            request.session.pop('inscription_data', None)
            request.session['dernier_participant_id'] = participant.pk

            return redirect('recu', pk=participant.pk)
    else:
        form = PaiementForm()

    return render(request, 'inscriptions/inscription_etape2.html', {
        'form': form,
        'inscription_data': inscription_data,
        'montant': montant,
        'config': config,
    })


def recu(request, pk):
    """Affiche le reçu de paiement."""
    participant = get_object_or_404(Participant, pk=pk)
    paiement = participant.paiement_set.first()
    return render(request, 'inscriptions/recu.html', {
        'participant': participant,
        'paiement': paiement,
    })


def telecharger_recu_pdf(request, pk):
    """Télécharge le reçu en PDF."""
    participant = get_object_or_404(Participant, pk=pk)
    buffer = generer_recu_pdf(participant)
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    filename = f"Recu_Galilee2026_{participant.numero_recu}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# ═══════════════════════════════════════════════════════════════
# ESPACE ADMINISTRATEUR
# ═══════════════════════════════════════════════════════════════

def admin_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user and user.is_staff:
            login(request, user)
            return redirect('dashboard')
        return render(request, 'inscriptions/admin_login.html', {'erreur': True})

    return render(request, 'inscriptions/admin_login.html')


def admin_logout(request):
    logout(request)
    return redirect('accueil')


@staff_required
def dashboard(request):
    """Tableau de bord principal."""
    form = AdminSearchForm(request.GET)
    qs = Participant.objects.prefetch_related('paiement_set').order_by('-date_inscription')

    if form.is_valid():
        q = form.cleaned_data.get('q', '')
        statut = form.cleaned_data.get('statut', '')
        mode = form.cleaned_data.get('mode', '')
        if q:
            qs = qs.filter(
                Q(nom__icontains=q) | Q(prenom__icontains=q) |
                Q(contact__icontains=q) | Q(quartier__icontains=q) |
                Q(paiement_set__numero_transaction__icontains=q)
            )
        if statut:
            qs = qs.filter(paiement_set__statut=statut)
        if mode:
            qs = qs.filter(paiement_set__mode=mode)

    paginator = Paginator(qs.distinct(), 15)
    page = paginator.get_page(request.GET.get('page', 1))

    total = Participant.objects.count()
    payes = Participant.objects.filter(paiement_set__statut='valide').distinct().count()
    en_attente = Participant.objects.filter(paiement_set__statut='en_attente').distinct().count()
    config = ConfigPaiement.get_config()
    montant_unit = config.montant if config else getattr(settings, 'INSCRIPTION_AMOUNT', 5000)

    quartiers = (Participant.objects.values('quartier')
                 .annotate(count=Count('id')).order_by('-count')[:6])
    modes = list(Paiement.objects.values('mode').annotate(count=Count('id')))
    orange_count = next((m['count'] for m in modes if m['mode'] == 'orange_money'), 0)
    wave_count = next((m['count'] for m in modes if m['mode'] == 'wave'), 0)

    return render(request, 'inscriptions/dashboard.html', {
        'form': form,
        'page': page,
        'total': total,
        'payes': payes,
        'en_attente': en_attente,
        'rejetes': Participant.objects.filter(paiement_set__statut='rejete').distinct().count(),
        'montant_total': f"{payes * montant_unit:,}".replace(',', ' '),
        'taux_paiement': round((payes / total * 100) if total else 0, 1),
        'quartiers': list(quartiers),
        'orange_count': orange_count,
        'wave_count': wave_count,
        'total_paiements': orange_count + wave_count,
        'config': config,
    })


@staff_required
def config_paiement(request):
    """
    L'admin configure les liens de paiement Wave et Orange Money
    depuis le dashboard.
    """
    config = ConfigPaiement.get_config()
    initial = {}
    if config:
        initial = {
            'lien_orange_money': config.lien_orange_money or '',
            'lien_wave': config.lien_wave or '',
            'montant': config.montant,
        }

    if request.method == 'POST':
        form = ConfigPaiementForm(request.POST)
        if form.is_valid():
            if config:
                config.lien_orange_money = form.cleaned_data['lien_orange_money']
                config.lien_wave = form.cleaned_data['lien_wave']
                config.montant = form.cleaned_data['montant']
                config.save()
            else:
                ConfigPaiement.objects.create(
                    lien_orange_money=form.cleaned_data['lien_orange_money'],
                    lien_wave=form.cleaned_data['lien_wave'],
                    montant=form.cleaned_data['montant'],
                )
            messages.success(request, "✅ Configuration des liens de paiement mise à jour.")
            return redirect('dashboard')
    else:
        form = ConfigPaiementForm(initial=initial)

    return render(request, 'inscriptions/config_paiement.html', {
        'form': form,
        'config': config,
    })


@staff_required
def valider_paiement(request, pk):
    """L'admin valide un paiement en attente."""
    paiement = get_object_or_404(Paiement, pk=pk)
    paiement.statut = 'valide'
    paiement.date_validation = timezone.now()
    paiement.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'statut': 'Validé'})
    messages.success(request, f"✅ Paiement de {paiement.participant.nom_complet} validé.")
    return redirect('dashboard')


@staff_required
def rejeter_paiement(request, pk):
    """L'admin rejette un paiement."""
    paiement = get_object_or_404(Paiement, pk=pk)
    paiement.statut = 'rejete'
    paiement.save()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True, 'statut': 'Rejeté'})
    messages.warning(request, f"⚠️ Paiement de {paiement.participant.nom_complet} rejeté.")
    return redirect('dashboard')


@staff_required
def participant_detail(request, pk):
    """Détail d'un participant (AJAX)."""
    p = get_object_or_404(Participant, pk=pk)
    paiement = p.paiement_set.first()

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'nom': p.nom,
            'prenom': p.prenom,
            'contact': p.contact,
            'quartier': p.quartier,
            'allergies': p.allergies or 'Aucune allergie signalée',
            'mode': paiement.get_mode_display() if paiement else '—',
            'mode_icon': paiement.get_mode_display_icon() if paiement else '',
            'numero_transaction': paiement.numero_transaction if paiement else '—',
            'statut': paiement.get_statut_display() if paiement else 'En attente',
            'statut_code': paiement.statut if paiement else 'en_attente',
            'paiement_pk': paiement.pk if paiement else None,
            'montant': f"{int(paiement.montant):,} FCFA".replace(',', ' ') if paiement else '—',
            'date': p.date_inscription.strftime('%d/%m/%Y à %H:%M'),
            'numero_recu': p.numero_recu,
        })

    return render(request, 'inscriptions/participant_detail.html', {
        'participant': p, 'paiement': paiement,
    })


@staff_required
def export_pdf(request):
    qs = Participant.objects.prefetch_related('paiement_set').order_by('-date_inscription')
    buffer = generer_liste_pdf(qs)
    response = HttpResponse(buffer.read(), content_type='application/pdf')
    filename = f"Galilee2026_Participants_{timezone.now().strftime('%Y%m%d')}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@staff_required
def export_excel(request):
    qs = Participant.objects.prefetch_related('paiement_set').order_by('-date_inscription')
    buffer = generer_liste_excel(qs)
    response = HttpResponse(
        buffer.read(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"Galilee2026_Participants_{timezone.now().strftime('%Y%m%d')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@staff_required
def stats_api(request):
    total = Participant.objects.count()
    payes = Participant.objects.filter(paiement_set__statut='valide').distinct().count()
    return JsonResponse({
        'total': total,
        'payes': payes,
        'en_attente': total - payes,
    })
