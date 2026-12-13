from getpass import getpass
from werkzeug.security import generate_password_hash
from app import app
from models import db, User

print("إنشاء حساب مدير أو مطور")
role = ""
while role not in ("admin", "developer"):
    role = input("الدور (اكتبي admin للمدير أو developer للمطور): ").strip().lower()

first = input("الاسم الأول: ").strip()
last = input("الاسم الأخير: ").strip()
email = input("الإيميل: ").strip().lower()
phone = input("الجوال (05xxxxxxxx): ").strip()
password = getpass("كلمة المرور (ما تظهر وانتِ تكتبين): ")

with app.app_context():
    user = User.query.filter_by(email=email).first()
    if user:
        user.role = role          # الحساب موجود: نغيّر دوره
        print("الحساب موجود، تم تغيير دوره إلى", role)
    else:
        user = User(first_name=first, last_name=last, email=email, phone=phone,
                    password_hash=generate_password_hash(password), role=role)
        db.session.add(user)
        print("تم إنشاء الحساب بدور", role)
    db.session.commit()