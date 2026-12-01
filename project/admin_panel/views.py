from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from accounts.models import StaffRequest
from accounts.permissions import role_required
from accounts.roles import ADMIN
from accounts.services import decide_staff_request


@role_required(ADMIN)
def staff_requests_view(request):
    """UC-40: รายการคำขอสิทธิ์เจ้าหน้าที่ · กรองตามสถานะ (ค่าเริ่มต้น = รอพิจารณา)"""
    status = request.GET.get('status', StaffRequest.Status.PENDING)
    qs = StaffRequest.objects.select_related('user__user')
    if status in StaffRequest.Status.values:
        qs = qs.filter(status=status)
    else:
        status = ''
    return render(request, 'admin_panel/staff_requests.html', {
        'requests': qs, 'status': status, 'statuses': StaffRequest.Status.choices,
        'pending_count': StaffRequest.objects.filter(status=StaffRequest.Status.PENDING).count(),
        'total_count': StaffRequest.objects.count(),
    })


@require_POST
@role_required(ADMIN)
def staff_request_decide_view(request, pk):
    action = request.POST.get('action')
    if action not in ('approve', 'reject'):
        raise Http404
    try:
        req = decide_staff_request(
            request.user.admin_account, pk, action == 'approve', request.POST.get('reject_reason'),
        )
    except StaffRequest.DoesNotExist:
        raise Http404
    except ValidationError as e:
        messages.error(request, e.messages[0])
    else:
        verb = 'อนุมัติ' if action == 'approve' else 'ปฏิเสธ'
        messages.success(request, f'{verb}คำขอของ {req.user.user} แล้ว')
    return redirect('admin_panel:staff_requests')
