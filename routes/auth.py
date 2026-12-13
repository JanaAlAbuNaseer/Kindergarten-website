import re
import secrets
from datetime import datetime, timedelta
from flask import (Blueprint, render_template, request, redirect, url_for,
                   flash, session)
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, ResetCode, LoginAttempt
from services.i18n import t
from services.mailer import send_email

auth_bp = Blueprint("auth", __name__)

CODE_VALID_MINUTES = 10     # صلاحية الرمز
MAX_ATTEMPTS = 5            # محاولات الإدخال الخاطئ للرمز
RESEND_SECONDS = 60         # أقل مدة بين إرسالين
VERIFIED_MINUTES = 15       # المدة المتاحة لتغيير الباسورد بعد التحقق

LOGIN_MAX_PER_EMAIL = 5     # محاولات دخول خاطئة لنفس الإيميل
LOGIN_MAX_PER_IP = 20       # محاولات دخول خاطئة من نفس الجهاز
LOGIN_WINDOW_MINUTES = 15   # مدة العدّ ومدة الإيقاف


# ---------------------------------------------------
# التحقق من قوة كلمة المرور (ترجع مفاتيح الشروط الناقصة)
# ---------------------------------------------------
def check_password_strength(password):
    errors = []

    if len(password) < 8:
        errors.append("pw_len")
    if len(re.findall(r"[A-Z]", password)) < 1:
        errors.append("pw_upper")
    if len(re.findall(r"[a-z]", password)) < 3:
        errors.append("pw_lower")
    if len(re.findall(r"[0-9]", password)) < 3:
        errors.append("pw_digit")
    if len(re.findall(r"[^A-Za-z0-9]", password)) < 1:
        errors.append("pw_symbol")

    return errors


def is_valid_phone(phone):
    return re.fullmatch(r"05\d{8}", phone) is not None


def weak_message(problems):
    return t("msg_pass_weak") + " - ".join(t(k) for k in problems)


# ---------------------------------------------------
# حد محاولات الدخول الخاطئة
# ---------------------------------------------------
def too_many_attempts(email, ip):
    since = datetime.now() - timedelta(minutes=LOGIN_WINDOW_MINUTES)
    by_email = LoginAttempt.query.filter(
        LoginAttempt.email == email, LoginAttempt.created_at >= since).count()
    by_ip = LoginAttempt.query.filter(
        LoginAttempt.ip == ip, LoginAttempt.created_at >= since).count()
    return by_email >= LOGIN_MAX_PER_EMAIL or by_ip >= LOGIN_MAX_PER_IP


def record_failed_attempt(email, ip):
    db.session.add(LoginAttempt(email=email[:120], ip=ip[:64]))
    # ننظف السجلات القديمة (أكثر من يوم)
    LoginAttempt.query.filter(
        LoginAttempt.created_at < datetime.now() - timedelta(days=1)).delete()
    db.session.commit()


# ---------------------------------------------------
# تسجيل مستخدم جديد
# ---------------------------------------------------
@auth_bp.route("/register", methods=["POST"])
def register():
    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")
    confirm = request.form.get("confirm_password", "")

    back = redirect(url_for("auth.login", mode="register"))

    if not all([first_name, last_name, email, phone, password]):
        flash(t("msg_fill_all"), "error")
        return back

    if not is_valid_phone(phone):
        flash(t("msg_phone"), "error")
        return back

    if password != confirm:
        flash(t("msg_pass_mismatch"), "error")
        return back

    problems = check_password_strength(password)
    if problems:
        flash(weak_message(problems), "error")
        return back

    if User.query.filter_by(email=email).first():
        flash(t("msg_email_exists"), "error")
        return back

    user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone=phone,
        password_hash=generate_password_hash(password),
        role="parent",
    )
    db.session.add(user)
    db.session.commit()

    login_user(user)
    flash(t("msg_account_created"), "success")
    return redirect(url_for("home"))


# ---------------------------------------------------
# تسجيل الدخول
# ---------------------------------------------------
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        ip = request.remote_addr or ""

        if too_many_attempts(email, ip):
            flash(t("msg_too_many"), "error")
            return render_template("login.html", mode="login")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password_hash, password):
            # نجح الدخول: نصفّر محاولات هذا الإيميل
            LoginAttempt.query.filter_by(email=email).delete()
            db.session.commit()

            login_user(user)
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            return redirect(url_for("home"))

        record_failed_attempt(email, ip)
        flash(t("msg_bad_login"), "error")

    mode = request.args.get("mode", "login")
    return render_template("login.html", mode=mode)


# ---------------------------------------------------
# تسجيل الخروج
# ---------------------------------------------------
@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("home"))


# ===================================================
# نسيت كلمة المرور برمز على الإيميل (لأولياء الأمور فقط)
# ===================================================
def clear_reset_session():
    for key in ("reset_user_id", "reset_verified_at"):
        session.pop(key, None)


@auth_bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()

        if user and user.role == "parent":
            last = (ResetCode.query.filter_by(user_id=user.id)
                    .order_by(ResetCode.created_at.desc()).first())
            too_soon = (last and
                        (datetime.now() - last.created_at).total_seconds() < RESEND_SECONDS)

            if not too_soon:
                code = f"{secrets.randbelow(1000000):06d}"
                ResetCode.query.filter_by(user_id=user.id).delete()
                db.session.add(ResetCode(
                    user_id=user.id,
                    code_hash=generate_password_hash(code),
                    channel="email",
                    expires_at=datetime.now() + timedelta(minutes=CODE_VALID_MINUTES),
                ))
                db.session.commit()

                body = t("msg_code_body").format(code=code, minutes=CODE_VALID_MINUTES)
                send_email(user.email, t("mail_code_subject"), body)

            session["reset_user_id"] = user.id
        else:
            # حتى لو الحساب غير موجود نكمل بنفس الشكل، عشان ما أحد يكتشف الحسابات
            session["reset_user_id"] = 0

        session.pop("reset_verified_at", None)
        flash(t("msg_code_sent"), "success")
        return redirect(url_for("auth.verify"))

    return render_template("forgot.html")


@auth_bp.route("/verify", methods=["GET", "POST"])
def verify():
    user_id = session.get("reset_user_id")
    if user_id is None:
        return redirect(url_for("auth.forgot"))

    if request.method == "POST":
        code = request.form.get("code", "").strip()
        record = (ResetCode.query.filter_by(user_id=user_id)
                  .order_by(ResetCode.created_at.desc()).first()) if user_id else None

        if (not record or record.expires_at < datetime.now()
                or record.attempts >= MAX_ATTEMPTS):
            flash(t("msg_code_expired"), "error")
            return redirect(url_for("auth.forgot"))

        if not check_password_hash(record.code_hash, code):
            record.attempts += 1
            db.session.commit()
            flash(t("msg_code_wrong"), "error")
            return redirect(url_for("auth.verify"))

        # الرمز صح: نبطله ونفتح صفحة تغيير كلمة المرور
        db.session.delete(record)
        db.session.commit()
        session["reset_verified_at"] = datetime.now().timestamp()
        return redirect(url_for("auth.reset"))

    return render_template("verify.html")


@auth_bp.route("/reset", methods=["GET", "POST"])
def reset():
    user_id = session.get("reset_user_id")
    verified_at = session.get("reset_verified_at")

    valid = (user_id and verified_at and
             datetime.now().timestamp() - verified_at < VERIFIED_MINUTES * 60)
    user = db.session.get(User, user_id) if valid else None
    if not user or user.role != "parent":
        clear_reset_session()
        flash(t("msg_code_expired"), "error")
        return redirect(url_for("auth.forgot"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if password != confirm:
            flash(t("msg_pass_mismatch"), "error")
            return redirect(url_for("auth.reset"))

        problems = check_password_strength(password)
        if problems:
            flash(weak_message(problems), "error")
            return redirect(url_for("auth.reset"))

        user.password_hash = generate_password_hash(password)
        user.must_change_password = False
        db.session.commit()
        clear_reset_session()
        flash(t("msg_pw_changed"), "success")
        return redirect(url_for("auth.login"))

    return render_template("reset.html")


# ---------------------------------------------------
# تغيير كلمة المرور (لكل مستخدم مسجّل دخول)
# ---------------------------------------------------
@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current = request.form.get("current_password", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not check_password_hash(current_user.password_hash, current):
            flash(t("msg_bad_current"), "error")
            return redirect(url_for("auth.change_password"))

        if password != confirm:
            flash(t("msg_pass_mismatch"), "error")
            return redirect(url_for("auth.change_password"))

        problems = check_password_strength(password)
        if problems:
            flash(weak_message(problems), "error")
            return redirect(url_for("auth.change_password"))

        current_user.password_hash = generate_password_hash(password)
        current_user.must_change_password = False
        db.session.commit()
        flash(t("msg_pw_changed"), "success")
        return redirect(url_for("home"))

    return render_template("change_password.html")