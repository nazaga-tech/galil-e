"""
Service de paiement — Genius Pay API
Galilée 2026

Documentation Genius Pay : https://geniuspay.africa/docs
À adapter selon la documentation officielle reçue.
"""
import json
import logging
import hashlib
import hmac
from datetime import datetime

from django.conf import settings

logger = logging.getLogger(__name__)


class GeniusPayService:
    """
    Interface avec l'API Genius Pay pour les paiements Orange Money et Wave.
    """

    BASE_URL = getattr(settings, 'GENIUS_PAY_BASE_URL', 'https://api.geniuspay.africa/v1')
    API_KEY = getattr(settings, 'GENIUS_PAY_API_KEY', '')
    SECRET = getattr(settings, 'GENIUS_PAY_SECRET', '')
    CALLBACK_URL = getattr(settings, 'GENIUS_PAY_CALLBACK_URL', '')

    MODE_MAP = {
        'orange_money': 'ORANGE_CI',
        'wave': 'WAVE_CI',
    }

    def _get_headers(self):
        return {
            'Authorization': f'Bearer {self.API_KEY}',
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        }

    def initier_paiement(self, participant, mode, telephone, montant):
        """
        Initie un paiement Mobile Money via Genius Pay.

        Retourne :
            dict: {
                'success': bool,
                'transaction_id': str,
                'redirect_url': str (optionnel),
                'message': str,
                'raw': dict (réponse brute)
            }
        """
        import urllib.request
        import urllib.error

        payload = {
            'amount': int(montant),
            'currency': 'XOF',
            'payment_method': self.MODE_MAP.get(mode, mode),
            'customer_phone': self._format_phone(telephone),
            'customer_name': participant.nom_complet,
            'reference': participant.numero_recu,
            'description': f'Inscription Galilée 2026 — {participant.nom_complet}',
            'callback_url': self.CALLBACK_URL,
            'metadata': {
                'participant_id': participant.pk,
                'event': 'Galilee2026',
            }
        }

        try:
            data = json.dumps(payload).encode('utf-8')
            req = urllib.request.Request(
                f'{self.BASE_URL}/payments/initiate',
                data=data,
                headers=self._get_headers(),
                method='POST'
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                response_data = json.loads(resp.read().decode('utf-8'))
                logger.info(f"Genius Pay réponse: {response_data}")
                return {
                    'success': True,
                    'transaction_id': response_data.get('transaction_id', ''),
                    'redirect_url': response_data.get('payment_url', ''),
                    'message': 'Paiement initié avec succès.',
                    'raw': response_data
                }
        except urllib.error.HTTPError as e:
            error_body = e.read().decode('utf-8') if e.fp else ''
            logger.error(f"Genius Pay erreur HTTP {e.code}: {error_body}")
            return {
                'success': False,
                'transaction_id': None,
                'message': f'Erreur du service de paiement (code {e.code}).',
                'raw': {}
            }
        except Exception as e:
            logger.error(f"Genius Pay erreur inattendue: {e}")
            return {
                'success': False,
                'transaction_id': None,
                'message': 'Service de paiement temporairement indisponible.',
                'raw': {}
            }

    def verifier_paiement(self, transaction_id):
        """
        Vérifie le statut d'un paiement existant.
        """
        import urllib.request
        try:
            req = urllib.request.Request(
                f'{self.BASE_URL}/payments/{transaction_id}',
                headers=self._get_headers(),
                method='GET'
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode('utf-8'))
                statut_brut = data.get('status', '').upper()
                # Adapter selon la vraie réponse Genius Pay
                if statut_brut in ('SUCCESS', 'COMPLETED', 'PAID'):
                    return {'success': True, 'statut': 'valide', 'raw': data}
                elif statut_brut in ('FAILED', 'CANCELLED', 'EXPIRED'):
                    return {'success': False, 'statut': 'echoue', 'raw': data}
                else:
                    return {'success': False, 'statut': 'en_attente', 'raw': data}
        except Exception as e:
            logger.error(f"Vérification paiement erreur: {e}")
            return {'success': False, 'statut': 'en_attente', 'raw': {}}

    def verifier_signature_callback(self, payload_bytes, signature_header):
        """
        Vérifie la signature HMAC du webhook Genius Pay.
        """
        if not self.SECRET:
            return True  # En dev, on accepte tout
        expected = hmac.new(
            self.SECRET.encode('utf-8'),
            payload_bytes,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature_header or '')

    def _format_phone(self, phone):
        """Formate le numéro au format international +225."""
        digits = phone.replace(' ', '').replace('-', '').replace('+', '').replace('225', '', 1)
        return f"+225{digits}"

    # ─── MODE SIMULATION (pour les tests sans API réelle) ────
    def simuler_paiement(self, participant, mode, telephone):
        """
        Simule un paiement réussi pour les tests en développement.
        Supprimer ou désactiver en production.
        """
        import random
        transaction_id = f"SIM-{random.randint(100000, 999999)}"
        return {
            'success': True,
            'transaction_id': transaction_id,
            'message': f'[SIMULATION] Paiement {mode} de 5000 FCFA accepté.',
            'raw': {
                'status': 'SUCCESS',
                'transaction_id': transaction_id,
                'amount': 5000,
                'currency': 'XOF',
                'simulation': True,
            }
        }


# Instance globale du service
genius_pay = GeniusPayService()
