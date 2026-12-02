"""M6 รอบ 6b — UC-35 ครุภัณฑ์เสียหาย/แจ้งซ่อม, UC-19 ประวัติทั้งระบบ"""
from django.urls import reverse
from django.utils import timezone

from borrow import services as borrow
from borrow.models import DamageReport, Queue, ReturnItem
from catalog.models import Equipment

from . import services
from .tests import ReturnFixture, student

DAMAGED = reverse("staff:damaged_equipment")
HISTORY = reverse("staff:all_history")


class DamagedTests(ReturnFixture):
    """UC-35"""

    def setUp(self):
        super().setUp()
        self.confirm([(self.proj_bi, 1, "DAMAGED")])  # คืนมาชำรุด → ขึ้นแท็บ 1 อัตโนมัติ

    def act(self, ids, action):
        return self.client.post(reverse("staff:damaged_action"),
                                {"ids": ",".join(str(i) for i in ids), "action": action}, follow=True)

    def test_returned_damaged_appears_in_tab_1(self):
        r = self.client.get(DAMAGED)
        self.assertEqual([i.pk for i in r.context["items"]], [self.proj.pk])
        menu = {m["key"]: m for m in r.context["nav_menu"]}
        self.assertTrue(menu["damaged-equipment"]["ready"])

    def test_latest_symptom_comes_from_return_item_or_open_damage_report(self):
        """ตาม mockup: อาการล่าสุดดึงจากผลตรวจรับ (RETURN_ITEM) หรือใบแจ้งชำรุดที่ยังไม่ปิด (DAMAGE_REPORT) ไม่เก็บซ้ำที่ครุภัณฑ์"""
        from borrow.models import DamageReport
        r = self.client.get(DAMAGED)
        self.assertContains(r, "ตรวจรับคืน")
        _, reporter = student(8)
        DamageReport.objects.create(student=reporter, item=self.proj, item_name=self.proj.name,
                                    location="ห้อง EN6-204", symptom="สายไฟขาด", status="PENDING")
        r = self.client.get(DAMAGED)
        self.assertContains(r, "ผู้ยืมแจ้งชำรุด: สายไฟขาด")
        self.assertContains(r, "ห้อง EN6-204")

    def test_repair_flow_and_fixed_notifies_queue(self):
        _, waiting = student(5)
        q = borrow.join_queue(waiting, self.fresh(self.proj))
        self.act([self.proj.pk], "repair")
        self.assertEqual(self.fresh(self.proj).equipment.status, Equipment.Status.MAINTENANCE)
        r = self.client.get(DAMAGED + "?f=MAINTENANCE")
        self.assertEqual(len(r.context["items"]), 1)
        self.act([self.proj.pk], "fixed")
        self.assertEqual(self.fresh(self.proj).equipment.status, Equipment.Status.AVAILABLE)
        q.refresh_from_db()
        self.assertEqual(q.status, Queue.Status.NOTIFIED)
        self.assertEqual(len(self.client.get(DAMAGED).context["items"]), 0)

    def test_batch_retire_skips_wrong_status(self):
        from catalog.models import Item
        from catalog.services import create_item
        cam = create_item(Item.ItemType.EQUIPMENT, name="กล้อง", asset_tag="UBU-EQ-003-01", status=Equipment.Status.DAMAGED)
        ok = create_item(Item.ItemType.EQUIPMENT, name="ไมค์", asset_tag="UBU-EQ-004-01")  # ปกติ ไม่อยู่ในรายการ
        r = self.act([self.proj.pk, cam.pk, ok.pk], "retire")
        self.assertContains(r, "ปลดระวาง แล้ว 2 ชิ้น")
        self.assertContains(r, "ข้าม 1 ชิ้น")
        self.assertEqual(self.fresh(cam).equipment.status, Equipment.Status.RETIRED)
        self.assertEqual(self.fresh(ok).equipment.status, Equipment.Status.AVAILABLE)

    def test_empty_tabs(self):
        self.act([self.proj.pk], "retire")
        r = self.client.get(DAMAGED + "?f=DAMAGED")  # ปลดระวางแล้ว ยังอยู่ในแท็บเดียวกัน (กรองในหน้า)
        self.assertEqual((r.context["n_damaged"], r.context["n_retired"]), (0, 1))
        self.assertContains(r, "ไม่มีครุภัณฑ์ในหมวดนี้")
        self.assertContains(self.client.get(DAMAGED + "?tab=reports"), "ยังไม่มีรายการแจ้งชำรุดจากผู้ยืม")

    def test_student_reports_accept_and_close(self):
        rep = borrow.report_damage(self.st, "ไม่เย็น", "EN 304", other_item_name="แอร์")
        r = self.client.get(DAMAGED + "?tab=reports")
        self.assertContains(r, "แอร์")
        self.assertContains(r, "รอตรวจสอบ")
        self.client.post(reverse("staff:damage_report_action", args=[rep.pk, "accept"]))
        rep.refresh_from_db()
        self.assertEqual(rep.status, DamageReport.Status.IN_PROGRESS)
        self.client.post(reverse("staff:damage_report_action", args=[rep.pk, "close"]))
        rep.refresh_from_db()
        self.assertEqual(rep.status, DamageReport.Status.RESOLVED)
        r = self.client.post(reverse("staff:damage_report_action", args=[rep.pk, "accept"]), follow=True)
        self.assertContains(r, "ปิดงานไปแล้ว")
        self.client.force_login(self.s_auth)
        self.assertContains(self.client.get(reverse("borrow:report_damage")), "ซ่อมเสร็จสิ้น")

    def test_m7_status_change_to_available_also_notifies_queue(self):
        _, waiting = student(6)
        q = borrow.join_queue(waiting, self.fresh(self.proj))
        self.client.post(reverse("staff_inventory:equipment_status_update", args=[self.proj.pk]),
                         {"status": "AVAILABLE", "note": "ซ่อมแล้ว"})
        q.refresh_from_db()
        self.assertEqual(q.status, Queue.Status.NOTIFIED)


class HistoryTests(ReturnFixture):
    """UC-19"""

    def test_requests_tab_has_every_request_with_filter_data(self):
        """ตาม mockup: ส่งทุกคำขอให้หน้าเว็บ แล้วกรองในหน้า (ค้นหา สถานะ ช่วงวันที่) · มี data-* ให้กรอง"""
        _, other = student(7)
        other_req = self.request_for(other, (self.paper, 1))
        r = self.client.get(HISTORY)
        self.assertEqual({x["req"].pk for x in r.context["req_rows"]}, {self.req.pk, other_req.pk})
        row = next(x for x in r.context["req_rows"] if x["req"].pk == self.req.pk)
        self.assertIn("ubu-eq-001-01", row["search"])  # ค้นด้วยรหัสครุภัณฑ์ได้
        self.assertContains(r, 'data-status="PENDING"')
        self.assertContains(r, "ตามใบคำขอยืม")
        self.assertContains(r, "ติดตามสิ่งของรายชิ้น")
        # ตัวกรองเริ่มต้นจาก query string (ใช้ลิงก์มาจากหน้าอื่นได้)
        self.assertContains(self.client.get(HISTORY + "?status=PENDING&q=abc"), "status: 'PENDING'")

    def test_items_tab_flattens_borrow_items_with_status_and_location(self):
        from borrow.models import BorrowItem
        borrow.relocate(self.st, BorrowItem.objects.get(pk=self.proj_bi.pk), "หอพักสุขใจ ห้อง 12")
        r = self.client.get(HISTORY)
        rows = {x["bi"].pk: x for x in r.context["item_rows"]}
        self.assertEqual(rows[self.proj_bi.pk]["key"], "BORROWING")
        self.assertContains(r, "หอพักสุขใจ ห้อง 12")
        self.assertContains(r, "ผู้ถือครอง (ผู้ยืม)")

    def test_detail_shows_approver_inspector_and_fines(self):
        self.confirm([(self.proj_bi, 1, "NORMAL"), (self.hdmi_bi, 3, "LOST", "300")])
        r = self.client.get(reverse("staff:history_detail", args=[self.req.pk]))
        self.assertContains(r, self.staff.user.name or "")
        self.assertContains(r, "สูญหาย")
        self.assertContains(r, "฿300")
        self.assertContains(r, "ค้างชำระ")

    def test_student_cannot_access(self):
        self.client.force_login(self.s_auth)
        for url in [HISTORY, DAMAGED, reverse("staff:history_detail", args=[self.req.pk])]:
            self.assertEqual(self.client.get(url).status_code, 403)


class AdminHistoryAccessTests(ReturnFixture):
    """ข้อ H: แอดมินดูประวัติทั้งระบบได้"""

    def test_admin_menu_and_pages(self):
        from accounts.tests_shell import make_admin
        self.client.force_login(make_admin())
        r = self.client.get(HISTORY)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([m["key"] for m in r.context["nav_menu"]], ["staff-requests"])  # ซ่อนจากเมนูก่อน แต่ URL ยังเข้าได้
        self.assertEqual(self.client.get(reverse("staff:history_detail", args=[self.req.pk])).status_code, 200)
        self.assertEqual(self.client.get(DAMAGED).status_code, 403)  # หน้าอื่นของเจ้าหน้าที่ยังเข้าไม่ได้


class BorrowingListTests(ReturnFixture):
    """UC-41: กำลังยืม รายชิ้น/รายบุคคล"""

    def test_lists_outstanding_returnable_items_only(self):
        r = self.client.get(reverse("staff:borrowing_list"))
        self.assertEqual(r.status_code, 200)
        names = {x["item"].name for x in r.context["rows"]}
        self.assertEqual(names, {self.proj.name, self.hdmi.name})  # วัสดุสิ้นเปลืองไม่แสดง
        self.assertEqual(r.context["counts"]["all"], 2)
        self.assertEqual(len(r.context["people"]), 1)
        self.assertContains(r, "ดูรายละเอียดคำขอ")

    def test_announced_item_is_pending_not_overdue(self):
        from datetime import timedelta

        from django.utils import timezone

        from borrow.models import BorrowItem
        BorrowItem.objects.filter(pk=self.proj_bi.pk).update(due_date=timezone.localdate() - timedelta(days=2))
        rows = {x["item"].pk: x for x in self.client.get(reverse("staff:borrowing_list")).context["rows"]}
        self.assertTrue(rows[self.proj.pk]["late"])
        borrow.notify_return(self.st, self.req, [(self.proj_bi.pk, 1, "NORMAL", "", None)])
        rows = {x["item"].pk: x for x in self.client.get(reverse("staff:borrowing_list")).context["rows"]}
        self.assertTrue(rows[self.proj.pk]["pending"])
        self.assertFalse(rows[self.proj.pk]["late"])  # แจ้งคืนแล้วไม่นับว่าเกินกำหนด

    def test_only_staff_and_in_menu(self):
        r = self.client.get(reverse("staff:borrowing_list"))
        self.assertIn("borrowing", [m["key"] for m in r.context["nav_menu"]])
        self.client.force_login(self.s_auth)
        self.assertEqual(self.client.get(reverse("staff:borrowing_list")).status_code, 403)


class UpdateLostGuardTests(ReturnFixture):
    def test_cannot_set_compensation_on_item_that_is_not_lost(self):
        """ERD: ค่าชดใช้มีได้เฉพาะเมื่อผลตรวจเป็นสูญหาย (ตรวจที่โปรแกรมก่อนถึง CHECK ของฐานข้อมูล)"""
        from django.core.exceptions import ValidationError

        from staff import services
        self.confirm([(self.proj_bi, 1, "NORMAL")])
        ri = ReturnItem.objects.get()
        with self.assertRaises(ValidationError):
            services.update_lost(ri, "500")
