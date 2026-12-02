"""UC-39 ขอสิทธิ์เจ้าหน้าที่ · UC-40 แอดมินพิจารณา"""
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Staff, StaffRequest, Student
from .services import decide_staff_request, submit_staff_request
from .tests_shell import make_admin, make_staff, make_student

ONBOARDING = "/accounts/onboarding/"
PROFILE = "/accounts/profile/"
ASK = "/accounts/staff-request/"
LIST = "/admin-panel/staff-requests/"


def student_of(auth):
    return Student.objects.get(pk=auth.ubu_user.pk)


class OnboardingRequestTests(TestCase):
    def setUp(self):
        self.auth = make_student("new@gmail.com", complete=False)
        self.client.force_login(self.auth)

    def _post(self, **data):
        return self.client.post(ONBOARDING, {"name": "ผู้ใช้ ใหม่", "phone": "0899999999"} | data)

    def test_checkbox_offered(self):
        self.assertContains(self.client.get(ONBOARDING), 'name="want_staff"')

    def test_without_checkbox_no_request(self):
        self._post()
        self.assertEqual(StaffRequest.objects.count(), 0)

    def test_checked_creates_pending_request(self):
        self._post(want_staff="on", staff_reason="ดูแลห้องปฏิบัติการ")
        req = StaffRequest.objects.get()
        self.assertEqual((req.status, req.reason, req.user), ("PENDING", "ดูแลห้องปฏิบัติการ", student_of(self.auth)))
        self.assertFalse(Staff.objects.filter(user_id=req.user_id).exists())
        self.assertTrue(req.at_signup)  # ส่งตอนกรอกข้อมูลครั้งแรก → ถือเป็นเจ้าหน้าที่ที่รอยืนยัน (เข้าได้เฉพาะหน้ารอ)

    def test_reason_is_optional(self):
        self._post(want_staff="on", staff_reason="  ")
        self.assertEqual(StaffRequest.objects.get().reason, "")

class ProfileRequestTests(TestCase):
    def setUp(self):
        self.auth = make_student()
        self.client.force_login(self.auth)

    def test_submit_once_then_blocked(self):
        self.assertContains(self.client.get(PROFILE), 'name="reason"')
        self.client.post(ASK, {"reason": "ภาควิชาคอมพิวเตอร์"})
        r = self.client.post(ASK, {"reason": "อีกครั้ง"}, follow=True)
        self.assertEqual(StaffRequest.objects.count(), 1)
        self.assertContains(r, "รอแอดมินพิจารณา")
        self.assertNotContains(r, 'name="reason"')

    def test_blank_reason_accepted(self):
        self.client.post(ASK, {"reason": " "})
        self.assertEqual(StaffRequest.objects.get().reason, "")

    def test_rejected_shows_reason_and_can_ask_again(self):
        req = submit_staff_request(student_of(self.auth), "ครั้งแรก")
        decide_staff_request(make_admin().admin_account, req.pk, False, "ข้อมูลไม่ครบ")
        r = self.client.get(PROFILE)
        self.assertContains(r, "ข้อมูลไม่ครบ")
        self.assertContains(r, 'name="reason"')

    def test_staff_cannot_request(self):
        s = student_of(self.auth)
        Staff.objects.create(user=s.user)
        with self.assertRaises(ValidationError):
            submit_staff_request(s, "x")


class AdminDecideTests(TestCase):
    def setUp(self):
        self.auth = make_student()
        self.req = submit_staff_request(student_of(self.auth), "ดูแลคลัง")
        self.admin = make_admin()
        self.client.force_login(self.admin)
        self.url = reverse("admin_panel:staff_request_decide", args=[self.req.pk])

    def test_list_and_menu_badge(self):
        r = self.client.get(LIST)
        self.assertContains(r, "ดูแลคลัง")
        menu = {m["key"]: m for m in r.context["nav_menu"]}
        self.assertEqual((menu["staff-requests"]["badge"], menu["staff-requests"]["active"]), (1, True))

    def test_approve_grants_staff(self):
        self.client.post(self.url, {"action": "approve"})
        self.req.refresh_from_db()
        staff = Staff.objects.get(user_id=self.req.user_id)
        self.assertEqual((self.req.status, self.req.decided_by), ("APPROVED", self.admin.admin_account))
        self.assertEqual((staff.is_override, staff.assigned_by), (True, self.admin.admin_account))
        self.assertTrue(Student.objects.filter(pk=self.req.user_id).exists())

    def test_reject_with_or_without_reason(self):
        self.client.post(self.url, {"action": "reject", "reject_reason": ""})
        self.req.refresh_from_db()
        self.assertEqual((self.req.status, self.req.reject_reason), ("REJECTED", ""))
        self.assertFalse(Staff.objects.filter(user_id=self.req.user_id).exists())

    def test_cannot_decide_twice(self):
        self.client.post(self.url, {"action": "reject", "reject_reason": "ไม่"})
        self.client.post(self.url, {"action": "approve"})
        self.assertFalse(Staff.objects.filter(user_id=self.req.user_id).exists())

    def test_only_admin(self):
        for auth in [self.auth, make_staff()]:
            self.client.force_login(auth)
            self.assertEqual(self.client.get(LIST).status_code, 403)
            self.assertEqual(self.client.post(self.url, {"action": "approve"}).status_code, 403)
        self.assertFalse(Staff.objects.filter(user_id=self.req.user_id).exists())


class RevokedStaffTests(TestCase):
    """ERD: STAFF.revoked_at · NULL = ยังมีสิทธิ์ · ยกเลิกแล้วไม่นับเป็นเจ้าหน้าที่ · อนุมัติใหม่เปิดสิทธิ์เดิม"""

    def test_revoked_staff_loses_role_and_can_be_approved_again(self):
        from django.utils import timezone

        from .models import Admin, StaffRequest
        from .roles import available_roles
        from .services import can_request_staff, decide_staff_request
        make_admin()
        auth = make_student()
        student = student_of(auth)
        req = StaffRequest.objects.create(user=student, reason="x")
        decide_staff_request(Admin.objects.first(), req.pk, True)
        auth.refresh_from_db()
        self.assertIn("staff", available_roles(auth))
        staff = Staff.objects.get(user_id=student.pk)
        staff.revoked_at = timezone.now()
        staff.save()
        auth.refresh_from_db()
        self.assertNotIn("staff", available_roles(auth))
        self.assertTrue(can_request_staff(student))  # ขอใหม่ได้
        req2 = StaffRequest.objects.create(user=student, reason="ขอใหม่")
        decide_staff_request(Admin.objects.first(), req2.pk, True)
        staff.refresh_from_db()
        self.assertIsNone(staff.revoked_at)  # เปิดสิทธิ์ในแถวเดิม
        self.assertEqual(Staff.objects.filter(user_id=student.pk).count(), 1)
