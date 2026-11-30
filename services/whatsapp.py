import requests
import json
import logging
from datetime import datetime
from config import WHATSAPP_TOKEN, WHATSAPP_PHONE_ID

logger = logging.getLogger(__name__)

class WhatsAppService:
    """Service to handle WhatsApp API interactions"""
    
    BASE_URL = "https://graph.facebook.com/v22.0"
    
    def __init__(self, token=None, phone_id=None):
        self.token = token or WHATSAPP_TOKEN
        self.phone_id = phone_id or WHATSAPP_PHONE_ID
        
    def send_message(self, recipient_phone, message_text):
        """Send a text message to a WhatsApp user"""
        url = f"{self.BASE_URL}/{self.phone_id}/messages"
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        data = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient_phone,
            "type": "text",
            "text": {
                "body": message_text
            }
        }
        
        try:
            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()
            logger.info(f"Message sent to {recipient_phone}")
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to send WhatsApp message: {e}")
            return None

    def send_welcome_message(self, recipient_phone):
        """Send the welcome message with menu options"""
        message = (
            "*WhatsApp Payment Gateway Demo*\n\n"
            "This is an independent portfolio project that shows how a tax help and payment bot works. "
            "Use sample details and Flutterwave sandbox payments only.\n\n"
            "Which demo feature would you like to try?\n\n"
            "*A.* Try a Sample TIN Request\n"
            "*B.* Verify a Sample TIN\n"
            "*C.* Learn About e-Invoicing\n"
            "*D.* Learn About Stamp Duty\n"
            "*E.* Tax Filing Information\n"
            "*F.* Try a Sample Receipt Check\n"
            "*G.* TaxPro Max Information\n"
            "*H.* Try a Demo Payment\n"
            "*I.* Check a Demo Payment Status\n"
            "*K.* FIRS Contact Information\n"
            "*L.* Tax FAQs"
        )
        
        return self.send_message(recipient_phone, message)
    
    def send_payment_link(self, recipient_phone, payment_link, amount, currency, reference):
        """Send a payment link with details to a WhatsApp user"""
        message = (
            f"💰 *Demo Payment Request*\n\n"
            f"Amount: {amount} {currency}\n"
            f"Reference: {reference}\n\n"
            f"Open this link and use Flutterwave test payment details only:\n"
            f"{payment_link}\n\n"
            f"This checkout is for the portfolio demo."
        )
        
        return self.send_message(recipient_phone, message)
    
    def send_payment_confirmation(self, recipient_phone, reference, amount, currency):
        """Send a payment confirmation message"""
        message = (
            f"✅ *Demo Payment Confirmed*\n\n"
            f"Amount: {amount} {currency}\n"
            f"Reference: {reference}\n"
            f"Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC\n\n"
            f"The payment was recorded in the demo."
        )
        
        return self.send_message(recipient_phone, message)

    def send_faqs_menu(self, recipient_phone):
        """Send the FAQs menu"""
        message = (
            "*Tax FAQs | Portfolio Demo*\n\n"
            "Please select a category:\n\n"
            "1. General Tax\n"
            "2. Administration\n"
            "3. Personal Income Tax\n"
            "4. Withholding Tax (WHT)\n"
            "5. Value Added Tax\n"
            "6. Tax Audit Process\n\n"
            "Reply with a number (1-6) to view FAQs in that category."
        )
        
        return self.send_message(recipient_phone, message)
