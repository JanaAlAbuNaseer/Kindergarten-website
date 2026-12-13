import os

from models import db

from services import integration_models

from services.integration_hooks import (
    install_integration_hooks,
)

from services.scheduler import start_scheduler

from routes.developer_integrations import (
    developer_integrations_bp,
)


def setup_integrations(app):

    if app.extensions.get(
        "rawda_integrations_initialized"
    ):
        return

    app.register_blueprint(
        developer_integrations_bp
    )

    with app.app_context():

        db.create_all()

    install_integration_hooks()

    app.extensions[
        "rawda_integrations_initialized"
    ] = True


def setup_integration_scheduler(app):

    if app.extensions.get(
        "rawda_integration_scheduler"
    ):
        return

    if app.debug:

        if os.environ.get(
            "WERKZEUG_RUN_MAIN"
        ) != "true":
            return

    scheduler = start_scheduler(app)

    app.extensions[
        "rawda_integration_scheduler"
    ] = scheduler