import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Flask configuration
DEBUG = os.getenv('FLASK_DEBUG', 'False') == '1'
SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY or not SECRET_KEY.strip():
    raise RuntimeError('Set SECRET_KEY in the environment or .env before starting the app.')

# Database configuration
SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///transactions.db')
SQLALCHEMY_TRACK_MODIFICATIONS = False

# WhatsApp API configuration
WHATSAPP_TOKEN = os.getenv('WHATSAPP_TOKEN_PART1', '') + os.getenv('WHATSAPP_TOKEN_PART2', '')
WHATSAPP_PHONE_ID = os.getenv('WHATSAPP_PHONE_ID')
WEBHOOK_VERIFY_TOKEN = os.getenv('WEBHOOK_VERIFY_TOKEN')
WHATSAPP_APP_SECRET = os.getenv('WHATSAPP_APP_SECRET', '').strip()

# Flutterwave API configuration
FLUTTERWAVE_PUBLIC_KEY = os.getenv('FLUTTERWAVE_PUBLIC_KEY')
FLUTTERWAVE_SECRET_KEY = os.getenv('FLUTTERWAVE_SECRET_KEY')
FLUTTERWAVE_REDIRECT_URL = os.getenv('FLUTTERWAVE_REDIRECT_URL')
FLUTTERWAVE_API_URL = 'https://api.flutterwave.com/v3'

# Payment settings
FIXED_PAYMENT_AMOUNT = int(os.getenv('FIXED_PAYMENT_AMOUNT', 5000))
CURRENCY = os.getenv('CURRENCY', 'NGN')
APP_URL = os.getenv('APP_URL')

# Payment description
PAYMENT_DESCRIPTION = "Portfolio demo checkout. Use sandbox payment details only."
PAYMENT_TITLE = "WhatsApp Payment Gateway Demo"