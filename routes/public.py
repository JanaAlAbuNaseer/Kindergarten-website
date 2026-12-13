import time
from urllib.parse import urlparse
from flask import Blueprint, render_template, request, redirect, session, url_for, flash
from models import db, Program, PaymentMethod, Comment
from services.pricing import get_fee_rows
from services.i18n import t

public_bp = Blueprint("public", __name__)


# ---------------------------------------------------
# تبديل اللغة: يحفظ الاختيار ويرجع لنفس الصفحة
# ---------------------------------------------------
@public_bp.route("/lang/<code>")
def set_lang(code):
    if code in ("ar", "en"):
        session["lang"] = code
    ref = request.referrer
    if ref and urlparse(ref).netloc == request.host:
        return redirect(ref)
    return redirect(url_for("home"))


@public_bp.route("/programs")
def programs():
    items = (Program.query.filter_by(is_active=True)
             .order_by(Program.sort_order, Program.id).all())
    return render_template("programs.html", programs=items)


@public_bp.route("/fees")
def fees():
    rows = get_fee_rows()
    methods = (PaymentMethod.query.filter_by(is_active=True)
               .order_by(PaymentMethod.sort_order, PaymentMethod.id).all())
    return render_template("fees.html", rows=rows, methods=methods)


# ---------------------------------------------------
# استقبال تعليق جديد (أي زائر، ويظهر بعد اعتماد المدير)
# ---------------------------------------------------
@public_bp.route("/comments/new", methods=["POST"])
def comment_new():
    back = redirect(url_for("home") + "#comments")

    # حقل مخفي: الإنسان ما يعبّيه، والبوتات تعبّيه
    if request.form.get("website"):
        return back

    name = request.form.get("author_name", "").strip()[:60]
    text = request.form.get("text", "").strip()[:500]

    if not name or not text:
        flash(t("msg_comment_empty"), "error")
        return back

    # تعليق واحد كل دقيقة لكل زائر
    if time.time() - session.get("last_comment", 0) < 60:
        flash(t("msg_comment_wait"), "error")
        return back

    db.session.add(Comment(author_name=name, text=text, is_approved=False))
    db.session.commit()
    session["last_comment"] = time.time()

    flash(t("msg_comment_sent"), "success")
    return back