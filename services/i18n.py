from flask import session, request, has_request_context, g

# صفحات لوحات الإدارة والمطور تبقى عربي دائماً
ADMIN_BLUEPRINTS = ("admin", "admin_fees", "admin_comments", "admin_applications",
                    "developer", "developer_staff", "developer_errors")

# كل النصوص: "المفتاح": ("العربي", "English")
TEXT = {
    # ---------- الشريط والفوتر ----------
    "logo_alt": ("شعار الروضة", "Kindergarten logo"),
    "nav_home": ("الرئيسية", "Home"),
    "nav_programs": ("البرامج", "Programs"),
    "nav_fees": ("الرسوم", "Fees"),
    "nav_register": ("التسجيل", "Register"),
    "nav_my_applications": ("طلباتي", "My applications"),
    "nav_review": ("⭐ قيّمنا", "⭐ Rate us"),
    "nav_admin_applications": ("إدارة الطلبات", "Manage Applications"),
    "nav_admin_programs": ("إدارة البرامج", "Manage Programs"),
    "nav_admin_fees": ("إدارة الرسوم", "Manage Fees"),
    "nav_admin_comments": ("إدارة التعليقات", "Manage Comments"),
    "nav_developer": ("لوحة المطور", "Developer Panel"),
    "nav_change_password": ("تغيير كلمة المرور", "Change password"),
    "login": ("تسجيل الدخول", "Log in"),
    "logout": ("تسجيل الخروج", "Log out"),
    "welcome": ("أهلاً", "Welcome"),
    "copyright": ("جميع الحقوق محفوظة 2027", "All rights reserved 2027"),

    # ---------- الرئيسية ----------
    "home_title": ("أهلاً بكم في روضتنا", "Welcome to our kindergarten"),
    "register_child": ("سجّل طفلك الآن", "Register your child"),
    "our_vision": ("رؤيتنا", "Our Vision"),
    "founded": ("سنة التأسيس", "Year Founded"),
    "address": ("العنوان", "Address"),
    "our_location": ("موقعنا", "Our Location"),
    "map_soon": ("سيتم إضافة الخريطة هنا.", "The map will be added here."),
    "directions": ("الاتجاهات", "Get Directions"),
    "your_opinion": ("رأيكم يهمنا ⭐", "We Value Your Opinion ⭐"),
    "review_text": ("تقييمكم على قوقل ماب يساعد أهالي آخرين يوصلون لنا",
                    "Your Google Maps review helps other families find us"),
    "rate_google": ("قيّمنا على قوقل ماب", "Rate us on Google Maps"),
    "review_soon": ("سيتم إضافة رابط التقييم هنا.", "The review link will be added here."),

    # ---------- التعليقات ----------
    "parents_say": ("آراء الأهالي", "What Parents Say"),
    "no_comments": ("كوني أول من يشاركنا رأيه!", "Be the first to share your opinion!"),
    "share_opinion": ("شاركنا رأيك", "Share Your Opinion"),
    "your_name": ("اسمك", "Your name"),
    "your_comment": ("اكتب تعليقك هنا", "Write your comment here"),
    "send_comment": ("إرسال التعليق", "Send comment"),
    "comment_note": ("يظهر تعليقك بعد مراجعة إدارة الروضة", "Your comment will appear after review by the kindergarten"),
    "msg_comment_sent": ("شكراً لك! وصل تعليقك وسيظهر بعد مراجعة الإدارة", "Thank you! Your comment was received and will appear after review"),
    "msg_comment_empty": ("اكتب اسمك وتعليقك", "Please write your name and comment"),
    "msg_comment_wait": ("انتظر دقيقة قبل إرسال تعليق آخر", "Please wait a minute before sending another comment"),

    # ---------- البرامج ----------
    "page_programs": ("برامجنا", "Our Programs"),
    "programs_soon": ("سيتم إضافة البرامج قريباً.", "Programs will be added soon."),

    # ---------- الرسوم ----------
    "page_fees": ("الرسوم الدراسية", "Tuition Fees"),
    "currency": ("ريال", "SAR"),
    "discount": ("خصم", "Discount"),
    "offer_until": ("العرض ساري حتى", "Offer valid until"),
    "fees_soon": ("سيتم إضافة الرسوم قريباً.", "Fees will be added soon."),
    "payment_methods": ("طرق الدفع", "Payment Methods"),
    "payments_soon": ("سيتم إضافة طرق الدفع قريباً.", "Payment methods will be added soon."),

    # ---------- تسجيل الطفل ----------
    "reg_title": ("تسجيل طفل جديد", "Register a new child"),
    "reg_intro": ("عبّي بيانات الطفل وبنراجع طلبك ونتواصل معك.", "Fill in your child's details and we will review your request and contact you."),
    "reg_level": ("المرحلة", "Level"),
    "reg_choose": ("اختر المرحلة", "Choose a level"),
    "reg_child_name": ("اسم الطفل الكامل", "Child's full name"),
    "reg_birthdate": ("تاريخ ميلاد الطفل", "Child's date of birth"),
    "reg_gender": ("الجنس", "Gender"),
    "reg_male": ("ذكر", "Male"),
    "reg_female": ("أنثى", "Female"),
    "reg_notes": ("ملاحظات (اختياري): حساسية، احتياجات خاصة، أي شيء تحب نعرفه",
                  "Notes (optional): allergies, special needs, anything you want us to know"),
    "reg_interview_title": ("المقابلة الشخصية", "Personal interview"),
    "reg_interview_note": ("المقابلة إلزامية قبل القبول. بعد مراجعة الطلب ستصلكم رسالة على الإيميل أو رقم الجوال المسجّل فيها كل تفاصيل المقابلة وموعدها.",
                           "An interview is required before admission. After your request is reviewed, you will receive a message on your registered email or mobile number with all the interview details and the date."),
    "reg_submit": ("إرسال الطلب", "Submit request"),
    "reg_login_hint": ("لازم تسجّل دخولك أول لتسجيل طفلك", "Please log in first to register your child"),

    "done_title": ("تم استلام طلبك", "Your request was received"),
    "done_text": ("شكراً لك! حفظنا طلبك وبنراجعه. بيوصلكم إشعار على الإيميل أو رقم الجوال المسجّل فيه تفاصيل المقابلة وموعدها.",
                  "Thank you! We saved your request and will review it. You will receive a message on your registered email or mobile number with the interview details and date."),
    "app_number": ("رقم الطلب", "Request number"),
    "app_time": ("وقت الطلب", "Request time"),
    "my_apps": ("طلباتي", "My applications"),
    "my_apps_empty": ("ما عندك طلبات بعد.", "You have no requests yet."),
    "app_child": ("الطفل", "Child"),
    "app_status": ("الحالة", "Status"),
    "app_interview": ("موعد المقابلة", "Interview date"),
    "app_interview_pending": ("سيصلكم إشعار بالتفاصيل", "You will be notified with the details"),
    "new_request": ("طلب جديد", "New request"),

    "status_pending": ("قيد المراجعة", "Under review"),
    "status_interview": ("بانتظار المقابلة", "Interview pending"),
    "status_approved": ("مقبول", "Accepted"),
    "status_rejected": ("مرفوض", "Rejected"),

    "msg_choose_level": ("اختر المرحلة", "Please choose a level"),
    "msg_child_name": ("اكتب اسم الطفل", "Please enter the child's name"),
    "msg_child_birth": ("تاريخ الميلاد غير صحيح", "The date of birth is not valid"),
    "msg_child_gender": ("اختر الجنس", "Please choose the gender"),
    "msg_duplicate_app": ("عندك طلب مشابه لنفس الطفل والمرحلة قيد المراجعة", "You already have a similar request for this child and level under review"),

    # ---------- الدخول والتسجيل ----------
    "title_login": ("تسجيل الدخول", "Log in"),
    "title_register": ("إنشاء حساب جديد", "Create an Account"),
    "have_account": ("عندي حساب", "I have an account"),
    "new_user": ("مستخدم جديد", "New user"),
    "first_name": ("الاسم الأول", "First name"),
    "last_name": ("الاسم الأخير", "Last name"),
    "email": ("الإيميل", "Email"),
    "phone": ("رقم الجوال (05xxxxxxxx)", "Mobile number (05xxxxxxxx)"),
    "phone_title": ("يجب أن يبدأ بـ 05 ويتكون من 10 أرقام", "Must start with 05 and be 10 digits"),
    "password": ("كلمة المرور", "Password"),
    "password_hint": ("كلمة المرور يجب ان تحتوي: 8 خانات على الأقل، حرف كبير، 3 حروف صغيرة، 3 أرقام، ورمز واحد (مثل ! @ #)",
                      "Password must contain: at least 8 characters, 1 uppercase letter, 3 lowercase letters, 3 digits, and 1 symbol (e.g. ! @ #)"),
    "confirm_password": ("تحقق من كلمة المرور", "Confirm password"),
    "create_account": ("إنشاء الحساب", "Create account"),
    "sign_in": ("دخول", "Sign in"),

    # ---------- رسائل النظام ----------
    "msg_login_required": ("سجّل دخولك أولاً للمتابعة", "Please log in first to continue"),
    "msg_fill_all": ("عبّي جميع الحقول", "Please fill in all fields"),
    "msg_phone": ("رقم الجوال لازم يبدأ بـ 05 ويتكون من 10 أرقام", "Mobile number must start with 05 and be 10 digits"),
    "msg_pass_mismatch": ("كلمتا المرور غير متطابقتين", "Passwords do not match"),
    "msg_pass_weak": ("كلمة المرور ضعيفة، ينقصها: ", "Weak password. Missing: "),
    "msg_email_exists": ("هذا الإيميل مسجّل من قبل", "This email is already registered"),
    "msg_account_created": ("تم إنشاء حسابك بنجاح", "Your account has been created"),
    "msg_bad_login": ("الإيميل أو كلمة المرور غير صحيحة", "Incorrect email or password"),
    "msg_too_many": ("محاولات دخول كثيرة. حاول مرة ثانية بعد 15 دقيقة.",
                     "Too many login attempts. Please try again in 15 minutes."),

    # ---------- شروط كلمة المرور ----------
    "pw_len": ("8 خانات على الأقل", "at least 8 characters"),
    "pw_upper": ("حرف كبير واحد على الأقل (A-Z)", "1 uppercase letter (A-Z)"),
    "pw_lower": ("3 حروف صغيرة على الأقل (a-z)", "at least 3 lowercase letters (a-z)"),
    "pw_digit": ("3 أرقام على الأقل (0-9)", "at least 3 digits (0-9)"),
    "pw_symbol": ("رمز واحد على الأقل مثل ! @ # $ %", "1 symbol such as ! @ # $ %"),

    # ---------- استعادة وتغيير كلمة المرور ----------
    "forgot_link": ("نسيت كلمة المرور؟", "Forgot your password?"),
    "forgot_title": ("استعادة كلمة المرور", "Reset your password"),
    "forgot_hint": ("اكتب إيميلك وبنرسل لك رمز تحقق من 6 أرقام",
                    "Enter your email and we will send you a 6-digit verification code"),
    "send_code": ("إرسال الرمز", "Send code"),
    "verify_title": ("إدخال رمز التحقق", "Enter verification code"),
    "verify_hint": ("اكتب الرمز المكوّن من 6 أرقام اللي وصلك", "Enter the 6-digit code we sent you"),
    "code_placeholder": ("رمز التحقق", "Verification code"),
    "verify_btn": ("تحقق", "Verify"),
    "resend_code": ("لم يصلك الرمز؟ إعادة الإرسال", "Did not get the code? Resend"),
    "reset_title": ("تعيين كلمة مرور جديدة", "Set a new password"),
    "new_password": ("كلمة المرور الجديدة", "New password"),
    "save_password": ("حفظ كلمة المرور", "Save password"),
    "change_pw_title": ("تغيير كلمة المرور", "Change password"),
    "current_password": ("كلمة المرور الحالية", "Current password"),
    "back_to_login": ("رجوع لتسجيل الدخول", "Back to log in"),
    "must_change_note": ("كلمة مرورك مؤقتة، لازم تغيّرها قبل ما تكمل", "Your password is temporary. Please change it before continuing"),
    "msg_code_sent": ("لو الحساب موجود، أرسلنا لك رمز التحقق (صالح 10 دقائق)",
                      "If the account exists, we sent you a verification code (valid for 10 minutes)"),
    "msg_code_wrong": ("الرمز غير صحيح", "The code is incorrect"),
    "msg_code_expired": ("الرمز منتهي أو غير صالح، اطلب رمز جديد", "The code is expired or invalid. Please request a new one"),
    "msg_code_body": ("رمز التحقق الخاص بك: {code}\nصالح لمدة {minutes} دقائق. لا تشاركه مع أحد.",
                      "Your verification code: {code}\nValid for {minutes} minutes. Do not share it with anyone."),
    "mail_code_subject": ("رمز التحقق لاستعادة كلمة المرور", "Password reset verification code"),
    "msg_pw_changed": ("تم تغيير كلمة المرور", "Your password has been changed"),
    "msg_bad_current": ("كلمة المرور الحالية غير صحيحة", "The current password is incorrect"),
}


def current_lang():
    """اللغة الحالية: عربي دائماً في لوحات الإدارة، وغيرها حسب اختيار الزائر."""
    if has_request_context():
        if request.blueprint in ADMIN_BLUEPRINTS:
            return "ar"
        lang = session.get("lang", "ar")
        return lang if lang in ("ar", "en") else "ar"
    return "ar"


def _overrides():
    """تعديلات المطور على النصوص (تنقرأ مرة وحدة لكل طلب)."""
    if not has_request_context():
        return {}
    if "text_overrides" not in g:
        from models import SiteSetting
        rows = SiteSetting.query.filter(SiteSetting.key.like("txt.%")).all()
        g.text_overrides = {r.key: r.value for r in rows}
    return g.text_overrides


def t(key):
    """ترجع النص بلغة الصفحة الحالية (تعديل المطور أول، ثم الأصل)."""
    pair = TEXT.get(key)
    if not pair:
        return key
    lang = current_lang()
    custom = _overrides().get(f"txt.{lang}.{key}")
    if custom:
        return custom
    return pair[1] if lang == "en" else pair[0]


def loc(obj, field):
    """ترجع field_en لو الصفحة إنجليزي والخانة معبّأة، وإلا field_ar."""
    arabic = getattr(obj, field + "_ar", "") or ""
    if current_lang() == "en":
        english = getattr(obj, field + "_en", None)
        if english:
            return english
    return arabic