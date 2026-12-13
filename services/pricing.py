from datetime import date
from models import Level, Discount


def is_running(d, today=None):
    """هل الخصم ساري الآن؟ (مفعّل وضمن تاريخه)"""
    today = today or date.today()
    if not d.is_active:
        return False
    if d.start_date and today < d.start_date:
        return False
    if d.end_date and today > d.end_date:
        return False
    return True


def discount_amount(d, fee):
    """قيمة الخصم بالريال على هذا السعر."""
    if d.kind == "percent":
        return round(fee * d.value / 100, 2)
    return min(d.value, fee)


def get_fee_rows():
    """صفوف صفحة الرسوم: المرحلة + السعر + أفضل خصم ساري + السعر النهائي."""
    discounts = [d for d in Discount.query.all() if is_running(d)]
    levels = (Level.query.filter_by(is_active=True)
              .order_by(Level.sort_order, Level.id).all())

    rows = []
    for lv in levels:
        best, best_amount = None, 0
        for d in discounts:
            if d.level_id is None or d.level_id == lv.id:
                amount = discount_amount(d, lv.fee)
                if amount > best_amount:
                    best, best_amount = d, amount
        rows.append({
            "level": lv,
            "fee": lv.fee,
            "discount": best,
            "final": lv.fee - best_amount,
        })
    return rows