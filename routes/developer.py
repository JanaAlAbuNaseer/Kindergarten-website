import os
import re
import time
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from models import db, SiteSetting
from services.decorators import roles_required
from services.settings import (DEFAULTS, SOCIAL_KEYS, get_settings, set_setting,
                               delete_setting, delete_prefix, icon_key)
from services.i18n import TEXT
from services.theme import FONTS, RADIUS, valid_color

developer_bp = Blueprint("developer", __name__, url_prefix="/developer")

# حقول بيانات الروضة: (المفتاح, الوصف, النوع)
SITE_FIELDS = [
    ("school_name", "اسم الروضة (عربي)", "text"),
    ("school_name_en", "اسم الروضة (إنجليزي)", "text"),
    ("about", "التعريف بالروضة (عربي)", "textarea"),
    ("about_en", "التعريف بالروضة (إنجليزي)", "textarea"),
    ("vision", "الرؤية (عربي)", "textarea"),
    ("vision_en", "الرؤية (إنجليزي)", "textarea"),
    ("founded_year", "سنة التأسيس", "text"),
    ("address", "العنوان (عربي)", "text"),
    ("address_en", "العنوان (إنجليزي)", "text"),
    ("map_embed_url", "رابط تضمين الخريطة (src فقط من قوقل ماب)", "url"),
    ("directions_url", "رابط الاتجاهات", "url"),
    ("google_review_url", "رابط تقييم قوقل", "url"),
    ("registration_form_url", "رابط فورم التسجيل الخارجي (اتركيه فاضي لاستخدام تسجيل الموقع)", "url"),
]
SOCIAL_FIELDS = [(key, label, "social") for key, label, _ in SOCIAL_KEYS]

THEME_KEYS = ["main_color", "main_dark", "bg_color", "text_color", "font", "font_size", "btn_radius"]
LOGO_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def upload_folder():
    folder = os.path.join(current_app.static_folder, "uploads")
    os.makedirs(folder, exist_ok=True)
    return folder


def detect_image(data):
    """نتأكد من نوع الصورة من محتواها الفعلي (مو من اسمها). ترجع الامتداد أو None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def remove_upload(name):
    """يحذف ملف مرفوع قديم (بأمان، داخل مجلد الرفع فقط)."""
    if not name:
        return
    path = os.path.join(upload_folder(), os.path.basename(name))
    if os.path.isfile(path):
        os.remove(path)


@developer_bp.route("/")
@roles_required("developer")
def index():
    return render_template("developer/index.html")


# ---------------------------------------------------
# بيانات الروضة والسوشيال
# ---------------------------------------------------
@developer_bp.route("/site", methods=["GET", "POST"])
@roles_required("developer")
def site():
    if request.method == "POST":
        for key, label, kind in SITE_FIELDS + SOCIAL_FIELDS:
            value = request.form.get(key, "").strip()

            if kind in ("url", "social") and value:
                match = re.search(r'src="([^"]+)"', value)
                if match:
                    value = match.group(1)
                if not value.startswith("https://"):
                    flash(f"«{label}» لازم يبدأ بـ https://", "error")
                    return redirect(url_for("developer.site"))

            if kind == "social":
                set_setting(key, value)          # الفاضي يتحفظ فاضي = أيقونة مخفية
            elif value:
                set_setting(key, value)
            else:
                delete_setting(key)              # فاضي = يرجع الافتراضي
        db.session.commit()
        flash("تم حفظ بيانات الروضة", "success")
        return redirect(url_for("developer.site"))

    return render_template("developer/site.html", fields=SITE_FIELDS,
                           social=SOCIAL_FIELDS, social_keys=SOCIAL_KEYS,
                           values=get_settings())


# ---------------------------------------------------
# رفع صورة أيقونة لتطبيق تواصل (أو حذفها والرجوع للحروف)
# ---------------------------------------------------
@developer_bp.route("/social-icon/<key>", methods=["POST"])
@roles_required("developer")
def social_icon(key):
    if key not in [k for k, _, _ in SOCIAL_KEYS]:
        flash("تطبيق غير معروف", "error")
        return redirect(url_for("developer.site"))

    skey = icon_key(key)
    current = get_settings().get(skey, "")

    if request.form.get("action") == "remove":
        remove_upload(current)
        delete_setting(skey)
        db.session.commit()
        flash("تم حذف الصورة، وصار يظهر الاختصار", "success")
        return redirect(url_for("developer.site"))

    file = request.files.get("icon")
    if not file or not file.filename:
        flash("اختاري صورة أول", "error")
        return redirect(url_for("developer.site"))

    data = file.read()
    if len(data) > 1 * 1024 * 1024:
        flash("حجم الصورة لازم يكون أقل من 1 ميغا", "error")
        return redirect(url_for("developer.site"))

    ext = detect_image(data)
    if not ext:
        flash("الصيغ المسموحة: PNG أو JPG أو WEBP (والملف لازم يكون صورة فعلاً)", "error")
        return redirect(url_for("developer.site"))

    name = f"{skey}_{int(time.time())}.{ext}"
    with open(os.path.join(upload_folder(), name), "wb") as f:
        f.write(data)

    remove_upload(current)          # نمسح الصورة القديمة عشان ما تتراكم
    set_setting(skey, name)
    db.session.commit()
    flash("تم تحديث صورة الأيقونة", "success")
    return redirect(url_for("developer.site"))


# ---------------------------------------------------
# رفع اللوقو
# ---------------------------------------------------
@developer_bp.route("/logo", methods=["POST"])
@roles_required("developer")
def logo():
    if request.form.get("action") == "remove":
        delete_setting("logo_file")
        db.session.commit()
        flash("تم حذف اللوقو المرفوع", "success")
        return redirect(url_for("developer.site"))

    file = request.files.get("logo")
    if not file or not file.filename:
        flash("اختاري صورة أول", "error")
        return redirect(url_for("developer.site"))

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in LOGO_EXTENSIONS:
        flash("الصيغ المسموحة: PNG أو JPG أو WEBP", "error")
        return redirect(url_for("developer.site"))

    data = file.read()
    if len(data) > 2 * 1024 * 1024:
        flash("حجم الصورة لازم يكون أقل من 2 ميغا", "error")
        return redirect(url_for("developer.site"))

    name = f"logo_{int(time.time())}.{ext}"
    with open(os.path.join(upload_folder(), name), "wb") as f:
        f.write(data)

    set_setting("logo_file", name)
    db.session.commit()
    flash("تم تحديث اللوقو", "success")
    return redirect(url_for("developer.site"))


# ---------------------------------------------------
# الشكل: الألوان والخط والأزرار
# ---------------------------------------------------
@developer_bp.route("/theme", methods=["GET", "POST"])
@roles_required("developer")
def theme():
    if request.method == "POST":
        if request.form.get("action") == "reset":
            for key in THEME_KEYS:
                delete_setting(key)
            db.session.commit()
            flash("رجع الشكل للأصل", "success")
            return redirect(url_for("developer.theme"))

        for key in ("main_color", "main_dark", "bg_color", "text_color"):
            set_setting(key, valid_color(request.form.get(key, ""), DEFAULTS[key]))

        font = request.form.get("font", "Tahoma")
        set_setting("font", font if font in FONTS else "Tahoma")

        try:
            size = min(max(int(request.form.get("font_size", 16)), 12), 22)
        except ValueError:
            size = 16
        set_setting("font_size", str(size))

        radius = request.form.get("btn_radius", "")
        set_setting("btn_radius", radius if radius in RADIUS else "")

        db.session.commit()
        flash("تم حفظ الشكل", "success")
        return redirect(url_for("developer.theme"))

    return render_template("developer/theme.html", values=get_settings(),
                           fonts=list(FONTS.keys()), radii=RADIUS)


# ---------------------------------------------------
# تعديل كل نصوص الواجهة
# ---------------------------------------------------
@developer_bp.route("/texts", methods=["GET", "POST"])
@roles_required("developer")
def texts():
    if request.method == "POST":
        if request.form.get("action") == "reset_all":
            delete_prefix("txt.")
            db.session.commit()
            flash("رجعت كل النصوص للأصل", "success")
            return redirect(url_for("developer.texts"))

        for key, (ar, en) in TEXT.items():
            for lang, default in (("ar", ar), ("en", en)):
                sent = request.form.get(f"{lang}__{key}")
                if sent is None:
                    continue
                full_key = f"txt.{lang}.{key}"
                if not sent.strip() or sent == default:
                    delete_setting(full_key)
                else:
                    set_setting(full_key, sent)
        db.session.commit()
        flash("تم حفظ النصوص", "success")
        return redirect(url_for("developer.texts"))

    saved = {r.key: r.value for r in
             SiteSetting.query.filter(SiteSetting.key.like("txt.%")).all()}
    rows = []
    for key, (ar, en) in TEXT.items():
        ar_val = saved.get(f"txt.ar.{key}", ar)
        en_val = saved.get(f"txt.en.{key}", en)
        rows.append({
            "key": key, "ar_default": ar, "en_default": en,
            "ar_val": ar_val, "en_val": en_val,
            "changed": ar_val != ar or en_val != en,
        })
    return render_template("developer/texts.html", rows=rows)