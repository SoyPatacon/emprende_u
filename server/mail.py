"""Envío mediante Gmail API por HTTPS, sin depender de puertos SMTP."""
# Estas utilidades estándar construyen el mensaje MIME y las peticiones HTTP.
import base64
import json
import os
from email.message import EmailMessage
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from fastapi import HTTPException


def mail_ready():
    # Evita iniciar una recuperación si faltan credenciales o el dominio del enlace.
    return all(os.getenv(key) for key in ('GMAIL_CLIENT_ID', 'GMAIL_CLIENT_SECRET', 'GMAIL_REFRESH_TOKEN', 'GMAIL_SENDER', 'EU_PUBLIC_ORIGIN'))


def send_reset(email, token):
    origin = os.environ['EU_PUBLIC_ORIGIN'].rstrip('/')
    send_message(email, 'Recupera tu contraseña · Emprende U',
                 f'Abre este enlace para cambiar tu contraseña (vence en 30 minutos):\n\n{origin}/#reset/{token}\n\nSi no lo solicitaste, ignora este mensaje.')


def send_verification(email, token):
    origin = os.environ['EU_PUBLIC_ORIGIN'].rstrip('/')
    send_message(email, 'Confirma tu correo · Emprende U',
                 f'Confirma tu correo con este enlace de un solo uso (vence en 24 horas):\n\n{origin}/#verify/{token}\n\nSi no creaste esta cuenta, ignora este mensaje.')


def send_message(email, subject, body):
    """Intercambia el refresh token por acceso temporal y envía un mensaje."""
    message = EmailMessage()
    message['From'] = os.environ['GMAIL_SENDER']
    message['To'] = email
    message['Subject'] = subject
    message.set_content(body)
    try:
        # OAuth permite enviar correo sin guardar la contraseña de la cuenta de Gmail.
        payload = urlencode({'client_id':os.environ['GMAIL_CLIENT_ID'], 'client_secret':os.environ['GMAIL_CLIENT_SECRET'],
                             'refresh_token':os.environ['GMAIL_REFRESH_TOKEN'], 'grant_type':'refresh_token'}).encode()
        with urlopen(Request('https://oauth2.googleapis.com/token', data=payload), timeout=15) as res:
            access = json.load(res)['access_token']
        # Gmail recibe el mensaje MIME completo codificado como base64 apto para URLs.
        body = json.dumps({'raw':base64.urlsafe_b64encode(message.as_bytes()).decode()}).encode()
        req = Request('https://gmail.googleapis.com/gmail/v1/users/me/messages/send', data=body,
                      headers={'Authorization':'Bearer '+access, 'Content-Type':'application/json'})
        with urlopen(req, timeout=15):
            pass
    except Exception:
        # No se incluyen tokens ni respuestas privadas del proveedor en el error público.
        raise HTTPException(503, 'No pudimos enviar el correo. Inténtalo más tarde.') from None
