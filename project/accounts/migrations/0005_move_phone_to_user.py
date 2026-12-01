import django.core.validators
from django.db import migrations, models


def copy_phone_to_user(apps, schema_editor):
    """ERD: เบอร์โทรอยู่ที่ USER (ใช้ร่วมกับเจ้าหน้าที่) → คัดลอกเบอร์เดิมของผู้ยืมไปก่อนลบคอลัมน์เก่า"""
    Student = apps.get_model("accounts", "Student")
    UbuUser = apps.get_model("accounts", "UbuUser")
    for s in Student.objects.exclude(phone=""):
        UbuUser.objects.filter(pk=s.user_id).update(phone=s.phone)


def copy_phone_back(apps, schema_editor):
    Student = apps.get_model("accounts", "Student")
    UbuUser = apps.get_model("accounts", "UbuUser")
    for s in Student.objects.all():
        Student.objects.filter(pk=s.pk).update(phone=UbuUser.objects.get(pk=s.user_id).phone)


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0004_remove_staffrequest_staff_request_reason_required_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="ubuuser",
            name="phone",
            field=models.CharField(
                blank=True, max_length=10, verbose_name="เบอร์โทรศัพท์",
                validators=[django.core.validators.RegexValidator(
                    "^0[689]\\d{8}$", "เบอร์โทรศัพท์ต้องเป็นตัวเลข 10 หลัก ขึ้นต้นด้วย 06, 08 หรือ 09")],
            ),
        ),
        migrations.RunPython(copy_phone_to_user, copy_phone_back),
        migrations.RemoveField(model_name="student", name="phone"),
    ]
