from django.test import TestCase
from django.urls import reverse

from accounts.tests_shell import make_staff, make_student

from .models import Suggestion

CREATE = reverse("suggestion:create")
REVIEW = reverse("suggestion:review")


class SuggestionTests(TestCase):
    """UC-12 ผู้ยืมเสนอแนะ · UC-28 เจ้าหน้าที่ดูคำเสนอแนะ"""

    def setUp(self):
        self.auth = make_student("a@ubu.ac.th")
        self.student = self.auth.ubu_user.student
        self.client.force_login(self.auth)

    def test_create_and_see_in_my_history(self):
        r = self.client.post(CREATE, {"name": "กล้อง DSLR", "detail": "ใช้ในกิจกรรมชมรม"}, follow=True)
        s = Suggestion.objects.get()
        self.assertEqual((s.student, s.name, s.detail), (self.student, "กล้อง DSLR", "ใช้ในกิจกรรมชมรม"))
        self.assertContains(r, "ส่งข้อเสนอแนะสำเร็จ")
        self.assertContains(r, "กล้อง DSLR")

    def test_both_fields_required(self):
        for data in ({"name": "", "detail": "x"}, {"name": "x", "detail": "  "}, {}):
            r = self.client.post(CREATE, data)
            self.assertContains(r, "กรุณากรอกชื่อสิ่งของและรายละเอียดก่อนส่งข้อเสนอแนะ")
        self.assertFalse(Suggestion.objects.exists())

    def test_history_shows_only_my_own(self):
        other = make_student("b@ubu.ac.th").ubu_user.student
        Suggestion.objects.create(student=other, name="ของคนอื่น", detail="x")
        Suggestion.objects.create(student=self.student, name="ของฉัน", detail="y")
        r = self.client.get(CREATE)
        self.assertContains(r, "ของฉัน")
        self.assertNotContains(r, "ของคนอื่น")

    def test_staff_sees_all_newest_first_read_only(self):
        other = make_student("c@ubu.ac.th").ubu_user.student
        Suggestion.objects.create(student=self.student, name="เก่า", detail="x")
        Suggestion.objects.create(student=other, name="ใหม่", detail="y")
        self.client.force_login(make_staff())
        r = self.client.get(REVIEW)
        self.assertEqual([s.name for s in r.context["rows"]], ["ใหม่", "เก่า"])
        self.assertContains(r, "2 รายการ")
        for word in ("รับทราบ", "ปฏิเสธ"):
            self.assertNotContains(r, word)  # ไม่มีการรับทราบ/ปฏิเสธ (อ่านอย่างเดียว)
        menu = {m["key"]: m for m in r.context["nav_menu"]}
        self.assertTrue(menu["suggestion-review"]["ready"])

    def test_roles_are_separated(self):
        self.assertEqual(self.client.get(REVIEW).status_code, 403)  # ผู้ยืมดูของเจ้าหน้าที่ไม่ได้
        self.client.force_login(make_staff())
        self.assertEqual(self.client.get(CREATE).status_code, 403)  # เจ้าหน้าที่ล้วนไม่ได้เสนอแนะ
