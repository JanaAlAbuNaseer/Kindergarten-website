from flask import Blueprint, render_template, redirect, url_for, flash
from models import db, Comment
from services.decorators import roles_required

admin_comments_bp = Blueprint("admin_comments", __name__, url_prefix="/admin")


# ---------------------------------------------------
# قائمة التعليقات (المدير والمطور يشوفونها)
# اللي ينتظر الاعتماد يظهر أول
# ---------------------------------------------------
@admin_comments_bp.route("/comments")
@roles_required("admin", "developer")
def comments():
    items = Comment.query.order_by(Comment.is_approved, Comment.created_at.desc()).all()
    pending = sum(1 for c in items if not c.is_approved)
    return render_template("admin/comments.html", comments=items, pending=pending)


# اعتماد (يظهر للزوار)
@admin_comments_bp.route("/comments/<int:comment_id>/approve", methods=["POST"])
@roles_required("admin")
def comment_approve(comment_id):
    c = db.get_or_404(Comment, comment_id)
    c.is_approved = True
    db.session.commit()
    flash("تم اعتماد التعليق وصار يظهر للزوار", "success")
    return redirect(url_for("admin_comments.comments"))


# إخفاء (يرجع لقائمة الانتظار)
@admin_comments_bp.route("/comments/<int:comment_id>/hide", methods=["POST"])
@roles_required("admin")
def comment_hide(comment_id):
    c = db.get_or_404(Comment, comment_id)
    c.is_approved = False
    db.session.commit()
    flash("تم إخفاء التعليق", "success")
    return redirect(url_for("admin_comments.comments"))


# حذف نهائي
@admin_comments_bp.route("/comments/<int:comment_id>/delete", methods=["POST"])
@roles_required("admin")
def comment_delete(comment_id):
    c = db.get_or_404(Comment, comment_id)
    db.session.delete(c)
    db.session.commit()
    flash("تم حذف التعليق", "success")
    return redirect(url_for("admin_comments.comments"))