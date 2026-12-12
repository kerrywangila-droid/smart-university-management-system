import requests
import base64
from datetime import datetime
from decimal import Decimal
from django.conf import settings

def generate_access_token():
    consumer_key = settings.DARAJA_CONSUMER_KEY
    consumer_secret = settings.DARAJA_CONSUMER_SECRET
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"

    response = requests.get(api_url, auth=(consumer_key, consumer_secret))
    response.raise_for_status()
        
    return response.json()["access_token"]
def generate_password():
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    shortcode = settings.DARAJA_SHORTCODE
    passkey = settings.DARAJA_PASSKEY
    password_string= shortcode + passkey + timestamp
    password=base64.b64encode(password_string.encode()).decode("utf-8")
    return password, timestamp
def initiate_stk_push(phone_number, amount, account_reference, callback_url):
    access_token = generate_access_token()
    password, timestamp = generate_password()
    shortcode = settings.DARAJA_SHORTCODE
    amount_value = int(Decimal(str(amount)))
    
    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount_value,
        "PartyA": phone_number,
        "PartyB": shortcode,
        "PhoneNumber": phone_number,
        "CallBackURL": callback_url,
        "AccountReference": account_reference,
        "TransactionDesc": "University Fee Payment"
    }
    
    response = requests.post(api_url, json=payload, headers=headers)
    response.raise_for_status()
    
    return response.json()
        