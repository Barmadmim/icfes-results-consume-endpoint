# ruta/app/services/mailer.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from dotenv import load_dotenv

load_dotenv()

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
EMAIL_EMISOR = os.getenv("EMAIL_EMISOR")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")


def enviar_correo(destinatario, asunto, mensaje):
    try:
        msg = MIMEMultipart()
        msg["From"] = EMAIL_EMISOR
        msg["To"] = destinatario
        msg["Subject"] = asunto

        msg.attach(MIMEText(mensaje, "plain", "utf-8"))
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(EMAIL_EMISOR, EMAIL_PASSWORD)
            server.send_message(msg)
        print(f"📧 Correo enviado a {destinatario}")
    except Exception as e:
        print(f"⚠️ Error al enviar correo a {destinatario}: {e}")
