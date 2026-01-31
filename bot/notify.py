import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from twilio.rest import Client
import os
from dotenv import load_dotenv

# =========================
# EMAIL CONFIG
# =========================

# =========================
# TWILIO WHATSAPP CONFIG
# =========================

def send_email(subject, message):
    try:
        msg = MIMEMultipart()
        msg["From"] = os.getenv(' EMAIL_ADDRESS')
        msg["To"] = os.getenv('EMAIL_RECEIVER')
        msg["Subject"] = subject

        msg.attach(MIMEText(message, "plain"))

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(os.getenv(' EMAIL_ADDRESS'), os.getenv('EMAIL_RECEIVER'))
        server.send_message(msg)
        server.quit()

        print("📧 Email sent successfully")

    except Exception as e:
        print("❌ Email error:", e)


def notify_user(title, message):
    full_message = f"""
🚨 TRADE ALERT 🚨

{title}

{message}

Risk Reward: 1:2
Timeframe: 1H
Strategy: RSI + S/R + Fibonacci
"""

    print("🔔 Notification Triggered")

    send_email(title, full_message)