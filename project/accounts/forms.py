from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.validators import RegexValidator

from .models import Student
from .services import can_request_staff, submit_staff_request

INVALID_LOGIN = "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง"
PHONE_MESSAGE = "กรุณากรอกเบอร์โทรศัพท์ให้ถูกต้อง (เป็นตัวเลข 10 หลัก)"

phone_validator = RegexValidator(r"^0[689]\d{8}$", PHONE_MESSAGE)  # ตัดสินใจ M1 ข้อ 1

INPUT = "w-full border border-gray-300 rounded-xl px-3.5 py-2 text-sm focus:outline-none focus:ring-2"


class AdminLoginForm(AuthenticationForm):
    """UC-15 ช่องทางที่ 2: รับเฉพาะ Django superuser · ผิดทุกกรณีใช้ข้อความเดียวกัน (ไม่บอกว่าผิดที่ช่องไหน)"""

    error_messages = {"invalid_login": INVALID_LOGIN, "inactive": INVALID_LOGIN}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cls = f"{INPUT} font-mono focus:ring-purple-500/20 focus:border-purple-500"
        self.fields["username"].widget.attrs.update({"class": cls, "id": "p_login_admin_user", "autocomplete": "username"})
        self.fields["password"].widget.attrs.update({"class": cls, "id": "p_login_admin_pass"})

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_superuser:
            raise forms.ValidationError(INVALID_LOGIN, code="invalid_login")


class FirstTimeSetupForm(forms.Form):
    """UC-15: ผู้ใช้กรอกเบอร์โทร (และตรวจชื่อ) ก่อนเข้าใช้งานครั้งแรก"""

    name = forms.CharField(label="ชื่อ - นามสกุล", max_length=150)
    phone = forms.CharField(label="เบอร์โทรศัพท์ติดต่อ (10 หลัก)", max_length=10, validators=[phone_validator])

    want_staff = forms.BooleanField(label="ต้องการขอสิทธิ์เป็นเจ้าหน้าที่ดูแลคลัง", required=False)
    staff_reason = forms.CharField(label="สังกัด / หน้าที่รับผิดชอบ (ไม่บังคับ)", required=False, max_length=255)

    def __init__(self, *args, student, **kwargs):
        self.student = student
        super().__init__(*args, **kwargs)
        self.offer_staff = can_request_staff(student)  # UC-39: เสนอเฉพาะผู้ที่ขอได้
        self.fields["staff_reason"].widget.attrs.update({
            "class": f"{INPUT} bg-white focus:ring-blue-500/20 focus:border-blue-500",
            "placeholder": "เช่น เจ้าหน้าที่ดูแลห้องปฏิบัติการคอมพิวเตอร์ ตึก EN6",
        })
        self.fields["want_staff"].widget.attrs.update({"x-model": "wantStaff", "class": "mt-0.5 w-4 h-4"})
        attrs = {"class": f"{INPUT} focus:ring-blue-500/20 focus:border-blue-500"}
        self.fields["name"].widget.attrs.update(attrs)
        self.fields["phone"].widget.attrs.update(attrs | {"inputmode": "numeric", "placeholder": "เช่น 0812345678"})

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def save(self):
        ubu = self.student.user
        ubu.name = self.cleaned_data["name"]
        ubu.save(update_fields=["name"])
        self.student.phone = self.cleaned_data["phone"]
        self.student.save(update_fields=["phone"])
        if self.offer_staff and self.cleaned_data.get("want_staff"):
            submit_staff_request(self.student, self.cleaned_data["staff_reason"])
        return self.student


class ProfileForm(forms.ModelForm):
    """UC-13: โหมดแก้ไขของโปรไฟล์ แก้ได้ชื่อ-นามสกุลและเบอร์โทร (อีเมลล็อก)

    ชื่อแก้ได้เพิ่มจาก UC-13 (ผู้ใช้ขอ 2026-11-13 · ดู docs/conflicts.md)
    """

    name = forms.CharField(label="ชื่อ - นามสกุล", max_length=150)
    phone = forms.CharField(label="เบอร์โทรศัพท์ติดต่อ", max_length=10, validators=[phone_validator])

    class Meta:
        model = Student
        fields = ["phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name"].initial = self.instance.user.name
        self.fields["name"].widget.attrs.update({
            "id": "p_profile_f-name",
            "class": "w-full border border-blue-400 rounded-xl px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20",
        })
        self.fields["phone"].widget.attrs.update({
            "id": "p_profile_f-phone", "maxlength": "10", "inputmode": "numeric",
            "placeholder": "ระบุเบอร์โทรศัพท์ 10 หลัก เช่น 0812345678",
            "class": "w-full border border-blue-400 rounded-xl px-3 py-2 text-sm font-mono focus:outline-none focus:ring-2 focus:ring-blue-500/20",
        })

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("กรุณากรอกชื่อ - นามสกุล")
        return name

    def save(self, commit=True):
        student = super().save(commit=commit)
        ubu = student.user
        ubu.name = self.cleaned_data["name"]
        if commit:
            ubu.save(update_fields=["name"])
        return student
