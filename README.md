# WhatsApp Payment Gateway Demo

![License](https://img.shields.io/badge/license-MIT-blue.svg)

An independent portfolio demo of a tax help and payment bot for WhatsApp. Use sample tax details and Flutterwave sandbox payments only.

## What the demo shows

- A WhatsApp menu with tax FAQs and a Tax Identification Number (TIN) check that uses sample records.
- A fixed-amount checkout hosted by Flutterwave, with a WhatsApp message after the demo payment is confirmed.
- A Flask backend that checks Meta's webhook signatures and verifies payment details with Flutterwave before confirming a payment.

## Run the demo

Clone the repo and install the Python packages.

```bash
git clone https://github.com/DonGuillotine/WhatsApp-Payment-Gateway.git
cd WhatsApp-Payment-Gateway
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add the variables below. Keep real credentials in your environment or local `.env` file.

- `SECRET_KEY`. Generate a Flask key with `python -c "import secrets; print(secrets.token_hex(32))"`.
- `WHATSAPP_APP_SECRET`. Use the App Secret from your Meta test app to check incoming event signatures.
- `WEBHOOK_VERIFY_TOKEN`. Use the separate token you chose when setting up the webhook in Meta.
- `WHATSAPP_TOKEN_PART1`, `WHATSAPP_TOKEN_PART2`, and `WHATSAPP_PHONE_ID`. Use your WhatsApp test access token and test phone number ID. You can put the whole token in `WHATSAPP_TOKEN_PART1` and leave `WHATSAPP_TOKEN_PART2` empty.
- `FLUTTERWAVE_PUBLIC_KEY` and `FLUTTERWAVE_SECRET_KEY`. Use sandbox keys.
- `FLUTTERWAVE_REDIRECT_URL`. Point Flutterwave to your app's `/payment/callback` URL.

Run `python app.py`. Configure Meta to send webhook events to your app's `/webhook` URL. The app uses SQLite by default.

## Try the demo

1. Say `hello` to open the demo menu.
2. Choose `B` to check a sample TIN or `L` to read the tax FAQs.
3. Choose `H` and type `PROCEED` to open the demo checkout. Use Flutterwave test payment details.

For actual tax services, use the relevant government portal.

## Contributing

Contributions and suggestions are welcome!

1. Fork the repo
2. Create your feature branch (`git checkout -b feature/awesome-feature`)
3. Commit your changes (`git commit -am 'Add awesome feature'`)
4. Push to the branch (`git push origin feature/awesome-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License. See [`LICENSE`](LICENSE) for more information.

## Contact

- **Author:** [DonGuillotine](https://github.com/DonGuillotine)
- **Issues:** [GitHub Issues](https://github.com/DonGuillotine/WhatsApp-Payment-Gateway/issues)
- **Email:** infect3dlab@gmail.com
