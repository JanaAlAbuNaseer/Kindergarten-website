import os
from datetime import datetime
from flask import render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from models import db, BugReport, User
from routes.admin import admin_bp
from services.decorators import roles_required
from services.mailer import send_email

STATUS_LABELS = {
    "open": "جديد",
    "in_progress": "قيد المعالجة",
    "resolved": "تم الحل",
}
CATEGORY_LABELS = {
    "error": "خطأ في الموقع",
    "display": "مشكلة في الشكل أو العرض",
    "data": "بيانات غير صحيحة",
    "request": "طلب تعديل أو إضافة",
    "other": "أخرى",
}
PRIORITY_LABELS = {"normal": "عادي", "urgent": "عاجل"}


def developer_emails():
    """إيميل المطور: من NOTIFY_EMAIL لو موجود، وإلا من حسابات المطورين."""
    custom = os.environ.get("NOTIFY_EMAIL")
    if custom:
        return [custom]
    return [u.email for u in User.query.filter_by(role="developer").all()]


def own_or_developer(report):
    """المطور يشوف الكل، والمدير بلاغاته فقط."""
    if current_user.role != "developer" and report.user_id != current_user.id:
        abort(403)


# ---------------------------------------------------
# قائمة البلاغات + نموذج بلاغ جديد (للمدير)
# ---------------------------------------------------
@admin_bp.route("/reports")
@roles_required("admin", "developer")
def report_list():
    current = request.args.get("status", "")
    query = BugReport.query
    if current_user.role != "developer":
        query = query.filter_by(user_id=current_user.id)
    if current in STATUS_LABELS:
        query = query.filter_by(status=current)
    items = query.order_by(BugReport.created_at.desc()).all()

    base = BugReport.query
    if current_user.role != "developer":
        base = base.filter_by(user_id=current_user.id)
    counts = {s: base.filter_by(status=s).count() for s in STATUS_LABELS}

    return render_template("admin/reports.html", items=items, current=current,
                           counts=counts, total=sum(counts.values()),
                           statuses=STATUS_LABELS, categories=CATEGORY_LABELS,
                           priorities=PRIORITY_LABELS)


# ---------------------------------------------------
# رفع بلاغ جديد (المدير فقط)
# ---------------------------------------------------
@admin_bp.route("/reports/new", methods=["POST"])
@roles_required("admin")
def report_new():
    title = request.form.get("title", "").strip()[:150]
    description = request.form.get("description", "").strip()[:3000]
    page = request.form.get("page", "").strip()[:200]
    category = request.form.get("category", "error")
    priority = request.form.get("priority", "normal")

    if not title or not description:
        flash("اكتبي عنوان البلاغ ووصف المشكلة", "error")
        return redirect(url_for("admin.report_list"))
    if category not in CATEGORY_LABELS:
        category = "other"
    if priority not in PRIORITY_LABELS:
        priority = "normal"

    report = BugReport(user_id=current_user.id, title=title, description=description,
                       page=page, category=category, priority=priority)
    db.session.add(report)
    db.session.commit()

    # إيميل للمطور
    body = (
        f"بلاغ جديد #{report.id} من {current_user.first_name} {current_user.last_name}\n"
        f"الأهمية: {PRIORITY_LABELS[priority]}\n"
        f"النوع: {CATEGORY_LABELS[category]}\n"
        f"الصفحة: {page or '—'}\n"
        f"الوقت: {report.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"{title}\n\n{description}\n"
    )
    for email in developer_emails():
        send_email(email, f"[بلاغ #{report.id}] {title}", body)

    flash("وصل البلاغ للمطور، وتقدرين تتابعين حالته من هنا", "success")
    return redirect(url_for("admin.report_detail", report_id=report.id))


# ---------------------------------------------------
# تفاصيل بلاغ
# ---------------------------------------------------
@admin_bp.route("/reports/<int:report_id>")
@roles_required("admin", "developer")
def report_detail(report_id):
    r = db.get_or_404(BugReport, report_id)
    own_or_developer(r)

    # صاحب البلاغ فتح الصفحة: نعتبر الرد مقروء
    if r.user_id == current_user.id and not r.reply_seen:
        r.reply_seen = True
        db.session.commit()

    return render_template("admin/report_detail.html", r=r, statuses=STATUS_LABELS,
                           categories=CATEGORY_LABELS, priorities=PRIORITY_LABELS)


# ---------------------------------------------------
# رد المطور وتغيير الحالة (المطور فقط)
# ---------------------------------------------------
@admin_bp.route("/reports/<int:report_id>/update", methods=["POST"])
@roles_required("developer")
def report_update(report_id):
    r = db.get_or_404(BugReport, report_id)

    status = request.form.get("status", r.status)
    if status not in STATUS_LABELS:
        status = r.status
    reply = request.form.get("dev_reply", "").strip()[:3000]

    changed = (status != r.status) or (reply != (r.dev_reply or ""))
    r.status = status
    r.dev_reply = reply
    r.updated_at = datetime.now()
    if changed:
        r.reply_seen = False        # المدير بيشوف دائرة حمراء بالرد الجديد
    db.session.commit()

    if changed and r.user.email:
        body = (
            f"تحديث على بلاغك #{r.id}: {r.title}\n"
            f"الحالة الآن: {STATUS_LABELS[status]}\n"
        )
        if reply:
            body += f"\nرد المطور:\n{reply}\n"
        send_email(r.user.email, f"تحديث على بلاغك #{r.id}", body)

    flash("تم حفظ الرد والحالة", "success")
    return redirect(url_for("admin.report_detail", report_id=r.id))