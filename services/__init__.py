from models import SiteSetting

# القيم الافتراضية (تتغير لكل روضة بعدين من لوحة المطور)
DEFAULTS = {
    "about": "نص تعريفي عن الروضة: من نحن، وكيف نعتني بأطفالنا ونعلّمهم في بيئة آمنة وممتعة.",
    "vision": "نص رؤية الروضة: نربّي جيلاً واثقاً بنفسه، متمسكاً بدينه وهويته، ومحباً للتعلّم.",
    "founded_year": "2010",
    "address": "خميس مشيط، منطقة عسير",
    "map_embed_url": "",       # رابط التضمين من قوقل ماب
    "directions_url": "",      # رابط الاتجاهات
    "google_review_url": "",   # رابط التقييم على قوقل
}


def get_settings():
    """ترجع كل الإعدادات: القيمة من القاعدة، وإذا ما فيه تاخذ الافتراضية."""
    saved = {s.key: s.value for s in SiteSetting.query.all()}
    return {k: (saved.get(k) or v) for k, v in DEFAULTS.items()}