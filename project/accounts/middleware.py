from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse

from .services import pending_staff_request
from .roles import ADMIN, SESSION_KEY, STUDENT, get_role, get_ubu_user

# ไม่ต้องตรวจ: Django admin, ไฟล์ static/media, dev reload
EXEMPT_PREFIXES = ("/admin/", "/static/", "/media/", "/__reload__/")
# หน้าของ accounts ที่ผู้ใช้ทุกสถานะต้องเข้าได้ (หน้าอื่นของ accounts เช่น profile ยังถูกตรวจตามปกติ)
OPEN_ACCOUNT_PAGES = {"login", "admin_login", "logout", "blocked", "onboarding", "switch_role", "staff_pending", "staff_request_cancel"}


def is_exempt(path):
    if path.startswith(EXEMPT_PREFIXES):
        return True
    try:
        match = resolve(path)
    except Resolver404:
        return True  # ปล่อยให้ Django ตอบ 404 เอง
    if match.namespace == "accounts":
        return match.url_name in OPEN_ACCOUNT_PAGES
    # URL ของ allauth (SSO callback ฯลฯ) อยู่ใต้ /accounts/ แต่ไม่มี namespace
    return path.startswith("/accounts/") and not match.namespace


class AccessGateMiddleware:
    """
    ทุก request ของผู้ใช้ที่ login แล้ว:
    1. ถูกระงับสิทธิ์ (USER.blocked) → หน้าแจ้งระงับสิทธิ์ แม้จะ login ค้างไว้ก่อนถูกระงับ (UC-15, UC-27, UC-32)
    2. นักศึกษาที่ยังไม่กรอกรหัสนักศึกษา/เบอร์โทร → หน้ากรอกข้อมูลครั้งแรก (UC-15 ข้อ 3ก)
    3. มีคำขอสิทธิ์เจ้าหน้าที่ที่รอพิจารณา → หน้ารอยืนยันสิทธิ์ (UC-39)

    ก่อนตรวจ: ใส่โหมดที่ผู้ใช้ Dual-Role เลือกไว้ใน session ลงที่ request.user._active_role (UC-33)
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            request.user._active_role = request.session.get(SESSION_KEY)
        redirect_to = self._gate(request)
        if redirect_to:
            return redirect(redirect_to)
        return self.get_response(request)

    def _gate(self, request):
        user = request.user
        if not user.is_authenticated or is_exempt(request.path_info):
            return None
        role = get_role(user)
        if role == ADMIN:
            return None
        ubu = get_ubu_user(user)
        if ubu and ubu.blocked:
            return reverse("accounts:blocked")
        if role == STUDENT and not ubu.student.is_profile_complete:
            return reverse("accounts:onboarding")
        if role == STUDENT and pending_staff_request(ubu.student):  # UC-39: รอแอดมินยืนยันสิทธิ์
            return reverse("accounts:staff_pending")
        return None
