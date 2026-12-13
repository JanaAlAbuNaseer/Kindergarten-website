from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from models import db, Level, Application
from services.i18n import t
from services.settings import get_settings
from services.notify import notify_new_application

registration_bp = Blueprint("registration", __name__)


def active_levels():
    return (Level.query.filter_by(is_active=True)
            .order_by(Level.sort_order, Level.id).all())


# ---------------------------------------------------
# نموذج تسجيل الطفل (لازم تسجيل دخول)
# ---------------------------------------------------
@registration_bp.route("/register-child", methods=["GET", "POST"])
def register_child():
    # لو الروضة حطت رابط فورم خارجي: أي أحد يروح له مباشرة بدون تسجيل دخول
    external = get_settings().get("registration_form_url", "")
    if external:
        return redirect(external)

    # بدون رابط خارجي: تسجيل الموقع الداخلي ويحتاج تسجيل دخول
    if not current_user.is_authenticated:
        return current_app.login_manager.unauthorized()

    levels = active_levels()

    if request.method == "POST":
        form = {
            "level_id": request.form.get("level_id", ""),
            "child_name": request.form.get("child_name", "").strip()[:100],
            "child_birthdate": request.form.get("child_birthdate", ""),
            "child_gender": request.form.get("child_gender", ""),
            "notes": request.form.get("notes", "").strip()[:1000],
        }

        def fail(key):
            flash(t(key), "error")
            return render_template("register_child.html", levels=levels, form=form)

        level = next((l for l in levels if str(l.id) == form["level_id"]), None)
        if not level:
            return fail("msg_choose_level")

        if not form["child_name"]:
            return fail("msg_child_name")

        try:
            birth = datetime.strptime(form["child_birthdate"], "%Y-%m-%d").date()
        except ValueError:
            return fail("msg_child_birth")
        if birth >= date.today() or (date.today().year - birth.year) > 12:
            return fail("msg_child_birth")

        if form["child_gender"] not in ("male", "female"):
            return fail("msg_child_gender")

        # منع تكرار نفس الطلب وهو لسه تحت المعالجة
        duplicate = Application.query.filter(
            Application.user_id == current_user.id,
            Application.level_id == level.id,
            Application.child_name == form["child_name"],
            Application.child_birthdate == birth,
            Application.status.in_(["pending", "interview"]),
        ).first()
        if duplicate:
            return fail("msg_duplicate_app")

        app_row = Application(
            user_id=current_user.id,
            level_id=level.id,
            child_name=form["child_name"],
            child_birthdate=birth,
            child_gender=form["child_gender"],
            notes=form["notes"],
            status="pending",
        )
        db.session.add(app_row)
        db.session.commit()
        notify_new_application(app_row)   # إيميل للروضة + جوجل شيت (في الخلفية)
        return redirect(url_for("registration.done", app_id=app_row.id))

    return render_template("register_child.html", levels=levels, form={})


# ---------------------------------------------------
# صفحة التأكيد (صاحب الطلب فقط)
# ---------------------------------------------------
@registration_bp.route("/register-child/done/<int:app_id>")
@login_required
def done(app_id):
    app_row = db.get_or_404(Application, app_id)
    if app_row.user_id != current_user.id:
        return redirect(url_for("registration.my_applications"))
    return render_template("register_done.html", a=app_row)


# ---------------------------------------------------
# طلباتي
# ---------------------------------------------------
@registration_bp.route("/my-applications")
@login_required
def my_applications():
    items = (Application.query.filter_by(user_id=current_user.id)
             .order_by(Application.created_at.desc()).all())
    return render_template("my_applications.html", items=items)