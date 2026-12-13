from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, Program
from services.decorators import roles_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# ---------------------------------------------------
# قائمة البرامج (المدير والمطور يشوفونها)
# ---------------------------------------------------
@admin_bp.route("/programs")
@roles_required("admin", "developer")
def programs():
    items = Program.query.order_by(Program.sort_order, Program.id).all()
    return render_template("admin/programs.html", programs=items)


# ---------------------------------------------------
# قراءة بيانات النموذج
# ---------------------------------------------------
def read_form():
    try:
        sort_order = int(request.form.get("sort_order", 0) or 0)
    except ValueError:
        sort_order = 0
    return {
        "icon": request.form.get("icon", "").strip() or "📘",
        "name_ar": request.form.get("name_ar", "").strip(),
        "name_en": request.form.get("name_en", "").strip(),
        "description_ar": request.form.get("description_ar", "").strip(),
        "description_en": request.form.get("description_en", "").strip(),
        "sort_order": sort_order,
        "is_active": request.form.get("is_active") == "on",
    }


# ---------------------------------------------------
# إضافة برنامج (المدير فقط)
# ---------------------------------------------------
@admin_bp.route("/programs/new", methods=["GET", "POST"])
@roles_required("admin")
def program_new():
    if request.method == "POST":
        data = read_form()
        if not data["name_ar"]:
            flash("اسم البرنامج بالعربي مطلوب", "error")
            return render_template("admin/program_form.html", program=None, form=data)
        db.session.add(Program(**data))
        db.session.commit()
        flash("تمت إضافة البرنامج", "success")
        return redirect(url_for("admin.programs"))
    return render_template("admin/program_form.html", program=None, form={"is_active": True, "sort_order": 0, "icon": "📘"})


# ---------------------------------------------------
# تعديل برنامج (المدير فقط)
# ---------------------------------------------------
@admin_bp.route("/programs/<int:program_id>/edit", methods=["GET", "POST"])
@roles_required("admin")
def program_edit(program_id):
    program = db.get_or_404(Program, program_id)
    if request.method == "POST":
        data = read_form()
        if not data["name_ar"]:
            flash("اسم البرنامج بالعربي مطلوب", "error")
            return render_template("admin/program_form.html", program=program, form=data)
        for key, value in data.items():
            setattr(program, key, value)
        db.session.commit()
        flash("تم حفظ التعديلات", "success")
        return redirect(url_for("admin.programs"))
    return render_template("admin/program_form.html", program=program, form=program)


# ---------------------------------------------------
# إظهار / إخفاء برنامج (المدير فقط)
# ---------------------------------------------------
@admin_bp.route("/programs/<int:program_id>/toggle", methods=["POST"])
@roles_required("admin")
def program_toggle(program_id):
    program = db.get_or_404(Program, program_id)
    program.is_active = not program.is_active
    db.session.commit()
    return redirect(url_for("admin.programs"))


# ---------------------------------------------------
# حذف برنامج (المدير فقط)
# ---------------------------------------------------
@admin_bp.route("/programs/<int:program_id>/delete", methods=["POST"])
@roles_required("admin")
def program_delete(program_id):
    program = db.get_or_404(Program, program_id)
    db.session.delete(program)
    db.session.commit()
    flash("تم حذف البرنامج", "success")
    return redirect(url_for("admin.programs"))