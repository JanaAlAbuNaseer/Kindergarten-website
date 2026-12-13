from datetime import timedelta

from models import db, Application

from services.integration_models import (
    RegistrationHistory,
    IntegrationJob,
    IntegrationLog,
)

from services.registration_history import (
    application_snapshot,
    get_changes,
    to_json,
    from_json,
    now_utc,
)

from services.integration_settings import (
    enabled,
    get_setting,
)

from services.google_integration import (
    upsert_row,
)


APPLICATION_HEADERS = [
    "رقم الطلب",
    "تاريخ التسجيل",
    "يوم التسجيل",
    "وقت التسجيل",
    "اسم الطفل",
    "تاريخ الميلاد",
    "الجنس",
    "الملاحظات",
    "رقم ولي الأمر",
    "اسم ولي الأمر",
    "اسم العائلة",
    "البريد الإلكتروني",
    "رقم الجوال",
    "رقم المستوى",
    "المستوى بالعربي",
    "المستوى بالإنجليزي",
    "رمز الحالة",
    "الحالة",
    "موعد المقابلة",
    "وقت إشعار المقابلة",
]


HISTORY_HEADERS = [
    "رقم الحدث",
    "رقم الطلب",
    "نوع العملية",
    "البيانات السابقة",
    "البيانات الجديدة",
    "التعديلات",
    "المسؤول",
    "وقت العملية UTC",
]


def write_log(
    service,
    action,
    status,
    message="",
    application_id=None
):

    db.session.add(
        IntegrationLog(
            service=service,
            action=action,
            status=status,
            message=message,
            application_id=application_id,
        )
    )


def record_application(
    application,
    before=None,
    actor=None,
    event_type="updated"
):

    after = application_snapshot(
        application
    )

    changes = get_changes(
        before,
        after
    )

    if event_type == "updated" and not changes:
        return

    history = RegistrationHistory(

        application_id=application.id,

        event_type=event_type,

        old_data=to_json(before or {}),

        new_data=to_json(after),

        changes=to_json(changes),

        actor_id=actor.id if actor else None,

        actor_name=(
            f"{actor.first_name} {actor.last_name}"
            if actor
            else "النظام"
        ),

    )

    db.session.add(history)

    db.session.flush()

    db.session.add(
        IntegrationJob(

            job_type="storage_sync",

            event_key=f"history-{history.id}",

            application_id=application.id,

            payload=to_json({
                "history_id": history.id
            }),

        )
    )


def sync_application(application):

    snapshot = application_snapshot(
        application
    )

    values = list(snapshot.values())

    upsert_row(
        "طلبات التسجيل",
        APPLICATION_HEADERS,
        values
    )


def sync_history(history):

    values = [

        history.id,

        history.application_id,

        history.event_type,

        history.old_data,

        history.new_data,

        history.changes,

        history.actor_name,

        history.created_at.isoformat(),

    ]

    upsert_row(
        "سجل التعديلات",
        HISTORY_HEADERS,
        values
    )


def queue_existing_applications():

    for application in Application.query.all():

        existing = RegistrationHistory.query.filter_by(
            application_id=application.id
        ).first()

        if not existing:

            record_application(
                application,
                event_type="initial_snapshot"
            )

    db.session.commit()


def process_sync_jobs():

    if not enabled("storage_enabled"):
        return

    if not enabled("auto_sync"):
        return

    if get_setting("storage_provider") != "google":
        return

    jobs = IntegrationJob.query.filter(

        IntegrationJob.job_type == "storage_sync",

        IntegrationJob.status == "pending",

        IntegrationJob.next_attempt_at <= now_utc()

    ).order_by(
        IntegrationJob.id
    ).limit(20).all()

    for job in jobs:

        try:

            payload = from_json(
                job.payload
            )

            history = db.session.get(
                RegistrationHistory,
                payload["history_id"]
            )

            application = db.session.get(
                Application,
                job.application_id
            )

            if application:

                sync_application(
                    application
                )

            if history:

                sync_history(history)

            job.status = "completed"

            job.completed_at = now_utc()

            job.last_error = None

            write_log(
                "google",
                "sync",
                "success",
                "تمت المزامنة",
                job.application_id
            )

        except Exception as error:

            job.attempts += 1

            job.last_error = type(error).__name__

            delay = min(
                60,
                2 ** min(job.attempts, 6)
            )

            job.next_attempt_at = (
                now_utc()
                + timedelta(minutes=delay)
            )

            write_log(
                "google",
                "sync",
                "failed",
                type(error).__name__,
                job.application_id
            )

        db.session.commit()