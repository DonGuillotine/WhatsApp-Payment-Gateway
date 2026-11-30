import os
import hmac
import json
import logging
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from flask import Flask, request, jsonify, render_template, redirect, url_for

from config import (
    DEBUG, SECRET_KEY, SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS,
    WHATSAPP_APP_SECRET, WEBHOOK_VERIFY_TOKEN, FIXED_PAYMENT_AMOUNT, CURRENCY
)

# Import models and services
from models.transaction import db, Transaction
from models.session import UserSession
from services.whatsapp import WhatsAppService
from services.flutterwave import FlutterwaveService
from services.firs_service import FIRSService

# Configure logging
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = SQLALCHEMY_TRACK_MODIFICATIONS
app.config['DEBUG'] = DEBUG

# Initialize database
db.init_app(app)

# Initialize services
whatsapp_service = WhatsAppService()
flutterwave_service = FlutterwaveService()
firs_service = FIRSService()

# Create database tables
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    """Home page route"""
    return jsonify({
        "status": "running",
        "service": "FIRS TaxAssist WhatsApp Service",
        "version": "1.0.0"
    })

@app.route('/webhook', methods=['GET', 'POST'])
def webhook():
    """WhatsApp webhook endpoint"""
    if request.method == 'GET':
        # Handle webhook verification from WhatsApp
        mode = request.args.get('hub.mode')
        token = request.args.get('hub.verify_token')
        challenge = request.args.get('hub.challenge')
        
        if mode and token:
            if mode == 'subscribe' and token == WEBHOOK_VERIFY_TOKEN:
                logger.info("Webhook verified successfully")
                return challenge
            else:
                logger.warning("Webhook verification failed")
                return jsonify({"status": "error", "message": "Verification failed"}), 403
    
    elif request.method == 'POST':
        if not WHATSAPP_APP_SECRET:
            return jsonify({"status": "error", "message": "Webhook unavailable"}), 503

        signature = request.headers.get('X-Hub-Signature-256', '')
        if len(signature) != 71 or not signature.startswith('sha256='):
            return jsonify({"status": "error", "message": "Invalid webhook signature"}), 403
        raw_body = request.get_data()
        digest = hmac.digest(WHATSAPP_APP_SECRET.encode(), raw_body, 'sha256').hex()
        if not hmac.compare_digest(signature.encode(), b'sha256=' + digest.encode()):
            return jsonify({"status": "error", "message": "Invalid webhook signature"}), 403

        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"status": "error", "message": "Invalid webhook payload"}), 400

        try:
            if data.get('object') == 'whatsapp_business_account':
                for entry in data.get('entry', []):
                    for change in entry.get('changes', []):
                        if change.get('field') == 'messages':
                            value = change.get('value', {})
                            for message in value.get('messages', []):
                                process_message(message, value)
            return jsonify({"status": "success"})
        except Exception:
            logger.error("Unable to process WhatsApp webhook")
            return jsonify({"status": "error", "message": "Unable to process webhook"}), 500

    return jsonify({"status": "error", "message": "Method not allowed"}), 405

def process_message(message, value):
    """Process incoming WhatsApp messages"""
    if message.get('type') == 'text':
        # Extract message details
        phone_number = value['contacts'][0]['wa_id']
        message_body = message['text']['body'].strip()

        # Get or create user session
        user_session = UserSession.get_or_create(phone_number)
        
        # Process based on current state
        if user_session.current_state == 'MAIN_MENU' or message_body.lower() == 'menu':
            # Handle main menu selection
            process_main_menu(user_session, message_body)
        
        elif user_session.current_state == 'TIN_VERIFICATION':
            # Handle TIN verification
            process_tin_verification(user_session, message_body)
        
        elif user_session.current_state == 'FAQ_MENU':
            # Handle FAQ category selection
            process_faq_selection(user_session, message_body)
        
        elif user_session.current_state == 'PAYMENT':
            # Handle payment process
            process_payment(user_session, message_body)
        
        else:
            # Default: reset to main menu
            whatsapp_service.send_message(
                phone_number,
                "I'm not sure how to process that request. Let me show you the main menu."
            )
            whatsapp_service.send_welcome_message(phone_number)
            user_session.update_state('MAIN_MENU')

def process_main_menu(session, message):
    """Process main menu selection"""
    phone_number = session.phone_number
    
    # Convert to uppercase for case-insensitive comparison
    option = message.upper()
    
    if len(option) == 1 and option in "ABCDEFGHIKLMNOPQRSTUVWXYZ":
        if option == 'A':
            # Request TIN
            whatsapp_service.send_message(
                phone_number,
                "To request a Tax Identification Number (TIN), please provide the following information:\n\n"
                "1. Full Name\n"
                "2. Business Name (if applicable)\n"
                "3. Address\n"
                "4. Phone Number\n"
                "5. Email Address\n\n"
                "Type 'MENU' at any time to return to the main menu."
            )
            session.update_state('REQUEST_TIN')
            
        elif option == 'B':
            # TIN Verification
            whatsapp_service.send_message(
                phone_number,
                "Please input your Tax Identification Number (TIN) for verification."
            )
            session.update_state('TIN_VERIFICATION')
            
        elif option == 'C':
            # Enable e-Invoicing
            whatsapp_service.send_message(
                phone_number,
                "To enable e-Invoicing, you need to:\n\n"
                "1. Have an active TIN\n"
                "2. Register on the TaxPro Max portal\n"
                "3. Apply for e-Invoicing access\n\n"
                "Would you like to proceed with e-Invoicing registration? (Yes/No)"
            )
            session.update_state('E_INVOICING')
            
        elif option == 'D':
            # Stamp Duty
            whatsapp_service.send_message(
                phone_number,
                "For Stamp Duty services, please select an option:\n\n"
                "1. What is Stamp Duty?\n"
                "2. How to Pay Stamp Duty\n"
                "3. Verify Stamp Duty Payment\n"
                "4. Request Stamp Duty Certificate\n\n"
                "Reply with a number (1-4)."
            )
            session.update_state('STAMP_DUTY')
            
        elif option == 'E':
            # File Your Taxes
            whatsapp_service.send_message(
                phone_number,
                "To file your taxes, please use our TaxPro Max portal at https://taxpromax.firs.gov.ng\n\n"
                "Would you like information on how to file specific types of taxes? (Yes/No)"
            )
            session.update_state('FILE_TAXES')
            
        elif option == 'F':
            # Verify Receipt
            whatsapp_service.send_message(
                phone_number,
                "Please provide your payment receipt number to verify."
            )
            session.update_state('VERIFY_RECEIPT')
            
        elif option == 'G':
            # TaxPro Max
            whatsapp_service.send_message(
                phone_number,
                "TaxPro Max is FIRS's integrated tax administration solution.\n\n"
                "Please select an option:\n"
                "1. How to Register on TaxPro Max\n"
                "2. Troubleshoot Login Issues\n"
                "3. Reset Password\n"
                "4. Learn TaxPro Max Features\n\n"
                "Reply with a number (1-4)."
            )
            session.update_state('TAXPRO_MAX')
            
        elif option == 'H':
            # Make Payment
            whatsapp_service.send_message(
                phone_number,
                "You've selected to make a payment to FIRS.\n\n"
                "For this MVP, we'll process a fixed payment amount of ₦" + 
                str(FIXED_PAYMENT_AMOUNT) + ".\n\n"
                "Type 'PROCEED' to continue with the payment or 'MENU' to return to the main menu."
            )
            session.update_state('PAYMENT')
            
        elif option == 'I':
            # Check Payment Status
            whatsapp_service.send_message(
                phone_number,
                "Please provide your payment reference number to check status."
            )
            session.update_state('PAYMENT_STATUS')
            
        elif option == 'K':
            # Contact Us
            whatsapp_service.send_message(
                phone_number,
                "*FIRS Contact Information*\n\n"
                "📞 *Phone*: 0700-CALL-FIRS (0700-2255-3477)\n"
                "📧 *Email*: enquiries@firs.gov.ng\n"
                "🌐 *Website*: www.firs.gov.ng\n\n"
                "*Head Office*:\n"
                "Revenue House, Plot 522, Sokode Crescent,\n"
                "Zone 5, Wuse, Abuja, Nigeria.\n\n"
                "You can also reach us on social media:\n"
                "Twitter: @firsNigeria\n"
                "Facebook: @firsNigeria"
            )
            # Send user back to main menu
            whatsapp_service.send_message(
                phone_number,
                "Type 'MENU' to return to the main menu."
            )
            session.update_state('MAIN_MENU')
            
        elif option == 'L':
            # FAQs
            whatsapp_service.send_faqs_menu(phone_number)
            session.update_state('FAQ_MENU')
            
        else:
            # Invalid option
            whatsapp_service.send_message(
                phone_number,
                "Sorry, that's not a valid option. Please select a letter from A to L."
            )
            whatsapp_service.send_welcome_message(phone_number)
    else:
        # Check if the message looks like a greeting (likely first interaction)
        greeting_patterns = ['hi', 'hello', 'hey', 'good', 'morning', 'afternoon', 'evening', 'howdy']
        
        if any(greeting.lower() in message.lower() for greeting in greeting_patterns):
            # If it looks like a greeting, just send the welcome message
            whatsapp_service.send_welcome_message(phone_number)
        else:
            # Not a greeting and not a single letter - provide guidance
            whatsapp_service.send_message(
                phone_number,
                "Please reply with just a single letter (A-L) to select an option."
            )
            whatsapp_service.send_welcome_message(phone_number)

def process_tin_verification(session, message):
    """Process TIN verification requests"""
    phone_number = session.phone_number
    tin = message.strip()
    
    # Check if user wants to return to main menu
    if tin.lower() == 'menu':
        whatsapp_service.send_welcome_message(phone_number)
        session.update_state('MAIN_MENU')
        return
    
    # Verify TIN format and existence
    verification_result = firs_service.verify_tin(tin)
    
    if not verification_result['valid']:
        # Invalid TIN format
        whatsapp_service.send_message(
            phone_number,
            verification_result['message'] + "\n\nPlease try again or type 'MENU' to return to the main menu."
        )
    elif verification_result['exists']:
        # TIN exists, show details
        details = verification_result['details']
        response = (
            f"✅ *TIN Verification Successful*\n\n"
            f"*TIN*: {tin}\n"
            f"*Name*: {details['name']}\n"
            f"*Status*: {details['status']}\n"
            f"*Address*: {details['address']}\n"
            f"*Registration Date*: {details['registration_date']}\n\n"
            f"Type 'MENU' to return to the main menu."
        )
        whatsapp_service.send_message(phone_number, response)
    else:
        # TIN is valid format but not found
        whatsapp_service.send_message(
            phone_number,
            "Please hold on whilst we verify... \n\n"
            "We couldn't find this TIN in our records. Please check the number and try again, "
            "or contact our support team for assistance.\n\n"
            "Type 'MENU' to return to the main menu."
        )

def process_faq_selection(session, message):
    """Process FAQ category selection"""
    phone_number = session.phone_number
    selection = message.strip()
    
    # Check if user wants to return to main menu
    if selection.lower() == 'menu':
        whatsapp_service.send_welcome_message(phone_number)
        session.update_state('MAIN_MENU')
        return
        
    # Validate selection (1-6)
    if selection in ['1', '2', '3', '4', '5', '6']:
        # Get FAQ for selected category
        faq = firs_service.get_faq_answer(selection)
        
        # Send FAQ content
        whatsapp_service.send_message(
            phone_number,
            f"*{faq['title']}*\n\n{faq['content']}\n\n"
            f"Type 'MENU' to return to the main menu or any number (1-6) to view another FAQ category."
        )
    else:
        # Invalid selection
        whatsapp_service.send_message(
            phone_number,
            "Please select a valid FAQ category by replying with a number from 1 to 6, "
            "or type 'MENU' to return to the main menu."
        )
        whatsapp_service.send_faqs_menu(phone_number)

def process_payment(session, message):
    """Process payment requests"""
    phone_number = session.phone_number
    response = message.strip().upper()
    
    # Check if user wants to return to main menu
    if response == 'MENU':
        whatsapp_service.send_welcome_message(phone_number)
        session.update_state('MAIN_MENU')
        return
        
    if response == 'PROCEED':
        # Generate transaction reference
        tx_ref = flutterwave_service.generate_reference()
        
        # Create a new transaction record
        transaction = Transaction(
            phone_number=phone_number,
            amount=FIXED_PAYMENT_AMOUNT,
            currency=CURRENCY,
            reference=tx_ref,
            status='PENDING'
        )
        
        # Save to database
        db.session.add(transaction)
        db.session.commit()
        
        # Create payment link with Flutterwave
        payment_result = flutterwave_service.create_payment_link(
            amount=FIXED_PAYMENT_AMOUNT,
            currency=CURRENCY,
            customer_phone=phone_number,
            tx_ref=tx_ref
        )
        
        if payment_result['success']:
            # Update transaction with payment details
            transaction.payment_link = payment_result['payment_link']
            transaction.flw_ref = payment_result.get('flw_ref')
            db.session.commit()
            
            # Send payment link to user
            whatsapp_service.send_payment_link(
                recipient_phone=phone_number,
                payment_link=payment_result['payment_link'],
                amount=FIXED_PAYMENT_AMOUNT,
                currency=CURRENCY,
                reference=tx_ref
            )
            
            # Add follow-up message
            whatsapp_service.send_message(
                phone_number,
                "After completing the payment, you can check its status by selecting 'I. Check Payment Status' "
                "from the main menu.\n\n"
                "Type 'MENU' to return to the main menu."
            )
            
            logger.info(f"Payment link sent to {phone_number}")
            session.update_state('MAIN_MENU')
        else:
            # Send error message
            whatsapp_service.send_message(
                phone_number,
                "Sorry, we couldn't create a payment link at this time. Please try again later.\n\n"
                "Type 'MENU' to return to the main menu."
            )
            transaction.status = 'FAILED'
            db.session.commit()
            
            logger.error(f"Failed to create payment link: {payment_result.get('error')}")
    else:
        # Invalid response
        whatsapp_service.send_message(
            phone_number,
            "Please type 'PROCEED' to continue with the payment or 'MENU' to return to the main menu."
        )

def payment_details_match(transaction, verification):
    currency = verification.get('currency')
    if (verification.get('tx_ref') != transaction.reference
            or not isinstance(currency, str)
            or currency.upper() != transaction.currency.upper()):
        return False
    try:
        amount = Decimal(str(verification.get('amount')))
        return amount.is_finite() and amount > 0 and amount == Decimal(str(transaction.amount))
    except InvalidOperation:
        return False


@app.route('/payment/callback', methods=['GET'])
def payment_callback():
    """Confirm only verified Flutterwave payments that match the saved transaction."""
    tx_ref = request.args.get('tx_ref')
    transaction_id = request.args.get('transaction_id', '')

    try:
        transaction = Transaction.query.filter_by(reference=tx_ref).first() if tx_ref else None
        if transaction is None:
            return render_template('payment_error.html'), 400

        if not transaction_id and request.args.get('status') in ('failed', 'cancelled', 'canceled'):
            return render_template('payment_complete.html', status='cancelled')
        if not transaction_id.isascii() or not transaction_id.isdecimal():
            return render_template('payment_error.html'), 400

        verification = flutterwave_service.verify_transaction(transaction_id)
        if verification.get('success') is not True:
            return render_template('payment_error.html'), 502

        status = verification.get('status')
        if (status not in ('successful', 'pending', 'failed', 'cancelled', 'canceled')
                or not payment_details_match(transaction, verification)):
            return render_template('payment_error.html'), 400

        updated = Transaction.query.filter(
            Transaction.id == transaction.id,
            Transaction.status.is_distinct_from('successful'),
        ).update({'status': status})
        db.session.commit()

        if updated and status == 'successful':
            whatsapp_service.send_payment_confirmation(
                recipient_phone=transaction.phone_number,
                reference=transaction.reference,
                amount=transaction.amount,
                currency=transaction.currency
            )
        return render_template('payment_complete.html', status=status)
    except Exception:
        db.session.rollback()
        logger.error("Unable to verify payment callback")
        return render_template('payment_error.html'), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
