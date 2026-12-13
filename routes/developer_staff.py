from flask import Blueprint, render_template, request, redirect, url_for, flash
from werkzeug.security import generate_password_hash
from models import db, User
from services.decorators import roles_required
from services.passwords import generate_temp_password
from routes.auth import check_password_strength, is_valid_phone

developer_staff_bp = Blueprint("developer_staff", __name__, url_prefix="/developer")


def staff_list():
    return (User.query.filter(User.role.in_(["admin", "developer"]))
            .order_by(User.role, User.id).all())


# ---------------------------------------------------
# قائمة المدراء والمطورين
# ---------------------------------------------------
@developer_staff_bp.route("/staff")
@roles_required("developer")
def staff():
    return render_template("developer/staff.html", staff=staff_list(), creds=None)


# ---------------------------------------------------
# إنشاء حساب مدير
# ---------------------------------------------------
@developer_staff_bp.route("/staff/new", methods=["POST"])
@roles_required("developer")
def staff_new():
    first = request.form.get("first_name", "").strip()
    last = request.form.get("last_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    typed = request.form.get("password", "")
    must_change = request.form.get("must_change") == "on"

    if not all([first, last, email, phone]):
        flash("عبّي الاسم والإيميل والجوال", "error")
        return redirect(url_for("developer_staff.staff"))
    if not is_valid_phone(phone):
        flash("الجوال لازم يبدأ بـ 05 ويتكون من 10 أرقام", "error")
        return redirect(url_for("developer_staff.staff"))
    if User.query.filter_by(email=email).first():
        flash("هذا الإيميل مسجّل من قبل", "error")
        return redirect(url_for("developer_staff.staff"))

    if typed:
        if check_password_strength(typed):
            flash("كلمة المرور ضعيفة: لازم 8 خانات، حرف كبير، 3 صغيرة، 3 أرقام، ورمز", "error")
            return redirect(url_for("developer_staff.staff"))
        password = typed
    else:
        password = generate_temp_password()

    db.session.add(User(
        first_name=first, last_name=last, email=email, phone=phone,
        password_hash=generate_password_hash(password),
        role="admin", must_change_password=must_change,
    ))
    db.session.commit()

    # تنعرض مرة وحدة فقط هنا
    return render_template("developer/staff.html", staff=staff_list(),
                           creds={"email": email, "password": password, "must_change": must_change})


# ---------------------------------------------------
# تعيين كلمة مرور جديدة لمدير (نسيها مثلاً)
# ---------------------------------------------------
@developer_staff_bp.route("/staff/<int:user_id>/reset", methods=["POST"])
@roles_required("developer")
def staff_reset(user_id):
    user = db.get_or_404(User, user_id)
    if user.role != "admin":
        flash("هذي الصفحة لحسابات المدراء فقط. كلمة مرورك تغيّرينها من «تغيير كلمة المرور».", "error")
        return redirect(url_for("developer_staff.staff"))

    typed = request.form.get("password", "")
    must_change = request.form.get("must_change") == "on"

    if typed:
        if check_password_strength(typed):
            flash("كلمة المرور ضعيفة: لازم 8 خانات، حرف كبير، 3 صغيرة، 3 أرقام، ورمز", "error")
            return redirect(url_for("developer_staff.staff"))
        password = typed
    else:
        password = generate_temp_password()

    user.password_hash = generate_password_hash(password)
    user.must_change_password = must_change
    db.session.commit()

    return render_template("developer/staff.html", staff=staff_list(),
                           creds={"email": user.email, "password": password, "must_change": must_change})


# ---------------------------------------------------
# حذف حساب مدير
# ---------------------------------------------------
@developer_staff_bp.route("/staff/<int:user_id>/delete", methods=["POST"])
@roles_required("developer")
def staff_delete(user_id):
    user = db.get_or_404(User, user_id)
    if user.role != "admin":
        flash("ما يمدي حذف هذا الحساب من هنا", "error")
    else:
        db.session.delete(user)
        db.session.commit()
        flash("تم حذف حساب المدير", "success")
    return redirect(url_for("developer_staff.staff"))