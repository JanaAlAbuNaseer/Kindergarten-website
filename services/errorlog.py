import traceback
from flask import request
from flask_login import current_user
from models import db, ErrorLog


def log_exception(error, status_code=500):
    """يحفظ الخطأ في القاعدة. ما نحفظ بيانات النماذج أبداً (عشان كلمات المرور)."""
    try:
        db.session.rollback()

        user_id = None
        try:
            if current_user.is_authenticated:
                user_id = current_user.id
        except Exception:
            pass

        tb = "".join(traceback.format_exception(type(error), error, error.__traceback__))

        db.session.add(ErrorLog(
            status_code=status_code,
            error_type=type(error).__name__[:150],
            message=str(error)[:500],
            traceback=tb[-10000:],
            path=request.path[:300],
            method=request.method,
            ip=(request.remote_addr or "")[:64],
            user_id=user_id,
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()