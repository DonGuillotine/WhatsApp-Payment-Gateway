import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify, render_template, redirect, url_for

# Import configuration
from config import (
    DEBUG, SECRET_KEY, SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS,
    WEBHOOK_VERIFY_TOKEN, FIXED_PAYMENT_AMOUNT, CURRENCY
)

# Import models and services
from models.transaction import db, Transaction
from services.whatsapp import WhatsAppService
from services.flutterwave import FlutterwaveService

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

# Create database tables
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    """Home page route"""
    return jsonify({
        "status": "running",
        "service": "FIRS WhatsApp Payment Gateway",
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
        # Handle incoming webhook data
        data = request.get_json()
        logger.info(f"Received webhook data: {data}")
        
        try:
            # Process WhatsApp messages
            if 'entry' in data and data.get('object') == 'whatsapp_business_account':
                for entry in data['entry']:
                    if 'changes' in entry:
                        for change in entry['changes']:
                            if change.get('field') == 'messages':
                                if 'value' in change and 'messages' in change['value']:
                                    for message in change['value']['messages']:
                                        # Process each message
                                        process_message(message, change['value'])
            
            return jsonify({"status": "success"})
            
        except Exception as e:
            logger.error(f"Error processing webhook: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500
    
    return jsonify({"status": "error", "message": "Method not allowed"}), 405

def process_message(message, value):
    """Process incoming WhatsApp messages"""
    if message.get('type') == 'text':
        # Extract message details
        phone_number = value['contacts'][0]['wa_id']
        message_body = message['text']['body'].strip().lower()
        
        logger.info(f"Received message from {phone_number}: {message_body}")
        
        # Command handling
        if message_body == '/pay':
            handle_pay_command(phone_number)
        elif message_body == '/status':
            handle_status_command(phone_number)
        elif message_body == '/help':
            whatsapp_service.send_welcome_message(phone_number)
        else:
            # Default response
            whatsapp_service.send_message(phone_number, 
                "I understand only specific commands. Please type /help to see available options.")

def handle_pay_command(phone_number):
    """Handle the /pay command from WhatsApp"""
    try:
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
            
            logger.info(f"Payment link sent to {phone_number}")
        else:
            # Send error message
            whatsapp_service.send_message(
                phone_number,
                "Sorry, we couldn't create a payment link at this time. Please try again later."
            )
            transaction.status = 'FAILED'
            db.session.commit()
            
            logger.error(f"Failed to create payment link: {payment_result.get('error')}")
    
    except Exception as e:
        logger.error(f"Error handling pay command: {e}")
        whatsapp_service.send_message(
            phone_number,
            "Sorry, an error occurred while processing your payment request. Please try again later."
        )

def handle_status_command(phone_number):
    """Handle the /status command from WhatsApp"""
    try:
        # Get the latest transaction for this user
        transaction = Transaction.query.filter_by(phone_number=phone_number).order_by(Transaction.created_at.desc()).first()
        
        if not transaction:
            whatsapp_service.send_message(
                phone_number,
                "You don't have any payment records yet. Use /pay to make a payment."
            )
            return
        
        # Check transaction status
        if transaction.status == 'PENDING':
            # Verify with Flutterwave if we have a transaction ID
            if transaction.flw_ref:
                verification = flutterwave_service.verify_transaction(transaction.flw_ref)
                if verification['success']:
                    # Update transaction status
                    transaction.status = verification['status']
                    db.session.commit()
                    
                    # If successful payment, send confirmation
                    if verification['status'] == 'successful':
                        whatsapp_service.send_payment_confirmation(
                            recipient_phone=phone_number,
                            reference=transaction.reference,
                            amount=transaction.amount,
                            currency=transaction.currency
                        )
                        return
            
            # If still pending or verification failed
            whatsapp_service.send_message(
                phone_number,
                f"Your payment (Reference: {transaction.reference}) is still pending. You can complete it using the payment link sent earlier."
            )
            
        elif transaction.status == 'successful':
            # Send success message
            whatsapp_service.send_message(
                phone_number,
                f"Your payment (Reference: {transaction.reference}) of {transaction.amount} {transaction.currency} was successful. Thank you!"
            )
            
        else:
            # Other status (failed, cancelled, etc.)
            whatsapp_service.send_message(
                phone_number,
                f"Your payment (Reference: {transaction.reference}) status is: {transaction.status}. Please use /pay to try again."
            )
    
    except Exception as e:
        logger.error(f"Error handling status command: {e}")
        whatsapp_service.send_message(
            phone_number,
            "Sorry, an error occurred while checking your payment status. Please try again later."
        )

@app.route('/payment/callback', methods=['GET'])
def payment_callback():
    """Handle payment callback from Flutterwave"""
    try:
        status = request.args.get('status')
        tx_ref = request.args.get('tx_ref')
        transaction_id = request.args.get('transaction_id')
        
        logger.info(f"Payment callback received: status={status}, tx_ref={tx_ref}, transaction_id={transaction_id}")
        
        if status and tx_ref:
            # Find the transaction
            transaction = Transaction.query.filter_by(reference=tx_ref).first()
            
            if transaction:
                # Only process if status is different (prevents duplicate notifications)
                current_status = transaction.status
                
                # Verify transaction with Flutterwave to ensure it's legitimate
                if transaction_id and status == 'successful' and current_status != 'successful':
                    verification = flutterwave_service.verify_transaction(transaction_id)
                    if verification['success']:
                        # Update transaction status
                        transaction.status = verification['status']
                        db.session.commit()
                        
                        # Only send confirmation if status changed to successful
                        if verification['status'] == 'successful' and current_status != 'successful':
                            whatsapp_service.send_payment_confirmation(
                                recipient_phone=transaction.phone_number,
                                reference=transaction.reference,
                                amount=transaction.amount,
                                currency=transaction.currency
                            )
                            logger.info(f"Payment confirmation sent to {transaction.phone_number}")
                
                # Return a simple thank you page
                return render_template('payment_complete.html', status=status)
            
        # If something is wrong, return generic message
        return render_template('payment_error.html')
        
    except Exception as e:
        logger.error(f"Error handling payment callback: {e}")
        return render_template('payment_error.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
