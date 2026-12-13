import os
import re
import threading
import time
import traceback
from datetime import datetime, timedelta
from flask import current_app
from models import db, SiteSetting, User, Application, ErrorLog
from services.mailer import send_email
from services import sheets
from services.settings import set_setting

STATUS_LABELS = {
    "pending": "قيد المراجعة",
    "interview": "بانتظار المقابلة",
    "approved": "مقبول",
    "rejected": "مرفوض",
}
GENDER_LABELS = {"male": "ذكر", "female": "أنثى"}
EMAIL_RE = re.compile(r"^[^@\s,]+@[^@\s,]+\.[^@\s,]+$")


# ---------------------------------------------------
# الإعدادات (تتخزن في القاعدة، والمدير يغيّرها من صفحة الإشعارات)
# ---------------------------------------------------
def _get(key, default=""):
    row = SiteSetting.query.filter_by(key=key).first()
    return (row.value if row and row.value else default)


def _int(value, default):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def get_config():
    return {
        "enabled": _get("alert_enabled", "1") == "1",
        "threshold": _int(_get("alert_threshold"), 10),
        "interval": _int(_get("alert_interval"), 60),
        "notify_email": _get("notify_email") or os.environ.get("NOTIFY_EMAIL", ""),
        "sheet_id": _get("sheet_id") or os.environ.get("SHEET_ID", ""),
        "last_sent": _get("alert_last_sent"),
    }


def recipients(cfg):
    """إيميلات الروضة: اللي كتبها المدير، وإلا إيميلات حسابات المدراء."""
    if cfg["notify_email"]:
        return [e.strip() for e in cfg["notify_email"].split(",") if e.strip()]
    return [u.email for u in User.query.filter_by(role="admin").all()]


def mail_configured():
    return bool(os.environ.get("MAIL_USERNAME") and os.environ.get("MAIL_PASSWORD"))


def valid_emails(text):
    parts = [p.strip() for p in text.split(",") if p.strip()]
    return all(EMAIL_RE.match(p) for p in parts)


# ---------------------------------------------------
# تحويل الطلب لبيانات بسيطة (تنبني داخل الطلب، وتنستخدم في الخلفية)
# ---------------------------------------------------
def application_data(a):
    return {
        "id": a.id,
        "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "child_name": a.child_name,
        "birthdate": str(a.child_birthdate),
        "gender": GENDER_LABELS.get(a.child_gender, ""),
        "level": a.level.name_ar if a.level else "",
        "parent": f"{a.user.first_name} {a.user.last_name}",
        "phone": a.user.phone,
        "email": a.user.email,
        "notes": a.notes or "",
        "status": STATUS_LABELS.get(a.status, a.status),
        "interview_at": a.interview_at.strftime("%Y-%m-%d %H:%M") if a.interview_at else "",
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


# ---------------------------------------------------
# تشغيل في الخلفية (عشان ولي الأمر ما ينتظر الإيميل أو الشيت)
# أي فشل ينحفظ في سجل الأخطاء عند المطور، ولا يوقف التسجيل
# ---------------------------------------------------
def _log_background_error(app, name, error):
    try:
        with app.app_context():
            db.session.add(ErrorLog(
                status_code=0, error_type=type(error).__name__[:150],
                message=str(error)[:500],
                traceback="".join(traceback.format_exception(type(error), error, error.__traceback__))[-8000:],
                path=f"background:{name}", method="BG"))
            db.session.commit()
    except Exception:
        pass


def run_background(name, fn):
    app = current_app._get_current_object()

    def job():
        try:
            fn()
        except Exception as e:
            print(f"فشل المهمة الخلفية {name}: {e}")
            _log_background_error(app, name, e)

    threading.Thread(target=job, daemon=True).start()


# ---------------------------------------------------
# طلب جديد: إيميل للروضة + صف في جوجل شيت
# ---------------------------------------------------
def notify_new_application(a):
    data = application_data(a)
    cfg = get_config()
    to_list = recipients(cfg)
    sheet_cfg = sheets.make_config(cfg["sheet_id"])

    subject = f"طلب تسجيل جديد #{data['id']} - {data['created_at']}"
    body = (
        "وصل طلب تسجيل جديد\n\n"
        f"رقم الطلب: #{data['id']}\n"
        f"وقت الطلب: {data['created_at']}\n\n"
        f"الطفل: {data['child_name']}\n"
        f"تاريخ الميلاد: {data['birthdate']}\n"
        f"المرحلة: {data['level']}\n\n"
        f"ولي الأمر: {data['parent']}\n"
        f"الجوال: {data['phone']}\n"
        f"الإيميل: {data['email']}\n"
    )

    def send_mails():
        if not to_list:
            print("ما فيه إيميل للإشعار (أضيفي إيميل من صفحة الإشعارات)")
        for to in to_list:
            send_email(to, subject, body)

    run_background("new_application_email", send_mails)

    if sheets.is_configured(sheet_cfg):
        run_background("new_application_sheet", lambda: sheets.upsert(sheet_cfg, data))


def sync_application(a):
    """يحدّث صف الطلب في الشيت (بعد تغيير الحالة أو الموعد)."""
    cfg = get_config()
    sheet_cfg = sheets.make_config(cfg["sheet_id"])
    if not sheets.is_configured(sheet_cfg):
        return
    data = application_data(a)
    run_background("update_application_sheet", lambda: sheets.upsert(sheet_cfg, data))


def all_application_rows():
    items = Application.query.order_by(Application.id).all()
    return [application_data(a) for a in items]


# ---------------------------------------------------
# تنبيه وقت الذروة: إيميل دوري فقط لو الطلبات قيد المراجعة تجاوزت الحد
# ---------------------------------------------------
def build_peak_email(pending, cfg):
    oldest = (Application.query.filter_by(status="pending")
              .order_by(Application.created_at).first())
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    body = (
        f"عدد الطلبات قيد المراجعة الآن: {pending}\n"
        f"الوقت: {now}\n"
        f"حد التنبيه: {cfg['threshold']} طلب\n"
    )
    if oldest:
        body += f"أقدم طلب منتظر: #{oldest.id} بتاريخ {oldest.created_at.strftime('%Y-%m-%d %H:%M')}\n"
    body += "\nادخلي لوحة المدير ← إدارة الطلبات لمراجعتها."
    return f"تنبيه: {pending} طلب قيد المراجعة", body


def send_peak_email(force=False):
    """ترسل تنبيه الذروة. force=True للتجربة (تتجاهل الحد والمدة). ترجع True لو انرسل."""
    cfg = get_config()
    pending = Application.query.filter_by(status="pending").count()
    subject, body = build_peak_email(pending, cfg)
    if force:
        subject = "[تجربة] " + subject
    to_list = recipients(cfg)
    if not to_list:
        print("ما فيه إيميل للإشعار")
        return False
    ok = False
    for to in to_list:
        ok = send_email(to, subject, body) or ok
    return ok


def check_peak_alert(now=None):
    """تنفحص كل دقيقة. ترسل فقط لو: مفعّلة + العدد وصل الحد + مرّت المدة من آخر إرسال."""
    cfg = get_config()
    if not cfg["enabled"]:
        return False
    now = now or datetime.now()

    if cfg["last_sent"]:
        try:
            last = datetime.fromisoformat(cfg["last_sent"])
            if now - last < timedelta(minutes=cfg["interval"]):
                return False
        except ValueError:
            pass

    pending = Application.query.filter_by(status="pending").count()
    if pending < cfg["threshold"]:
        return False

    # نسجّل الوقت قبل الإرسال، عشان ما يتكرر لو فيه أكثر من عملية شغّالة
    set_setting("alert_last_sent", now.isoformat())
    db.session.commit()
    send_peak_email()
    return True


def start_alert_worker(app):
    """خيط في الخلفية يفحص التنبيه كل دقيقة. ما يحتاج مكتبات إضافية."""
    def loop():
        time.sleep(20)
        while True:
            try:
                with app.app_context():
                    check_peak_alert()
            except Exception as e:
                print("خطأ في فحص تنبيه الذروة:", e)
                _log_background_error(app, "peak_alert", e)
            time.sleep(60)

    threading.Thread(target=loop, daemon=True, name="peak-alert").start()