from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Application
from services.decorators import roles_required
from services.mailer import send_email
from services.settings import get_settings
from services.notify import sync_application

admin_applications_bp = Blueprint("admin_applications", __name__, url_prefix="/admin")

STATUS_LABELS = {
    "pending": "قيد المراجعة",
    "interview": "بانتظار المقابلة",
    "approved": "مقبول",
    "rejected": "مرفوض",
}


# ---------------------------------------------------
# قائمة الطلبات (المدير والمطور يشوفونها)
# ---------------------------------------------------
@admin_applications_bp.route("/applications")
@roles_required("admin", "developer")
def applications():
    current = request.args.get("status", "")
    query = Application.query
    if current in STATUS_LABELS:
        query = query.filter_by(status=current)
    items = query.order_by(Application.created_at.desc()).all()

    counts = {s: Application.query.filter_by(status=s).count() for s in STATUS_LABELS}
    return render_template("admin/applications.html", items=items, current=current,
                           labels=STATUS_LABELS, counts=counts, total=sum(counts.values()))


# ---------------------------------------------------
# تفاصيل طلب
# ---------------------------------------------------
@admin_applications_bp.route("/applications/<int:app_id>")
@roles_required("admin", "developer")
def application_detail(app_id):
    a = db.get_or_404(Application, app_id)
    return render_template("admin/application_detail.html", a=a, labels=STATUS_LABELS)


# ---------------------------------------------------
# تحديث الحالة وموعد المقابلة (المدير فقط)
# ---------------------------------------------------
@admin_applications_bp.route("/applications/<int:app_id>/update", methods=["POST"])
@roles_required("admin")
def application_update(app_id):
    a = db.get_or_404(Application, app_id)

    status = request.form.get("status", a.status)
    if status not in STATUS_LABELS:
        status = a.status

    when_text = request.form.get("interview_at", "").strip()
    if when_text:
        try:
            a.interview_at = datetime.strptime(when_text, "%Y-%m-%dT%H:%M")
            # لو حدد موعد والطلب لسه قيد المراجعة، ننقله تلقائياً لمرحلة المقابلة
            if status == "pending":
                status = "interview"
        except ValueError:
            flash("صيغة الموعد غير صحيحة", "error")
            return redirect(url_for("admin_applications.application_detail", app_id=a.id))
    else:
        a.interview_at = None

    a.status = status
    db.session.commit()
    sync_application(a)   # تحديث الصف في جوجل شيت
    flash("تم حفظ التعديلات", "success")
    return redirect(url_for("admin_applications.application_detail", app_id=a.id))


# ---------------------------------------------------
# إرسال إشعار المقابلة لولي الأمر بالإيميل (المدير فقط)
# ---------------------------------------------------
@admin_applications_bp.route("/applications/<int:app_id>/notify", methods=["POST"])
@roles_required("admin")
def application_notify(app_id):
    a = db.get_or_404(Application, app_id)
    back = redirect(url_for("admin_applications.application_detail", app_id=a.id))

    if not a.interview_at:
        flash("حددي موعد المقابلة واحفظيه أول، ثم أرسلي الإشعار", "error")
        return back

    extra = request.form.get("details", "").strip()[:1000]
    settings = get_settings()
    when = a.interview_at.strftime("%Y-%m-%d  %H:%M")
    parent = a.user

    body = (
        f"السلام عليكم {parent.first_name}،\n\n"
        f"بخصوص طلب تسجيل الطفل/ة {a.child_name} (رقم الطلب #{a.id}).\n"
        f"المقابلة الشخصية إلزامية قبل القبول، وموعدها:\n{when}\n"
    )
    if extra:
        body += f"\nتفاصيل المقابلة:\n{extra}\n"
    body += f"\nمع التحية،\n{settings['school_name']}\n"

    body += (
        "\n----------------------------------------\n\n"
        f"Dear {parent.first_name},\n\n"
        f"Regarding the registration request for {a.child_name} (request #{a.id}).\n"
        f"A personal interview is required before admission. Date and time:\n{when}\n"
    )
    if extra:
        body += f"\nInterview details:\n{extra}\n"
    body += f"\nKind regards,\n{settings['school_name_en']}\n"

    sent = send_email(parent.email, f"موعد المقابلة | Interview schedule - #{a.id}", body)

    if sent:
        a.interview_notified_at = datetime.now()
        db.session.commit()
        sync_application(a)
        flash("تم إرسال إشعار المقابلة لولي الأمر", "success")
    else:
        flash("الإيميل غير مفعّل بعد، الرسالة انطبعت في التيرمينال بدل الإرسال", "error")
    return back