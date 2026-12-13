import re
from flask import render_template, request, redirect, url_for, flash
from models import db, Application
from routes.admin import admin_bp
from services.decorators import roles_required
from services import sheets
from services.mailer import send_email
from services.notify import (get_config, recipients, mail_configured, valid_emails,
                             all_application_rows, send_peak_email)
from services.settings import set_setting, delete_setting


def sheet_cfg():
    return sheets.make_config(get_config()["sheet_id"])


# ---------------------------------------------------
# صفحة الإشعارات وجوجل شيت (المدير والمطور)
# ---------------------------------------------------
@admin_bp.route("/notifications")
@roles_required("admin", "developer")
def notifications():
    cfg = get_config()
    return render_template(
        "admin/notifications.html", cfg=cfg,
        mail_ok=mail_configured(),
        to_list=recipients(cfg),
        sheet=sheets.status(sheets.make_config(cfg["sheet_id"])),
        pending=Application.query.filter_by(status="pending").count(),
    )


@admin_bp.route("/notifications/save", methods=["POST"])
@roles_required("admin", "developer")
def notifications_save():
    back = redirect(url_for("admin.notifications"))

    try:
        threshold = int(request.form.get("threshold", ""))
        interval = int(request.form.get("interval", ""))
    except ValueError:
        flash("الحد والمدة لازم يكونون أرقام", "error")
        return back
    if not 1 <= threshold <= 1000:
        flash("حد التنبيه لازم يكون بين 1 و 1000", "error")
        return back
    if not 5 <= interval <= 1440:
        flash("المدة بين الإيميلات لازم تكون بين 5 دقائق و 1440 (يوم)", "error")
        return back

    emails = request.form.get("notify_email", "").strip()
    if emails and not valid_emails(emails):
        flash("الإيميل غير صحيح. لو أكثر من إيميل افصليهم بفاصلة", "error")
        return back

    sheet_text = request.form.get("sheet_id", "").strip()
    match = re.search(r"/d/([A-Za-z0-9_-]+)", sheet_text)   # لو لصقتي الرابط كامل نطلع الرقم منه
    sheet_id = match.group(1) if match else sheet_text
    if sheet_id and not re.fullmatch(r"[A-Za-z0-9_-]{20,}", sheet_id):
        flash("رقم الشيت غير صحيح. الصقي رابط الشيت كامل أو الرقم اللي بين /d/ و /edit", "error")
        return back

    set_setting("alert_enabled", "1" if request.form.get("enabled") == "on" else "0")
    set_setting("alert_threshold", str(threshold))
    set_setting("alert_interval", str(interval))
    for key, value in (("notify_email", emails), ("sheet_id", sheet_id)):
        if value:
            set_setting(key, value)
        else:
            delete_setting(key)
    db.session.commit()
    flash("تم حفظ الإعدادات", "success")
    return back


@admin_bp.route("/notifications/test-email", methods=["POST"])
@roles_required("admin", "developer")
def notifications_test_email():
    to_list = recipients(get_config())
    if not to_list:
        flash("ما فيه إيميل للإشعار. اكتبي إيميل واحفظي أول", "error")
    else:
        ok = False
        for to in to_list:
            ok = send_email(to, "[تجربة] إيميل من موقع الروضة", "هذا إيميل تجريبي، لو وصلك فالإيميل شغّال.") or ok
        if ok:
            flash("تم إرسال إيميل تجريبي، شوفي صندوق الوارد (وبريد السبام)", "success")
        else:
            flash("الإيميل غير مفعّل أو فشل الإرسال. الرسالة انطبعت في التيرمينال، وتفاصيل التفعيل تحت.", "error")
    return redirect(url_for("admin.notifications"))


@admin_bp.route("/notifications/test-peak", methods=["POST"])
@roles_required("admin", "developer")
def notifications_test_peak():
    if send_peak_email(force=True):
        flash("تم إرسال تنبيه الذروة التجريبي", "success")
    else:
        flash("ما انرسل التنبيه (الإيميل غير مفعّل أو ما فيه مستلم). شوفي التيرمينال.", "error")
    return redirect(url_for("admin.notifications"))


def friendly_sheet_error(e):
    name = type(e).__name__
    if name == "SpreadsheetNotFound":
        return "ما لقيت الشيت. تأكدي من رقمه، وإنك شاركتيه مع إيميل حساب الخدمة (كمحرّر)."
    if name == "PermissionError" or "403" in str(e):
        return "ما عندي صلاحية على الشيت. شاركيه مع إيميل حساب الخدمة كـ Editor، وفعّلي Google Sheets API و Drive API."
    if isinstance(e, ImportError):
        return "مكتبة gspread غير مثبتة. شغّلي في التيرمينال: pip install gspread"
    if isinstance(e, FileNotFoundError):
        return "ما لقيت ملف credentials.json. حطيه بجانب app.py."
    return f"{name}: {str(e)[:200]}"


@admin_bp.route("/notifications/test-sheet", methods=["POST"])
@roles_required("admin", "developer")
def notifications_test_sheet():
    cfg = sheet_cfg()
    if not cfg["sheet_id"]:
        flash("اكتبي رقم الشيت واحفظي أول", "error")
        return redirect(url_for("admin.notifications"))
    try:
        title = sheets.test_connection(cfg)
        flash(f"الاتصال ناجح، الشيت: «{title}»", "success")
    except Exception as e:
        flash(friendly_sheet_error(e), "error")
    return redirect(url_for("admin.notifications"))


@admin_bp.route("/notifications/sync-sheet", methods=["POST"])
@roles_required("admin", "developer")
def notifications_sync_sheet():
    cfg = sheet_cfg()
    if not cfg["sheet_id"]:
        flash("اكتبي رقم الشيت واحفظي أول", "error")
        return redirect(url_for("admin.notifications"))
    try:
        updated, added = sheets.sync_all(cfg, all_application_rows())
        flash(f"تمت المزامنة: {added} طلب جديد أُضيف، و{updated} طلب تحدّث", "success")
    except Exception as e:
        flash(friendly_sheet_error(e), "error")
    return redirect(url_for("admin.notifications"))