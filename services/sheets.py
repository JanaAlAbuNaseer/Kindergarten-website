import json
import os

# أعمدة الشيت بالترتيب (العمود الأول لازم يكون رقم الطلب)
HEADERS = [
    "رقم الطلب", "وقت الطلب", "اسم الطفل", "تاريخ الميلاد", "الجنس", "المرحلة",
    "ولي الأمر", "الجوال", "الإيميل", "ملاحظات", "الحالة", "موعد المقابلة", "آخر تحديث",
]

BASEDIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make_config(sheet_id):
    """إعدادات الربط: رقم الشيت (من الإعدادات أو .env) ومكان ملف المفاتيح."""
    return {
        "sheet_id": (sheet_id or "").strip(),
        "credentials": os.environ.get("GOOGLE_CREDENTIALS") or os.path.join(BASEDIR, "credentials.json"),
    }


def row_from(d):
    """يحوّل بيانات الطلب إلى صف نصوص بنفس ترتيب الأعمدة."""
    return [str(x) for x in (
        d["id"], d["created_at"], d["child_name"], d["birthdate"], d["gender"], d["level"],
        d["parent"], d["phone"], d["email"], d["notes"], d["status"], d["interview_at"], d["updated"],
    )]


def gspread_installed():
    try:
        import gspread  # noqa: F401
        return True
    except ImportError:
        return False


def service_email(cfg):
    """إيميل حساب الخدمة (اللي لازم تشاركين الشيت معه). ما نقرأ أي سر غيره."""
    try:
        with open(cfg["credentials"], encoding="utf-8") as f:
            return json.load(f).get("client_email", "")
    except Exception:
        return ""


def status(cfg):
    return {
        "library": gspread_installed(),
        "file": os.path.isfile(cfg["credentials"]),
        "sheet_id": bool(cfg["sheet_id"]),
        "service_email": service_email(cfg),
    }


def is_configured(cfg):
    s = status(cfg)
    return s["library"] and s["file"] and s["sheet_id"]


def _open(cfg):
    import gspread
    gc = gspread.service_account(filename=cfg["credentials"])
    return gc.open_by_key(cfg["sheet_id"]).sheet1


def ensure_header(ws):
    """لو الصف الأول فاضي نكتب العناوين. لو فيه شيء ما نلمسه."""
    first = ws.row_values(1)
    if not any(first):
        ws.update(range_name="A1", values=[HEADERS])
        try:
            ws.format("A1:M1", {"textFormat": {"bold": True}})
            ws.freeze(rows=1)
        except Exception:
            pass


def upsert(cfg, data, ws=None):
    """يضيف الطلب لو جديد، أو يحدّث صفه لو موجود. ترجع 'added' أو 'updated'."""
    ws = ws or _open(cfg)
    ensure_header(ws)
    values = row_from(data)
    ids = ws.col_values(1)
    sid = str(data["id"])
    if sid in ids:
        idx = ids.index(sid) + 1
        ws.update(range_name=f"A{idx}", values=[values], value_input_option="RAW")
        return "updated"
    ws.append_row(values, value_input_option="RAW")
    return "added"


def sync_all(cfg, rows, ws=None):
    """يرفع كل الطلبات مرة وحدة. ترجع (عدد المحدّث, عدد المضاف)."""
    ws = ws or _open(cfg)
    ensure_header(ws)
    ids = ws.col_values(1)
    updates, new = [], []
    for d in rows:
        values = row_from(d)
        sid = str(d["id"])
        if sid in ids:
            updates.append({"range": f"A{ids.index(sid) + 1}", "values": [values]})
        else:
            new.append(values)
    if updates:
        ws.batch_update(updates, value_input_option="RAW")
    if new:
        ws.append_rows(new, value_input_option="RAW")
    return len(updates), len(new)


def test_connection(cfg):
    """يفتح الشيت ويرجع اسمه. لو فيه مشكلة يرفع خطأ واضح."""
    import gspread
    gc = gspread.service_account(filename=cfg["credentials"])
    sh = gc.open_by_key(cfg["sheet_id"])
    ensure_header(sh.sheet1)
    return sh.title