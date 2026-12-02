"""M3 รอบ 3b — UC-08 แจ้งคืน, UC-10 คิว, UC-11 ประวัติ, UC-38 แจ้งชำรุด"""
import io
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from catalog.models import Equipment, Item

from . import services
from .models import BorrowRequest, CartItem, DamageReport, Queue, ReturnRequest
from .tests_m3a import Fixture

MEDIA = "/tmp/yuemdee-test-media-3b"


def png():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(buf, "PNG")
    return SimpleUploadedFile("p.png", buf.getvalue(), content_type="image/png")


def release(req, days=7):
    """จำลอง UC-17 (M6): ปล่อยของ → BORROWING + กำหนดคืน"""
    req.status = BorrowRequest.Status.BORROWING
    req.save()
    for bi in req.items.select_related("item", "borrow_request"):
        bi.due_date = services.compute_due_date(bi, timezone.localdate())
        bi.save()


def inspect(rr):
    """จำลอง UC-18 (M6): ตรวจรับคืนรอบนี้สำเร็จ"""
    rr.status = ReturnRequest.Status.RETURNED
    rr.returned_at = timezone.now()
    rr.save()
    req = rr.borrow_request
    req.status = BorrowRequest.Status.BORROWING if services.returnable_lines(req) else BorrowRequest.Status.RETURNED
    req.save()


@override_settings(MEDIA_ROOT=MEDIA)
class ReturnTests(Fixture):
    """UC-08"""

    def setUp(self):
        super().setUp()
        services.cart_add(self.student, self.proj, 1)
        services.cart_add(self.student, self.hdmi, 3)
        services.cart_add(self.student, self.paper, 2)
        self.req = services.submit_request(self.student)
        release(self.req)
        self.proj_bi = self.req.items.get(item=self.proj)
        self.hdmi_bi = self.req.items.get(item=self.hdmi)
        self.url = reverse("borrow:return_notify", args=[self.req.pk])

    def test_page_lists_only_returnable(self):
        r = self.client.get(self.url)
        card = next(c for c in r.context["cards"] if c["req"].pk == self.req.pk)
        self.assertEqual({x["bi"].pk for x in card["sel"]}, {self.proj_bi.pk, self.hdmi_bi.pk})  # วัสดุสิ้นเปลืองไม่ต้องคืน

    def test_partial_return_with_conditions(self):
        r = self.client.post(self.url, {
            f"pick_{self.hdmi_bi.pk}": "1", f"qty_{self.hdmi_bi.pk}": "2", f"cond_{self.hdmi_bi.pk}": "DAMAGED",
            f"desc_{self.hdmi_bi.pk}": "หัวงอ", f"photo_{self.hdmi_bi.pk}": png()})
        self.assertRedirects(r, self.url)
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "RETURN_PENDING")
        rr = ReturnRequest.objects.get()
        self.assertTrue(rr.items.get().photo)      # รูปรายชิ้น (แนบได้)
        self.assertFalse(hasattr(rr, "return_photo"))  # ERD ไม่มีรูปรวมทั้งรอบ
        self.assertFalse(hasattr(rr, "note"))  # ERD ไม่มีหมายเหตุรวมทั้งรอบ
        ri = rr.items.get()
        # ผู้ยืมแจ้งสภาพและหมายเหตุรายชิ้น · ผลตรวจจริงของเจ้าหน้าที่ยังว่างจนกว่าจะตรวจรับ
        self.assertEqual((ri.qty_returned, ri.declared_condition, ri.note), (3, "DAMAGED", "หัวงอ"))  # แจ้งคืนทั้งจำนวนที่ค้าง (ไม่มีช่องเลือกจำนวน)
        self.assertIsNone(ri.condition_status)
        self.assertEqual(ri.inspect_note, "")
        self.assertEqual(Equipment.objects.get(pk=self.proj.pk).status, Equipment.Status.BORROWED)  # ไม่ได้คืนชิ้นนี้

    def test_equipment_goes_return_pending(self):
        self.client.post(self.url, {f"pick_{self.proj_bi.pk}": "1", f"qty_{self.proj_bi.pk}": "1",
                                    f"cond_{self.proj_bi.pk}": "NORMAL", f"photo_{self.proj_bi.pk}": png()})
        self.assertEqual(Equipment.objects.get(pk=self.proj.pk).status, Equipment.Status.RETURN_PENDING)

    def test_damaged_requires_a_description(self):
        """ชำรุดต้องระบุอาการ (บังคับ) · สูญหายไม่บังคับ · ปกติไม่เก็บหมายเหตุ"""
        data = {f"pick_{self.hdmi_bi.pk}": "1", f"qty_{self.hdmi_bi.pk}": "1", f"cond_{self.hdmi_bi.pk}": "DAMAGED"}
        for blank in ("", "   "):
            r = self.client.post(self.url, data | {f"desc_{self.hdmi_bi.pk}": blank})
            self.assertContains(r, "กรุณาระบุอาการชำรุดของ")
            self.assertFalse(ReturnRequest.objects.exists())
            self.req.refresh_from_db()
            self.assertEqual(self.req.status, "BORROWING")
        r = self.client.post(self.url, data | {f"desc_{self.hdmi_bi.pk}": "หัวงอ"})
        self.assertRedirects(r, self.url)

    def test_normal_condition_drops_any_note(self):
        self.client.post(self.url, {f"pick_{self.proj_bi.pk}": "1", f"qty_{self.proj_bi.pk}": "1",
                                    f"cond_{self.proj_bi.pk}": "NORMAL", f"desc_{self.proj_bi.pk}": "ข้อความเก่าที่ค้างในช่อง"})
        self.assertEqual(ReturnRequest.objects.get().items.get().note, "")

    def test_photo_is_optional_but_pick_is_required(self):
        """รูปรายชิ้นไม่บังคับ (ทุกสภาพ) · ต้องเลือกอย่างน้อย 1 รายการ"""
        r = self.client.post(self.url, {})
        self.assertContains(r, "เลือกสิ่งของที่จะคืนอย่างน้อย 1 รายการ")
        self.assertFalse(ReturnRequest.objects.exists())
        r = self.client.post(self.url, {f"pick_{self.proj_bi.pk}": "1", f"qty_{self.proj_bi.pk}": "1",
                                        f"cond_{self.proj_bi.pk}": "NORMAL"})  # ไม่แนบรูป
        self.assertRedirects(r, self.url)
        item = ReturnRequest.objects.get().items.get()
        self.assertFalse(item.photo)

    def test_lost_without_photo(self):
        r = self.client.post(self.url, {f"pick_{self.proj_bi.pk}": "1", f"qty_{self.proj_bi.pk}": "1",
                                        f"cond_{self.proj_bi.pk}": "LOST", f"desc_{self.proj_bi.pk}": "ลืมไว้บนรถ"})
        self.assertRedirects(r, self.url)

    def test_qty_is_always_the_whole_outstanding_amount(self):
        """ตาม mockup: ไม่มีช่องเลือกจำนวน · แม้ส่ง qty มา ก็แจ้งคืนทั้งจำนวนที่ค้าง"""
        self.client.post(self.url, {f"pick_{self.hdmi_bi.pk}": "1", f"qty_{self.hdmi_bi.pk}": "9",
                                    f"cond_{self.hdmi_bi.pk}": "NORMAL"})
        self.assertEqual(ReturnRequest.objects.get().items.get().qty_returned, 3)

    def test_announce_more_while_pending(self):
        """mockup: ระหว่างรอตรวจรับ แจ้งเพิ่มชิ้นอื่นได้ · ชิ้นที่แจ้งแล้วเลือกซ้ำไม่ได้ · ใบแจ้งคืนใบเดียวต่อคำขอ"""
        self.client.post(self.url, {f"pick_{self.hdmi_bi.pk}": "1", f"qty_{self.hdmi_bi.pk}": "1",
                                    f"cond_{self.hdmi_bi.pk}": "NORMAL"})
        r = self.client.get(self.url)
        card = next(c for c in r.context["cards"] if c["req"].pk == self.req.pk)
        self.assertEqual({x["bi"].pk for x in card["sel"]}, {self.proj_bi.pk})
        self.assertEqual({x["bi"].pk for x in card["pend"]}, {self.hdmi_bi.pk})
        self.client.post(self.url, {f"pick_{self.proj_bi.pk}": "1", f"cond_{self.proj_bi.pk}": "NORMAL"})
        self.assertEqual(ReturnRequest.objects.count(), 1)
        self.assertEqual(ReturnRequest.objects.get().items.count(), 2)
        self.client.post(self.url, {f"pick_{self.hdmi_bi.pk}": "1", f"cond_{self.hdmi_bi.pk}": "NORMAL"})
        self.assertEqual(ReturnRequest.objects.get().items.count(), 2)

    def test_after_inspection_item_moves_to_returned(self):
        self.client.post(self.url, {f"pick_{self.hdmi_bi.pk}": "1", f"cond_{self.hdmi_bi.pk}": "NORMAL"})
        inspect(ReturnRequest.objects.get())
        card = next(c for c in self.client.get(self.url).context["cards"] if c["req"].pk == self.req.pk)
        self.assertEqual({x["bi"].pk for x in card["sel"]}, {self.proj_bi.pk})
        self.assertEqual({x["bi"].pk for x in card["done_rows"]}, {self.hdmi_bi.pk})

    def test_cancel_notification_per_item(self):
        """UC-08 Alternative (mockup): ยกเลิกแจ้งคืนรายชิ้น · ไม่เหลือชิ้นที่แจ้ง → กลับเป็นกำลังยืม"""
        self.client.post(self.url, {f"pick_{self.proj_bi.pk}": "1", f"cond_{self.proj_bi.pk}": "NORMAL",
                                    f"pick_{self.hdmi_bi.pk}": "1", f"qty_{self.hdmi_bi.pk}": "1",
                                    f"cond_{self.hdmi_bi.pk}": "NORMAL"})
        rr = ReturnRequest.objects.get()
        self.assertContains(self.client.get(self.url), "ยกเลิกการแจ้ง")
        self.client.post(reverse("borrow:return_item_cancel", args=[rr.items.get(borrow_item=self.proj_bi).pk]))
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "RETURN_PENDING")  # ยังเหลือ HDMI ที่แจ้งไว้
        self.assertEqual(Equipment.objects.get(pk=self.proj.pk).status, Equipment.Status.BORROWED)
        self.client.post(reverse("borrow:return_item_cancel", args=[rr.items.get().pk]))
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "BORROWING")
        self.assertFalse(ReturnRequest.objects.exists())

    def test_not_borrowing_yet(self):
        services.cart_add(self.student, self.reload(self.paper)[0], 1)
        pending = services.submit_request(self.student)
        r = self.client.post(reverse("borrow:return_notify", args=[pending.pk]), {})
        self.assertContains(r, "แจ้งคืนไม่ได้")


@override_settings(QUEUE_ENABLED=True)
class QueueTests(Fixture):
    """UC-10"""

    def setUp(self):
        super().setUp()
        _, self.other = self.other_student()
        services.cart_add(self.other, self.proj, 1)
        self.loan = services.submit_request(self.other)
        release(self.loan)

    def join(self, item):
        return self.client.post(reverse("borrow:queue_join", args=[item.pk]), follow=True)

    def test_join_borrowed_equipment_shows_position_and_estimate(self):
        r = self.join(self.proj)
        q = Queue.objects.get(student=self.student)
        self.assertEqual(q.status, "WAITING")
        due = self.loan.items.get().due_date
        self.assertContains(r, "ลำดับที่ 1")
        self.assertContains(r, f"{due:%d/%m/%Y}")
        row = r.context["active"][0]
        self.assertEqual((row["pos"], row["date"]), (1, due))

    def test_second_in_line_adds_borrow_days(self):
        """ตัดสินใจ M3 ข้อ 4"""
        a3, s3 = self.other_student(3)
        services.join_queue(s3, self.proj)
        self.join(self.proj)
        q = Queue.objects.get(student=self.student)
        date, _ = services.estimate_available(q)
        self.assertEqual(date, self.loan.items.get().due_date + timedelta(days=7))

    def test_cannot_join_when_available_material_or_twice(self):
        r = self.join(self.hdmi)
        self.assertContains(r, "ยืมได้ทันที")
        r = self.join(self.paper)
        self.assertContains(r, "วัสดุสิ้นเปลืองจองคิวไม่ได้")
        self.join(self.proj)
        r = self.join(self.proj)
        self.assertContains(r, "คุณอยู่ในคิวแล้ว")
        self.assertEqual(Queue.objects.filter(student=self.student).count(), 1)

    def test_queue_instead_from_cart_removes_line(self):
        """UC-05 → UC-10: จองคิวแทนเมื่อถูกตัดหน้า"""
        Equipment.objects.filter(pk=self.proj.pk).update(status=Equipment.Status.AVAILABLE)
        services.cart_add(self.student, self.reload(self.proj)[0], 1)
        Equipment.objects.filter(pk=self.proj.pk).update(status=Equipment.Status.BORROWED)
        line = CartItem.objects.get(cart__student=self.student)
        self.assertContains(self.client.get(reverse("borrow:cart")), "⏳ จองคิวแทน</button>")
        self.client.post(reverse("borrow:queue_join", args=[self.proj.pk]), {"from_cart": line.pk})
        self.assertFalse(CartItem.objects.filter(pk=line.pk).exists())
        self.assertTrue(Queue.objects.filter(student=self.student, item=self.proj).exists())

    def test_notify_confirm_leave(self):
        self.join(self.proj)
        q = Queue.objects.get(student=self.student)
        Equipment.objects.filter(pk=self.proj.pk).update(status=Equipment.Status.AVAILABLE)  # คืนแล้ว (M6)
        services.notify_next(self.reload(self.proj)[0])
        q.refresh_from_db()
        self.assertEqual(q.status, "NOTIFIED")
        r = self.client.get(reverse("borrow:queue_list"))
        self.assertContains(r, "ถึงคิวของคุณแล้ว")
        menu = {m["key"]: m for m in r.context["nav_menu"]}
        self.assertEqual(menu["queue-list"]["badge"], 1)
        self.client.post(reverse("borrow:queue_action", args=[q.pk, "confirm"]))
        q.refresh_from_db()
        self.assertEqual(q.status, "CONFIRMED")
        self.client.post(reverse("borrow:queue_action", args=[q.pk, "leave"]))
        q.refresh_from_db()
        self.assertEqual(q.status, "CANCELLED")

    def test_expired_after_one_day_and_next_notified(self):
        """UC-10 Alternative: ไม่ยืนยันใน 1 วัน → EXPIRED + แจ้งคิวถัดไป"""
        self.join(self.proj)
        _, s3 = self.other_student(3)
        q3 = services.join_queue(s3, self.proj)
        Equipment.objects.filter(pk=self.proj.pk).update(status=Equipment.Status.AVAILABLE)
        services.notify_next(self.reload(self.proj)[0], now=timezone.now() - timedelta(days=2))
        self.client.get(reverse("borrow:queue_list"))
        mine = Queue.objects.get(student=self.student)
        q3.refresh_from_db()
        self.assertEqual((mine.status, q3.status), ("EXPIRED", "NOTIFIED"))
        r = self.client.post(reverse("borrow:queue_action", args=[mine.pk, "confirm"]), follow=True)
        self.assertContains(r, "ยังไม่ถึงคิวของคุณ")

    def test_m2_queue_button_live(self):
        r = self.client.get(reverse("catalog:item_detail", args=[self.proj.pk]))
        self.assertContains(r, "จองคิวรหัสนี้")
        self.assertNotContains(r, "จองคิว · เปิดใช้เร็ว ๆ นี้")


class HistoryTests(Fixture):
    """UC-11"""

    def test_empty(self):
        self.assertContains(self.client.get(reverse("borrow:history")), "ยังไม่มีประวัติการยืม")

    def test_includes_active_requests(self):
        """UC-11 "ทั้งหมด": คำขอที่กำลังยืม/รอตรวจของก็อยู่ในประวัติด้วย (ผู้ใช้เลือก)"""
        services.cart_add(self.student, self.proj, 1)
        pending = services.submit_request(self.student)
        services.cart_add(self.student, self.reload(self.hdmi)[0], 1)
        borrowing = services.submit_request(self.student)
        release(borrowing)
        r = self.client.get(reverse("borrow:history"))
        self.assertEqual({row["req"].pk for row in r.context["rows"]}, {pending.pk, borrowing.pk})
        r = self.client.get(reverse("borrow:history") + "?status=BORROWING")
        self.assertEqual([row["req"].pk for row in r.context["rows"]], [borrowing.pk])

    @override_settings(MEDIA_ROOT=MEDIA)
    def test_finished_requests_with_review_progress(self):
        services.cart_add(self.student, self.proj, 1)
        services.cart_add(self.student, self.hdmi, 1)
        req = services.submit_request(self.student)
        release(req)
        rr = services.notify_return(self.student, req, [(bi.pk, bi.qty, "NORMAL", "", png()) for bi in req.items.all()])
        inspect(rr)
        services.cart_add(self.student, self.reload(self.paper)[0], 1)
        services.cancel_request(self.student, services.submit_request(self.student))
        r = self.client.get(reverse("borrow:history"))
        rows = {row["req"].status: row for row in r.context["rows"]}
        self.assertEqual(set(rows), {"RETURNED", "CANCELLED"})
        self.assertEqual((rows["RETURNED"]["reviewed"], rows["RETURNED"]["review_total"]), (0, 2))
        self.assertContains(r, "รีวิวรายชิ้น")  # ยังไม่ได้รีวิวชิ้นไหนเลย (ตาม mockup)
        self.assertNotContains(r, f"คำขอ #{req.pk + 99}")
        r = self.client.get(reverse("borrow:history") + "?status=CANCELLED")
        self.assertEqual([row["req"].status for row in r.context["rows"]], ["CANCELLED"])


@override_settings(MEDIA_ROOT=MEDIA)
class ReportDamageTests(Fixture):
    """UC-38"""

    URL = reverse("borrow:report_damage")

    def test_no_tag_free_text_device(self):
        """ไม่เห็นเลขครุภัณฑ์: พิมพ์ชื่อเอง + เลือกสถานที่/อาการ (mockup)"""
        r = self.client.post(self.URL, {"no_tag": "on", "other_item_name": "แอร์", "loc_select": "OTHER",
                                        "loc_other": "ตึก EN ห้อง 304", "symptom_select": "OTHER",
                                        "symptom_detail": "ไม่เย็น", "photo": png()}, follow=True)
        d = DamageReport.objects.get()
        self.assertEqual((d.item, d.item_name, d.location, d.symptom, d.status), (None, "แอร์", "ตึก EN ห้อง 304", "ไม่เย็น", "PENDING"))
        self.assertTrue(d.photo)
        self.assertContains(r, "รอเจ้าหน้าที่ตรวจสอบ")
        self.assertContains(r, "ส่งเรื่องแจ้งอุปกรณ์ชำรุดเรียบร้อยแล้ว")

    def test_pick_equipment_from_list_without_borrow_history(self):
        self.client.post(self.URL, {"target": "EQ:UBU-EQ-001-01", "loc_select": "ห้องเรียน EN6-302",
                                    "symptom_select": "เปิดไม่ติด / ไฟไม่เข้า", "symptom_detail": "ไฟไม่ติดเลย"})
        d = DamageReport.objects.get()
        self.assertEqual(d.item_id, self.proj.pk)
        self.assertEqual((d.item_name, d.location), ("โปรเจกเตอร์", "ห้องเรียน EN6-302"))
        self.assertEqual(d.symptom, "เปิดไม่ติด / ไฟไม่เข้า — ไฟไม่ติดเลย")  # อาการที่เลือก + รายละเอียด

    def test_typed_name_matching_durable_links_item(self):
        self.client.post(self.URL, {"no_tag": "on", "other_item_name": self.hdmi.name, "loc_select": "ห้องเรียน EN6-302",
                                    "symptom_select": "สายไฟ / พอร์ตเชื่อมต่อชำรุดหรือหลวม"})
        self.assertEqual(DamageReport.objects.get().item_id, self.hdmi.pk)

    def test_required_fields(self):
        r = self.client.post(self.URL, {"no_tag": "on", "other_item_name": "", "symptom_select": "OTHER", "symptom_detail": ""})
        for k in ("item", "location", "symptom"):
            self.assertIn(k, r.context["errors"])
        self.assertContains(r, "กรุณาเลือกสิ่งของ สถานที่ และอาการชำรุดให้ครบถ้วน")
        self.assertFalse(DamageReport.objects.exists())

    def test_page_lists_catalog_entries_and_locations(self):
        r = self.client.get(self.URL)
        keys = {e["key"] for e in r.context["entries"]}
        self.assertIn("EQ:UBU-EQ-001-01", keys)
        self.assertIn(f"DM:{self.hdmi.pk}", keys)
        self.assertIn("ห้องแล็บโปรเจกต์ EN6-304", r.context["locations"])

    def test_staff_damage_badge_counts_report(self):
        self.client.post(self.URL, {"no_tag": "on", "other_item_name": "ปลั๊ก", "loc_select": "OTHER", "loc_other": "EN-1", "symptom_select": "OTHER", "symptom_detail": "ไหม้"})
        from accounts.tests_shell import make_staff
        self.client.force_login(make_staff())
        r = self.client.get(reverse("staff_inventory:item_overview"))
        menu = {m["key"]: m for m in r.context["nav_menu"]}
        self.assertEqual(menu["damaged-equipment"]["badge"], 1)


def tearDownModule():
    import shutil
    shutil.rmtree(MEDIA, ignore_errors=True)


@override_settings(MEDIA_ROOT=MEDIA, QUEUE_ENABLED=True)
class OwnItemQueueTests(Fixture):
    """ห้ามจองคิวสิ่งของที่ตัวเองยืม/ขอยืมอยู่ (ผู้ใช้เลือก ก)"""

    def setUp(self):
        super().setUp()
        services.cart_add(self.student, self.hdmi, 3)   # วัสดุคงทนหมดเพราะตัวเอง
        self.req = services.submit_request(self.student)

    def join(self, item):
        return self.client.post(reverse("borrow:queue_join", args=[item.pk]), follow=True)

    def test_pending_request_blocks_queue(self):
        r = self.join(self.hdmi)
        self.assertContains(r, "อยู่แล้ว จองคิวซ้ำไม่ได้")
        self.assertFalse(Queue.objects.exists())

    def test_borrowing_blocks_queue_and_catalog_shows_badge(self):
        release(self.req)
        r = self.join(self.hdmi)
        self.assertContains(r, "จองคิวซ้ำไม่ได้")
        r = self.client.get(reverse("catalog:item_list"))
        self.assertContains(r, "data-own")
        self.assertContains(r, "คุณยืม/ขอยืมอยู่แล้ว")

    def test_other_student_can_still_queue(self):
        _, other = self.other_student()
        q = services.join_queue(other, self.hdmi)
        self.assertEqual(q.status, "WAITING")

    def test_after_full_return_not_own_anymore(self):
        release(self.req)
        bi = self.req.items.get()
        services.notify_return(self.student, self.req, [(bi.pk, 3, "NORMAL", "", png())])
        inspect(self.req.return_requests.get())
        self.assertNotIn(self.hdmi.pk, services.own_item_ids(self.student))


class QueueDisabledTests(Fixture):
    """ปิดฟังก์ชันคิวชั่วคราว (QUEUE_ENABLED = False ค่าเริ่มต้น): ซ่อนจากหน้าจอและปิด URL"""

    def test_hidden_everywhere_and_urls_redirect(self):
        home = reverse("borrow:request_list")
        r = self.client.get(home)
        self.assertNotContains(r, 'data-summary="queues"')
        self.assertNotContains(r, "คิวของฉัน")
        self.assertEqual(self.client.get(reverse("borrow:queue_list")).status_code, 302)
        r = self.client.post(reverse("borrow:queue_join", args=[self.proj.pk]))
        self.assertRedirects(r, home, fetch_redirect_response=False)
        self.assertFalse(Queue.objects.exists())

    def test_unavailable_item_shows_plain_unavailable_button(self):
        Equipment.objects.filter(pk=self.proj.pk).update(status=Equipment.Status.BORROWED)
        r = self.client.get(reverse("catalog:item_list"))
        self.assertContains(r, "data-unavailable")
        self.assertNotContains(r, "จองคิว")


class ErdConstraintTests(Fixture):
    """RETURN_ITEM: ค่าชดใช้มีได้เฉพาะของสูญหาย · รายการยืมซ้ำในใบเดียวกันไม่ได้"""

    def _round(self):
        services.cart_add(self.student, self.hdmi, 2)
        req = services.submit_request(self.student)
        release(req)
        bi = req.items.get()
        rr = ReturnRequest.objects.create(borrow_request=req)
        return rr, bi

    def test_lost_compensation_only_when_lost(self):
        from decimal import Decimal

        from django.db import IntegrityError, transaction

        from .models import ReturnItem
        rr, bi = self._round()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ReturnItem.objects.create(return_request=rr, borrow_item=bi, qty_returned=1, condition_status="DAMAGED",
                                      lost_compensation=Decimal("100"))
        ReturnItem.objects.create(return_request=rr, borrow_item=bi, qty_returned=1, condition_status="LOST",
                                  lost_compensation=Decimal("100"))

    def test_same_borrow_item_once_per_round(self):
        from django.db import IntegrityError, transaction

        from .models import ReturnItem
        rr, bi = self._round()
        ReturnItem.objects.create(return_request=rr, borrow_item=bi, qty_returned=1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ReturnItem.objects.create(return_request=rr, borrow_item=bi, qty_returned=1)
