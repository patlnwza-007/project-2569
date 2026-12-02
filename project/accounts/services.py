from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Staff, StaffRequest, Student, UbuUser


@transaction.atomic
def link_sso_user(auth_user, name="", email=""):
    """UC-15: login SSO ครั้งแรก → ผูก/สร้าง USER และสร้าง STUDENT

    - ถ้ามี USER ที่แอดมินตั้ง Role Override ไว้ล่วงหน้า (อีเมลตรงกัน) ให้ผูกกับบัญชี login นี้
    - ถ้ายังไม่เป็นเจ้าหน้าที่ ให้เริ่มเป็นนักศึกษา (ตัดสินใจข้อ 1 = ก.)
    """
    email = (email or auth_user.email or "").lower()
    ubu_user, _ = UbuUser.objects.get_or_create(email=email, defaults={"name": name})
    changed = []
    if ubu_user.auth_user_id is None:
        ubu_user.auth_user = auth_user
        changed.append("auth_user")
    if not ubu_user.first_login:
        ubu_user.first_login = timezone.now()
        changed.append("first_login")
    if name and not ubu_user.name:
        ubu_user.name = name
        changed.append("name")
    if changed:
        ubu_user.save(update_fields=changed)
    if not ubu_user.is_staff_member and not ubu_user.is_student:
        Student.objects.create(user=ubu_user)
    return ubu_user


def can_request_staff(student):
    """UC-39 Pre-condition: ยังไม่มีสิทธิ์เจ้าหน้าที่ และไม่มีคำขอที่รอพิจารณา"""
    if Staff.objects.filter(user_id=student.pk, revoked_at__isnull=True).exists():
        return False
    return not student.staff_requests.filter(status=StaffRequest.Status.PENDING).exists()


def pending_staff_request(student):
    """คำขอสิทธิ์เจ้าหน้าที่ที่รอพิจารณา (UC-39)"""
    return student.staff_requests.filter(status=StaffRequest.Status.PENDING).first()


def gating_staff_request(student):
    """คำขอที่ส่งตอนกรอกข้อมูลครั้งแรกและยังรออยู่ → ผู้ใช้เข้าได้เฉพาะหน้ารอยืนยันสิทธิ์
    (ผู้ยืมที่ขอจากหน้าโปรไฟล์ไม่ถูกกัน ใช้งานเป็นผู้ยืมต่อได้ระหว่างรอ)"""
    return student.staff_requests.filter(status=StaffRequest.Status.PENDING, at_signup=True).first()


@transaction.atomic
def cancel_staff_request(student):
    """UC-39 Alternative: ผู้ขอยกเลิกคำขอที่รอพิจารณา → CANCELLED · กลับมาใช้งานผู้ยืมได้ตามปกติ"""
    req = StaffRequest.objects.select_for_update().filter(user=student, status=StaffRequest.Status.PENDING).first()
    if not req:
        raise ValidationError("ไม่มีคำขอที่รอพิจารณา หรือแอดมินพิจารณาไปแล้ว")
    req.status = StaffRequest.Status.CANCELLED
    req.save(update_fields=["status"])
    return req


@transaction.atomic
def submit_staff_request(student, reason, at_signup=False):
    reason = (reason or "").strip()
    Student.objects.select_for_update().get(pk=student.pk)  # กันกดส่งซ้ำพร้อมกัน
    if not can_request_staff(student):
        raise ValidationError("คุณมีสิทธิ์เจ้าหน้าที่แล้ว หรือมีคำขอที่รอพิจารณาอยู่")
    return StaffRequest.objects.create(user=student, reason=reason, at_signup=at_signup)


@transaction.atomic
def decide_staff_request(admin, request_id, approve, reject_reason=""):
    """UC-40: อนุมัติ = ได้สิทธิ์เหมือน Role Override (UC-33) · เหตุผลไม่บังคับทั้งตอนขอและตอนปฏิเสธ"""
    req = StaffRequest.objects.select_for_update().get(pk=request_id)
    if req.status != StaffRequest.Status.PENDING:
        raise ValidationError("คำขอนี้ถูกพิจารณาไปแล้ว")
    reject_reason = (reject_reason or "").strip()
    now = timezone.now()
    req.status = StaffRequest.Status.APPROVED if approve else StaffRequest.Status.REJECTED
    req.reject_reason = "" if approve else reject_reason
    req.decided_by = admin
    req.decided_at = now
    req.save(update_fields=["status", "reject_reason", "decided_by", "decided_at"])
    if approve:
        staff, created = Staff.objects.get_or_create(
            user_id=req.user_id, defaults={"is_override": True, "assigned_by": admin, "assigned_at": now},
        )
        if not created and staff.revoked_at is not None:  # เคยถูกยกเลิกสิทธิ์ → อนุมัติใหม่เปิดสิทธิ์ในข้อมูลเดิม
            staff.revoked_at, staff.is_override = None, True
            staff.assigned_by, staff.assigned_at = admin, now
            staff.save(update_fields=["revoked_at", "is_override", "assigned_by", "assigned_at"])
    return req

