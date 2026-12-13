import json

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from models import db, Application


SAUDI_TZ = ZoneInfo("Asia/Riyadh")

DAYS_AR = [
    "الاثنين",
    "الثلاثاء",
    "الأربعاء",
    "الخميس",
    "الجمعة",
    "السبت",
    "الأحد",
]

STATUS_LABELS = {
    "pending": "قيد المراجعة",
    "interview": "بانتظار المقابلة",
    "approved": "مقبول",
    "rejected": "مرفوض",
}


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def now_saudi():
    return datetime.now(SAUDI_TZ)


def date_parts(value):

    if not value:
        return "", "", ""

    if value.tzinfo is not None:
        value = value.astimezone(SAUDI_TZ)

    return (
        value.strftime("%Y-%m-%d"),
        DAYS_AR[value.weekday()],
        value.strftime("%H:%M:%S"),
    )


def format_value(value):

    if value is None:
        return ""

    if hasattr(value, "isoformat"):
        return value.isoformat()

    return value


def application_snapshot(application):

    parent = application.user
    level = application.level

    registration_date, registration_day, registration_time = (
        date_parts(application.created_at)
    )

    return {
        "request_id": application.id,
        "registration_date": registration_date,
        "registration_day": registration_day,
        "registration_time": registration_time,

        "child_name": application.child_name,
        "child_birthdate": format_value(
            application.child_birthdate
        ),
        "child_gender": application.child_gender,
        "notes": application.notes or "",

        "parent_id": application.user_id,
        "parent_first_name": parent.first_name if parent else "",
        "parent_last_name": parent.last_name if parent else "",
        "parent_email": parent.email if parent else "",
        "parent_phone": parent.phone if parent else "",

        "level_id": application.level_id,
        "level_name_ar": level.name_ar if level else "",
        "level_name_en": level.name_en if level else "",

        "status": application.status,
        "status_ar": STATUS_LABELS.get(
            application.status,
            application.status
        ),

        "interview_at": format_value(
            application.interview_at
        ),

        "interview_notified_at": format_value(
            application.interview_notified_at
        ),
    }


def get_changes(before, after):

    before = before or {}
    after = after or {}

    changes = {}

    for key in sorted(set(before) | set(after)):

        old_value = before.get(key)
        new_value = after.get(key)

        if old_value != new_value:

            changes[key] = {
                "old": old_value,
                "new": new_value,
            }

    return changes


def to_json(value):

    return json.dumps(
        value,
        ensure_ascii=False,
        default=str
    )


def from_json(value):

    if not value:
        return {}

    return json.loads(value)