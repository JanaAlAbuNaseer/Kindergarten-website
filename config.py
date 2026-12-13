import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    # مفتاح سري لحماية الجلسات. بعد الرفع نحطه في .env بقيمة عشوائية طويلة
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-to-a-long-random-text")

    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(basedir, "rawda.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ---------- أمان الكوكيز ----------
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"   # نفعّلها بعد الرفع على https
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "0") == "1"

    # أكبر حجم طلب مسموح (3 ميغا)، يكفي للوقو
    MAX_CONTENT_LENGTH = 3 * 1024 * 1024