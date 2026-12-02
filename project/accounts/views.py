from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import AdminLoginForm, FirstTimeSetupForm, ProfileForm
from .navigation import NAV_BY_KEY, NAV_ROLES, home_url
from .permissions import role_required

from .roles import ADMIN, SESSION_KEY, STAFF, STUDENT, available_roles, get_role, get_ubu_user
from .services import can_request_staff, cancel_staff_request, gating_staff_request, submit_staff_request


class CustomLoginView(LoginView):
    """UC-15 — หน้าเข้าสู่ระบบ 2 ช่องทาง

    GET  /accounts/login/            → แท็บ UBU SSO (ปุ่มไป Google ผ่าน allauth)
    GET  /accounts/login/?tab=admin  → แท็บผู้ดูแลระบบ
    POST /accounts/login/admin/      → ตรวจ username/password ของ Django superuser
    """

    template_name = 'accounts/login.html'
    form_class = AdminLoginForm
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        is_admin = self.request.method == 'POST' or self.request.GET.get('tab') == 'admin'
        ctx['active_tab'] = 'admin' if is_admin else 'sso'
        return ctx

    def get_success_url(self):
        return reverse_lazy('home')


@require_POST
@login_required
def switch_role_view(request):
    """UC-33 Role Switching: ผู้ใช้ Dual-Role (นักศึกษา + เจ้าหน้าที่) สลับโหมดแล้วไปหน้าแรกของโหมดนั้น"""
    role = request.POST.get("role")
    roles = available_roles(request.user)
    if len(roles) < 2 or role not in roles:
        raise PermissionDenied("บัญชีนี้ไม่สามารถสลับเป็นบทบาทดังกล่าวได้")
    request.session[SESSION_KEY] = role
    request.user._active_role = role
    return redirect(home_url(role))


def logout_view(request):
    was_admin = request.user.is_authenticated and get_role(request.user) == ADMIN
    logout(request)
    if was_admin:  # แอดมินออกจากระบบแล้วกลับหน้าเข้าสู่ระบบของแอดมิน ไม่ใช่หน้า Google รวม
        return redirect(f"{reverse('accounts:login')}?tab=admin")
    return redirect('accounts:login')


@login_required
def home_view(request):
    """UC-15 ข้อ 5: นำเข้าหน้าหลักตามบทบาท (นศ. → หน้าคำขอ, จนท. → แดชบอร์ด, แอดมิน → จัดการผู้ใช้)"""
    role = get_role(request.user)
    if role is None:
        raise PermissionDenied("บัญชีนี้ยังไม่มีบทบาทในระบบ กรุณาติดต่อผู้ดูแลระบบ")
    return redirect(home_url(role))


@login_required
def coming_soon_view(request, key):
    """หน้าชั่วคราวของเมนูที่ยังไม่ได้ทำ (เฟส 3 จะแทนด้วยหน้าจริงทีละ module)"""
    if key not in NAV_BY_KEY:
        raise Http404
    _, item = NAV_BY_KEY[key]
    if get_role(request.user) not in NAV_ROLES[key]:
        raise PermissionDenied("บทบาทของคุณไม่มีสิทธิ์เข้าถึงหน้านี้")
    return render(request, 'coming_soon.html', {'page_item': item})


@require_POST
@login_required
def staff_request_cancel_view(request):
    """UC-39 Alternative: ยกเลิกคำขอสิทธิ์เจ้าหน้าที่จากหน้ารอยืนยันสิทธิ์"""
    try:
        cancel_staff_request(get_ubu_user(request.user).student)
    except ValidationError as e:
        messages.error(request, e.messages[0])
    else:
        messages.success(request, 'ยกเลิกคำขอสิทธิ์เจ้าหน้าที่แล้ว')
    return redirect('accounts:profile' if request.POST.get('from') == 'profile' else 'home')


@login_required
def staff_pending_view(request):
    """UC-39: หน้ารอยืนยันสิทธิ์ — ผู้ที่ขอสิทธิ์เจ้าหน้าที่ยังไม่ได้ใช้งานหน้าอื่นจนกว่าแอดมินพิจารณา"""
    ubu = get_ubu_user(request.user)
    req = gating_staff_request(ubu.student) if ubu and ubu.is_student else None
    if not req:
        return redirect('home')
    return render(request, 'accounts/staff_pending.html', {'ubu_user': ubu, 'staff_request': req})


@login_required
def blocked_view(request):
    """UC-15 Alternative Flow: บัญชีถูกระงับสิทธิ์"""
    ubu = get_ubu_user(request.user)
    if not ubu or not ubu.blocked:
        return redirect('home')
    return render(request, 'accounts/blocked.html', {'ubu_user': ubu})


def _safe_next(request):
    nxt = request.POST.get('next') or request.GET.get('next')
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return None


@login_required
def first_time_setup_view(request):
    """UC-15 ข้อ 3ก (FirstTimeSetupView): บันทึกชื่อ + เบอร์โทร 10 หลัก ก่อนเข้าใช้งาน"""
    ubu = get_ubu_user(request.user)
    if not ubu or not ubu.is_student or ubu.student.is_profile_complete:
        return redirect('home')
    student = ubu.student
    form = FirstTimeSetupForm(
        request.POST or None, student=student,
        initial={'name': ubu.name, 'phone': ubu.phone},
    )
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'บันทึกข้อมูลเรียบร้อย ยินดีต้อนรับสู่ YuemDee')
        return redirect('home')
    return render(request, 'accounts/onboarding.html', {'form': form, 'ubu_user': ubu})


@role_required(STUDENT, STAFF)
def profile_view(request):
    """UC-13 (ProfileDetailView / ProfileUpdateView): โหมดดูเป็นค่าเริ่มต้น · ?edit=1 = โหมดแก้ไขเบอร์โทร

    มาจาก UC-06 ด้วย ?next=<url> → เปิดโหมดแก้ไข แสดงแถบเตือน และบันทึกแล้วพากลับไปหน้าเดิม
    """
    ubu = get_ubu_user(request.user)
    student = ubu.student if ubu.is_student else None  # เจ้าหน้าที่ล้วนไม่มีแถวผู้ยืม
    nxt = _safe_next(request)
    edit_mode = request.method == 'POST' or request.GET.get('edit') == '1' or bool(nxt)

    form = ProfileForm(request.POST or None, instance=ubu)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'บันทึกข้อมูลส่วนตัวสำเร็จ')
        return redirect(nxt or reverse('accounts:profile'))

    show_staff_card = get_role(request.user) == STUDENT  # ขอสิทธิ์ได้เฉพาะตอนใช้โหมดผู้ยืม
    staff_request = student.staff_requests.first() if show_staff_card else None  # ล่าสุด
    return render(request, 'accounts/profile.html', {
        'show_staff_card': show_staff_card, 'staff_request': staff_request,
        'can_request_staff': show_staff_card and can_request_staff(student),
        'has_staff_role': ubu.is_staff_member,
        'ubu_user': ubu, 'student': student, 'form': form,
        'edit_mode': edit_mode, 'next': nxt,
    })


@require_POST
@role_required(STUDENT)
def staff_request_view(request):
    """UC-39: ขอสิทธิ์เจ้าหน้าที่จากหน้าโปรไฟล์"""
    try:
        submit_staff_request(get_ubu_user(request.user).student, request.POST.get('reason'))
    except ValidationError as e:
        messages.error(request, e.messages[0])
    else:
        messages.success(request, 'ส่งคำขอสิทธิ์เจ้าหน้าที่ให้แอดมินพิจารณาแล้ว')
    return redirect('accounts:profile')

