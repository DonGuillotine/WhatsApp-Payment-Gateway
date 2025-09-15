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
            "*Hi, Welcome to FIRS TaxAssist.*\n\n"
            "The official customer service chatbot for the Federal Inland Revenue Service "
            "dedicated to assisting you with all your tax needs and queries.\n\n"
            "How can I assist you today?\n\n"
            "*A.* Request TIN\n"
            "*B.* TIN Verification\n"
            "*C.* Enable e-Invoicing\n"
            "*D.* Stamp Duty\n"
            "*E.* File Your Taxes\n"
            "*F.* Verify Receipt\n"
            "*G.* TaxPro Max\n"
            "*H.* Make Payment\n"
            "*I.* Check Payment Status\n"
            "*K.* Contact Us\n"
            "*L.* FAQS"
        )
        
        return self.send_message(recipient_phone, message)
    
    def send_payment_link(self, recipient_phone, payment_link, amount, currency, reference):
        """Send a payment link with details to a WhatsApp user"""
        message = (
            f"💰 *FIRS Payment Request*\n\n"
            f"Amount: {amount} {currency}\n"
            f"Reference: {reference}\n\n"
            f"Please click the link below to complete your payment:\n"
            f"{payment_link}\n\n"
            f"This link will expire in 30 minutes."
        )
        
        return self.send_message(recipient_phone, message)
    
    def send_payment_confirmation(self, recipient_phone, reference, amount, currency):
        """Send a payment confirmation message"""
        message = (
            f"✅ *Your Payment is Confirmed*\n\n"
            f"Thank you for your payment to FIRS.\n\n"
            f"Amount: {amount} {currency}\n"
            f"Reference: {reference}\n"
            f"Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC\n\n"
            f"Your payment has been recorded successfully."
        )
        
        return self.send_message(recipient_phone, message)

    def send_faqs_menu(self, recipient_phone):
        """Send the FAQs menu"""
        message = (
            "*FIRS Frequently Asked Questions*\n\n"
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
