import os

try:
    from dotenv import load_dotenv   # يقرأ ملف .env لو موجود
    load_dotenv()
except ImportError:
    pass

from flask import Flask, render_template, request, redirect, url_for, session
from markupsafe import Markup
from sqlalchemy import inspect, text
from werkzeug.exceptions import HTTPException
from flask_login import LoginManager, current_user
from config import Config
from models import db, User, Comment, Application, BugReport

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

# ---------------------------------------------------
# الأمان: حماية CSRF وترويسات الأمان (نسجّلها أول شي)
# ---------------------------------------------------
from services.security import init_security
init_security(app)

# ---------------------------------------------------
# إعداد نظام تسجيل الدخول
# ---------------------------------------------------
from services.i18n import t, loc, current_lang
from services.theme import build_theme
from services.errorlog import log_exception

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "auth.login"
login_manager.login_message = "msg_login_required"
login_manager.localize_callback = t


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------------------------------------------
# ربط ملفات الصفحات (Blueprints) والخدمات
# ---------------------------------------------------
from routes.auth import auth_bp
from routes.public import public_bp
from routes.registration import registration_bp
from routes.admin import admin_bp
import routes.admin_reports   # يضيف صفحات البلاغات على admin_bp (لازم قبل التسجيل)
import routes.admin_notifications   # صفحة الإشعارات وجوجل شيت (لازم قبل التسجيل)
from routes.admin_fees import admin_fees_bp
from routes.admin_comments import admin_comments_bp
from routes.admin_applications import admin_applications_bp
from routes.developer import developer_bp
from routes.developer_staff import developer_staff_bp
from routes.developer_errors import developer_errors_bp
from services.settings import get_settings

app.register_blueprint(auth_bp)
app.register_blueprint(public_bp)
app.register_blueprint(registration_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(admin_fees_bp)
app.register_blueprint(admin_comments_bp)
app.register_blueprint(admin_applications_bp)
app.register_blueprint(developer_bp)
app.register_blueprint(developer_staff_bp)
app.register_blueprint(developer_errors_bp)


# ---------------------------------------------------
# إنشاء الجداول + إضافة أي أعمدة جديدة لقاعدتك الحالية (بدون ما تضيع بياناتك)
# ---------------------------------------------------
def add_missing_columns(table, columns):
    existing = [c["name"] for c in inspect(db.engine).get_columns(table)]
    for name, definition in columns.items():
        if name not in existing:
            db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {definition}"))
    db.session.commit()


with app.app_context():
    db.create_all()
    add_missing_columns("users", {"must_change_password": "BOOLEAN DEFAULT 0"})
    add_missing_columns("applications", {
        "child_gender": "VARCHAR(10)",
        "interview_attendee": "VARCHAR(20) DEFAULT 'child_parent'",
        "interview_at": "DATETIME",
        "interview_notified_at": "DATETIME",
    })


# ---------------------------------------------------
# صفحات الأخطاء (الزائر ما يشوف أي تفاصيل تقنية)
# ---------------------------------------------------
ERRORS = {
    400: {"ar": ("الطلب غير صالح", "انتهت الجلسة أو الطلب غير صحيح. ارجع للصفحة السابقة وحدّثها ثم حاول مرة ثانية."),
          "en": ("Invalid request", "Your session expired or the request was invalid. Go back, refresh the page and try again.")},
    403: {"ar": ("ما عندك صلاحية", "ما عندك صلاحية لفتح هذه الصفحة."),
          "en": ("Access denied", "You do not have permission to open this page.")},
    404: {"ar": ("الصفحة غير موجودة", "الرابط غير صحيح أو الصفحة انحذفت."),
          "en": ("Page not found", "The link is incorrect or the page was removed.")},
    405: {"ar": ("الطلب غير مسموح", "هذا الطلب غير مسموح لهذه الصفحة."),
          "en": ("Method not allowed", "This request is not allowed for this page.")},
    413: {"ar": ("الملف كبير", "حجم الملف أكبر من المسموح."),
          "en": ("File too large", "The file is larger than allowed.")},
    500: {"ar": ("صار خطأ عندنا", "حصل خطأ غير متوقع، وتم تسجيله وبنصلحه. جرّب مرة ثانية بعد شوي."),
          "en": ("Something went wrong", "An unexpected error occurred. It was recorded and we will fix it. Please try again shortly.")},
}


def render_error(code):
    """نعرض الصفحة بدون قالب الموقع الأساسي، عشان لو القاعدة هي المعطّلة ما يتكرر الخطأ."""
    lang = session.get("lang", "ar")
    lang = lang if lang in ("ar", "en") else "ar"
    title, message = ERRORS.get(code, ERRORS[500])[lang]
    home = "الرئيسية" if lang == "ar" else "Home"
    html = app.jinja_env.get_template("errors/error.html").render(
        code=code, title=title, message=message, home=home, lang=lang)
    return html, code


@app.errorhandler(HTTPException)
def handle_http_error(e):
    code = e.code or 500
    if code >= 500:
        log_exception(e, code)
    return render_error(code)


@app.errorhandler(Exception)
def handle_unexpected_error(e):
    log_exception(e, 500)
    # أثناء التطوير نخلي صفحة تفاصيل الخطأ تظهر لك، وبعد الرفع (APP_DEBUG=0) تطلع صفحة مرتبة
    if app.debug:
        raise e
    return render_error(500)


# ---------------------------------------------------
# لو كلمة المرور مؤقتة: نجبره يغيّرها قبل أي شي ثاني
# ---------------------------------------------------
@app.before_request
def force_password_change():
    if current_user.is_authenticated and current_user.must_change_password:
        if request.endpoint not in ("auth.change_password", "auth.logout", "static"):
            return redirect(url_for("auth.change_password"))


# ---------------------------------------------------
# فلاتر لعرض الأرقام في القوالب
# ---------------------------------------------------
@app.template_filter("money")
def money(value):
    value = float(value or 0)
    return f"{value:,.0f}" if value == int(value) else f"{value:,.2f}"


@app.template_filter("plain")
def plain(value):
    value = float(value or 0)
    return str(int(value)) if value == int(value) else str(value)


# ---------------------------------------------------
# متغيرات تظهر في كل الصفحات
# ---------------------------------------------------
@app.context_processor
def inject_globals():
    comments = (Comment.query.filter_by(is_approved=True)
                .order_by(Comment.created_at.desc()).limit(10).all())
    settings = get_settings()
    lang = current_lang()
    theme_css, font_link = build_theme(settings)

    pending = 0
    pending_apps = 0
    reports_badge = 0
    if current_user.is_authenticated and current_user.role in ("admin", "developer"):
        pending = Comment.query.filter_by(is_approved=False).count()
        pending_apps = Application.query.filter_by(status="pending").count()
        if current_user.role == "developer":
            # المطور: البلاغات الجديدة
            reports_badge = BugReport.query.filter_by(status="open").count()
        else:
            # المدير: الردود الجديدة على بلاغاته
            reports_badge = BugReport.query.filter_by(
                user_id=current_user.id, reply_seen=False).count()

    def st(key):
        if lang == "en":
            return settings.get(key + "_en") or settings.get(key, "")
        return settings.get(key, "")

    return dict(ticker_comments=comments, s=settings,
                pending_comments=pending, pending_apps=pending_apps,
                reports_badge=reports_badge,
                theme_tag=Markup("<style>" + theme_css + "</style>"),
                font_link=font_link,
                lang=lang, t=t, loc=loc, st=st)


@app.route("/")
def home():
    return render_template("home.html")


# ---------------------------------------------------
# عامل تنبيه وقت الذروة: يشتغل مرة وحدة فقط
# (في وضع التطوير فلاسك يشغّل نسختين، فنختار النسخة الفعلية)
# ---------------------------------------------------
from services.notify import start_alert_worker
if os.environ.get("APP_DEBUG", "1") != "1" or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
    start_alert_worker(app)


if __name__ == "__main__":
    # محلياً: APP_DEBUG=1 (الافتراضي). بعد الرفع نحط APP_DEBUG=0 في .env
    app.run(debug=os.environ.get("APP_DEBUG", "1") == "1")