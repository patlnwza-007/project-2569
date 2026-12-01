"""M4 · suggestion — ERD: SUGGESTION (ไม่มีสถานะและไม่มีแผนจัดซื้อ: เจ้าหน้าที่ดูข้อเสนอแนะอย่างเดียว)"""
from django.db import models

from accounts.models import Student


class Suggestion(models.Model):
    """ERD: SUGGESTION — นักศึกษาเสนอแนะสิ่งของใหม่ (UC-12)"""

    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, db_column="user_id", related_name="suggestions", verbose_name="ผู้เสนอแนะ",
    )
    name = models.CharField("ชื่อสิ่งของที่เสนอ", max_length=200)
    detail = models.TextField("รายละเอียด/เหตุผล", blank=True)
    created_at = models.DateTimeField("วันที่เสนอแนะ", auto_now_add=True)

    class Meta:
        db_table = "suggestion"
        verbose_name = "ข้อเสนอแนะ (SUGGESTION)"
        verbose_name_plural = "ข้อเสนอแนะ (SUGGESTION)"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
