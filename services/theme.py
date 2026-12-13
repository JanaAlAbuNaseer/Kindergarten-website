import re

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")

# الخطوط المتاحة: الاسم -> (عائلة الخط, رابط قوقل فونتس أو None)
FONTS = {
    "Tahoma": ("Tahoma, Arial, sans-serif", None),
    "Cairo": ("'Cairo', Tahoma, sans-serif",
              "https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap"),
    "Tajawal": ("'Tajawal', Tahoma, sans-serif",
                "https://fonts.googleapis.com/css2?family=Tajawal:wght@400;700&display=swap"),
    "Almarai": ("'Almarai', Tahoma, sans-serif",
                "https://fonts.googleapis.com/css2?family=Almarai:wght@400;700&display=swap"),
    "Noto Kufi Arabic": ("'Noto Kufi Arabic', Tahoma, sans-serif",
                         "https://fonts.googleapis.com/css2?family=Noto+Kufi+Arabic:wght@400;700&display=swap"),
}

# استدارة الأزرار
RADIUS = {
    "": ("افتراضي", None),
    "sharp": ("حادة", "4px"),
    "medium": ("متوسطة", "12px"),
    "round": ("دائرية", "30px"),
}


def valid_color(value, default):
    return value if value and HEX.match(value) else default


def build_theme(s):
    """ترجع (CSS جاهز, رابط الخط أو None)."""
    font = s.get("font") if s.get("font") in FONTS else "Tahoma"
    family, link = FONTS[font]

    try:
        size = min(max(int(s.get("font_size") or 16), 12), 22)
    except ValueError:
        size = 16

    css = (
        ":root{"
        f"--main-color:{valid_color(s.get('main_color'), '#2e86c1')};"
        f"--main-dark:{valid_color(s.get('main_dark'), '#1b4f72')};"
        f"--bg-color:{valid_color(s.get('bg_color'), '#f7f9fb')};"
        f"--text-color:{valid_color(s.get('text_color'), '#222222')};"
        "}"
        f"body{{font-family:{family};font-size:{size}px;}}"
    )

    radius = RADIUS.get(s.get("btn_radius") or "", ("", None))[1]
    if radius:
        css += f".btn,.btn-lang,.btn-big,.subnav a,.inline-price button{{border-radius:{radius};}}"

    return css, link