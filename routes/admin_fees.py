from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Level, Discount, PaymentMethod, Application
from services.decorators import roles_required
from services.pricing import is_running

admin_fees_bp = Blueprint("admin_fees", __name__, url_prefix="/admin")


# ---------------------------------------------------
# دوال مساعدة لقراءة الأرقام والتواريخ
# ---------------------------------------------------
def to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def to_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------
# صفحة إدارة الرسوم (المدير والمطور يشوفونها)
# ---------------------------------------------------
@admin_fees_bp.route("/fees")
@roles_required("admin", "developer")
def fees():
    levels = Level.query.order_by(Level.sort_order, Level.id).all()
    discounts = Discount.query.order_by(Discount.id.desc()).all()
    payments = PaymentMethod.query.order_by(PaymentMethod.sort_order, PaymentMethod.id).all()
    running_ids = {d.id for d in discounts if is_running(d)}
    return render_template("admin/fees.html", levels=levels, discounts=discounts,
                           payments=payments, running_ids=running_ids)


# ===================================================
# المراحل
# ===================================================
def read_level():
    return {
        "name_ar": request.form.get("name_ar", "").strip(),
        "name_en": request.form.get("name_en", "").strip(),
        "fee": request.form.get("fee", "").strip(),
        "sort_order": to_int(request.form.get("sort_order")),
        "is_active": request.form.get("is_active") == "on",
    }


def check_level(data):
    """ترجع رسالة خطأ أو None."""
    if not data["name_ar"]:
        return "اسم المرحلة بالعربي مطلوب"
    fee = to_float(data["fee"])
    if fee is None or fee < 0:
        return "اكتبي رسوم صحيحة (رقم صفر أو أكبر)"
    return None


@admin_fees_bp.route("/levels/new", methods=["GET", "POST"])
@roles_required("admin")
def level_new():
    if request.method == "POST":
        data = read_level()
        error = check_level(data)
        if error:
            flash(error, "error")
            return render_template("admin/level_form.html", level=None, form=data)
        db.session.add(Level(
            name_ar=data["name_ar"],
            name_en=data["name_en"] or data["name_ar"],
            fee=float(data["fee"]),
            sort_order=data["sort_order"],
            is_active=data["is_active"],
        ))
        db.session.commit()
        flash("تمت إضافة المرحلة", "success")
        return redirect(url_for("admin_fees.fees"))
    return render_template("admin/level_form.html", level=None,
                           form={"is_active": True, "sort_order": 0, "fee": 0})


@admin_fees_bp.route("/levels/<int:level_id>/edit", methods=["GET", "POST"])
@roles_required("admin")
def level_edit(level_id):
    level = db.get_or_404(Level, level_id)
    if request.method == "POST":
        data = read_level()
        error = check_level(data)
        if error:
            flash(error, "error")
            return render_template("admin/level_form.html", level=level, form=data)
        level.name_ar = data["name_ar"]
        level.name_en = data["name_en"] or data["name_ar"]
        level.fee = float(data["fee"])
        level.sort_order = data["sort_order"]
        level.is_active = data["is_active"]
        db.session.commit()
        flash("تم حفظ التعديلات", "success")
        return redirect(url_for("admin_fees.fees"))
    return render_template("admin/level_form.html", level=level, form=level)


# تغيير السعر السريع من الجدول
@admin_fees_bp.route("/levels/<int:level_id>/price", methods=["POST"])
@roles_required("admin")
def level_price(level_id):
    level = db.get_or_404(Level, level_id)
    fee = to_float(request.form.get("fee"))
    if fee is None or fee < 0:
        flash("اكتبي سعر صحيح", "error")
    else:
        level.fee = fee
        db.session.commit()
        flash("تم تحديث السعر", "success")
    return redirect(url_for("admin_fees.fees"))


@admin_fees_bp.route("/levels/<int:level_id>/toggle", methods=["POST"])
@roles_required("admin")
def level_toggle(level_id):
    level = db.get_or_404(Level, level_id)
    level.is_active = not level.is_active
    db.session.commit()
    return redirect(url_for("admin_fees.fees"))


@admin_fees_bp.route("/levels/<int:level_id>/delete", methods=["POST"])
@roles_required("admin")
def level_delete(level_id):
    level = db.get_or_404(Level, level_id)
    # لو فيه طلبات تسجيل على هذي المرحلة ما نحذفها (نحمي بيانات الطلبات)
    if Application.query.filter_by(level_id=level.id).count() > 0:
        flash("ما يمدي حذف مرحلة عليها طلبات تسجيل. استخدمي الإخفاء بدل الحذف.", "error")
        return redirect(url_for("admin_fees.fees"))
    Discount.query.filter_by(level_id=level.id).delete()
    db.session.delete(level)
    db.session.commit()
    flash("تم حذف المرحلة", "success")
    return redirect(url_for("admin_fees.fees"))


# ===================================================
# الخصومات والعروض
# ===================================================
def read_discount():
    level_id = request.form.get("level_id", "")
    return {
        "title_ar": request.form.get("title_ar", "").strip(),
        "title_en": request.form.get("title_en", "").strip(),
        "level_id": int(level_id) if level_id.isdigit() else None,
        "kind": "amount" if request.form.get("kind") == "amount" else "percent",
        "value": request.form.get("value", "").strip(),
        "start_date": request.form.get("start_date", "").strip(),
        "end_date": request.form.get("end_date", "").strip(),
        "is_active": request.form.get("is_active") == "on",
    }


def check_discount(data):
    if not data["title_ar"]:
        return "اسم العرض بالعربي مطلوب"
    value = to_float(data["value"])
    if value is None or value <= 0:
        return "اكتبي قيمة خصم أكبر من صفر"
    if data["kind"] == "percent" and value > 100:
        return "نسبة الخصم ما تزيد عن 100"
    start, end = to_date(data["start_date"]), to_date(data["end_date"])
    if start and end and end < start:
        return "تاريخ النهاية قبل تاريخ البداية"
    return None


def apply_discount(d, data):
    d.title_ar = data["title_ar"]
    d.title_en = data["title_en"] or data["title_ar"]
    d.level_id = data["level_id"]
    d.kind = data["kind"]
    d.value = float(data["value"])
    d.start_date = to_date(data["start_date"])
    d.end_date = to_date(data["end_date"])
    d.is_active = data["is_active"]


@admin_fees_bp.route("/discounts/new", methods=["GET", "POST"])
@roles_required("admin")
def discount_new():
    levels = Level.query.order_by(Level.sort_order, Level.id).all()
    if request.method == "POST":
        data = read_discount()
        error = check_discount(data)
        if error:
            flash(error, "error")
            return render_template("admin/discount_form.html", discount=None, form=data, levels=levels)
        d = Discount()
        apply_discount(d, data)
        db.session.add(d)
        db.session.commit()
        flash("تمت إضافة العرض", "success")
        return redirect(url_for("admin_fees.fees"))
    return render_template("admin/discount_form.html", discount=None, levels=levels,
                           form={"is_active": True, "kind": "percent"})


@admin_fees_bp.route("/discounts/<int:discount_id>/edit", methods=["GET", "POST"])
@roles_required("admin")
def discount_edit(discount_id):
    d = db.get_or_404(Discount, discount_id)
    levels = Level.query.order_by(Level.sort_order, Level.id).all()
    if request.method == "POST":
        data = read_discount()
        error = check_discount(data)
        if error:
            flash(error, "error")
            return render_template("admin/discount_form.html", discount=d, form=data, levels=levels)
        apply_discount(d, data)
        db.session.commit()
        flash("تم حفظ التعديلات", "success")
        return redirect(url_for("admin_fees.fees"))
    return render_template("admin/discount_form.html", discount=d, form=d, levels=levels)


@admin_fees_bp.route("/discounts/<int:discount_id>/toggle", methods=["POST"])
@roles_required("admin")
def discount_toggle(discount_id):
    d = db.get_or_404(Discount, discount_id)
    d.is_active = not d.is_active
    db.session.commit()
    return redirect(url_for("admin_fees.fees"))


@admin_fees_bp.route("/discounts/<int:discount_id>/delete", methods=["POST"])
@roles_required("admin")
def discount_delete(discount_id):
    d = db.get_or_404(Discount, discount_id)
    db.session.delete(d)
    db.session.commit()
    flash("تم حذف العرض", "success")
    return redirect(url_for("admin_fees.fees"))


# ===================================================
# طرق الدفع
# ===================================================
def read_payment():
    return {
        "name_ar": request.form.get("name_ar", "").strip(),
        "name_en": request.form.get("name_en", "").strip(),
        "details_ar": request.form.get("details_ar", "").strip(),
        "details_en": request.form.get("details_en", "").strip(),
        "sort_order": to_int(request.form.get("sort_order")),
        "is_active": request.form.get("is_active") == "on",
    }


@admin_fees_bp.route("/payments/new", methods=["GET", "POST"])
@roles_required("admin")
def payment_new():
    if request.method == "POST":
        data = read_payment()
        if not data["name_ar"]:
            flash("اسم طريقة الدفع بالعربي مطلوب", "error")
            return render_template("admin/payment_form.html", payment=None, form=data)
        db.session.add(PaymentMethod(**data))
        db.session.commit()
        flash("تمت إضافة طريقة الدفع", "success")
        return redirect(url_for("admin_fees.fees"))
    return render_template("admin/payment_form.html", payment=None,
                           form={"is_active": True, "sort_order": 0})


@admin_fees_bp.route("/payments/<int:payment_id>/edit", methods=["GET", "POST"])
@roles_required("admin")
def payment_edit(payment_id):
    p = db.get_or_404(PaymentMethod, payment_id)
    if request.method == "POST":
        data = read_payment()
        if not data["name_ar"]:
            flash("اسم طريقة الدفع بالعربي مطلوب", "error")
            return render_template("admin/payment_form.html", payment=p, form=data)
        for key, value in data.items():
            setattr(p, key, value)
        db.session.commit()
        flash("تم حفظ التعديلات", "success")
        return redirect(url_for("admin_fees.fees"))
    return render_template("admin/payment_form.html", payment=p, form=p)


@admin_fees_bp.route("/payments/<int:payment_id>/toggle", methods=["POST"])
@roles_required("admin")
def payment_toggle(payment_id):
    p = db.get_or_404(PaymentMethod, payment_id)
    p.is_active = not p.is_active
    db.session.commit()
    return redirect(url_for("admin_fees.fees"))


@admin_fees_bp.route("/payments/<int:payment_id>/delete", methods=["POST"])
@roles_required("admin")
def payment_delete(payment_id):
    p = db.get_or_404(PaymentMethod, payment_id)
    db.session.delete(p)
    db.session.commit()
    flash("تم حذف طريقة الدفع", "success")
    return redirect(url_for("admin_fees.fees"))