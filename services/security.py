import hmac
import re
import secrets
from flask import session, request, abort

# يلقط وسم أي نموذج طريقته POST
FORM_RE = re.compile(r'(<form\b[^>]*\bmethod\s*=\s*["\']?post["\']?[^>]*>)', re.IGNORECASE)


def csrf_token():
    """رمز الجلسة السري (ينشأ مرة وحدة لكل جلسة)."""
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(32)
    return session["_csrf"]


def init_security(app):
    """يفعّل حماية CSRF وترويسات الأمان."""

    app.jinja_env.globals["csrf_token"] = csrf_token

    # ---------- نتأكد من الرمز في كل طلب يعدّل بيانات ----------
    @app.before_request
    def csrf_protect():
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            expected = session.get("_csrf")
            sent = request.form.get("csrf_token", "") or request.headers.get("X-CSRFToken", "")
            if not expected or not sent or not hmac.compare_digest(expected, sent):
                abort(400)

    # ---------- نضيف الرمز تلقائياً لكل نموذج POST + ترويسات الأمان ----------
    @app.after_request
    def secure_response(resp):
        if resp.mimetype == "text/html" and not resp.direct_passthrough:
            html = resp.get_data(as_text=True)
            if "<form" in html.lower():
                field = f'<input type="hidden" name="csrf_token" value="{csrf_token()}">'
                resp.set_data(FORM_RE.sub(lambda m: m.group(1) + field, html))

        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        return resp