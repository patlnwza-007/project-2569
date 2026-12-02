"""M6 · staff รอบ 6a — UC-16 แดชบอร์ด, UC-17 ปล่อยของ, UC-18 รับคืน, UC-36 ค่าปรับ"""
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from accounts.navigation import url_ready
from accounts.permissions import role_required
from accounts.roles import ADMIN, STAFF, get_ubu_user
from borrow import services as borrow
from borrow.models import BorrowItem, BorrowRequest, DamageReport, ReturnItem, ReturnRequest
from catalog.models import Equipment

from . import services

S = BorrowRequest.Status
ITEMS = BorrowItem.objects.select_related("item", "item__equipment", "item__material", "item__durablematerial")


def _staff(request):
    return get_ubu_user(request.user).staff


def _err(err):
    return err.messages[0] if err.messages else "เกิดข้อผิดพลาด"


def _back(request, default):
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return redirect(nxt)
    return redirect(default)


def _overdue_items(today):
    """รายการที่ยังคืนไม่ครบและเลยกำหนดคืน"""
    qs = ITEMS.filter(borrow_request__status__in=[S.BORROWING, S.RETURN_PENDING], due_date__lt=today)
    return [bi for bi in qs if bi.qty_outstanding > 0]


# ---- UC-16 ------------------------------------------------------------------
@role_required(STAFF)
def dashboard_view(request):
    """UC-16 (StaffDashboardView) · แถบรายการรอดำเนินการ + การ์ด 4 ใบ + กราฟสถานะ"""
    borrow.expire_and_advance()
    today = timezone.localdate()
    pending = BorrowRequest.objects.filter(status=S.PENDING).count()
    loans = borrow.active_loans()
    borrowing = len(loans)
    overdue = borrow.count_overdue_requests(loans, today)
    unpaid = sum(1 for rr in ReturnRequest.objects.filter(status=ReturnRequest.Status.RETURNED)
                 .prefetch_related("items") if services.has_unpaid(rr))
    cards = [
        {"label": "คำขอรออนุมัติ", "count": pending, "url": "staff:pending_requests", "suffix": "", "color": "amber"},
        {"label": "กำลังยืมอยู่ (รอส่งคืน)", "count": borrowing, "url": "staff:return_list", "suffix": "", "color": "indigo"},
        {"label": "เกินกำหนดคืน", "count": overdue, "url": "staff:return_list", "suffix": "", "color": "red"},
        {"label": "ใบค้างชำระ", "count": unpaid, "url": "staff:fines", "suffix": "", "color": "rose"},
    ]
    for c in cards:
        c["url"] = c["url"] if url_ready(c["url"]) else ""
    count = lambda *st: BorrowRequest.objects.filter(status__in=st).count()
    chart = [
        {"label": "คำขอรออนุมัติ", "count": pending, "bar": "bg-amber-500", "danger": False},
        {"label": "กำลังยืม", "count": borrowing, "bar": "bg-blue-500", "danger": False},
        {"label": "ถูกปฏิเสธ", "count": count(S.REJECTED), "bar": "bg-gray-400", "danger": False},
        {"label": "ยกเลิกแล้ว", "count": count(S.CANCELLED), "bar": "bg-gray-400", "danger": False},
        {"label": "คืนเกินกำหนด", "count": overdue, "bar": "bg-red-500", "danger": True},
    ]
    top = max([1] + [c["count"] for c in chart])
    for c in chart:
        c["percent"] = round(c["count"] / top * 100)
    return render(request, "staff/dashboard.html", {
        "cards": cards, "chart": chart,
        "pending": pending, "borrowing": borrowing, "overdue": overdue,
    })


# ---- UC-17 ------------------------------------------------------------------
@role_required(STAFF)
def pending_requests_view(request):
    """UC-17 (RequestApproveRejectView) · ตรวจนับของจริงบนโต๊ะ ติ๊กรายชิ้น"""
    q = request.GET.get("q", "").strip()
    reqs = BorrowRequest.objects.filter(status=S.PENDING).select_related("student__user") \
        .prefetch_related(Prefetch("items", queryset=ITEMS)).order_by("created_at")
    if q:
        reqs = reqs.filter(_search(q)).distinct()
    reqs = list(reqs)
    for r in reqs:  # ค้นหาทันทีในหน้า (ตาม mockup): เลขคำขอ ชื่อ อีเมล ชื่อสิ่งของ รหัสครุภัณฑ์
        parts = [str(r.pk), r.student.user.name, r.student.user.email]
        for bi in r.items.all():
            parts.append(bi.item.name)
            if bi.item.is_equipment:
                parts.append(bi.item.equipment.asset_tag)
        r.search_text = " ".join(p for p in parts if p).lower()
    return render(request, "staff/pending_requests.html", {"reqs": reqs, "q": q, "today": timezone.localdate()})


@require_POST
@role_required(STAFF)
def request_approve_view(request, pk):
    req = get_object_or_404(BorrowRequest, pk=pk)
    due = request.POST.get("custom_due_date") or None
    try:
        due = date.fromisoformat(due) if due else None
        qtys = {int(k[4:]): int(v) for k, v in request.POST.items() if k.startswith("qty_") and v.strip()}
        req, removed = services.approve_request(_staff(request), req, request.POST.getlist("keep"), due, qtys)
    except (ValidationError, ValueError) as err:
        messages.error(request, f"คำขอ #{pk}: " + (_err(err) if isinstance(err, ValidationError) else "วันที่หรือจำนวนไม่ถูกต้อง"))
    else:
        extra = f" · ตัดออก {len(removed)} รายการ (คืนเข้าคลังแล้ว)" if removed else ""
        messages.success(request, f"ปล่อยของคำขอ #{pk} แล้ว — {req.get_status_display()}{extra}")
    return redirect("staff:pending_requests")


@require_POST
@role_required(STAFF)
def request_reject_view(request, pk):
    req = get_object_or_404(BorrowRequest, pk=pk)
    try:
        services.reject_request(_staff(request), req, request.POST.get("reject_reason"))
    except ValidationError as err:
        messages.error(request, f"คำขอ #{pk}: {_err(err)}")
    else:
        messages.success(request, f"ปฏิเสธคำขอ #{pk} แล้ว สิ่งของถูกคืนเข้าคลัง")
    return redirect("staff:pending_requests")


# ---- UC-41 กำลังยืม -----------------------------------------------------------
@role_required(STAFF)
def borrowing_list_view(request):
    """UC-41 (BorrowingListView) · ของที่ยังไม่คืน รายชิ้น/รายบุคคล เรียงตามกำหนดคืน (ไม่มีการแก้ไขข้อมูล)"""
    today = timezone.localdate()
    reqs = BorrowRequest.objects.filter(status__in=[S.BORROWING, S.RETURN_PENDING]) \
        .select_related("student__user", "approved_by") \
        .prefetch_related(Prefetch("items", queryset=ITEMS), "return_requests__items")
    rows = []
    for r in reqs:
        announced = {ri.borrow_item_id for rr in r.return_requests.all()
                     if rr.status == ReturnRequest.Status.RETURN_PENDING for ri in rr.items.all()}
        for bi in r.items.all():
            if not bi.item.is_returnable or not bi.due_date or bi.qty_outstanding <= 0:
                continue
            left = (bi.due_date - today).days
            pending = bi.pk in announced
            rows.append({
                "req": r, "bi": bi, "item": bi.item, "borrower": r.student.user, "due": bi.due_date, "left": left,
                "pending": pending, "late": (not pending) and left < 0, "late_days": -left,
                "tag": bi.item.equipment.asset_tag if bi.item.is_equipment else "",
                "search": " ".join(x for x in [bi.item.name, bi.item.equipment.asset_tag if bi.item.is_equipment else "",
                                               r.student.user.name, str(r.pk)] if x).lower(),
            })
    rows.sort(key=lambda x: x["due"])
    groups = {}
    for x in rows:
        g = groups.setdefault(x["req"].student_id, {"borrower": x["borrower"], "rows": [], "late": 0})
        g["rows"].append(x)
        g["late"] += 1 if x["late"] else 0
    people = sorted(groups.values(), key=lambda g: (not g["late"], g["rows"][0]["due"]))
    return render(request, "staff/borrowing.html", {
        "rows": rows, "people": people,
        "counts": {"all": len(rows), "overdue": sum(1 for x in rows if x["late"]),
                   "special": sum(1 for x in rows if x["req"].is_special)},
    })


# ---- UC-18 + UC-36 ----------------------------------------------------------
@role_required(STAFF)
def return_list_view(request):
    """UC-18 (ReturnConfirmView) · แสดงเฉพาะคำขอที่ผู้ยืมแจ้งคืนแล้ว (ไม่มีแท็บ ไม่มีรับคืนที่เคาน์เตอร์ ตาม mockup)

    ค่าปรับค้างชำระอยู่ที่หน้า "ค่าปรับและค่าชดใช้" (UC-36)
    """
    borrow.expire_and_advance()
    q = request.GET.get("q", "").strip()
    today = timezone.localdate()
    ctx = {"q": q, "today": today}

    reqs = BorrowRequest.objects.filter(status=S.RETURN_PENDING) \
        .select_related("student__user").prefetch_related(Prefetch("items", queryset=ITEMS)).order_by("created_at")
    if q:
        reqs = reqs.filter(_search(q)).distinct()
    cards = []
    for r in reqs:
        lines, pending = services.outstanding_lines(r)
        lines = [line for line in lines if line[2]]  # แสดง/รับเฉพาะชิ้นที่ผู้ยืมแจ้งไว้ในใบ
        if not lines:
            continue
        overdue = any(bi.due_date and bi.due_date < today for bi, _, _ in lines)
        partial = any(bi.qty_returned for bi in r.items.all())
        rows = []
        for bi, left, d in lines:
            until = services.announce_date(pending) if d else today  # แจ้งคืนแล้วคิดถึงวันที่แจ้ง
            rows.append({"bi": bi, "left": left, "declared": d, "price_total": (bi.item.purchase_price or 0) * left,
                         "fine_preview": borrow.compute_fine(bi, until, left),
                         "late_days": max(0, (until - bi.due_date).days) if bi.due_date else 0})
        parts = [str(r.pk), r.student.user.name, r.student.user.email, r.student.student_id or ""]
        for bi, _, _ in lines:
            parts.append(bi.item.name)
            if bi.item.is_equipment:
                parts.append(bi.item.equipment.asset_tag)
        cards.append({"req": r, "pending": pending, "rows": rows, "overdue": overdue, "partial": partial,
                      "search_text": " ".join(x for x in parts if x).lower(),
                      "returned": sum(bi.qty_returned for bi in r.items.all() if bi.item.is_returnable),
                      "total": sum(bi.qty for bi in r.items.all() if bi.item.is_returnable)})
    ctx["cards"] = cards
    ctx["conditions"] = ReturnItem.Condition.choices
    return render(request, "staff/return_list.html", ctx)


def _search(q, prefix=""):
    cond = Q(**{f"{prefix}student__user__name__icontains": q}) | Q(**{f"{prefix}student__student_id__icontains": q}) \
        | Q(**{f"{prefix}student__user__email__icontains": q}) | Q(**{f"{prefix}items__item__name__icontains": q}) \
        | Q(**{f"{prefix}items__item__equipment__asset_tag__icontains": q})
    if q.isdigit():
        cond |= Q(**{f"{prefix}pk": int(q)} if prefix else {"pk": int(q)})
    return cond


@require_POST
@role_required(STAFF)
def return_confirm_view(request, pk):
    """UC-18: ยืนยันรับคืน (มีหรือไม่มีการแจ้งคืนจากนักศึกษาก็ได้ — ตัดสินใจ M6 ข้อ 3)"""
    req = get_object_or_404(BorrowRequest, pk=pk)
    rows = []
    for bi_id in request.POST.getlist("receive"):
        rows.append((bi_id, request.POST.get(f"qty_{bi_id}", 1), request.POST.get(f"cond_{bi_id}", ""),
                     request.POST.get(f"lost_{bi_id}"), request.POST.get(f"note_{bi_id}", "")))
    try:
        rr, now_qty, left = services.confirm_return(
            _staff(request), req, rows, request.POST.get("custom_fine"), request.POST.get("fine_reason"),
            request.POST.get("paid") == "on")
    except (ValidationError, ValueError) as err:
        messages.error(request, f"คำขอ #{pk}: " + (_err(err) if isinstance(err, ValidationError) else "ข้อมูลไม่ถูกต้อง"))
    else:
        tail = f" (ยังค้างส่งอีก {left} ชิ้น)" if left else " — คืนครบแล้ว"
        fine = f" · ค่าปรับ ฿{rr.total_fine:,.2f}" if rr.total_fine else ""
        messages.success(request, f"รับคืนคำขอ #{pk} แล้ว {now_qty} ชิ้น{tail}{fine}")
    return _back(request, "staff:return_list")


@require_POST
@role_required(STAFF)
def edit_fine_view(request, pk):
    """UC-36 (FineManagementView): แก้ยอดค่าปรับ / แก้ค่าชดใช้ของหาย / รับชำระทั้งใบ"""
    rr = get_object_or_404(ReturnRequest, pk=pk, status=ReturnRequest.Status.RETURNED)
    action = request.POST.get("action")
    try:
        if action == "fine":
            services.update_fine(rr, request.POST.get("custom_fine"), request.POST.get("fine_reason"))
            messages.success(request, f"บันทึกยอดค่าปรับรอบคืน #{rr.pk} แล้ว")
        elif action == "pay_all":
            services.pay_round(rr)
            messages.success(request, f"รับชำระรอบคืน #{rr.pk} ครบแล้ว")
        elif action == "lost":
            ri = get_object_or_404(ReturnItem, pk=request.POST.get("item"), return_request=rr)
            services.update_lost(ri, request.POST.get("lost_compensation"))
            messages.success(request, "บันทึกค่าชดใช้แล้ว")
        else:
            raise Http404
    except ValidationError as err:
        messages.error(request, _err(err))
    return _back(request, "staff:return_list")


@role_required(STAFF)
def fines_view(request):
    """UC-36 (FineManagementView) · หน้า "ค่าปรับและค่าชดใช้" ตามรอบคืน · แท็บค้างชำระ / ชำระแล้ว"""
    tab = request.GET.get("tab", "unpaid")
    tab = tab if tab in ("unpaid", "paid") else "unpaid"
    q = request.GET.get("q", "").strip()
    rrs = ReturnRequest.objects.filter(status=ReturnRequest.Status.RETURNED) \
        .select_related("borrow_request__student__user", "inspected_by__user") \
        .prefetch_related(Prefetch("items", queryset=ReturnItem.objects.select_related("borrow_item__item__equipment"))) \
        .order_by("-returned_at")
    if q:
        rrs = rrs.filter(_search(q, "borrow_request__")).distinct()
    rounds = []
    for rr in rrs:
        total = services.round_total(rr)
        if total <= 0:
            continue
        rounds.append({"rr": rr, "total": total, "due": services.round_due(rr), "unpaid": services.has_unpaid(rr),
                       "fines": [ri for ri in rr.items.all() if ri.fine > 0],
                       "lost": [ri for ri in rr.items.all() if ri.lost_compensation > 0]})
    groups = {"unpaid": [r for r in rounds if r["unpaid"]], "paid": [r for r in rounds if not r["unpaid"]]}
    return render(request, "staff/fines.html", {
        "tab": tab, "q": q, "rounds": groups[tab],
        "counts": {k: len(v) for k, v in groups.items()},
    })


# =============================================================================
# รอบ 6b — UC-35 ครุภัณฑ์เสียหาย, UC-19 ประวัติทั้งระบบ
# =============================================================================
from django.core.paginator import Paginator  # noqa: E402

from catalog.models import Item  # noqa: E402

DAMAGE_FILTERS = [("", "ทั้งหมด"), ("DAMAGED", "รอส่งซ่อม"), ("MAINTENANCE", "กำลังส่งซ่อม"), ("RETIRED", "ปลดระวาง")]


@role_required(STAFF)
def damaged_equipment_view(request):
    """UC-35 (DamagedEquipmentListView) · แท็บ 1 ครุภัณฑ์เสียหายในคลัง · แท็บ 2 แจ้งซ่อมจากนักศึกษา"""
    tab = request.GET.get("tab", "warehouse")
    ctx = {"tab": tab, "filters": DAMAGE_FILTERS}
    if tab == "reports":
        status = request.GET.get("status", "")
        reports = DamageReport.objects.select_related("student__user", "item__equipment").order_by("-created_at")
        if status in DamageReport.Status.values:
            reports = reports.filter(status=status)
        ctx.update({"reports": reports, "status": status, "report_statuses": DamageReport.Status.choices})
    else:
        f = request.GET.get("f", "")
        items = Item.objects.filter(item_type=Item.ItemType.EQUIPMENT,
                                    equipment__status__in=services.DAMAGE_STATUSES).select_related("equipment") \
            .order_by("equipment__status", "equipment__asset_tag")
        if f in dict(DAMAGE_FILTERS) and f:
            items = items.filter(equipment__status=f)
        items = list(items)
        for it in items:
            it.latest_symptom = services.latest_symptom(it)
        ctx.update({"items": items, "f": f})
    ctx["counts"] = {
        "warehouse": Equipment.objects.filter(status__in=services.DAMAGE_STATUSES[:2]).count(),
        "reports": DamageReport.objects.exclude(status=DamageReport.Status.RESOLVED).count(),
    }
    return render(request, "staff/damaged_equipment.html", ctx)


@require_POST
@role_required(STAFF)
def damaged_action_view(request):
    """UC-35 แท็บ 1: ส่งซ่อม / ซ่อมเสร็จ / ปลดระวาง — รายชิ้น (ids=1 ตัว) หรือกลุ่ม"""
    try:
        ids = [int(x) for x in request.POST.get("ids", "").split(",") if x.strip()]
    except ValueError:
        ids = []
    action = request.POST.get("action", "")
    labels = {"repair": "ส่งซ่อม", "fixed": "ซ่อมเสร็จ (พร้อมให้ยืม)", "retire": "ปลดระวาง"}
    if not ids:
        messages.error(request, "กรุณาเลือกครุภัณฑ์อย่างน้อย 1 ชิ้น")
    else:
        try:
            done, skipped = services.damaged_action(
                Item.objects.filter(pk__in=ids).select_related("equipment"), action)
        except ValidationError as err:
            messages.error(request, _err(err))
        else:
            msg = f"{labels.get(action, action)} แล้ว {len(done)} ชิ้น"
            if skipped:
                msg += f" · ข้าม {len(skipped)} ชิ้น (สถานะไม่ตรง)"
            (messages.warning if skipped else messages.success)(request, msg)
    return _back(request, "staff:damaged_equipment")


@require_POST
@role_required(STAFF)
def damage_report_action_view(request, pk, action):
    """UC-35 แท็บ 2: รับเรื่อง / ปิดงานซ่อม"""
    report = get_object_or_404(DamageReport, pk=pk)
    try:
        services.damage_report_action(report, action)
    except ValidationError as err:
        messages.error(request, _err(err))
    else:
        messages.success(request, f"เรื่องแจ้งซ่อม #{pk}: {report.get_status_display()}")
    return _back(request, "staff:damaged_equipment")


@role_required(STAFF, ADMIN)  # แอดมินดูได้ด้วย (ผู้ใช้เลือก 2026-11-16)
def all_history_view(request):
    """UC-19 (StaffHistoryAllView) · แท็บตามใบคำขอ / ติดตามสิ่งของรายชิ้น · ค้นหา กรองสถานะ ช่วงวันที่ (กรองในหน้า ตาม mockup)"""
    C = ReturnItem.Condition
    today = timezone.localdate()
    reqs = BorrowRequest.objects.select_related("student__user") \
        .prefetch_related(Prefetch("items", queryset=ITEMS), "return_requests__items").order_by("-created_at")
    req_rows, item_rows = [], []
    for r in reqs:
        announced, done = set(), {}
        for rr in r.return_requests.all():
            for ri in rr.items.all():
                if rr.status == ReturnRequest.Status.RETURN_PENDING:
                    announced.add(ri.borrow_item_id)
                elif rr.status == ReturnRequest.Status.RETURNED:
                    done[ri.borrow_item_id] = ri
        loaned = r.status in (S.BORROWING, S.RETURN_PENDING)
        stu = r.student.user
        summary, overdue_days, tags = [], 0, []
        for bi in r.items.all():
            item = bi.item
            tag = item.equipment.asset_tag if item.is_equipment else ""
            if tag:
                tags.append(tag)
            out = bi.qty_outstanding
            returned = item.is_returnable and out == 0
            summary.append({"item": item, "tag": tag, "bi": bi, "returned": returned,
                            "due": bi.due_date if item.is_returnable and not returned else None})
            late = loaned and item.is_returnable and out > 0 and bi.pk not in announced and bi.due_date \
                and bi.due_date < today
            if late:
                overdue_days = max(overdue_days, (today - bi.due_date).days)
            # สถานะรายชิ้น (mockup): สูญหาย / ชำรุด / คืนแล้ว / เบิกจ่าย / รอตรวจรับ / เกินกำหนด / กำลังยืม / ตามสถานะคำขอ
            dn = done.get(bi.pk)
            if dn and dn.condition_status == C.LOST:
                key = "LOST"
            elif dn and dn.condition_status == C.DAMAGED:
                key = "DAMAGED"
            elif returned or (r.status == S.RETURNED and item.is_returnable):
                key = "RETURNED"
            elif r.status in (S.PENDING, S.REJECTED, S.CANCELLED, S.EXPIRED):
                key = r.status
            elif r.status == S.ISSUED or item.is_material:
                key = "ISSUED"
            elif bi.pk in announced:
                key = "RETURN_PENDING"
            elif loaned:
                key = "OVERDUE" if late else "BORROWING"
            else:
                key = r.status
            item_rows.append({
                "req": r, "bi": bi, "item": item, "borrower": stu, "key": key, "tag": tag, "late": bool(late),
                "late_days": (today - bi.due_date).days if late else 0, "due": bi.due_date if item.is_returnable else None,
                "search": " ".join(x for x in [item.name, tag, stu.name, stu.email, str(r.pk)] if x).lower(),
                "date": r.created_at.date().isoformat(),
            })
        req_rows.append({
            "req": r, "borrower": stu, "items": summary, "overdue": overdue_days > 0, "overdue_days": overdue_days,
            "search": " ".join(x for x in [str(r.pk), stu.name, stu.email, r.student.student_id or ""]
                               + [i["item"].name for i in summary] + tags if x).lower(),
            "date": r.created_at.date().isoformat(),
        })
    return render(request, "staff/all_history.html", {
        "req_rows": req_rows, "item_rows": item_rows, "today": today,
        "q": request.GET.get("q", "").strip(), "status": request.GET.get("status", ""),
        "from": request.GET.get("from", ""), "to": request.GET.get("to", ""),
    })


@role_required(STAFF, ADMIN)  # แอดมินดูได้ด้วย (ผู้ใช้เลือก 2026-11-16)
def history_detail_view(request, pk):
    """UC-19 (StaffHistoryDetailModalView) · รายละเอียดเจาะลึกของคำขอ"""
    req = get_object_or_404(BorrowRequest.objects.select_related("student__user", "approved_by__user"), pk=pk)
    items = list(ITEMS.filter(borrow_request=req))
    rounds = req.return_requests.select_related("inspected_by__user") \
        .prefetch_related(Prefetch("items", queryset=ReturnItem.objects.select_related("borrow_item__item__equipment"))) \
        .order_by("created_at")
    rounds = list(rounds)
    announced = {ri.borrow_item_id for rr in rounds if rr.status == ReturnRequest.Status.RETURN_PENDING
                 for ri in rr.items.all()}
    for bi in items:  # สถานะรายชิ้น (ค่าคำนวณ ไม่มีคอลัมน์เก็บ · mockup)
        out = bi.qty_outstanding
        if req.status in (S.REJECTED, S.CANCELLED):
            bi.state = ""
        elif req.status == S.PENDING:
            bi.state = "รอตรวจของ"
        elif not bi.item.is_returnable:
            bi.state = "เบิกแล้ว"
        elif out == 0 or req.status == S.RETURNED:
            bi.state = "คืนแล้ว"
        elif bi.pk in announced:
            bi.state = "รอตรวจรับคืน"
        else:
            bi.state = f"กำลังยืม (คืนแล้ว {bi.qty_returned}/{bi.qty})" if bi.qty_returned else "กำลังยืม"
    for rr in rounds:
        raw = sum((ri.fine + ri.lost_compensation for ri in rr.items.all()), Decimal("0.00"))
        rr.has_charges = raw > 0 or (rr.custom_fine or 0) > 0
        rr.waived = rr.has_charges and rr.total_charges == 0
        rr.due = rr.total_charges
    return render(request, "staff/history_detail.html", {"req": req, "items": items, "rounds": rounds})
