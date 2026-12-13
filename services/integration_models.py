from datetime import datetime, timezone

from models import db


def utc_now():

    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


class IntegrationSetting(db.Model):

    __tablename__ = "integration_settings"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    key = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    value = db.Column(db.Text)

    encrypted = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now
    )


class RegistrationHistory(db.Model):

    __tablename__ = "registration_history"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    application_id = db.Column(
        db.Integer,
        index=True,
        nullable=False
    )

    event_type = db.Column(
        db.String(50),
        nullable=False
    )

    old_data = db.Column(db.Text)

    new_data = db.Column(db.Text)

    changes = db.Column(db.Text)

    actor_id = db.Column(db.Integer)

    actor_name = db.Column(db.String(150))

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        index=True
    )


class IntegrationJob(db.Model):

    __tablename__ = "integration_jobs"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    job_type = db.Column(
        db.String(50),
        nullable=False
    )

    event_key = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    application_id = db.Column(
        db.Integer,
        index=True
    )

    payload = db.Column(db.Text)

    status = db.Column(
        db.String(30),
        default="pending",
        index=True
    )

    attempts = db.Column(
        db.Integer,
        default=0
    )

    last_error = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime,
        default=utc_now
    )

    next_attempt_at = db.Column(
        db.DateTime,
        default=utc_now
    )

    completed_at = db.Column(db.DateTime)


class IntegrationLog(db.Model):

    __tablename__ = "integration_logs"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    service = db.Column(
        db.String(50),
        nullable=False
    )

    action = db.Column(
        db.String(100),
        nullable=False
    )

    status = db.Column(
        db.String(30),
        nullable=False
    )

    message = db.Column(db.Text)

    application_id = db.Column(db.Integer)

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        index=True
    )


class RegistrationNotification(db.Model):

    __tablename__ = "registration_notifications"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    application_id = db.Column(
        db.Integer,
        unique=True,
        nullable=False
    )

    status = db.Column(
        db.String(30),
        default="pending"
    )

    mode = db.Column(
        db.String(30),
        default="instant"
    )

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        index=True
    )

    sent_at = db.Column(db.DateTime)