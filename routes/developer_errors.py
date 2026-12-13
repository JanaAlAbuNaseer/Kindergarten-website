from flask import Blueprint, render_template, request, redirect, url_for, flash
from models import db, ErrorLog
from services.decorators import roles_required

developer_errors_bp = Blueprint("developer_errors", __name__, url_prefix="/developer/errors")


# ---------------------------------------------------
# قائمة الأخطاء (المطور فقط)
# ---------------------------------------------------
@developer_errors_bp.route("/")
@roles_required("developer")
def errors():
    show = request.args.get("show", "open")
    query = ErrorLog.query
    if show != "all":
        query = query.filter_by(resolved=False)
    items = query.order_by(ErrorLog.created_at.desc()).limit(200).all()

    open_count = ErrorLog.query.filter_by(resolved=False).count()
    total = ErrorLog.query.count()
    return render_template("developer/errors.html", items=items, show=show,
                           open_count=open_count, total=total)


@developer_errors_bp.route("/<int:error_id>")
@roles_required("developer")
def error_detail(error_id):
    e = db.get_or_404(ErrorLog, error_id)
    return render_template("developer/error_detail.html", e=e)


# ---------------------------------------------------
# تعليم خطأ كمنحلّ / إعادته مفتوح
# ---------------------------------------------------
@developer_errors_bp.route("/<int:error_id>/resolve", methods=["POST"])
@roles_required("developer")
def error_resolve(error_id):
    e = db.get_or_404(ErrorLog, error_id)
    e.resolved = not e.resolved
    db.session.commit()
    return redirect(request.referrer or url_for("developer_errors.errors"))


# ---------------------------------------------------
# حذف الأخطاء المنحلّة
# ---------------------------------------------------
@developer_errors_bp.route("/clear-resolved", methods=["POST"])
@roles_required("developer")
def clear_resolved():
    count = ErrorLog.query.filter_by(resolved=True).delete()
    db.session.commit()
    flash(f"تم حذف {count} خطأ منحلّ", "success")
    return redirect(url_for("developer_errors.errors"))


# ---------------------------------------------------
# خطأ تجريبي للتأكد إن السجل يشتغل
# ---------------------------------------------------
@developer_errors_bp.route("/test", methods=["POST"])
@roles_required("developer")
def test_error():
    raise RuntimeError("خطأ تجريبي من لوحة المطور: للتأكد إن سجل الأخطاء يشتغل")