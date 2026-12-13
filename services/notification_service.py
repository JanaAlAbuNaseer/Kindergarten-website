from datetime import datetime, timedelta
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import smtplib
import ssl

from models import Application

from services.integration_settings import (
    get_setting,
    enabled,
    integer_setting,
)


SAUDI_TZ = ZoneInfo("Asia/Riyadh")

DAYS = [
    "الاثنين",
    "الثلاثاء",
    "الأربعاء",
    "الخميس",
    "الجمعة",
    "السبت",
    "الأحد",
]


def saudi_now():

    return datetime.now(
        SAUDI_TZ
    ).replace(tzinfo=None)


def is_peak():

    threshold = integer_setting(
        "peak_threshold",
        1,
        1000
    )

    minutes = integer_setting(
        "peak_window_minutes",
        1,
        1440
    )

    since = saudi_now() - timedelta(
        minutes=minutes
    )

    count = Application.query.filter(
        Application.created_at >= since
    ).count()

    return count >= threshold


def notification_mode():

    if not enabled("email_enabled"):
        return "off"

    mode = get_setting(
        "notification_mode"
    )

    if mode == "smart":

        return (
            "digest"
            if is_peak()
            else "instant"
        )

    return mode


def build_instant_message(application):

    created = application.created_at

    subject = (
        f"طلب تسجيل جديد – رقم {application.id}"
    )

    body = (
        "السلام عليكم ورحمة الله وبركاته،\n\n"

        "تم استقبال طلب تسجيل جديد "
        "عبر الموقع الإلكتروني للروضة.\n\n"

        f"رقم الطلب: {application.id}\n"

        f"التاريخ: {created:%Y-%m-%d}\n"

        f"اليوم: {DAYS[created.weekday()]}\n"

        f"الوقت: {created:%H:%M:%S}\n\n"

        "يرجى الدخول إلى لوحة الإدارة "
        "لمراجعة الطلب.\n\n"

        "نظام التسجيل الإلكتروني للروضة\n"

        "هذه رسالة آلية."
    )

    return subject, body


def build_digest_message(start, end):

    applications = Application.query.filter(

        Application.created_at >= start,

        Application.created_at < end

    ).all()

    total = len(applications)

    pending = sum(
        a.status == "pending"
        for a in applications
    )

    reviewed = total - pending

    accumulated = Application.query.filter_by(
        status="pending"
    ).count()

    subject = "التقرير المجمع لطلبات التسجيل"

    body = (
        "السلام عليكم ورحمة الله وبركاته،\n\n"

        "إليكم ملخص طلبات التسجيل.\n\n"

        f"بداية الفترة: {start:%Y-%m-%d %H:%M}\n"

        f"نهاية الفترة: {end:%Y-%m-%d %H:%M}\n"

        f"عدد الطلبات الجديدة: {total}\n"

        f"الطلبات الجديدة التي تمت مراجعتها: {reviewed}\n"

        f"الطلبات الجديدة غير المراجعة: {pending}\n"

        f"إجمالي الطلبات بانتظار المراجعة: {accumulated}\n\n"

        "يرجى الدخول إلى لوحة الإدارة "
        "لمتابعة الطلبات.\n\n"

        "نظام التسجيل الإلكتروني للروضة\n"

        "هذه رسالة آلية."
    )

    return subject, body


def send_smtp_email(subject, body):

    if not enabled("email_enabled"):

        raise RuntimeError(
            "الإشعارات البريدية معطلة"
        )

    provider = get_setting(
        "email_provider"
    )

    sender = get_setting(
        "sender_email"
    )

    recipient = get_setting(
        "recipient_email"
    )

    username = (
        get_setting("smtp_username")
        or sender
    )

    password = get_setting(
        "smtp_password"
    )

    if provider == "gmail":

        host = "smtp.gmail.com"
        port = 587

    elif provider == "smtp":

        host = get_setting(
            "smtp_host"
        )

        port = integer_setting(
            "smtp_port",
            1,
            65535
        )

    else:

        raise RuntimeError(
            "هذا المزود يحتاج إعداد مصادقة OAuth"
        )

    if not all([
        sender,
        recipient,
        host,
        username,
        password
    ]):

        raise RuntimeError(
            "بيانات البريد الإلكتروني غير مكتملة"
        )

    message = EmailMessage()

    message["From"] = sender

    message["To"] = recipient

    message["Subject"] = subject

    message.set_content(body)

    context = ssl.create_default_context()

    if port == 465:

        with smtplib.SMTP_SSL(
            host,
            port,
            timeout=30,
            context=context
        ) as server:

            server.login(
                username,
                password
            )

            server.send_message(message)

    else:

        with smtplib.SMTP(
            host,
            port,
            timeout=30
        ) as server:

            server.ehlo()

            server.starttls(
                context=context
            )

            server.ehlo()

            server.login(
                username,
                password
            )

            server.send_message(message)

    return True