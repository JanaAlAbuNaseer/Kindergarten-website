from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from models import Application

from services.integration_models import (
    RegistrationNotification,
)

from services.registration_history import (
    application_snapshot,
    format_value,
)

from services.sync_service import record_application


def install_integration_hooks():

    if getattr(
        Session,
        "_rawda_integration_hooks",
        False
    ):
        return

    Session._rawda_integration_hooks = True

    @event.listens_for(Session, "before_flush")
    def capture_changes(session, flush_context, instances):

        events = session.info.setdefault(
            "registration_events",
            []
        )

        for application in list(session.new):

            if isinstance(application, Application):

                events.append({
                    "application": application,
                    "before": {},
                    "type": "created",
                })

        for application in list(session.dirty):

            if not isinstance(application, Application):
                continue

            if not session.is_modified(
                application,
                include_collections=False
            ):
                continue

            before = application_snapshot(application)

            state = inspect(application)

            for attribute in state.mapper.column_attrs:

                key = attribute.key

                history = state.attrs[key].history

                if history.has_changes() and history.deleted:

                    if key in before:

                        before[key] = format_value(
                            history.deleted[0]
                        )

            events.append({
                "application": application,
                "before": before,
                "type": "updated",
            })

    @event.listens_for(Session, "after_flush_postexec")
    def save_registration_events(session, flush_context):

        events = session.info.pop(
            "registration_events",
            []
        )

        for item in events:

            application = item["application"]

            record_application(
                application,
                before=item["before"],
                event_type=item["type"]
            )

            if item["type"] == "created":

                session.add(
                    RegistrationNotification(
                        application_id=application.id,
                        status="pending",
                    )
                )

    @event.listens_for(Session, "after_rollback")
    def clear_registration_events(session):

        session.info.pop(
            "registration_events",
            None
        )