from datetime import timedelta

from apscheduler.schedulers.background import BackgroundScheduler

from models import db, Application

from services.integration_models import (
    RegistrationNotification,
    IntegrationLog,
)

from services.registration_history import now_utc

from services.integration_settings import (
    enabled,
    integer_setting,
)

from services.sync_service import process_sync_jobs

from services.notification_service import (
    notification_mode,
    build_instant_message,
    build_digest_message,
    send_smtp_email,
    saudi_now,
)


def process_notifications():

    if not enabled("email_enabled"):
        return

    mode = notification_mode()

    if mode == "off":
        return

    pending = RegistrationNotification.query.filter_by(
        status="pending"
    ).order_by(
        RegistrationNotification.created_at
    ).all()

    if not pending:
        return

    if mode == "instant":

        for notification in pending:

            application = db.session.get(
                Application,
                notification.application_id
            )

            if application is None:
                continue

            try:

                subject, body = build_instant_message(
                    application
                )

                send_smtp_email(subject, body)

                notification.status = "sent"
                notification.sent_at = now_utc()
                notification.mode = "instant"

                db.session.add(
                    IntegrationLog(
                        service="email",
                        action="instant_notification",
                        status="success",
                        message="تم إرسال إشعار التسجيل",
                        application_id=application.id,
                    )
                )

                db.session.commit()

            except Exception as error:

                db.session.rollback()

                db.session.add(
                    IntegrationLog(
                        service="email",
                        action="instant_notification",
                        status="failed",
                        message=type(error).__name__,
                        application_id=application.id,
                    )
                )

                db.session.commit()

    elif mode == "digest":

        interval = integer_setting(
            "digest_interval_minutes",
            5,
            1440
        )

        oldest = pending[0].created_at

        if now_utc() < oldest + timedelta(minutes=interval):
            return

        end = saudi_now()

        start = end - timedelta(minutes=interval)

        try:

            subject, body = build_digest_message(
                start,
                end
            )

            send_smtp_email(subject, body)

            for notification in pending:

                notification.status = "sent"
                notification.sent_at = now_utc()
                notification.mode = "digest"

            db.session.add(
                IntegrationLog(
                    service="email",
                    action="digest_notification",
                    status="success",
                    message="تم إرسال التقرير المجمع",
                )
            )

            db.session.commit()

        except Exception as error:

            db.session.rollback()

            db.session.add(
                IntegrationLog(
                    service="email",
                    action="digest_notification",
                    status="failed",
                    message=type(error).__name__,
                )
            )

            db.session.commit()


def start_scheduler(app):

    scheduler = BackgroundScheduler(
        timezone="Asia/Riyadh"
    )

    def run_sync():

        with app.app_context():

            try:
                process_sync_jobs()

            except Exception:
                db.session.rollback()

            finally:
                db.session.remove()

    def run_notifications():

        with app.app_context():

            try:
                process_notifications()

            except Exception:
                db.session.rollback()

            finally:
                db.session.remove()

    scheduler.add_job(
        run_sync,
        "interval",
        seconds=60,
        id="registration_sync",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )

    scheduler.add_job(
        run_notifications,
        "interval",
        seconds=60,
        id="registration_notifications",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )

    scheduler.start()

    return scheduler