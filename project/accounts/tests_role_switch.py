"""UC-33 Role Switching: ผู้ใช้ Dual-Role สลับโหมดนักศึกษา ↔ เจ้าหน้าที่"""
from django.test import TestCase
from django.urls import reverse

from .models import Staff
from .navigation import MENU, home_url
from .roles import STAFF, STUDENT
from .tests_shell import make_admin, make_staff, make_student

SWITCH = reverse("accounts:switch_role")


def make_dual(email="dual@ubu.ac.th", complete=True):
    auth = make_student(email, complete=complete)
    Staff.objects.create(user=auth.ubu_user, is_override=True)
    return auth


class RoleSwitchTests(TestCase):
    def test_dual_user_defaults_to_staff_and_sees_switch(self):
        self.client.force_login(make_dual())
        r = self.client.get("/", follow=True)
        self.assertEqual(r.context["role"], STAFF)
        self.assertContains(r, 'id="role-switch-btn"')
        self.assertEqual(dict(r.context["switch_roles"]).keys(), {STAFF, STUDENT})

    def test_switch_to_student_changes_menu_and_access(self):
        self.client.force_login(make_dual())
        r = self.client.post(SWITCH, {"role": STUDENT})
        self.assertRedirects(r, home_url(STUDENT), fetch_redirect_response=False)
        r = self.client.get(reverse("accounts:profile"))
        self.assertEqual(r.status_code, 200)                       # หน้าของนักศึกษาเข้าได้
        self.assertEqual([m["key"] for m in r.context["nav_menu"]], [m.key for m in MENU[STUDENT] if m.key != "queue-list"])
        self.assertContains(r, "ผู้ยืม (ใช้อยู่)")
        self.assertEqual(self.client.get(reverse("catalog:item_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("coming_soon", args=["pending-requests"])).status_code, 403)

    def test_switch_back_to_staff(self):
        self.client.force_login(make_dual())
        self.client.post(SWITCH, {"role": STUDENT})
        self.client.post(SWITCH, {"role": STAFF})
        r = self.client.get(reverse("coming_soon", args=["staff-dashboard"]))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)  # เจ้าหน้าที่มีโปรไฟล์ด้วย

    def test_choice_resets_after_logout(self):
        auth = make_dual()
        self.client.force_login(auth)
        self.client.post(SWITCH, {"role": STUDENT})
        self.client.post(reverse("accounts:logout"))
        self.client.force_login(auth)
        self.assertEqual(self.client.get("/", follow=True).context["role"], STAFF)

    def test_single_role_users_cannot_switch(self):
        for maker, target in [(make_student, STAFF), (make_staff, STUDENT), (make_admin, STUDENT)]:
            with self.subTest(target=target):
                self.client.force_login(maker())
                self.assertEqual(self.client.post(SWITCH, {"role": target}).status_code, 403)
                self.assertNotContains(self.client.get("/", follow=True), 'id="role-switch-btn"')

    def test_invalid_role_and_get_rejected(self):
        self.client.force_login(make_dual())
        self.assertEqual(self.client.post(SWITCH, {"role": "admin"}).status_code, 403)
        self.assertEqual(self.client.get(SWITCH).status_code, 405)

    def test_student_mode_still_requires_profile(self):
        """โหมดนักศึกษายังต้องกรอกข้อมูลครั้งแรกก่อน แต่โหมดเจ้าหน้าที่ใช้งานได้"""
        self.client.force_login(make_dual(complete=False))
        self.assertEqual(self.client.get(reverse("coming_soon", args=["staff-dashboard"])).status_code, 200)
        self.client.post(SWITCH, {"role": STUDENT})
        self.assertRedirects(self.client.get(reverse("catalog:item_list")), reverse("accounts:onboarding"))

    def test_losing_staff_row_falls_back_to_student(self):
        """แอดมินยกเลิก Override ระหว่างที่ผู้ใช้อยู่โหมดเจ้าหน้าที่ → กลับเป็นนักศึกษาทันที"""
        auth = make_dual()
        self.client.force_login(auth)
        Staff.objects.filter(pk=auth.ubu_user.pk).delete()
        r = self.client.get("/", follow=True)
        self.assertEqual(r.context["role"], STUDENT)
        self.assertNotContains(r, 'id="role-switch-btn"')


class LogoutRedirectTests(TestCase):
    """ออกจากระบบ: แอดมินกลับหน้าเข้าสู่ระบบแอดมิน · ผู้ใช้อื่นกลับหน้า Google"""

    def test_admin_returns_to_admin_login(self):
        from .tests_shell import make_admin
        self.client.force_login(make_admin())
        r = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(r, reverse("accounts:login") + "?tab=admin", fetch_redirect_response=False)

    def test_student_returns_to_google_login(self):
        from .tests_shell import make_student
        self.client.force_login(make_student())
        r = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(r, reverse("accounts:login"), fetch_redirect_response=False)


class StaffPendingGateTests(TestCase):
    """UC-39: ผู้ที่ขอสิทธิ์เจ้าหน้าที่ เข้าได้เฉพาะหน้ารอยืนยันสิทธิ์จนกว่าแอดมินพิจารณา"""

    def setUp(self):
        from .tests_shell import make_student
        self.auth = make_student()
        self.client.force_login(self.auth)
        self.student = self.auth.ubu_user.student

    def _request(self, at_signup=True):
        from .models import StaffRequest
        return StaffRequest.objects.create(user=self.student, reason="อาจารย์ EN6", at_signup=at_signup)

    def test_no_request_no_gate(self):
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)
        self.assertRedirects(self.client.get(reverse("accounts:staff_pending")), reverse("home"),
                             fetch_redirect_response=False)

    def test_pending_redirects_every_page_to_waiting_page(self):
        self._request()
        waiting = reverse("accounts:staff_pending")
        for name in ("accounts:profile", "borrow:request_list", "catalog:item_list", "borrow:cart"):
            self.assertRedirects(self.client.get(reverse(name)), waiting, fetch_redirect_response=False)
        r = self.client.get(waiting)
        self.assertContains(r, "รอแอดมินพิจารณา")
        self.assertContains(r, "อาจารย์ EN6")
        r = self.client.post(reverse("accounts:logout"))  # ออกจากระบบได้
        self.assertEqual(r.status_code, 302)

    def test_released_after_decision(self):
        from .models import Admin
        from .services import decide_staff_request
        from .tests_shell import make_admin
        make_admin()
        req = self._request()
        decide_staff_request(Admin.objects.first(), req.pk, False, "ไม่ผ่าน")
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)

    def test_cancel_request_releases_user_and_allows_new_request(self):
        from .models import StaffRequest
        req = self._request()
        self.assertContains(self.client.get(reverse("accounts:staff_pending")), "ยกเลิกคำขอ")
        r = self.client.post(reverse("accounts:staff_request_cancel"))
        self.assertRedirects(r, reverse("home"), fetch_redirect_response=False)
        req.refresh_from_db()
        self.assertEqual(req.status, StaffRequest.Status.CANCELLED)
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)  # ใช้งานผู้ยืมได้ตามปกติ
        self._request()  # ขอใหม่ได้
        self.assertEqual(StaffRequest.objects.filter(status="PENDING").count(), 1)

    def test_cancel_without_pending_request_is_harmless(self):
        r = self.client.post(reverse("accounts:staff_request_cancel"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse("accounts:staff_request_cancel")).status_code, 405)

    def test_request_from_profile_is_not_gated(self):
        """ผู้ยืมที่ขอจากหน้าโปรไฟล์ใช้งานเป็นผู้ยืมต่อได้ระหว่างรอ · เห็นแบนเนอร์ที่หน้าหลัก · ยกเลิกได้จากโปรไฟล์"""
        from .models import StaffRequest
        req = self._request(at_signup=False)
        self.assertEqual(self.client.get(reverse("catalog:item_list")).status_code, 200)
        self.assertContains(self.client.get(reverse("borrow:request_list")), "p_request_staff_pending")
        r = self.client.get(reverse("accounts:profile"))
        self.assertContains(r, "p_profile_staff_cancel")
        self.assertRedirects(self.client.get(reverse("accounts:staff_pending")), reverse("home"), fetch_redirect_response=False)
        r = self.client.post(reverse("accounts:staff_request_cancel"), {"from": "profile"})
        self.assertRedirects(r, reverse("accounts:profile"), fetch_redirect_response=False)
        req.refresh_from_db()
        self.assertEqual(req.status, StaffRequest.Status.CANCELLED)

    def test_submit_from_profile_vs_onboarding_flag(self):
        from .models import StaffRequest
        self.client.post(reverse("accounts:staff_request"), {"reason": "x"})
        self.assertFalse(StaffRequest.objects.get().at_signup)


class StaffOnlyAfterSignupRequestTests(TestCase):
    """UC-40: อนุมัติคำขอที่ส่งตอนสมัคร → เจ้าหน้าที่อย่างเดียว · ขอจากโปรไฟล์ → ทั้งสองบทบาท"""

    def _approved(self, at_signup):
        from .models import Admin, StaffRequest
        from .roles import available_roles
        from .services import decide_staff_request
        from .tests_shell import make_admin, make_student
        make_admin()  # สร้างแถวแอดมินผู้พิจารณา
        auth = make_student()
        req = StaffRequest.objects.create(user=auth.ubu_user.student, reason="x", at_signup=at_signup)
        decide_staff_request(Admin.objects.first(), req.pk, True)
        auth.refresh_from_db()
        return auth, available_roles(auth)

    def test_signup_request_becomes_staff_only(self):
        auth, roles = self._approved(at_signup=True)
        self.assertEqual(roles, ["staff"])
        self.client.force_login(auth)
        r = self.client.get(reverse("staff:dashboard"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["switch_roles"], [])  # ไม่มีปุ่มสลับ
        self.assertEqual(self.client.get(reverse("borrow:request_list")).status_code, 403)  # ไม่มีโหมดผู้ยืม

    def test_profile_request_becomes_both_roles(self):
        auth, roles = self._approved(at_signup=False)
        self.assertEqual(set(roles), {"staff", "student"})
        self.client.force_login(auth)
        r = self.client.get(reverse("staff:dashboard"))
        self.assertEqual(len(r.context["switch_roles"]), 2)
