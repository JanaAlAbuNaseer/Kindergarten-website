from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
)

from models import db

from services.decorators import roles_required

from services.integration_settings import (
    DEFAULTS,
    SECRET_KEYS,
    set_setting,
    get_public_settings,
)

from services.integration_models import (
    IntegrationLog,
    IntegrationJob,
)

from services.google_integration import test_connection

from services.notification_service import send_smtp_email

from services.sync_service import (
    queue_existing_applications,
    process_sync_jobs,
)


developer_integrations_bp = Blueprint(
    "developer_integrations",
    __name__,
    url_prefix="/developer/integrations"
)


@developer_integrations_bp.route(
    "/",
    methods=["GET", "POST"]
)
@roles_required("developer")
def index():

    if request.method == "POST":

        try:

            for key in DEFAULTS:

                if key not in request.form:
                    continue

                value = request.form.get(
                    key,
                    ""
                ).strip()

                if key in SECRET_KEYS and not value:
                    continue

                set_setting(key, value)

            db.session.commit()

            flash(
                "تم حفظ إعدادات التكاملات",
                "success"
            )

        except Exception:

            db.session.rollback()

            flash(
                "تعذر حفظ الإعدادات. تحقق من إعداد التشفير.",
                "error"
            )

        return redirect(
            url_for("developer_integrations.index")
        )

    return render_template(
        "developer/integrations.html",
        values=get_public_settings()
    )


@developer_integrations_bp.route(
    "/test-google",
    methods=["POST"]
)
@roles_required("developer")
def test_google():

    try:

        name = test_connection()

        flash(
            f"تم الاتصال بنجاح: {name}",
            "success"
        )

    except Exception as error:

        flash(
            f"تعذر الاتصال: {type(error).__name__}",
            "error"
        )

    return redirect(
        url_for("developer_integrations.index")
    )


@developer_integrations_bp.route(
    "/test-email",
    methods=["POST"]
)
@roles_required("developer")
def test_email():

    try:

        send_smtp_email(
            "اختبار نظام تسجيل الروضة",
            "تم إرسال هذه الرسالة لاختبار إعدادات البريد الإلكتروني."
        )

        flash(
            "تم إرسال البريد التجريبي",
            "success"
        )

    except Exception as error:

        flash(
            f"تعذر إرسال البريد: {type(error).__name__}",
            "error"
        )

    return redirect(
        url_for("developer_integrations.index")
    )


@developer_integrations_bp.route(
    "/sync",
    methods=["POST"]
)
@roles_required("developer")
def sync():

    try:

        queue_existing_applications()

        process_sync_jobs()

        flash(
            "تمت جدولة الطلبات للمزامنة",
            "success"
        )

    except Exception:

        db.session.rollback()

        flash(
            "تعذرت المزامنة",
            "error"
        )

    return redirect(
        url_for("developer_integrations.index")
    )


@developer_integrations_bp.route("/logs")
@roles_required("developer")
def logs():

    rows = IntegrationLog.query.order_by(
        IntegrationLog.id.desc()
    ).limit(200).all()

    pending_count = IntegrationJob.query.filter_by(
        status="pending"
    ).count()

    completed_count = IntegrationJob.query.filter_by(
        status="completed"
    ).count()

    return render_template(
        "developer/integration_logs.html",
        rows=rows,
        pending_count=pending_count,
        completed_count=completed_count,
    )