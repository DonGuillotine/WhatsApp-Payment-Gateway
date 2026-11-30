import requests
from decimal import Decimal
import json
import logging
import uuid
from datetime import datetime
from config import (
    FLUTTERWAVE_SECRET_KEY, 
    FLUTTERWAVE_PUBLIC_KEY,
    FLUTTERWAVE_API_URL,
    FLUTTERWAVE_REDIRECT_URL,
    PAYMENT_TITLE,
    PAYMENT_DESCRIPTION
)

logger = logging.getLogger(__name__)

class FlutterwaveService:
    """Service to handle Flutterwave API interactions"""
    
    def __init__(self, secret_key=None, public_key=None):
        self.secret_key = secret_key or FLUTTERWAVE_SECRET_KEY
        self.public_key = public_key or FLUTTERWAVE_PUBLIC_KEY
        self.api_url = FLUTTERWAVE_API_URL
        
    def generate_reference(self):
        """Generate a unique transaction reference"""
        return f"FIRS-{uuid.uuid4().hex[:8]}-{datetime.utcnow().strftime('%y%m%d')}"
        
    def create_payment_link(self, amount, currency, customer_phone, tx_ref=None):
        """Create a payment link using Flutterwave"""
        if not tx_ref:
            tx_ref = self.generate_reference()
            
        url = f"{self.api_url}/payments"
        
        headers = {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json"
        }
        
        phone = customer_phone.replace('+', '')
        
        data = {
            "tx_ref": tx_ref,
            "amount": amount,
            "currency": currency,
            "redirect_url": FLUTTERWAVE_REDIRECT_URL,
            "payment_options": "card,banktransfer,ussd",
            "meta": {
                "source": "whatsapp",
                "consumer_id": phone
            },
            "customer": {
                "email": f"{phone}@whatsapp.firs.example",
                "phonenumber": phone,
                "name": f"WhatsApp User {phone[-4:]}"
            },
            "customizations": {
                "title": PAYMENT_TITLE,
                "description": PAYMENT_DESCRIPTION,
                "logo": "https://assets.flutterwave.com/inline-payments/firs-logo.png"
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=data, timeout=15)
            response.raise_for_status()
            result = response.json()
            
            if result.get('status') == 'success':
                return {
                    'success': True,
                    'payment_link': result.get('data', {}).get('link'),
                    'tx_ref': tx_ref,
                    'flw_ref': result.get('data', {}).get('flw_ref')
                }
            else:
                logger.error(
                    f"Payment link creation failed: {result}. Request data: {json.dumps(data)}"
                )
                return {
                    'success': False,
                    'error': result.get('message', 'Failed to create payment link'),
                    'details': result
                }
                
        except requests.Timeout as e:
            logger.error(f"Timeout creating payment link: {e}. Request data: {json.dumps(data)}")
            return {
                'success': False,
                'error': "Request timed out while creating payment link."
            }
        except requests.ConnectionError as e:
            logger.error(f"Connection error creating payment link: {e}. Request data: {json.dumps(data)}")
            return {
                'success': False,
                'error': "Connection error occurred while creating payment link."
            }
        except requests.RequestException as e:
            logger.error(f"Error creating payment link: {e}. Request data: {json.dumps(data)}")
            try:
                error_response = response.json()
            except Exception:
                error_response = {}
            return {
                'success': False,
                'error': str(e),
                'details': error_response
            }
        except Exception as e:
            logger.exception(f"Unexpected error creating payment link: {e}. Request data: {json.dumps(data)}")
            return {
                'success': False,
                'error': "An unexpected error occurred while creating payment link."
            }
    
    def verify_transaction(self, transaction_id):
        """Verify a transaction status using Flutterwave"""
        url = f"{self.api_url}/transactions/{transaction_id}/verify"
        
        headers = {
            "Authorization": f"Bearer {self.secret_key}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            result = response.json(parse_float=Decimal)
            
            if result.get('status') == 'success':
                transaction_data = result.get('data', {})
                return {
                    'success': True,
                    'status': transaction_data.get('status'),
                    'amount': transaction_data.get('amount'),
                    'currency': transaction_data.get('currency'),
                    'tx_ref': transaction_data.get('tx_ref'),
                    'flw_ref': transaction_data.get('flw_ref')
                }
            else:
                logger.error(
                    f"Transaction verification failed: {result}. Transaction ID: {transaction_id}"
                )
                return {
                    'success': False,
                    'error': result.get('message', 'Failed to verify transaction'),
                    'details': result
                }
                
        except requests.Timeout as e:
            logger.error(f"Timeout verifying transaction: {e}. Transaction ID: {transaction_id}")
            return {
                'success': False,
                'error': "Request timed out while verifying transaction."
            }
        except requests.ConnectionError as e:
            logger.error(f"Connection error verifying transaction: {e}. Transaction ID: {transaction_id}")
            return {
                'success': False,
                'error': "Connection error occurred while verifying transaction."
            }
        except requests.RequestException as e:
            logger.error(f"Error verifying transaction: {e}. Transaction ID: {transaction_id}")
            try:
                error_response = response.json()
            except Exception:
                error_response = {}
            return {
                'success': False,
                'error': str(e),
                'details': error_response
            }
        except Exception as e:
            logger.exception(f"Unexpected error verifying transaction: {e}. Transaction ID: {transaction_id}")
            return {
                'success': False,
                'error': "An unexpected error occurred while verifying transaction."
            }
