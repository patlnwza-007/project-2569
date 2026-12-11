"""M6 รอบ 6a — UC-16 แดชบอร์ด, UC-17 ปล่อยของ, UC-18 รับคืน + กันของให้คิว"""
from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.tests_shell import make_staff, make_student
from borrow import services as borrow
from borrow.tests_m3b import png
from borrow.models import BorrowItem, BorrowRequest, Queue, ReturnItem, ReturnRequest
from catalog.models import Equipment, Item
from catalog.services import create_item

from . import services

S = BorrowRequest.Status


def student(n):
    a = make_student(f"s{n}@ubu.ac.th", complete=False)
    st = a.ubu_user.student
    st.user.phone = "0812345678"
    st.user.save()
    return a, st


class Fixture(TestCase):
    def setUp(self):
        self.staff_auth = make_staff()
        self.staff = self.staff_auth.ubu_user.staff
        self.client.force_login(self.staff_auth)
        self.s_auth, self.st = student(1)
        self.paper = create_item(Item.ItemType.MATERIAL, name="กระดาษ", qty_total=10)
        self.hdmi = create_item(Item.ItemType.DURABLE_MATERIAL, name="สาย HDMI", qty_total=10,
                                max_borrow_days=3)
        self.proj = create_item(Item.ItemType.EQUIPMENT, name="โปรเจกเตอร์", asset_tag="UBU-EQ-001-01",
                                max_borrow_days=7, purchase_price=Decimal("18500"))

    def fresh(self, item):
        return Item.objects.select_related("material", "durablematerial", "equipment").get(pk=item.pk)

    def request_for(self, st, *pairs, special_due=None):
        for item, qty in pairs:
            borrow.cart_add(st, self.fresh(item), qty)
        return borrow.submit_request(st, bool(special_due), special_due)


class AccessTests(Fixture):
    def test_staff_only_and_menus_live(self):
        r = self.client.get(reverse("staff:dashboard"))
        self.assertEqual(r.status_code, 200)
        menu = {m["key"]: m for m in r.context["nav_menu"]}
        for key in ["staff-dashboard", "pending-requests", "return-list"]:
            self.assertTrue(menu[key]["ready"], key)
        self.client.force_login(self.s_auth)
        for name in ["staff:dashboard", "staff:pending_requests", "staff:return_list"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)


class DashboardTests(Fixture):
    """UC-16"""

    def test_cards_and_chart(self):
        self.request_for(self.st, (self.paper, 1))
        req = self.request_for(self.st, (self.hdmi, 1))
        services.approve_request(self.staff, req, [bi.pk for bi in req.items.all()])
        BorrowItem.objects.filter(borrow_request=req).update(due_date=timezone.localdate() - timedelta(days=1))
        r = self.client.get(reverse("staff:dashboard"))
        counts = {c["label"]: c["count"] for c in r.context["cards"]}
        self.assertEqual(counts, {"คำขอรออนุมัติ": 1, "กำลังยืมอยู่ (รอส่งคืน)": 1, "เกินกำหนดคืน": 1})
        chart = {c["label"]: c["count"] for c in r.context["chart"]}
        self.assertEqual(chart, {"คำขอรออนุมัติ": 1, "กำลังยืม": 1, "ถูกปฏิเสธ": 0, "ยกเลิกแล้ว": 0, "คืนเกินกำหนด": 1})
        self.assertContains(r, 'id="p_dashboard_banner"')
        self.assertContains(r, 'data-bar="คืนเกินกำหนด"')
        self.assertNotContains(r, "คำขอที่รอตรวจของ")

    def test_no_banner_when_nothing_to_do(self):
        r = self.client.get(reverse("staff:dashboard"))
        self.assertNotContains(r, 'id="p_dashboard_banner"')


class OverdueDateTests(Fixture):
    """UC-18: นับวันเกินกำหนดถึงวันที่ผู้ยืมแจ้งคืน ไม่ใช่วันที่เจ้าหน้าที่ตรวจรับ (ตาม ERD)"""

    def _loan(self):
        req = self.request_for(self.st, (self.hdmi, 1))
        services.approve_request(self.staff, req, [bi.pk for bi in req.items.all()])
        bi = req.items.get()
        BorrowItem.objects.filter(pk=bi.pk).update(due_date=timezone.localdate() - timedelta(days=10))
        bi.refresh_from_db()
        return req, bi

    def test_item_not_in_the_announcement_cannot_be_received(self):
        """ชิ้นที่ผู้ยืมไม่ได้ใส่ในใบแจ้งคืน ต้องให้แจ้งรอบใหม่ (รับในใบนี้ไม่ได้) · ไม่มีอะไรถูกบันทึก"""
        req = self.request_for(self.st, (self.hdmi, 1), (self.proj, 1))
        services.approve_request(self.staff, req, [bi.pk for bi in req.items.all()])
        hdmi_bi, proj_bi = req.items.get(item=self.hdmi), req.items.get(item=self.proj)
        borrow.notify_return(self.st, req, [(hdmi_bi.pk, 1, "NORMAL", "", png())])
        with self.assertRaisesMessage(ValidationError, "ต้องให้ผู้ยืมแจ้งคืนรอบใหม่"):
            services.confirm_return(self.staff, req, [(hdmi_bi.pk, 1, "NORMAL", ""), (proj_bi.pk, 1, "NORMAL", "")])
        req.refresh_from_db()
        self.assertEqual((req.status, ReturnItem.objects.filter(condition_status__isnull=False).count()), (S.RETURN_PENDING, 0))

    def test_return_list_preview_uses_announce_date(self):
        req, bi = self._loan()
        rr = borrow.notify_return(self.st, req, [(bi.pk, 1, "NORMAL", "", png())])
        ReturnRequest.objects.filter(pk=rr.pk).update(created_at=timezone.now() - timedelta(days=6))
        r = self.client.get(reverse("staff:return_list"))
        row = r.context["cards"][0]["rows"][0]
        self.assertEqual(row["late_days"], 4)


class DeclaredVsInspectedTests(Fixture):
    """ERD: declared_condition (ผู้ยืมแจ้ง) แยกจาก condition_status (เจ้าหน้าที่ตรวจจริง) ไม่เขียนทับกัน"""

    def test_inspection_keeps_what_the_borrower_declared(self):
        req = self.request_for(self.st, (self.proj, 1))
        services.approve_request(self.staff, req, [bi.pk for bi in req.items.all()])
        bi = req.items.get()
        borrow.notify_return(self.st, req, [(bi.pk, 1, "NORMAL", "", png())])
        ri = ReturnItem.objects.get()
        self.assertEqual((ri.declared_condition, ri.condition_status, ri.note), ("NORMAL", None, ""))
        services.confirm_return(self.staff, req, [(bi.pk, 1, "DAMAGED", "เลนส์แตก")])
        again = ReturnItem.objects.get()
        self.assertEqual(again.pk, ri.pk)  # แถวเดิม ไม่ลบแล้วสร้างใหม่
        self.assertEqual((again.declared_condition, again.condition_status, again.note, again.inspect_note),
                         ("NORMAL", "DAMAGED", "", "เลนส์แตก"))
        page = self.client.get(reverse("staff:history_detail", args=[req.pk]))
        self.assertContains(page, "ชำรุด")  # รายละเอียดคำขอ (ตาม mockup) แสดงผลตรวจจริง


class ApproveTests(Fixture):
    """UC-17"""

    def test_pending_search_by_request_name_email_item_and_tag(self):
        r1 = self.request_for(self.st, (self.hdmi, 1))
        other = student(7)[0]
        r2 = self.request_for(other.ubu_user.student, (self.proj, 1))
        page = reverse("staff:pending_requests")
        def ids(q):
            return sorted(x.pk for x in self.client.get(page + f"?q={q}").context["reqs"])
        self.assertEqual(ids(""), sorted([r1.pk, r2.pk]))
        self.assertEqual(ids(r2.pk), [r2.pk])                                   # เลขคำขอ
        self.assertIn(r1.pk, ids(self.st.user.name))                            # ชื่อผู้ยืม
        self.assertEqual(ids("HDMI"), [r1.pk])                                  # ชื่อสิ่งของ
        self.assertEqual(ids("UBU-EQ-001-01"), [r2.pk])                         # รหัสครุภัณฑ์
        self.assertEqual(ids(other.ubu_user.email), [r2.pk])                    # อีเมล
        self.assertContains(self.client.get(page + "?q=zzz"), "ไม่พบคำขอที่ค้นหา")

    def test_reduce_quantity_returns_difference_to_stock(self):
        req = self.request_for(self.st, (self.hdmi, 3))
        stock_before = self.fresh(self.hdmi).detail.qty_available
        bi = req.items.get()
        services.approve_request(self.staff, req, [bi.pk], qtys={bi.pk: 2})
        bi.refresh_from_db()
        self.assertEqual(bi.qty, 2)
        self.assertEqual(self.fresh(self.hdmi).detail.qty_available, stock_before + 1)

    def test_reduce_rejects_out_of_range(self):
        req = self.request_for(self.st, (self.hdmi, 3))
        bi = req.items.get()
        for bad in (0, 4):
            with self.assertRaises(ValidationError):
                services.approve_request(self.staff, req, [bi.pk], qtys={bi.pk: bad})
        req.refresh_from_db()
        self.assertEqual((req.status, req.items.get().qty), ("PENDING", 3))

    def test_equipment_quantity_is_not_editable(self):
        req = self.request_for(self.st, (self.proj, 1))
        bi = req.items.get()
        services.approve_request(self.staff, req, [bi.pk], qtys={bi.pk: 5})
        bi.refresh_from_db()
        self.assertEqual(bi.qty, 1)

    def test_reduce_through_the_page(self):
        req = self.request_for(self.st, (self.paper, 4))
        bi = req.items.get()
        r = self.client.post(reverse("staff:request_approve", args=[req.pk]), {"keep": bi.pk, f"qty_{bi.pk}": "1"})
        self.assertRedirects(r, reverse("staff:pending_requests"))
        bi.refresh_from_db()
        self.assertEqual(bi.qty, 1)

    def test_release_all_sets_borrowing_due_dates_and_approver(self):
        req = self.request_for(self.st, (self.proj, 1), (self.hdmi, 2), (self.paper, 3))
        keep = [bi.pk for bi in req.items.all()]
        self.client.post(reverse("staff:request_approve", args=[req.pk]), {"keep": keep})
        req.refresh_from_db()
        self.assertEqual((req.status, req.approved_by, req.approved_at is not None), (S.BORROWING, self.staff, True))
        today = timezone.localdate()
        dues = {bi.item_id: bi.due_date for bi in req.items.all()}
        self.assertEqual(dues[self.proj.pk], today + timedelta(days=7))
        self.assertEqual(dues[self.hdmi.pk], today + timedelta(days=3))
        self.assertIsNone(dues[self.paper.pk])
        self.assertEqual(self.fresh(self.proj).equipment.status, Equipment.Status.BORROWED)

    def test_materials_only_issued(self):
        req = self.request_for(self.st, (self.paper, 2))
        self.client.post(reverse("staff:request_approve", args=[req.pk]), {"keep": [req.items.get().pk]})
        req.refresh_from_db()
        self.assertEqual(req.status, S.ISSUED)
        self.assertEqual(self.fresh(self.paper).material.qty_available, 8)

    def test_unticked_item_removed_and_restocked(self):
        """ตัดสินใจ M6 ข้อ 2"""
        req = self.request_for(self.st, (self.proj, 1), (self.paper, 3))
        paper_bi = req.items.get(item=self.paper)
        self.client.post(reverse("staff:request_approve", args=[req.pk]), {"keep": [req.items.get(item=self.proj).pk]})
        self.assertFalse(BorrowItem.objects.filter(pk=paper_bi.pk).exists())
        self.assertEqual(self.fresh(self.paper).material.qty_available, 10)

    def test_nothing_ticked_not_allowed(self):
        req = self.request_for(self.st, (self.proj, 1))
        r = self.client.post(reverse("staff:request_approve", args=[req.pk]), {}, follow=True)
        self.assertContains(r, "ไม่ได้เลือกสิ่งของที่จะปล่อยเลย")
        req.refresh_from_db()
        self.assertEqual(req.status, S.PENDING)

    def test_special_due_adjusted(self):
        due = timezone.localdate() + timedelta(days=30)
        req = self.request_for(self.st, (self.proj, 1), special_due=due)
        new_due = timezone.localdate() + timedelta(days=20)
        self.client.post(reverse("staff:request_approve", args=[req.pk]),
                         {"keep": [req.items.get().pk], "custom_due_date": new_due.isoformat()})
        self.assertEqual(req.items.get().due_date, new_due)

    def test_reject_requires_reason_and_restocks(self):
        req = self.request_for(self.st, (self.proj, 1), (self.paper, 2))
        self.client.post(reverse("staff:request_reject", args=[req.pk]), {"reject_reason": ""})
        req.refresh_from_db()
        self.assertEqual(req.status, S.PENDING)
        self.client.post(reverse("staff:request_reject", args=[req.pk]), {"reject_reason": "ของไม่ครบ"})
        req.refresh_from_db()
        self.assertEqual((req.status, req.reject_reason), (S.REJECTED, "ของไม่ครบ"))
        self.assertEqual(self.fresh(self.proj).equipment.status, Equipment.Status.AVAILABLE)
        self.assertEqual(self.fresh(self.paper).material.qty_available, 10)
        self.client.force_login(self.s_auth)
        # คำขอที่ถูกปฏิเสธไม่อยู่ในหน้าหลัก (แสดงเฉพาะคำขอที่ยังดำเนินการ ตาม mockup)
        self.assertEqual(self.client.get(reverse("borrow:request_list")).context["cards"], [])

    def test_cannot_release_cancelled(self):
        req = self.request_for(self.st, (self.proj, 1))
        borrow.cancel_request(self.st, req)
        r = self.client.post(reverse("staff:request_approve", args=[req.pk]), {"keep": [req.items.get().pk]}, follow=True)
        self.assertContains(r, "ปล่อยของไม่ได้")

    def test_dual_role_can_release_own_request(self):
        """UC-17 business rule: เจ้าหน้าที่ Dual-Role ปล่อยของให้คำขอตัวเองได้"""
        from accounts.models import Student
        self.staff_auth.ubu_user.phone = "0811111111"
        self.staff_auth.ubu_user.save()
        Student.objects.create(user=self.staff_auth.ubu_user)
        own = self.request_for(self.staff_auth.ubu_user.student, (self.paper, 1))
        self.client.post(reverse("staff:request_approve", args=[own.pk]), {"keep": [own.items.get().pk]})
        own.refresh_from_db()
        self.assertEqual(own.status, S.ISSUED)


class ReturnFixture(Fixture):
    def setUp(self):
        super().setUp()
        self.req = self.request_for(self.st, (self.proj, 1), (self.hdmi, 3))
        services.approve_request(self.staff, self.req, [bi.pk for bi in self.req.items.all()])
        self.proj_bi = self.req.items.get(item=self.proj)
        self.hdmi_bi = self.req.items.get(item=self.hdmi)
        self.url = reverse("staff:return_confirm", args=[self.req.pk])

    def announce(self, rows):
        """ผู้ยืมต้องแจ้งคืนในระบบก่อน เจ้าหน้าที่จึงรับคืนได้ (UC-18) · แจ้งทุกชิ้นที่จะรับ"""
        from django.test import override_settings
        if borrow.pending_return(self.req):
            return
        with override_settings(MEDIA_ROOT="/tmp/yuemdee-test-media-6a"):
            borrow.notify_return(self.st, self.req, [(bi.pk, qty, cond, "อาการชำรุดทดสอบ" if cond == "DAMAGED" else "", png())
                                                      for bi, qty, cond in rows])

    def confirm(self, rows, announce=True, **extra):
        if announce:
            self.announce(rows)
        data = {"receive": [str(r[0].pk) for r in rows], **extra}
        for bi, qty, cond in rows:
            data[f"qty_{bi.pk}"] = qty
            data[f"cond_{bi.pk}"] = cond
        return self.client.post(self.url, data, follow=True)


class ReturnTests(ReturnFixture):
    """UC-18"""

    def test_return_requires_announcement(self):
        """ตัดรับคืนที่เคาน์เตอร์: ผู้ยืมยังไม่แจ้งคืน → ไม่โผล่ในหน้ารับคืน และรับคืนไม่ได้"""
        r = self.client.get(reverse("staff:return_list") + f"?q={self.req.pk}")
        self.assertEqual(r.context["cards"], [])
        r = self.confirm([(self.proj_bi, 1, "NORMAL")], announce=False)
        self.assertContains(r, "ผู้ยืมยังไม่ได้แจ้งคืนในระบบ")
        self.req.refresh_from_db()
        self.assertEqual((self.req.status, ReturnRequest.objects.count()), (S.BORROWING, 0))

    def test_return_all_normal_after_announcement(self):
        r = self.client.get(reverse("staff:return_list"))
        self.assertEqual(r.context["cards"], [])
        r = self.confirm([(self.proj_bi, 1, "NORMAL"), (self.hdmi_bi, 3, "NORMAL")])
        self.assertContains(r, "คืนครบแล้ว")
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, S.RETURNED)
        rr = ReturnRequest.objects.get()
        self.assertEqual((rr.status, rr.inspected_by), ("RETURNED", self.staff))
        self.assertEqual(self.fresh(self.proj).equipment.status, Equipment.Status.AVAILABLE)
        self.assertEqual(self.fresh(self.hdmi).durablematerial.qty_available, 10)

    def test_return_page_has_no_tabs(self):
        """ตาม mockup: ไม่มีแท็บ"""
        r = self.client.get(reverse("staff:return_list"))
        self.assertNotContains(r, "data-tab")
        self.assertFalse(any(k in r.context for k in ("tab", "tabs")))

    def test_partial_return_keeps_borrowing(self):
        r = self.confirm([(self.hdmi_bi, 2, "NORMAL")])
        self.assertContains(r, "ยังค้างส่งอีก 2 ชิ้น")
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, S.BORROWING)
        r = self.client.get(reverse("staff:return_list") + f"?q={self.req.pk}")
        self.assertEqual(r.context["cards"], [])  # ที่ค้างอีก 2 ชิ้นยังไม่ได้แจ้งคืน จึงไม่ขึ้นหน้ารับคืน
        self.assertEqual(self.req.items.get(item=self.hdmi).qty_returned, 2)

    def test_student_notified_round_prechecked_and_unticked_goes_back(self):
        from borrow.tests_m3b import png
        from django.test import override_settings
        with override_settings(MEDIA_ROOT="/tmp/yuemdee-test-media-6a"):
            borrow.notify_return(self.st, self.req, [(self.proj_bi.pk, 1, "NORMAL", "", png()),
                                                     (self.hdmi_bi.pk, 1, "NORMAL", "", png())])
        r = self.client.get(reverse("staff:return_list"))
        self.assertContains(r, 'data-source="notified"')
        self.assertNotContains(r, "data-open-counter")
        self.assertNotContains(r, 'data-source="counter"')  # แจ้งแล้ว → ไม่ใช่การ์ดรับคืนที่เคาน์เตอร์
        rows = {row["bi"].pk: row for row in r.context["cards"][0]["rows"]}
        self.assertIsNotNone(rows[self.proj_bi.pk]["declared"])
        self.assertContains(r, "data-return-photo", count=2)  # เจ้าหน้าที่เห็นรูปรายชิ้นที่ นศ. แนบ
        with override_settings(MEDIA_ROOT="/tmp/yuemdee-test-media-6a"):
            self.confirm([(self.hdmi_bi, 1, "NORMAL")])  # โปรเจกเตอร์ไม่ได้นำมาจริง
        self.assertEqual(self.fresh(self.proj).equipment.status, Equipment.Status.BORROWED)
        kept = ReturnRequest.objects.get().items.get()
        self.assertEqual(kept.borrow_item_id, self.hdmi_bi.pk)
        self.assertTrue(kept.photo)  # รูปของ นศ. ยังอยู่หลังเจ้าหน้าที่ตรวจรับ

    def test_damaged_and_lost_effects(self):
        """UC-18 ข้อ 3 + ตัดสินใจ M6 ข้อ 4, 5"""
        self.announce([(self.proj_bi, 1, "DAMAGED"), (self.hdmi_bi, 3, "LOST")])
        self.client.post(self.url, {"receive": [self.proj_bi.pk, self.hdmi_bi.pk],
                                    f"qty_{self.proj_bi.pk}": 1, f"cond_{self.proj_bi.pk}": "DAMAGED",
                                    f"note_{self.proj_bi.pk}": "เลนส์แตก",
                                    f"qty_{self.hdmi_bi.pk}": 3, f"cond_{self.hdmi_bi.pk}": "LOST"})
        eq = self.fresh(self.proj).equipment
        self.assertEqual(eq.status, Equipment.Status.DAMAGED)  # อาการอยู่ที่ RETURN_ITEM.inspect_note ไม่เก็บซ้ำที่ครุภัณฑ์
        d = self.fresh(self.hdmi).durablematerial
        self.assertEqual((d.qty_total, d.qty_available), (7, 7))
        lost = ReturnItem.objects.get(borrow_item=self.hdmi_bi)
        self.assertEqual(lost.condition_status, "LOST")
        from borrow.models import DamageReport
        self.assertFalse(DamageReport.objects.exists())

    def test_lost_equipment_marked_lost(self):
        self.confirm([(self.proj_bi, 1, "LOST")])
        self.assertEqual(self.fresh(self.proj).equipment.status, Equipment.Status.LOST)
        self.assertEqual(ReturnItem.objects.get().condition_status, "LOST")

    def test_durable_damaged_removed_from_total(self):
        self.confirm([(self.hdmi_bi, 3, "DAMAGED")])
        d = self.fresh(self.hdmi).durablematerial
        self.assertEqual((d.qty_total, d.qty_available), (7, 7))


class OverdueReturnTests(ReturnFixture):
    """UC-18: คืนช้าแสดงว่าเกินกำหนด แต่ระบบไม่คิดเงิน"""

    def test_overdue_card_is_flagged_and_can_be_received(self):
        BorrowItem.objects.filter(borrow_request=self.req).update(due_date=timezone.localdate() - timedelta(days=4))
        rows = [(self.proj_bi, 1, "NORMAL"), (self.hdmi_bi, 3, "NORMAL")]
        self.announce(rows)
        r = self.client.get(reverse("staff:return_list") + f"?q={self.req.pk}")
        self.assertEqual((len(r.context["cards"]), r.context["cards"][0]["overdue"]), (1, True))
        self.assertNotContains(r, "ค่าปรับ")
        self.confirm(rows)
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, S.RETURNED)
