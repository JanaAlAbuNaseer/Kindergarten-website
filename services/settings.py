from models import db, SiteSetting

# القيم الافتراضية (المطور يغيّرها من لوحته، وتتخزن في القاعدة)
DEFAULTS = {
    "school_name": "اسم الروضة",
    "school_name_en": "Kindergarten Name",

    "about": "نص تعريفي عن الروضة: من نحن، وكيف نعتني بأطفالنا ونعلّمهم في بيئة آمنة وممتعة.",
    "about_en": "About our kindergarten: who we are, and how we care for and teach our children in a safe and joyful environment.",

    "vision": "نص رؤية الروضة: نربّي جيلاً واثقاً بنفسه، متمسكاً بدينه وهويته، ومحباً للتعلّم.",
    "vision_en": "Our vision: raising a confident generation, firm in its faith and identity, and in love with learning.",

    "founded_year": "2010",

    "address": "خميس مشيط، منطقة عسير",
    "address_en": "Khamis Mushait, Asir Region",

    "map_embed_url": "",                                        # الصقي رابط التضمين الحقيقي من قوقل ماب
    "directions_url": "https://maps.google.com/?q=demo",        # وهمي مبدئي
    "google_review_url": "https://g.page/r/demo/review",        # وهمي مبدئي

    # ---------- السوشيال (وهمية مبدئياً، فرّغي الخانة لإخفاء الأيقونة) ----------
    "social_instagram": "https://instagram.com/demo_kindergarten",
    "social_tiktok": "https://tiktok.com/@demo_kindergarten",
    "social_snapchat": "https://snapchat.com/add/demo_kindergarten",
    "social_whatsapp": "https://wa.me/966500000000",
    "social_x": "https://x.com/demo_kindergarten",
    "social_youtube": "",

    # ---------- صور أيقونات السوشيال (اسم الملف المرفوع، الفاضي = حروف) ----------
    "social_icon_instagram": "",
    "social_icon_tiktok": "",
    "social_icon_snapchat": "",
    "social_icon_whatsapp": "",
    "social_icon_x": "",
    "social_icon_youtube": "",

    # رابط فورم التسجيل الخارجي (قوقل فورمز مثلاً). الفاضي = تسجيل الموقع الداخلي
    "registration_form_url": "",

    "logo_file": "",

    # ---------- الشكل ----------
    "main_color": "#2e86c1",
    "main_dark": "#1b4f72",
    "bg_color": "#f7f9fb",
    "text_color": "#222222",
    "font": "Tahoma",
    "font_size": "16",
    "btn_radius": "",
}

# (مفتاح الرابط, الاسم, الاختصار لو ما فيه صورة)
SOCIAL_KEYS = [
    ("social_instagram", "انستقرام", "IG"),
    ("social_tiktok", "تيك توك", "TT"),
    ("social_snapchat", "سناب شات", "SC"),
    ("social_whatsapp", "واتساب", "WA"),
    ("social_x", "إكس (تويتر)", "X"),
    ("social_youtube", "يوتيوب", "YT"),
]


def icon_key(social_key):
    """social_instagram -> social_icon_instagram"""
    return social_key.replace("social_", "social_icon_", 1)


def get_settings():
    """القيمة من القاعدة، وإذا ما فيه تاخذ الافتراضية. خانات السوشيال الفاضية تبقى فاضية."""
    saved = {s.key: s.value for s in SiteSetting.query.all()}
    result = {}
    for key, default in DEFAULTS.items():
        if key.startswith("social_"):
            result[key] = (saved[key] or "") if key in saved else default
        else:
            result[key] = saved.get(key) or default
    return result


def set_setting(key, value):
    row = SiteSetting.query.filter_by(key=key).first()
    if row:
        row.value = value
    else:
        db.session.add(SiteSetting(key=key, value=value))


def delete_setting(key):
    SiteSetting.query.filter_by(key=key).delete()


def delete_prefix(prefix):
    SiteSetting.query.filter(SiteSetting.key.like(prefix + "%")).delete(synchronize_session=False)