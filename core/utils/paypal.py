from django.conf import settings
import requests
import logging
import uuid

logger = logging.getLogger(__name__)

class PayPalClient:
    def __init__(self):
        self.client_id = settings.PAYPAL_CLIENT_ID
        self.client_secret = settings.PAYPAL_CLIENT_SECRET
        self.base_url = (
            "https://api.sandbox.paypal.com"
            if settings.PAYPAL_MODE == "sandbox"
            else "https://api.paypal.com"
        )

    def get_access_token(self):
        """Get an access token from PayPal."""
        url = f"{self.base_url}/v1/oauth2/token"
        headers = {
            "Accept": "application/json",
            "Accept-Language": "en_US",
        }
        data = {"grant_type": "client_credentials"}

        try:
            response = requests.post(
                url,
                headers=headers,
                data=data,
                auth=(self.client_id, self.client_secret),
                timeout=10
            )
            response.raise_for_status()
            access_token = response.json().get("access_token")
            logger.debug(f"Access Token: {access_token}")
            return access_token
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get access token: {e}")
            return None

    def create_payout(self, recipient_email, amount, currency="USD"):
        """Create a payout using the PayPal Payouts REST API."""
        if currency != "USD":
            logger.warning("Payouts may require USD for US accounts. Overriding currency.")
            currency = "USD"

        access_token = self.get_access_token()
        if not access_token:
            return {"error": "Authentication failed"}

        url = f"{self.base_url}/v1/payments/payouts"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }
        body = {
            "sender_batch_header": {
                "sender_batch_id": f"batch_{uuid.uuid4().hex}",
                "email_subject": "Payout from MyApp",
            },
            "items": [{
                "recipient_type": "EMAIL",
                "receiver": recipient_email,
                "amount": {"value": f"{amount:.2f}", "currency": currency},
                "note": "Thank you!",
            }],
        }

        try:
            response = requests.post(url, headers=headers, json=body)
            logger.debug(f"PayPal Payout Request: {body}")
            logger.debug(f"PayPal Payout Response: {response.status_code} - {response.text}")
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"PayPal Payout Failed: {str(e)}")
            return {"error": response.text if response else str(e)}
