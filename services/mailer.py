import os
import smtplib
import ssl
from email.message import EmailMessage


def send_email(to, subject, body):
    """يرسل إيميل. لو الإيميل غير مفعّل يطبع المحتوى في التيرمينال بدل الإرسال."""
    user = os.environ.get("MAIL_USERNAME")
    password = os.environ.get("MAIL_PASSWORD")

    if not user or not password:
        print("\n========== الإيميل غير مفعّل: هذا اللي كان بينرسل ==========")
        print("إلى:", to)
        print("العنوان:", subject)
        print(body)
        print("=============================================================\n")
        return False

    try:
        msg = EmailMessage()
        msg["From"] = user
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context()) as server:
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception as e:
        print("فشل إرسال الإيميل:", e)
        return False