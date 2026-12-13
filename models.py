from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="parent")  # parent / admin / developer
    must_change_password = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    applications = db.relationship("Application", backref="user", lazy=True)


class Program(db.Model):
    __tablename__ = "programs"

    id = db.Column(db.Integer, primary_key=True)
    icon = db.Column(db.String(10), default="📘")
    name_ar = db.Column(db.String(100), nullable=False)
    name_en = db.Column(db.String(100))
    description_ar = db.Column(db.Text)
    description_en = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)


class Level(db.Model):
    __tablename__ = "levels"

    id = db.Column(db.Integer, primary_key=True)
    name_ar = db.Column(db.String(100), nullable=False)
    name_en = db.Column(db.String(100), nullable=False)
    fee = db.Column(db.Float, nullable=False, default=0)
    is_active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)


class Discount(db.Model):
    __tablename__ = "discounts"

    id = db.Column(db.Integer, primary_key=True)
    title_ar = db.Column(db.String(150), nullable=False)
    title_en = db.Column(db.String(150))
    level_id = db.Column(db.Integer, db.ForeignKey("levels.id"), nullable=True)
    kind = db.Column(db.String(10), default="percent")   # percent / amount
    value = db.Column(db.Float, nullable=False, default=0)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    is_active = db.Column(db.Boolean, default=True)

    level = db.relationship("Level")


class PaymentMethod(db.Model):
    __tablename__ = "payment_methods"

    id = db.Column(db.Integer, primary_key=True)
    name_ar = db.Column(db.String(100), nullable=False)
    name_en = db.Column(db.String(100))
    details_ar = db.Column(db.Text)
    details_en = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)


# status: pending / interview / approved / rejected
class Application(db.Model):
    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    level_id = db.Column(db.Integer, db.ForeignKey("levels.id"), nullable=False)

    child_name = db.Column(db.String(100), nullable=False)
    child_birthdate = db.Column(db.Date, nullable=False)
    child_gender = db.Column(db.String(10))
    notes = db.Column(db.Text)

    interview_attendee = db.Column(db.String(20), default="child_parent")  # قديم، غير مستخدم
    interview_at = db.Column(db.DateTime)
    interview_notified_at = db.Column(db.DateTime)

    status = db.Column(db.String(20), default="pending")
    created_at = db.Column(db.DateTime, default=datetime.now)

    level = db.relationship("Level")


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    author_name = db.Column(db.String(100), nullable=False)
    text = db.Column(db.Text, nullable=False)
    is_approved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)


class SiteSetting(db.Model):
    __tablename__ = "site_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)


class ResetCode(db.Model):
    __tablename__ = "reset_codes"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    code_hash = db.Column(db.String(255), nullable=False)
    channel = db.Column(db.String(10))
    attempts = db.Column(db.Integer, default=0)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)


class LoginAttempt(db.Model):
    __tablename__ = "login_attempts"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), index=True)
    ip = db.Column(db.String(64), index=True)
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)


class ErrorLog(db.Model):
    __tablename__ = "error_logs"

    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.now, index=True)
    status_code = db.Column(db.Integer, default=500)
    error_type = db.Column(db.String(150))
    message = db.Column(db.String(500))
    traceback = db.Column(db.Text)
    path = db.Column(db.String(300))
    method = db.Column(db.String(10))
    ip = db.Column(db.String(64))
    user_id = db.Column(db.Integer)
    resolved = db.Column(db.Boolean, default=False)


# ---------------------------------------------------
# بلاغات الأعطال (المدير يرفعها والمطور يعالجها)
# status: open (جديد) / in_progress (قيد المعالجة) / resolved (تم الحل)
# ---------------------------------------------------
class BugReport(db.Model):
    __tablename__ = "bug_reports"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(20), default="error")     # error / display / data / request / other
    priority = db.Column(db.String(10), default="normal")    # normal / urgent
    page = db.Column(db.String(200))                         # الصفحة المتأثرة
    description = db.Column(db.Text, nullable=False)

    status = db.Column(db.String(20), default="open")
    dev_reply = db.Column(db.Text)                           # رد المطور
    reply_seen = db.Column(db.Boolean, default=True)         # هل المدير شاف آخر رد
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship("User")