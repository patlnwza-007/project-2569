from decimal import Decimal

from django.db import migrations, models
from django.db.models import Sum


def merge_paid(apps, schema_editor):
    """ERD: RETURN_REQUEST.paid ช่องเดียว = ชำระทั้งใบ (ค่าปรับที่เรียกเก็บ + ค่าชดใช้)

    paid = มียอดต้องชำระ และค่าปรับ (ถ้ามี) ชำระแล้ว และค่าชดใช้ทุกรายการชำระแล้ว
    """
    ReturnRequest = apps.get_model("borrow", "ReturnRequest")
    ReturnItem = apps.get_model("borrow", "ReturnItem")
    for rr in ReturnRequest.objects.all():
        items = ReturnItem.objects.filter(return_request=rr)
        fine = rr.custom_fine if rr.custom_fine is not None else (items.aggregate(s=Sum("fine"))["s"] or Decimal("0"))
        lost = items.filter(lost_compensation__gt=0)
        fine_ok = fine <= 0 or rr.fine_paid
        lost_ok = not lost.filter(lost_paid=False).exists()
        has_charges = fine > 0 or lost.exists()
        ReturnRequest.objects.filter(pk=rr.pk).update(paid=bool(has_charges and fine_ok and lost_ok))


def split_paid(apps, schema_editor):
    ReturnRequest = apps.get_model("borrow", "ReturnRequest")
    ReturnItem = apps.get_model("borrow", "ReturnItem")
    for rr in ReturnRequest.objects.filter(paid=True):
        ReturnRequest.objects.filter(pk=rr.pk).update(fine_paid=True)
        ReturnItem.objects.filter(return_request=rr, lost_compensation__gt=0).update(lost_paid=True)


class Migration(migrations.Migration):

    dependencies = [
        ("borrow", "0003_remove_borrowrequest_use_date"),
    ]

    operations = [
        migrations.AddField(
            model_name="returnrequest",
            name="paid",
            field=models.BooleanField(default=False, verbose_name="ชำระเงินแล้ว (ทั้งใบ: ค่าปรับ + ค่าชดใช้)"),
        ),
        migrations.RunPython(merge_paid, split_paid),
        migrations.RemoveField(model_name="returnrequest", name="fine_paid"),
        migrations.RemoveField(model_name="returnitem", name="lost_paid"),
    ]
