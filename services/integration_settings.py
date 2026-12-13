import os

from cryptography.fernet import Fernet

from models import db

from services.integration_models import (
    IntegrationSetting
)


DEFAULTS = {

    # مستودع البيانات

    "storage_enabled": "0",
    "storage_provider": "google",
    "spreadsheet_id": "",
    "spreadsheet_name": "مستودع تسجيل الروضة",

    "google_credentials": "",

    "microsoft_client_id": "",
    "microsoft_tenant_id": "common",
    "microsoft_client_secret": "",
    "microsoft_workbook_id": "",

    "auto_sync": "1",

    # البريد الإلكتروني

    "email_enabled": "0",
    "email_provider": "gmail",

    "sender_name": "نظام تسجيل الروضة",
    "sender_email": "",
    "recipient_email": "",

    "smtp_host": "",
    "smtp_port": "587",
    "smtp_username": "",
    "smtp_password": "",

    # الإشعارات

    "notification_mode": "smart",

    "peak_threshold": "5",
    "peak_window_minutes": "10",
    "digest_interval_minutes": "60",
    "quiet_minutes": "30",

    "send_empty_digest": "0",

    "timezone": "Asia/Riyadh",
}


SECRET_KEYS = {

    "google_credentials",
    "microsoft_client_secret",
    "smtp_password",

}


def get_cipher():

    key = os.environ.get(
        "INTEGRATION_ENCRYPTION_KEY"
    )

    if not key:

        raise RuntimeError(
            "لم يتم إعداد مفتاح تشفير التكاملات"
        )

    return Fernet(key.encode())


def get_setting(key):

    row = IntegrationSetting.query.filter_by(
        key=key
    ).first()

    if row is None:
        return DEFAULTS.get(key, "")

    value = row.value or ""

    if row.encrypted and value:

        return get_cipher().decrypt(
            value.encode()
        ).decode()

    return value


def set_setting(key, value):

    if key not in DEFAULTS:

        raise ValueError(
            "إعداد غير معروف"
        )

    row = IntegrationSetting.query.filter_by(
        key=key
    ).first()

    if row is None:

        row = IntegrationSetting(key=key)

        db.session.add(row)

    value = str(value or "")

    if key in SECRET_KEYS and value:

        row.value = get_cipher().encrypt(
            value.encode()
        ).decode()

        row.encrypted = True

    else:

        row.value = value
        row.encrypted = False


def get_public_settings():

    result = {}

    for key in DEFAULTS:

        if key in SECRET_KEYS:

            row = IntegrationSetting.query.filter_by(
                key=key
            ).first()

            result[key] = ""

            result[key + "_configured"] = bool(
                row and row.value
            )

        else:

            result[key] = get_setting(key)

    return result


def enabled(key):

    return get_setting(key) == "1"


def integer_setting(key, minimum, maximum):

    try:

        value = int(get_setting(key))

    except (ValueError, TypeError):

        value = int(DEFAULTS[key])

    return max(
        minimum,
        min(maximum, value)
    )