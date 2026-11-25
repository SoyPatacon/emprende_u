"""Gmail delivery through HTTPS (also works on hosts that block SMTP)."""
import base64
import json
import os
from email.message import EmailMessage
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from fastapi import HTTPException


def mail_ready():
    return all(os.getenv(key) for key in ('GMAIL_CLIENT_ID', 'GMAIL_CLIENT_SECRET', 'GMAIL_REFRESH_TOKEN', 'GMAIL_SENDER', 'EU_PUBLIC_ORIGIN'))


def send_reset(email, token):
    message = EmailMessage()
    message['From'] = os.environ['GMAIL_SENDER']
    message['To'] = email
    message['Subject'] = 'Recupera tu contraseña · Emprende U'
    origin = os.environ['EU_PUBLIC_ORIGIN'].rstrip('/')
    message.set_content(f'Abre este enlace para cambiar tu contraseña (vence en 30 minutos):\n\n{origin}/#reset/{token}\n\nSi no lo solicitaste, ignora este mensaje.')
    try:
        payload = urlencode({'client_id':os.environ['GMAIL_CLIENT_ID'], 'client_secret':os.environ['GMAIL_CLIENT_SECRET'],
                             'refresh_token':os.environ['GMAIL_REFRESH_TOKEN'], 'grant_type':'refresh_token'}).encode()
        with urlopen(Request('https://oauth2.googleapis.com/token', data=payload), timeout=15) as res:
            access = json.load(res)['access_token']
        body = json.dumps({'raw':base64.urlsafe_b64encode(message.as_bytes()).decode()}).encode()
        req = Request('https://gmail.googleapis.com/gmail/v1/users/me/messages/send', data=body,
                      headers={'Authorization':'Bearer '+access, 'Content-Type':'application/json'})
        with urlopen(req, timeout=15):
            pass
    except Exception:
        raise HTTPException(503, 'No pudimos enviar el correo. Inténtalo más tarde.') from None
