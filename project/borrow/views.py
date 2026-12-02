"""M3 · borrow รอบ 3a — UC-05 ตะกร้า, UC-06 ส่งคำขอ, UC-07 ยกเลิก, UC-09 หน้าหลัก, แจ้งย้ายที่ตั้ง"""
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.navigation import url_ready
from accounts.permissions import role_required
from accounts.roles import STUDENT, get_ubu_user
from catalog.models import Item

from . import services
from .forms import RequestForm
from .models import BorrowItem, BorrowRequest, CartItem, Queue, ReturnItem, ReturnRequest

ACTIVE = (BorrowRequest.Status.PENDING, BorrowRequest.Status.BORROWING, BorrowRequest.Status.RETURN_PENDING)
RECENT_DAYS = 7  # ตัดสินใจ M3 ข้อ 9


def queue_enabled_only(view):
    """ปิดฟังก์ชันคิวชั่วคราว: ถ้า settings.QUEUE_ENABLED เป็น False ส่งกลับหน้าหลัก"""
    from functools import wraps

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not settings.QUEUE_ENABLED:
            return redirect("borrow:request_list")
        return view(request, *args, **kwargs)
    return wrapper


def _student(request):
    return get_ubu_user(request.user).student


def _unpaid(borrow_request):
    """UC-36 Alternative: ยังไม่ชำระค่าปรับ/ค่าชดใช้ → แสดง "ค้างชำระ" ให้ผู้ยืมเห็น"""
    for rr in borrow_request.return_requests.all():
        if rr.status != ReturnRequest.Status.RETURNED:
            continue
        if rr.is_unpaid:
            return True
    return False


def _first_error(err):
    return err.messages[0] if err.messages else "เกิดข้อผิดพลาด"


def _back(request, default):
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect(default)


# ---- UC-05 ตะกร้า ------------------------------------------------------------
@require_POST
@role_required(STUDENT)
def cart_add_view(request, item_id):
    """UC-05 (CartAddView) · มาจาก popup เลือกจำนวนในหน้ารายการ/รายละเอียด"""
    item = get_object_or_404(Item.objects.select_related("material", "durablematerial", "equipment"), pk=item_id)
    try:
        services.cart_add(_student(request), item, request.POST.get("qty", 1))
    except (ValidationError, ValueError) as err:
        messages.error(request, _first_error(err) if isinstance(err, ValidationError) else "จำนวนไม่ถูกต้อง")
    else:
        messages.success(request, f"ใส่ \"{item}\" ลงตะกร้าแล้ว")
    return _back(request, "catalog:item_list")


@role_required(STUDENT)
def cart_view(request):
    """UC-05 (CartDetailView) · ตรวจตัดหน้าทุกครั้งที่เปิดหน้า (Anti-Snipe)"""
    lines = services.cart_lines(_student(request))
    sniped = [line for line, _, s in lines if s]
    types = {line.item.item_type for line, _, _ in lines}
    return render(request, "borrow/cart.html", {
        "lines": lines, "sniped_count": len(sniped), "total_qty": sum(line.qty for line, _, _ in lines),
        "mixed": Item.ItemType.MATERIAL in types and len(types) > 1,
        "queue_ready": settings.QUEUE_ENABLED and url_ready("borrow:queue_join", 0),
    })


@require_POST
@role_required(STUDENT)
def cart_update_view(request, line_id):
    line = get_object_or_404(CartItem.objects.select_related("item"), pk=line_id, cart__student=_student(request))
    try:
        services.cart_update(line, request.POST.get("qty", line.qty))
    except (ValidationError, ValueError) as err:
        messages.error(request, _first_error(err) if isinstance(err, ValidationError) else "จำนวนไม่ถูกต้อง")
    return redirect("borrow:cart")


@require_POST
@role_required(STUDENT)
def cart_remove_view(request, line_id):
    student = _student(request)
    if request.POST.get("all_sniped"):
        removed = [line.pk for line, _, s in services.cart_lines(student) if s]
        CartItem.objects.filter(pk__in=removed).delete()
        messages.success(request, f"ลบรายการที่ไม่พร้อมยืม {len(removed)} รายการแล้ว")
    else:
        CartItem.objects.filter(pk=line_id, cart__student=student).delete()
    return redirect("borrow:cart")


# ---- UC-06 ส่งคำขอ -----------------------------------------------------------
@role_required(STUDENT)
def request_create_view(request):
    """UC-06 (RequestCreateView)"""
    student = _student(request)
    if not student.is_profile_complete:  # UC-06 Alternative → UC-13
        messages.warning(request, "กรุณากรอกเบอร์โทรศัพท์ให้ครบก่อนส่งคำขอยืม")
        return redirect(f"{reverse('accounts:profile')}?next={reverse('borrow:request_create')}")
    if student.user.blocked:  # mockup: ซ่อนฟอร์มและแจ้งว่าถูกระงับสิทธิ์
        return render(request, "borrow/request_form.html", {"blocked": True, "block_reason": student.user.block_reason})
    lines = services.cart_lines(student)
    if not lines:
        messages.info(request, "ตะกร้าว่าง กรุณาเลือกสิ่งของก่อน")
        return redirect("borrow:cart")
    if any(s for _, _, s in lines):
        messages.error(request, "มีรายการในตะกร้าถูกยืม/เบิกตัดหน้า กรุณาจองคิวแทนหรือลบออกก่อน")
        return redirect("borrow:cart")

    form = RequestForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        photos = {line.pk: request.FILES.get(f"photo_{line.pk}") for line, _, _ in lines}
        try:
            req = services.submit_request(student, form.cleaned_data["is_special"],
                                          form.cleaned_data.get("custom_due_date"), photos)
        except services.SnipedError as err:
            messages.error(request, _first_error(err))
            return redirect("borrow:cart")
        except ValidationError as err:
            if hasattr(err, "error_dict") and "custom_due_date" in err.message_dict:
                form.add_error("custom_due_date", err.message_dict["custom_due_date"])
            else:
                form.add_error(None, err.messages)
        else:
            messages.success(request, f"ส่งคำขอ #{req.pk} แล้ว กรุณานำสิ่งของไปแสดงที่เคาน์เตอร์เพื่อให้เจ้าหน้าที่ตรวจ")
            return redirect("borrow:request_list")
    return render(request, "borrow/request_form.html", {"form": form, "lines": lines})


# ---- UC-09 หน้าหลัก + UC-07 ยกเลิก + แจ้งย้าย -----------------------------------
def _home_card(r, today):
    """การ์ดคำขอบนหน้าหลัก (mockup page-request-list.html · p_request_list_renderCard)"""
    C = ReturnItem.Condition
    announced = {}  # borrow_item_id → ReturnItem ที่แจ้งคืนแล้วรอตรวจ
    done = {}       # borrow_item_id → ReturnItem ที่ตรวจรับแล้ว (ล่าสุด)
    for rr in r.return_requests.all():
        for ri in rr.items.all():
            if rr.status == ReturnRequest.Status.RETURN_PENDING:
                announced[ri.borrow_item_id] = ri
            elif rr.status == ReturnRequest.Status.RETURNED:
                done[ri.borrow_item_id] = ri
    loaned = r.status in (BorrowRequest.Status.BORROWING, BorrowRequest.Status.RETURN_PENDING)
    rows, fine = [], Decimal("0.00")
    waiting_due = []  # กำหนดคืนของชิ้นที่ยังไม่ได้แจ้งคืน
    for bi in r.items.all():
        item = bi.item
        out = bi.qty_outstanding
        ann, dn = announced.get(bi.pk), done.get(bi.pk)
        days_left = (bi.due_date - today).days if bi.due_date else None
        row = {"bi": bi, "item": item, "ann": ann, "done": dn, "days_left": days_left, "kind": "",
               "returned": item.is_returnable and out == 0 and dn is not None}
        if ann:
            row["kind"] = {C.LOST: "ann_lost", C.DAMAGED: "ann_damaged"}.get(ann.declared_condition, "ann_normal")
        elif row["returned"]:
            row["kind"] = {C.LOST: "lost", C.DAMAGED: "damaged"}.get(dn.condition_status, "returned")
        elif loaned and bi.due_date:
            row["kind"] = "due"
            waiting_due.append(bi)
            if days_left < 0:
                fine += services.compute_fine(bi, today, out)
        elif r.status == BorrowRequest.Status.PENDING:
            row["kind"] = "wait_check"
        row["selectable"] = loaned and item.is_returnable and out > 0 and not ann
        row["left"] = out
        row["price"] = item.purchase_price * out if item.purchase_price else Decimal("0")
        row["can_relocate"] = (loaned and item.is_returnable and out > 0 and not ann)
        row["show_location"] = item.is_returnable and (loaned or bi.current_location)
        rows.append(row)
    returned_n = sum(1 for x in rows if x["returned"])
    return {
        "req": r, "rows": rows, "fine": fine, "returned_n": returned_n, "total_n": len(rows),
        "partial": loaned and 0 < returned_n < len(rows), "left_n": len(rows) - returned_n,
        "overdue": any(x["kind"] == "due" and x["days_left"] < 0 for x in rows),
        "near": any(x["kind"] == "due" and 0 <= x["days_left"] <= 2 for x in rows),
        "pending_return": services.pending_return(r) if r.status == BorrowRequest.Status.RETURN_PENDING else None,
        "steps": _steps(r.status),
    }


def _steps(status):
    order = [("PENDING", "รอตรวจของที่เคาน์เตอร์"), ("BORROWING", "กำลังยืม"), ("RETURN_PENDING", "รอตรวจรับคืน"),
             ("RETURNED", "สำเร็จ")]
    idx = next((i for i, (k, _) in enumerate(order) if k == status), 0)
    return [{"label": label, "state": "done" if i < idx else ("now" if i == idx else "todo"),
             "key": key} for i, (key, label) in enumerate(order)]


def _home_alerts(student, cards, today):
    """แบนเนอร์แจ้งเตือน: ถึงคิว / เกินกำหนด / ใกล้ถึงกำหนดคืน (ชิ้นที่ยังไม่แจ้งคืน)"""
    alerts, overdue = [], False
    queues = Queue.objects.filter(student=student, status__in=[Queue.Status.NOTIFIED, Queue.Status.CONFIRMED]) \
        .select_related("item") if settings.QUEUE_ENABLED else []
    for q in queues:
        text = "ยืนยันสิทธิ์แล้ว ยังไม่ได้ส่งคำขอ" if q.status == Queue.Status.CONFIRMED else "ถึงคิวคุณแล้ว"
        alerts.append({"kind": "queue", "html": f"{q.item.name} {text}"})
    for c in cards:
        r = c["req"]
        dues = [x for x in c["rows"] if x["kind"] == "due"]
        if not dues:
            continue
        nxt = min(dues, key=lambda x: x["bi"].due_date)
        if nxt["days_left"] < 0:
            overdue = True
            alerts.append({"kind": "overdue", "req": r.pk, "name": nxt["item"].name, "days": -nxt["days_left"]})
        elif nxt["days_left"] <= 2:
            alerts.append({"kind": "near", "req": r.pk, "name": nxt["item"].name, "days": nxt["days_left"],
                           "due": nxt["bi"].due_date})
    return alerts, overdue


def _home_debt(student):
    """ยอดค้างชำระ: รอบคืนที่ตรวจรับแล้วแต่ยังไม่ชำระ (แสดงจนกว่าจะชำระ แม้คำขอคืนครบแล้ว)"""
    rounds = [rr for rr in ReturnRequest.objects.filter(borrow_request__student=student,
                                                       status=ReturnRequest.Status.RETURNED, paid=False)
              .select_related("borrow_request").prefetch_related("items__borrow_item__item") if rr.is_unpaid]
    return {"rounds": rounds, "total": sum((rr.total_charges for rr in rounds), Decimal("0.00"))}


@role_required(STUDENT)
def request_list_view(request):
    """UC-09 (StudentDashboardView) · คำขอที่ยังดำเนินการอยู่ (รายการเก่าดูที่เมนูประวัติการยืม)"""
    services.expire_and_advance()  # นับคิวที่หมดเวลาออกก่อนแสดงการ์ดสรุป
    student = _student(request)
    items_qs = BorrowItem.objects.select_related("item", "item__equipment", "item__material", "item__durablematerial")
    reqs = (BorrowRequest.objects.filter(student=student, status__in=ACTIVE)
            .prefetch_related(Prefetch("items", queryset=items_qs), "return_requests__items")
            .order_by("-created_at"))
    today = timezone.localdate()
    cards = [_home_card(r, today) for r in reqs]
    alerts, has_overdue = _home_alerts(student, cards, today)
    return render(request, "borrow/request_list.html", {
        "student": student, "summary": services.home_summary(student, today), "cards": cards,
        "alerts": alerts, "has_overdue": has_overdue, "debt": _home_debt(student),
        "staff_pending": student.staff_requests.filter(status="PENDING").exists(),
    })


@require_POST
@role_required(STUDENT)
def request_cancel_view(request, pk):
    """UC-07 (RequestCancelView)"""
    req = get_object_or_404(BorrowRequest, pk=pk, student=_student(request))
    try:
        services.cancel_request(_student(request), req)
    except ValidationError as err:
        messages.error(request, _first_error(err))
    else:
        messages.success(request, f"ยกเลิกคำขอ #{req.pk} แล้ว สิ่งของถูกคืนเข้าคลัง")
    return redirect("borrow:request_list")


@require_POST
@role_required(STUDENT)
def relocate_view(request, pk):
    """แจ้งย้ายที่ตั้งของที่กำลังยืม (ตัดสินใจ M3 ข้อ 6)"""
    bi = get_object_or_404(BorrowItem.objects.select_related("borrow_request", "item"), pk=pk,
                           borrow_request__student=_student(request))
    try:
        services.relocate(_student(request), bi, request.POST.get("location"))
    except ValidationError as err:
        messages.error(request, _first_error(err))
    else:
        messages.success(request, f"บันทึกที่ตั้งใหม่ของ \"{bi.item}\" แล้ว")
    return redirect("borrow:request_list")


# =============================================================================
# รอบ 3b — UC-08 แจ้งคืน, UC-10 คิว, UC-11 ประวัติ, UC-38 แจ้งชำรุด
# =============================================================================
from .models import DamageReport, ReturnItem, ReturnRequest  # noqa: E402


def _return_cards(student, today, highlight=None):
    """หน้าส่งคืน (mockup page-notify-return.html): ทุกคำขอของผู้ยืมที่กำลังยืม/รอตรวจรับคืน เรียงตามกำหนดคืน"""
    items_qs = BorrowItem.objects.select_related("item", "item__equipment", "item__material", "item__durablematerial")
    reqs = BorrowRequest.objects.filter(student=student, status__in=(BorrowRequest.Status.BORROWING,
                                                                      BorrowRequest.Status.RETURN_PENDING)) \
        .prefetch_related(Prefetch("items", queryset=items_qs), "return_requests__items")
    cards = []
    for r in reqs:
        c = _home_card(r, today)
        rows = [x for x in c["rows"] if x["item"].is_returnable]
        sel = [x for x in rows if x["selectable"]]
        pend = [x for x in rows if x["ann"]]
        done = [x for x in rows if x["returned"]]
        open_rows = [x for x in rows if not x["returned"] and x["bi"].due_date]
        waiting = [x for x in open_rows if not x["ann"]]
        nxt = min(waiting or open_rows, key=lambda x: x["bi"].due_date, default=None)
        overdue_days = max((-x["days_left"] for x in waiting if x["days_left"] < 0), default=0)
        cards.append({**c, "sel": sel, "pend": pend, "done_rows": done, "left_rows": sel + pend, "next": nxt,
                      "overdue_days": overdue_days, "dl": nxt["days_left"] if nxt else 0,
                      "all_announced": bool(open_rows) and not waiting, "highlight": r.pk == highlight})
    cards.sort(key=lambda c: (c["next"]["bi"].due_date if c["next"] else today))
    return cards


@role_required(STUDENT)
def return_notify_view(request, pk=None):
    """UC-08 (ReturnNotifyView) · ติ๊กเลือกชิ้นที่คืน + สภาพต่อชิ้น (หน้ารวมทุกคำขอ ตาม mockup)"""
    student = _student(request)
    errors, err_req = {}, None
    if request.method == "POST" and pk:
        req = get_object_or_404(BorrowRequest, pk=pk, student=student)
        selections = []
        for bi, left in services.returnable_lines(req):
            if request.POST.get(f"pick_{bi.pk}"):
                # ตาม mockup: แจ้งคืนทั้งจำนวนที่ยังค้าง (ไม่มีช่องเลือกจำนวน)
                selections.append((bi.pk, left, request.POST.get(f"cond_{bi.pk}", ""), request.POST.get(f"desc_{bi.pk}", ""),
                                   request.FILES.get(f"photo_{bi.pk}")))
        try:
            services.notify_return(student, req, selections)
        except (ValidationError, ValueError) as err:
            err_req = req.pk
            if isinstance(err, ValidationError) and hasattr(err, "error_dict"):
                errors = {k: v[0] for k, v in err.message_dict.items()}
            else:
                errors = {"__all__": err.messages[0] if isinstance(err, ValidationError) else "จำนวนไม่ถูกต้อง"}
        else:
            messages.success(request, f"แจ้งส่งคืน {len(selections)} ชิ้นเรียบร้อย กรุณานำสิ่งของมาแสดงที่เคาน์เตอร์")
            return redirect("borrow:return_notify", pk=req.pk)
    cards = _return_cards(student, timezone.localdate(), highlight=pk)
    overdue = [c for c in cards if c["overdue_days"] > 0]
    return render(request, "borrow/return_notify.html", {
        "cards": cards, "overdue": overdue, "errors": errors, "err_req": err_req, "post": request.POST,
        "conditions": ReturnItem.Condition.choices,
    })


@require_POST
@role_required(STUDENT)
def return_item_cancel_view(request, pk):
    ri = get_object_or_404(ReturnItem, pk=pk, return_request__borrow_request__student=_student(request))
    req_pk = ri.return_request.borrow_request_id
    try:
        services.cancel_return_item(_student(request), ri)
    except ValidationError as err:
        messages.error(request, _first_error(err))
    else:
        messages.success(request, "ยกเลิกการแจ้งส่งคืนชิ้นนี้เรียบร้อยแล้ว")
    return redirect("borrow:return_notify", pk=req_pk)


@require_POST
@role_required(STUDENT)
@queue_enabled_only
def queue_join_view(request, item_id):
    """UC-10 (QueueJoinView) · จากหน้ารายการ/รายละเอียด หรือ "จองคิวแทน" ในตะกร้า"""
    student = _student(request)
    item = get_object_or_404(Item, pk=item_id)
    try:
        q = services.join_queue(student, item)
    except ValidationError as err:
        messages.error(request, _first_error(err))
        return _back(request, "catalog:item_list")
    if request.POST.get("from_cart"):
        CartItem.objects.filter(pk=request.POST["from_cart"], cart__student=student).delete()
    pos = services.queue_position(q)
    date, note = services.estimate_available(q, pos)
    when = f" · คาดว่าจะได้ยืมประมาณ {date:%d/%m/%Y}" if date else ""
    messages.success(request, f"จองคิว \"{q.item}\" แล้ว คุณอยู่ลำดับที่ {pos}{when}")
    return redirect("borrow:queue_list")


@role_required(STUDENT)
@queue_enabled_only
def queue_list_view(request):
    """UC-10 (QueueListView) · คิวที่หมดเวลาจะ EXPIRED และเลื่อนคิวถัดไปทุกครั้งที่เปิดหน้า"""
    services.expire_and_advance()
    student = _student(request)
    qs = Queue.objects.filter(student=student).select_related("item", "item__equipment", "item__durablematerial") \
        .order_by("-joined_at")
    active, past = [], []
    for q in qs:
        if q.status in services.ACTIVE_QUEUE + (Queue.Status.CONFIRMED,):
            pos = services.queue_position(q) if q.status != Queue.Status.CONFIRMED else None
            date, note = services.estimate_available(q, pos) if q.status == Queue.Status.WAITING else (None, "")
            active.append({"q": q, "pos": pos, "date": date, "note": note})
        else:
            past.append(q)
    return render(request, "borrow/queue_list.html", {"active": active, "past": past[:20]})


@require_POST
@role_required(STUDENT)
@queue_enabled_only
def queue_action_view(request, pk, action):
    if action not in ("confirm", "leave"):
        raise Http404
    q = get_object_or_404(Queue, pk=pk, student=_student(request))
    try:
        if action == "confirm":
            student = _student(request)
            services.confirm_queue(student, q)
            # ถึงคิว → ยืนยันแล้วไปหน้าส่งคำขอทันที (ผู้ใช้ขอ 2026-11-16): ใส่ของลงตะกร้าให้ 1 ชิ้น
            if not CartItem.objects.filter(cart__student=student, item=q.item).exists():
                services.cart_add(student, Item.objects.select_related(
                    "material", "durablematerial", "equipment").get(pk=q.item_id), 1)
            messages.success(request, f"ยืนยันรับสิทธิ์คิว \"{q.item}\" แล้ว ใส่ตะกร้าให้แล้ว กรุณายืนยันส่งคำขอ")
            return redirect("borrow:request_create")
        else:
            services.leave_queue(_student(request), q)
            messages.success(request, f"ออกจากคิว \"{q.item}\" แล้ว")
    except ValidationError as err:
        messages.error(request, _first_error(err))
    return redirect("borrow:queue_list")


@role_required(STUDENT)
def history_view(request):
    """UC-11 (BorrowHistoryListView) · คำขอทั้งหมด (รวมที่กำลังยืม) + สถานะการประเมินรายชิ้น"""
    student = _student(request)
    items_qs = BorrowItem.objects.select_related("item", "item__equipment", "review", "borrow_request")
    status = request.GET.get("status", "")
    # แสดงทุกคำขอ รวมที่กำลังยืม ตาม UC-11 "ประวัติการยืม-คืนทั้งหมด" (ผู้ใช้เลือก 2026-11-16)
    reqs = BorrowRequest.objects.filter(student=student) \
        .prefetch_related(Prefetch("items", queryset=items_qs)).order_by("-created_at")
    if status in BorrowRequest.Status.values:
        reqs = reqs.filter(status=status)
    rows = []
    for r in reqs:
        items = list(r.items.all())
        reviewable = [bi for bi in items if services.is_reviewable(bi)]
        done = [bi for bi in reviewable if hasattr(bi, "review")]
        returned_at = r.return_requests.filter(status=ReturnRequest.Status.RETURNED).order_by("-returned_at") \
            .values_list("returned_at", flat=True).first()
        todo = [bi for bi in reviewable if not hasattr(bi, "review")]
        rows.append({"req": r, "items": items, "reviewable": {bi.pk for bi in reviewable}, "unpaid": _unpaid(r),
                     "next_review": todo[0].pk if todo else None,
                     "fine": r.total_fine,
                     "reviewed": len(done), "review_total": len(reviewable), "returned_at": returned_at})
    return render(request, "borrow/history.html", {
        "rows": rows, "status": status, "has_any": BorrowRequest.objects.filter(student=student).exists(),
        "status_choices": BorrowRequest.Status.choices,
        "evaluate_ready": url_ready("evaluation:evaluate"),
    })


@role_required(STUDENT)
def report_damage_view(request):
    """UC-38 (ReportDamageCreateView) · เลือกสิ่งของจากฐานข้อมูลหรือพิมพ์ชื่อเอง + สถานที่ + อาการ (mockup)"""
    from catalog.models import Equipment, Item
    student = _student(request)
    errors = {}
    if request.method == "POST":
        sym_sel, sym_detail = request.POST.get("symptom_select", ""), request.POST.get("symptom_detail", "").strip()
        if sym_sel == "OTHER":
            symptom = sym_detail
        elif sym_sel:
            symptom = f"{sym_sel} — {sym_detail}" if sym_detail else sym_sel
        else:
            symptom = ""
        loc_sel = request.POST.get("loc_select", "")
        location = request.POST.get("loc_other", "") if loc_sel == "OTHER" else loc_sel
        try:
            services.report_damage(student, symptom, location, request.POST.get("target", ""),
                                   request.POST.get("other_item_name", "") if request.POST.get("no_tag") else "",
                                   request.FILES.get("photo"))
        except ValidationError as err:
            errors = {k: v[0] for k, v in err.message_dict.items()}
        else:
            messages.success(request, "ส่งเรื่องแจ้งอุปกรณ์ชำรุดเรียบร้อยแล้ว")
            return redirect("borrow:report_damage")
    default_origin = "ห้องคลัง EN6-101"
    entries = [{"key": f"EQ:{eq.asset_tag}", "name": eq.item.name, "tag": eq.asset_tag,
                "origin": eq.item.location or default_origin,
                "search": f"{eq.asset_tag} {eq.item.name} {eq.item.location or default_origin}".lower()}
               for eq in Equipment.objects.select_related("item").order_by("asset_tag")]
    entries += [{"key": f"DM:{it.pk}", "name": it.name, "tag": "", "origin": it.location or default_origin,
                 "search": f"{it.name} วัสดุคงทน {it.location or default_origin}".lower()}
                for it in Item.objects.filter(item_type=Item.ItemType.DURABLE_MATERIAL).order_by("name")]
    return render(request, "borrow/report_damage.html", {
        "errors": errors, "post": request.POST, "entries": entries, "default_origin": default_origin,
        "item_names": [it.name for it in Item.objects.filter(
            item_type__in=[Item.ItemType.EQUIPMENT, Item.ItemType.DURABLE_MATERIAL]).order_by("name")],
        "locations": ["ห้องคลังพัสดุ EN6-101", "ห้องแล็บโปรเจกต์ EN6-304", "ห้องเรียน EN6-302",
                      "ห้องปฏิบัติการคอมพิวเตอร์ EN6-204", "ห้องพักนักศึกษา / ห้องสาขา", "หอพักนักศึกษา (แจ้งย้ายชั่วคราว)"],
        "reports": DamageReport.objects.filter(student=student).select_related("item", "item__equipment")[:30],
    })
