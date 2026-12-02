"""M4 · suggestion — UC-12 ผู้ยืมเสนอแนะสิ่งของ · UC-28 เจ้าหน้าที่ดูคำเสนอแนะ"""
from django.contrib import messages
from django.shortcuts import redirect, render

from accounts.permissions import role_required
from accounts.roles import STAFF, STUDENT, get_ubu_user

from .models import Suggestion


@role_required(STUDENT)
def suggestion_create_view(request):
    """UC-12 (SuggestionCreateView) · ชื่อสิ่งของและเหตุผลต้องกรอกครบ · แสดงประวัติของตัวเองในหน้าเดียวกัน"""
    student = get_ubu_user(request.user).student
    error = False
    name = detail = ""
    if request.method == "POST":
        name, detail = request.POST.get("name", "").strip(), request.POST.get("detail", "").strip()
        if not name or not detail:
            error = True
        else:
            Suggestion.objects.create(student=student, name=name[:200], detail=detail)
            messages.success(request, "ส่งข้อเสนอแนะสำเร็จ ข้อมูลจะส่งถึงเจ้าหน้าที่เพื่อรวบรวมไว้พิจารณาจัดซื้อ")
            return redirect("suggestion:create")
    return render(request, "suggestion/create.html", {
        "error": error, "name": name, "detail": detail, "mine": Suggestion.objects.filter(student=student),
    })


@role_required(STAFF)
def suggestion_review_view(request):
    """UC-28 (SuggestionReviewView) · อ่านอย่างเดียว เรียงใหม่ไปเก่า ไม่มีการรับทราบหรือปฏิเสธ"""
    rows = Suggestion.objects.select_related("student__user")
    return render(request, "suggestion/review.html", {"rows": rows, "count": rows.count()})
