# WhatsApp Payment Gateway

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Status](https://img.shields.io/badge/status-active-brightgreen.svg)

A robust payment gateway integration for WhatsApp, enabling users to send, receive, and manage transactions directly from WhatsApp chats.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Running the App](#running-the-app)
- [Usage](#usage)
  - [Sending Payments](#sending-payments)
  - [Receiving Payments](#receiving-payments)
  - [Transaction History](#transaction-history)
- [Security](#security)
- [API Reference](#api-reference)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)

---

## Overview

**WhatsApp Payment Gateway** allows smooth financial transactions within WhatsApp conversations. It is designed for businesses and individuals who want to automate payments, invoices, and receipts in a secure, easy-to-use manner.

## Features

- **Send payments** to WhatsApp contacts.
- **Receive payments** from anyone on WhatsApp.
- **Transaction notifications** in real time.
- **Secure authentication** & data encryption.
- **Multi-currency support**.
- **Integration with popular payment providers** (e.g., Stripe, PayPal).
- **Customizable APIs** for advanced use cases.
- **Rich transaction history dashboard**.

## Architecture

The project typically includes:
- **Backend service** (Node.js/Python/Java) for payment processing.
- **WhatsApp Bot** (using WhatsApp Business API or Twilio).
- **Frontend dashboard** (optional, for admins).
- **Database** for transaction and user data.
- **Webhooks** for payment event handling.

```
WhatsApp
   |
[User]
   |
[WhatsApp Bot/API] <--> [Backend Service] <--> [Payment Provider]
   |
[Database] <--> [Admin Dashboard]
```

## Getting Started

### Prerequisites

- Node.js >= 18.x (or Python 3.10+, as per implementation)
- npm/yarn (for Node.js)
- WhatsApp Business API credentials or Twilio account
- Payment provider API keys (Stripe, PayPal, etc.)
- MongoDB/PostgreSQL/MySQL (as per backend setup)

### Installation

Clone the repository:

```bash
git clone https://github.com/DonGuillotine/WhatsApp-Payment-Gateway.git
cd WhatsApp-Payment-Gateway
```

Install dependencies:

```bash
npm install
# or
yarn install
```

### Configuration

1. Copy the example configuration file and fill in your credentials:

```bash
cp .env.example .env
```

2. Set the following environment variables in `.env`:

- `SECRET_KEY` (required). Generate your own with `python -c "import secrets; print(secrets.token_hex(32))"` and add it to `.env` or your deployment environment.
- `WHATSAPP_APP_SECRET` (required to receive webhook events). Use the App Secret from your Meta app settings.
- `WEBHOOK_VERIFY_TOKEN`. Use the separate token you chose when setting up the WhatsApp webhook.
- `WHATSAPP_API_KEY`
- `PAYMENT_PROVIDER_API_KEY`
- `DB_URI`
- `ADMIN_EMAIL`
- ...and others as needed.

### Running the App

Start the backend server:

```bash
npm start
# or for development
npm run dev
```

## Usage

### Sending Payments

- Open WhatsApp and start a chat with the bot.
- Use the command: `!pay +1234567890 50 USD`
- Bot will reply with a payment link or confirmation.

### Receiving Payments

- Share your payment link via WhatsApp.
- Incoming payments trigger notifications and receipts.

### Transaction History

- Use the dashboard or WhatsApp command: `!history`
- View a summary of sent and received payments.

## Security

- All communication is encrypted (HTTPS/TLS).
- Payment provider tokens are securely stored.
- User authentication via WhatsApp phone numbers.
- Optionally supports 2FA and OTP.

## API Reference

See [`docs/API.md`](docs/API.md) for full API documentation.

Basic endpoints:

| Endpoint           | Method | Description                    |
|--------------------|--------|--------------------------------|
| `/api/pay`         | POST   | Initiate a payment             |
| `/api/history`     | GET    | Get transaction history        |
| `/api/webhook`     | POST   | Receive payment events         |

## Contributing

Contributions and suggestions are welcome!

1. Fork the repo
2. Create your feature branch (`git checkout -b feature/awesome-feature`)
3. Commit your changes (`git commit -am 'Add awesome feature'`)
4. Push to the branch (`git push origin feature/awesome-feature`)
5. Open a Pull Request

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for more details.

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE) for more information.

## Contact

- **Author:** [DonGuillotine](https://github.com/DonGuillotine)
- **Issues:** [GitHub Issues](https://github.com/DonGuillotine/WhatsApp-Payment-Gateway/issues)
- **Email:** infect3dlab@gmail.com
