from django.db import migrations


def copy_block_fields(apps, schema_editor):
    """ย้ายสถานะระงับสิทธิ์จากตาราง USER ไปตาราง BORROWER (ตาม ERD) ของผู้ที่เป็นผู้ยืม"""
    UbuUser = apps.get_model("accounts", "UbuUser")
    Student = apps.get_model("accounts", "Student")
    for user in UbuUser.objects.filter(blocked=True):
        Student.objects.filter(pk=user.pk).update(
            blocked=True, block_reason=user.block_reason, blocked_by_admin_id=user.blocked_by_admin_id,
        )


def copy_back(apps, schema_editor):
    UbuUser = apps.get_model("accounts", "UbuUser")
    Student = apps.get_model("accounts", "Student")
    for st in Student.objects.filter(blocked=True):
        UbuUser.objects.filter(pk=st.pk).update(
            blocked=True, block_reason=st.block_reason, blocked_by_admin_id=st.blocked_by_admin_id,
        )


class Migration(migrations.Migration):
    dependencies = [("accounts", "0010_student_block_fields")]
    operations = [migrations.RunPython(copy_block_fields, copy_back)]
