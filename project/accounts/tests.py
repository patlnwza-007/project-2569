from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Admin, Staff, Student, UbuUser
from .roles import ADMIN, STAFF, STUDENT, get_role
from .services import link_sso_user

User = get_user_model()


class AdminAccountTests(TestCase):
    def test_createsuperuser_creates_admin_row(self):
        """UC-15 ช่องทางที่ 2: superuser ต้องมีแถว ADMIN คู่กัน"""
        su = User.objects.create_superuser("root", "root@example.com", "x")
        self.assertTrue(Admin.objects.filter(auth_user=su).exists())
        self.assertEqual(get_role(su), ADMIN)
        self.assertEqual(su.admin_account.username, "root")

    def test_normal_user_gets_no_admin_row(self):
        u = User.objects.create_user("a@ubu.ac.th")
        self.assertFalse(Admin.objects.filter(auth_user=u).exists())

    def test_admin_must_be_superuser(self):
        u = User.objects.create_user("plain")
        with self.assertRaises(ValidationError):
            Admin(auth_user=u).full_clean()


class SSOLinkTests(TestCase):
    def test_first_login_creates_user_and_student(self):
        """UC-15 ข้อ 3ก: login ครั้งแรก → USER + STUDENT, role = student"""
        auth = User.objects.create_user("new@ubu.ac.th", email="new@ubu.ac.th")
        ubu = link_sso_user(auth, name="นักศึกษาใหม่")
        self.assertTrue(ubu.is_student)
        self.assertFalse(ubu.student.is_profile_complete)
        self.assertIsNotNone(ubu.first_login)
        self.assertEqual(get_role(auth), STUDENT)

    def test_second_login_does_not_duplicate(self):
        auth = User.objects.create_user("x@ubu.ac.th", email="x@ubu.ac.th")
        link_sso_user(auth)
        link_sso_user(auth)
        self.assertEqual(UbuUser.objects.count(), 1)
        self.assertEqual(Student.objects.count(), 1)

    def test_preassigned_override_links_and_stays_staff(self):
        """ERD: Role Override ล่วงหน้า → login ครั้งแรกผูกบัญชี ไม่สร้าง STUDENT"""
        ubu = UbuUser.objects.create(email="pre@ubu.ac.th")
        Staff.objects.create(user=ubu, is_override=True)
        auth = User.objects.create_user("pre@ubu.ac.th", email="pre@ubu.ac.th")
        link_sso_user(auth)
        ubu.refresh_from_db()
        self.assertEqual(ubu.auth_user, auth)
        self.assertFalse(ubu.is_student)
        self.assertEqual(get_role(auth), STAFF)


class UbuUserRuleTests(TestCase):
    def test_any_google_email_allowed(self):
        UbuUser(email="someone@gmail.com").full_clean()

    def test_blocking_belongs_to_borrower_only(self):
        """ERD: blocked / block_reason / blocked_by_admin อยู่ที่ BORROWER · เจ้าหน้าที่ล้วนไม่ถูกระงับ"""
        admin = User.objects.create_superuser("root2", "r@x.com", "x").admin_account
        ubu = UbuUser.objects.create(email="b@ubu.ac.th")
        self.assertFalse(ubu.blocked)  # ยังไม่เป็นผู้ยืม
        Student.objects.create(user=ubu, blocked=True, block_reason="ค้างคืน", blocked_by_admin=admin)
        ubu.refresh_from_db()
        self.assertEqual((ubu.blocked, ubu.block_reason), (True, "ค้างคืน"))

    def test_overlapping_student_and_staff(self):
        ubu = UbuUser.objects.create(email="both@ubu.ac.th", phone="0812345699")
        Student.objects.create(user=ubu)
        Staff.objects.create(user=ubu, is_override=True)
        self.assertTrue(ubu.is_student and ubu.is_staff_member)


class StudentValidationTests(TestCase):
    def _student(self, phone="0812345678", **kw):
        return Student(user=UbuUser.objects.create(email="v@ubu.ac.th", phone=phone), **kw)

    def test_valid(self):
        s = self._student()
        s.full_clean()
        s.user.full_clean()

    def test_phone_format(self):
        """UC-15: เบอร์โทร ^0[689]\\d{8}$"""
        with self.assertRaises(ValidationError):
            self._student(phone="0212345678").user.full_clean()


class RoleTests(TestCase):
    def test_anonymous(self):
        from django.contrib.auth.models import AnonymousUser
        self.assertIsNone(get_role(AnonymousUser()))


class ErdConstraintTests(TestCase):
    """ข้อกำหนดของ ERD ที่ฐานข้อมูลบังคับให้ (CHECK / UNIQUE)"""

    def test_borrower_block_fields_consistent(self):
        admin = User.objects.create_superuser("rootc", "r@x.com", "x").admin_account
        ubu = UbuUser.objects.create(email="c1@ubu.ac.th")
        for bad in (dict(blocked=True, block_reason="", blocked_by_admin=admin),   # ระงับแต่ไม่มีเหตุผล
                    dict(blocked=True, block_reason="x"),                          # ระงับแต่ไม่มีผู้สั่ง
                    dict(blocked=False, block_reason="x"),                         # ไม่ระงับแต่มีเหตุผลค้าง
                    dict(blocked=False, blocked_by_admin=admin)):                  # ไม่ระงับแต่มีผู้สั่งค้าง
            with self.assertRaises(IntegrityError), transaction.atomic():
                Student.objects.create(user=UbuUser.objects.create(email=f"c{id(bad)}@ubu.ac.th"), **bad)
        Student.objects.create(user=ubu, blocked=True, block_reason="ค้างคืน", blocked_by_admin=admin)  # ถูกต้อง

    def test_staff_assignment_only_for_override(self):
        from django.utils import timezone
        admin = User.objects.create_superuser("rootd", "r@x.com", "x").admin_account
        direct = Staff.objects.create(user=UbuUser.objects.create(email="d1@ubu.ac.th"))  # ระบบกำหนดเอง ไม่มีค่าอื่น
        self.assertFalse(direct.is_override)
        for bad in (dict(assigned_by=admin), dict(assigned_at=timezone.now()), dict(revoked_at=timezone.now())):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Staff.objects.create(user=UbuUser.objects.create(email=f"d{id(bad)}@ubu.ac.th"), **bad)
        Staff.objects.create(user=UbuUser.objects.create(email="d2@ubu.ac.th"), is_override=True, assigned_by=admin,
                             assigned_at=timezone.now(), revoked_at=timezone.now())  # Override ใช้ได้ทุกฟิลด์

    def test_decided_request_needs_decider(self):
        from django.utils import timezone

        from .models import StaffRequest
        student = Student.objects.create(user=UbuUser.objects.create(email="e1@ubu.ac.th"))
        for st in ("APPROVED", "REJECTED"):
            with self.assertRaises(IntegrityError), transaction.atomic():
                StaffRequest.objects.create(user=student, status=st)
        StaffRequest.objects.create(user=student, status="CANCELLED")  # ยกเลิกเองไม่ต้องมีผู้พิจารณา
        admin = User.objects.create_superuser("roote", "r@x.com", "x").admin_account
        StaffRequest.objects.create(user=student, status="REJECTED", decided_by=admin, decided_at=timezone.now())
