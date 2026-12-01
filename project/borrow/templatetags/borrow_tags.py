from django import template

from borrow.models import BorrowRequest

register = template.Library()

S = BorrowRequest.Status
REQUEST_BADGE = {  # ป้ายสถานะตาม mockup (STATUS_LABEL / STATUS_COLOR ใน shared.js)
    S.PENDING: ("รอเจ้าหน้าที่ตรวจของ", "bg-amber-100 text-amber-700 border-transparent"),
    S.BORROWING: ("กำลังยืม", "bg-yellow-100 text-yellow-700 border-transparent"),
    S.RETURN_PENDING: ("รอเจ้าหน้าที่ตรวจรับคืน", "bg-amber-100 text-amber-700 border-transparent"),
    S.ISSUED: ("เบิกสำเร็จ", "bg-green-100 text-green-700 border-transparent"),
    S.RETURNED: ("คืนสำเร็จ", "bg-green-100 text-green-700 border-transparent"),
    S.REJECTED: ("ปฏิเสธแล้ว", "bg-red-100 text-red-700 border-transparent"),
    S.CANCELLED: ("ยกเลิกแล้ว", "bg-gray-100 text-gray-700 border-transparent"),
    S.EXPIRED: ("หมดอายุแล้ว", "bg-gray-100 text-gray-700 border-transparent"),
}


@register.inclusion_tag("borrow/_request_badge.html")
def request_badge(status):
    label, css = REQUEST_BADGE.get(status, (status, "bg-gray-100 text-gray-600 border-gray-200"))
    return {"label": label, "css": css}

