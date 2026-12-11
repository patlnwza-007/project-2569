# แผนภาพ ERD อ้างอิงทั้งหมด 19 ตาราง (YuemDee Database Schema)

```mermaid
erDiagram
    ADMIN {
        int id PK "รหัสผู้ดูแลระบบ (ตารางเดี่ยว ไม่อยู่ใน ISA ของ USER)"
        int auth_user_id FK, UK "บัญชี login ของ Django (ต้องเป็น superuser) → auth_user.id · username/password เก็บจริงที่ auth_user"
        string name "ชื่อผู้ดูแลระบบ (nullable · ไม่บังคับ)"
        string email "อีเมลติดต่อ (nullable · ไม่บังคับ · ไม่ใช่อีเมล Google)"
        datetime created_at "วันที่สร้างบัญชี"
    }

    USER {
        string id PK "รหัสบัญชีผู้ใช้ (Supertype ของผู้ใช้ทุกประเภท)"
        int auth_user_id FK, UK "บัญชี login ของ Django (nullable: ตั้ง Role Override ล่วงหน้าก่อน login ได้ · แอดมินต้องมีและเป็น superuser) → auth_user.id"
        string name "ชื่อ-นามสกุล"
        string email UK "อีเมลจากบัญชี Google (บังคับสำหรับผู้ยืมและเจ้าหน้าที่ · nullable สำหรับแอดมิน)"
        string phone "เบอร์โทรศัพท์ 10 หลัก (บังคับสำหรับผู้ยืมและเจ้าหน้าที่ · nullable สำหรับแอดมิน)"
        datetime first_login "เข้าสู่ระบบครั้งแรก (nullable สำหรับแอดมิน)"
        datetime last_login "เข้าสู่ระบบล่าสุด (อ่านจาก auth_user · ไม่เก็บซ้ำ)"
        datetime created_at "วันที่สร้างบัญชี"
    }

    BORROWER {
        string user_id PK, FK "รหัสบัญชีผู้ยืม → USER.id"
        boolean blocked "สถานะระงับสิทธิ์การยืม"
        string block_reason "เหตุผลการระงับสิทธิ์การยืม (nullable · บังคับเมื่อ blocked = true)"
        string blocked_by_admin FK "แอดมินผู้สั่งระงับสิทธิ์ (nullable · บังคับเมื่อ blocked = true) → ADMIN.id"
    }

    STAFF {
        string user_id PK, FK "รหัสบัญชีเจ้าหน้าที่ → USER.id"
        boolean is_override "true = ได้สิทธิ์จากแอดมิน (ตั้ง Role Override เองหรืออนุมัติคำขอ STAFF_REQUEST) · false = เจ้าหน้าที่ที่ระบบระบุบทบาทให้โดยตรง"
        string assigned_by FK "ผู้แต่งตั้งสิทธิ์ (nullable) → ADMIN.id"
        datetime assigned_at "วันที่แต่งตั้งสิทธิ์ (nullable)"
        datetime revoked_at "วันเวลาที่แอดมินยกเลิกสิทธิ์ (nullable: NULL = ยังมีสิทธิ์)"
    }

    ITEM {
        int id PK "รหัสสิ่งของ (Supertype)"
        string item_type "ตัวแยกประเภท ISA: MATERIAL / DURABLE_MATERIAL / EQUIPMENT"
        string name "ชื่อสิ่งของ"
        string location "สถานที่ตั้งวางในคลัง"
        string unit "หน่วยนับ"
        decimal purchase_price "ราคาจัดซื้อ"
        string base_status "สถานะพื้นฐาน: AVAILABLE / DAMAGED / MAINTENANCE (nullable: ใช้เฉพาะวัสดุคงทน · ครุภัณฑ์ใช้ EQUIPMENT.status · วัสดุสิ้นเปลืองเป็น NULL)"
        string description "รายละเอียด"
        string image "รูปภาพ"
    }

    MATERIAL {
        int item_id PK, FK "รหัสวัสดุสิ้นเปลือง → ITEM.id"
        int qty_total "จำนวนทั้งหมด"
        int qty_available "จำนวนคงเหลือ"
    }

    DURABLE_MATERIAL {
        int item_id PK, FK "รหัสวัสดุคงทน → ITEM.id"
        int qty_total "จำนวนทั้งหมด"
        int qty_available "จำนวนคงเหลือ"
        int max_borrow_days "จำนวนวันยืมสูงสุด"
        decimal fine_rate_per_day "อัตราค่าปรับต่อวัน"
    }

    EQUIPMENT {
        int item_id PK, FK "รหัสครุภัณฑ์รายชิ้น → ITEM.id"
        string asset_tag UK "เลขครุภัณฑ์ประจำชิ้น เช่น UBU-EQ-001-01"
        int max_borrow_days "จำนวนวันยืมสูงสุด"
        decimal fine_rate_per_day "อัตราค่าปรับต่อวัน"
        string status "AVAILABLE / BORROWED / RETURN_PENDING / DAMAGED / MAINTENANCE / RETIRED / LOST"
        string custodian "ผู้รับผิดชอบครุภัณฑ์ (พิมพ์ชื่อ ไม่บังคับ)"
    }

    CART {
        int id PK "รหัสตะกร้า"
        string user_id FK, UK "เจ้าของตะกร้า (1 คน 1 ตะกร้า) → BORROWER.user_id"
        datetime created_at "วันที่สร้างตะกร้า"
        datetime updated_at "วันที่แก้ไขล่าสุด"
    }

    CART_ITEM {
        int id PK "รหัสรายการในตะกร้า"
        int cart_id FK "ตะกร้า → CART.id"
        int item_id FK "สิ่งของ → ITEM.id"
        int qty "จำนวนที่ต้องการ"
        datetime added_at "วันที่เพิ่มลงตะกร้า"
    }

    BORROW_REQUEST {
        int id PK "เลขที่ใบคำขอ"
        string user_id FK "ผู้ขอยืม → BORROWER.user_id"
        string approved_by FK "เจ้าหน้าที่ผู้ตัดสิน ทั้งอนุมัติและปฏิเสธ (nullable จนกว่าจะตัดสิน) → STAFF.user_id"
        boolean is_special "ขอยืมกรณีพิเศษ"
        date custom_due_date "วันที่คืนกรณียืมพิเศษ: ผู้ยืมระบุตอนขอ เจ้าหน้าที่ปรับทับได้ก่อนอนุมัติ (UC-17) · nullable เมื่อ is_special = false"
        string status "PENDING / BORROWING (กำลังยืม · มีของที่ต้องคืน) / RETURN_PENDING / ISSUED (เบิกวัสดุสิ้นเปลืองล้วนสำเร็จ) / RETURNED / REJECTED / CANCELLED"
        datetime created_at "วันที่ส่งคำขอ"
        datetime approved_at "วันเวลาที่ตัดสิน: ถ้าอนุมัติ = เวลาปล่อยของ · ถ้าปฏิเสธ = เวลาที่ปฏิเสธ (nullable จนกว่าจะตัดสิน)"
        string reject_reason "เหตุผลที่ไม่อนุมัติ (nullable · บังคับเมื่อ REJECTED)"
    }

    BORROW_ITEM {
        int id PK "รหัสรายการยืม"
        int borrow_request_id FK "ใบคำขอ → BORROW_REQUEST.id"
        int item_id FK "สิ่งของที่ยืม/เบิก → ITEM.id"
        int qty "จำนวนที่ยืม/เบิก"
        date due_date "วันครบกำหนดคืนรายชิ้น (nullable สำหรับวัสดุสิ้นเปลือง)"
        string initial_photo "รูปถ่ายสภาพของก่อนยืม"
        string current_location "ที่ตั้งปัจจุบันที่ผู้ยืมแจ้งย้าย (เฉพาะครุภัณฑ์และวัสดุคงทนที่ยังไม่คืน · NULL = ยังไม่แจ้งย้าย ใช้ ITEM.location)"
        datetime moved_at "วันเวลาที่แจ้งย้ายล่าสุด (nullable)"
    }

    RETURN_REQUEST {
        int id PK "รหัสใบแจ้งคืน"
        int borrow_request_id FK "ใบคำขอยืม → BORROW_REQUEST.id"
        string inspected_by FK "ผู้ตรวจรับคืน (nullable จนกว่าจะตรวจรับ) → STAFF.user_id"
        string status "RETURN_PENDING / RETURNED / CANCELLED"
        decimal custom_fine "ยอดค่าปรับที่เรียกเก็บจริง (null = ใช้ SUM ของ RETURN_ITEM.fine)"
        boolean paid "สถานะชำระยอดของรอบคืนนี้ (ค่าปรับและค่าชดใช้ ชำระพร้อมกันทั้งใบ)"
        string fine_reason "เหตุผลการปรับ/ลดหย่อน"
        datetime created_at "วันที่แจ้งคืน"
        datetime returned_at "วันที่ตรวจรับคืนสำเร็จ (nullable จนกว่าจะตรวจรับ)"
    }

    RETURN_ITEM {
        int id PK "รหัสรายการที่คืน"
        int return_request_id FK "ใบแจ้งคืน → RETURN_REQUEST.id"
        int borrow_item_id FK "รายการยืมเดิม → BORROW_ITEM.id"
        int qty_returned "จำนวนที่คืนในรอบนี้"
        string declared_condition "สภาพที่ผู้ยืมแจ้งตอนแจ้งคืน: NORMAL / DAMAGED / LOST"
        string condition_status "สภาพที่เจ้าหน้าที่ตรวจจริง (ผลสุดท้าย): NORMAL / DAMAGED / LOST (nullable จนกว่าจะตรวจรับ)"
        string photo "รูปสภาพชิ้นนี้ ณ วันคืน (ไม่บังคับ · nullable)"
        string note "หมายเหตุสภาพจากผู้ยืม (nullable)"
        string inspect_note "หมายเหตุจากเจ้าหน้าที่ตอนตรวจรับ เช่น อาการชำรุด/สาเหตุสูญหาย (nullable)"
        decimal fine "ค่าปรับเกินกำหนดของรายการนี้ (คำนวณอัตโนมัติตอนตรวจรับ · nullable จนกว่าจะตรวจรับ)"
        decimal lost_compensation "ค่าชดใช้กรณีสูญหาย (nullable: มีค่าเฉพาะ condition_status = LOST)"
    }

    QUEUE {
        int id PK "รหัสคิว"
        int item_id FK "ครุภัณฑ์รายชิ้นที่จองคิว → EQUIPMENT.item_id"
        string user_id FK "ผู้จองคิว → BORROWER.user_id"
        string status "WAITING / NOTIFIED / CLAIMED (กดยืนยันยืมของชิ้นนี้แล้ว) / EXPIRED / CANCELLED"
        datetime joined_at "เวลาที่เข้าคิว"
        datetime notified_at "เวลาที่แจ้งเตือนถึงคิว (nullable จนกว่าจะถึงคิว)"
        datetime expired_at "เวลาหมดอายุคิว (nullable · มีค่าเมื่อสละสิทธิ์อัตโนมัติ)"
    }

    SUGGESTION {
        int id PK "รหัสข้อเสนอแนะ"
        string user_id FK "ผู้เสนอแนะ → BORROWER.user_id"
        string name "ชื่อสิ่งของที่เสนอ"
        string detail "รายละเอียด/เหตุผล"
        datetime created_at "วันที่เสนอแนะ"
    }

    REVIEW {
        int id PK "รหัสรีวิว"
        int borrow_item_id FK, UK "รายการที่ยืม (1 รายการรีวิวได้ 1 ครั้ง) → BORROW_ITEM.id"
        int rating "คะแนนดาว (1-5)"
        string comment "ความคิดเห็นรีวิว (nullable: ให้ดาวอย่างเดียวได้)"
        datetime created_at "วันที่รีวิว"
    }

    DAMAGE_REPORT {
        int id PK "รหัสใบแจ้งชำรุด"
        string user_id FK "ผู้แจ้ง → BORROWER.user_id"
        int item_id FK "สิ่งของในระบบที่ชำรุด (nullable) → ITEM.id"
        string item_name "ชื่อสิ่งของที่ชำรุด (กรอกเฉพาะเมื่อ item_id เป็น NULL · ถ้ามี item_id ดึงจาก ITEM.name)"
        string location "สถานที่พบความชำรุด"
        string symptom "อาการชำรุด"
        string photo "รูปถ่ายความเสียหาย"
        string status "PENDING / IN_PROGRESS / RESOLVED"
        datetime created_at "วันที่แจ้งชำรุด"
    }

    STAFF_REQUEST {
        int id PK "รหัสคำขอสิทธิ์เจ้าหน้าที่"
        string user_id FK "ผู้ขอ (ผู้ยืม) → BORROWER.user_id"
        string reason "สังกัด/หน้าที่รับผิดชอบที่ขอสิทธิ์ (nullable · ไม่บังคับกรอก)"
        string status "PENDING / APPROVED / REJECTED / CANCELLED (ผู้ขอยกเลิกเองขณะรอพิจารณา)"
        boolean at_signup "true = ส่งตอนกรอกข้อมูลครั้งแรก (ถือเป็นเจ้าหน้าที่ที่รอยืนยัน เข้าได้เฉพาะหน้ารอยืนยันสิทธิ์) · false = ผู้ยืมที่ใช้งานอยู่ขอจากหน้าโปรไฟล์ (ใช้เป็นผู้ยืมต่อได้ระหว่างรอ) · เมื่ออนุมัติ true → เจ้าหน้าที่อย่างเดียว ไม่มีโหมดผู้ยืมและปุ่มสลับ / false → ทั้งผู้ยืมและเจ้าหน้าที่ สลับโหมดได้"
        datetime created_at "วันที่ขอ"
        string decided_by FK "แอดมินผู้พิจารณา (nullable จนกว่าจะพิจารณา) → ADMIN.id"
        datetime decided_at "วันที่พิจารณา (nullable จนกว่าจะพิจารณา)"
        string reject_reason "เหตุผลที่ปฏิเสธ (nullable · ไม่บังคับ)"
    }

    USER ||--o| BORROWER : "ISA"
    USER ||--o| STAFF : "ISA"
    ADMIN |o--o{ BORROWER : "blocks"
    ADMIN |o--o{ STAFF : "assigns"
    ITEM ||--o| MATERIAL : "ISA"
    ITEM ||--o| DURABLE_MATERIAL : "ISA"
    ITEM ||--o| EQUIPMENT : "ISA"
    BORROWER ||--o| CART : "owns"
    CART ||--o{ CART_ITEM : "contains"
    ITEM ||--o{ CART_ITEM : "added_to"
    BORROWER ||--o{ BORROW_REQUEST : "submits"
    STAFF |o--o{ BORROW_REQUEST : "decides"
    BORROW_REQUEST ||--|{ BORROW_ITEM : "contains"
    ITEM ||--o{ BORROW_ITEM : "borrowed_in"
    BORROW_REQUEST ||--o{ RETURN_REQUEST : "has_returns"
    STAFF |o--o{ RETURN_REQUEST : "inspects"
    RETURN_REQUEST ||--|{ RETURN_ITEM : "contains_return_items"
    BORROW_ITEM ||--o{ RETURN_ITEM : "returned_via"
    EQUIPMENT ||--o{ QUEUE : "queued_for"
    BORROWER ||--o{ QUEUE : "joins"
    BORROWER ||--o{ SUGGESTION : "proposes"
    BORROW_ITEM ||--o| REVIEW : "reviewed_in"
    BORROWER ||--o{ DAMAGE_REPORT : "reports"
    ITEM |o--o{ DAMAGE_REPORT : "damaged_item"
    BORROWER ||--o{ STAFF_REQUEST : "requests"
    ADMIN |o--o{ STAFF_REQUEST : "decides"
```

## การเชื่อมกับตาราง login ของ Django (`auth_user`)

Django ต้องมีตาราง login กลาง `auth_user` (มากับ Django, ไม่นับรวมใน 19 ตาราง) ไว้เก็บรหัสผ่านและ session · `USER` และ `ADMIN` จึงมี `auth_user_id` ชี้ไปที่ตารางนี้ (`ADMIN` เป็นตารางเดี่ยว ไม่ได้เป็น subtype ของ `USER`)

| คอลัมน์ใน ERD | เก็บจริงที่ | เหตุผล |
| :--- | :--- | :--- |
| `auth_user.username` (ใช้ในหน้า login แอดมิน) | `auth_user.username` | Django ใช้ username ตอนตรวจรหัสผ่าน ถ้าเก็บซ้ำสองที่ข้อมูลจะไม่ตรงกัน |
| `auth_user.password` (ใช้ในหน้า login แอดมิน) | `auth_user.password` | เก็บเป็น hash ที่ Django จัดการ ไม่สร้างคอลัมน์รหัสผ่านซ้ำในตารางของระบบ และไม่เก็บเป็นข้อความธรรมดา |
| `USER.last_login` | `auth_user.last_login` | Django อัปเดตให้อัตโนมัติทุกครั้งที่ login สำเร็จ (ใช้กับผู้ใช้ที่มีแถว `USER` · แอดมินดูได้จาก `ADMIN.auth_user_id` → `auth_user.last_login`) |

- บัญชี Django ของแอดมิน (`ADMIN.auth_user_id`) ต้องเป็น superuser เท่านั้น · สร้างแถว `ADMIN` อัตโนมัติเมื่อสั่ง `createsuperuser` (ไม่สร้างแถว `USER`)
- `USER.auth_user_id` เป็น `NULL` ได้ เมื่อแอดมินตั้ง Role Override ให้อีเมลที่ยังไม่เคย login (UC-33) แล้วผูกบัญชีเมื่อ login ครั้งแรก
- ผู้ใช้ที่เข้าด้วย Google ไม่มีรหัสผ่านใน `auth_user` (UC-15 กฎข้อ 1)

## ชนิดข้อมูลตัวเงิน

คอลัมน์ตัวเงินทั้งหมดใช้ `decimal(10,2)` (ไม่ใช้ `float` เพราะทศนิยมแบบ float ปัดเศษผิดเวลาคำนวณเงิน): `ITEM.purchase_price`, `DURABLE_MATERIAL.fine_rate_per_day`, `EQUIPMENT.fine_rate_per_day`, `RETURN_REQUEST.custom_fine`, `RETURN_ITEM.fine`, `RETURN_ITEM.lost_compensation`

## โครงสร้าง ISA ของผู้ใช้งาน (Generalization / Specialization)

Mermaid วาดสัญลักษณ์สามเหลี่ยม ISA ไม่ได้ จึงแทนด้วยเส้น `USER ||--o| <Subtype> : "ISA"` เมื่อวาดเป็นแผนภาพ Chen ในเล่มให้ใช้สัญลักษณ์ ISA ตามรายละเอียดด้านล่าง

```
              USER (supertype, บัญชีผู้ใช้ทุกประเภท)
                         │
                       [ o ]   ← Overlapping, Total (เส้นคู่)
             ┌───────────┼───────────┐
          BORROWER     STAFF

        BORROWER และ STAFF ซ้อนกันได้ · ADMIN ไม่อยู่ใน ISA นี้ (เป็นตารางเดี่ยว แยกจาก USER ทั้งหมด)
```

| หัวข้อ | รายละเอียด |
| :--- | :--- |
| **Supertype** | `USER` คือบัญชีผู้ใช้ทุกประเภทในระบบ (ผู้ยืมและเจ้าหน้าที่เข้าด้วยบัญชี Google · แอดมินไม่อยู่ในตารางนี้) เก็บ attribute ที่ใช้ร่วมกัน (name, email, first_login, last_login, created_at) |
| **Subtype** | `BORROWER` (สถานะระงับสิทธิ์การยืม · เบอร์โทรเก็บที่ `USER.phone` ใช้ร่วมกับเจ้าหน้าที่ ผู้ยืมบันทึกตอน onboarding UC-15 โดยไม่มีการเก็บรหัสนักศึกษา เพื่อรองรับผู้ยืมทุกกลุ่มทั้งนักศึกษา อาจารย์ และบุคลากร), `STAFF` (ที่มาของบทบาท: ระบบกำหนดโดยตรง หรือสิทธิ์ที่แอดมินให้ผ่าน Role Override/อนุมัติคำขอ — UC-33/UC-40) |
| **Overlapping (o)** | บัญชีเดียวเป็นได้ทั้ง `BORROWER` และ `STAFF` พร้อมกัน เพื่อรองรับสิทธิ์ที่แอดมินให้ (Role Override UC-33 หรืออนุมัติคำขอ UC-40) เช่น ผู้ใช้ที่ได้รับสิทธิ์เจ้าหน้าที่ ยังคงมีสิทธิ์ในฐานะผู้ยืมและประวัติยืมเดิม แต่มีแถวใน `STAFF` เพิ่ม (`is_override = true`) · ข้อยกเว้น: ผู้ที่ขอสิทธิ์ตอนกรอกข้อมูลครั้งแรก (`STAFF_REQUEST.at_signup = true`) เมื่ออนุมัติแล้วใช้บทบาทเจ้าหน้าที่อย่างเดียว (ระบบไม่นับโหมดผู้ยืมให้ แม้ยังมีแถว `BORROWER` ค้างอยู่) |
| **Total participation** | ทุกแถวใน `USER` ต้องมีแถวใน subtype อย่างน้อย 1 ตาราง |
| **Primary key ของ subtype** | `user_id` เป็นทั้ง PK และ FK อ้างถึง `USER.id` (shared primary key) |
| **บทบาทที่ใช้งานจริง** | มีแถวใน `STAFF` ที่ `revoked_at` เป็น `NULL` → staff (ถูกยกเลิกแล้วถือว่าไม่ใช่ staff) · มีแค่ `BORROWER` → borrower (ผู้ยืม) · มีทั้งสองแถว (ได้รับ Override) → ยืมได้และเป็นเจ้าหน้าที่ สลับโหมดได้ (ยกเว้นผู้ที่คำขอล่าสุดสถานะ `APPROVED` มี `at_signup = true` → เจ้าหน้าที่อย่างเดียว ยืมไม่ได้ ไม่มีปุ่มสลับ) · มีแต่ `STAFF` (เจ้าหน้าที่ที่ระบบกำหนดโดยตรง) → ยืมไม่ได้ · มีแถวใน `ADMIN` (ผ่านบัญชี Django superuser) → แอดมิน (ไม่มีแถว `USER`) |
| **ADMIN เป็นตารางเดี่ยว (ไม่อยู่ใน ISA)** | แอดมินเป็นบัญชีภายในที่ login ด้วย Django `username`/`password` ไม่ผ่าน Google จึงไม่ต้องมีอีเมล Google เบอร์โทร หรือ `first_login` ของ `USER` · `ADMIN` เก็บเฉพาะ `id`, `auth_user_id`, `name`, `email` (ไม่บังคับ), `created_at` · `username`/`password` (hash) เก็บจริงที่ `auth_user` |
| **การอ้างอิงจากตารางอื่น** | งานฝั่งผู้ยืม (`CART`, `BORROW_REQUEST.user_id`, `QUEUE`, `SUGGESTION`, `DAMAGE_REPORT`) อ้าง `BORROWER` · งานฝั่งเจ้าหน้าที่ (`approved_by`, `inspected_by`) อ้าง `STAFF` · งานฝั่งแอดมิน (`STAFF.assigned_by`, `BORROWER.blocked_by_admin`, `STAFF_REQUEST.decided_by`) อ้าง `ADMIN.id` · `STAFF_REQUEST.user_id` อ้าง `BORROWER` |

**กฎทางธุรกิจที่ต้องตรวจในระดับโปรแกรม:**
- กำหนด Role Override (UC-33) = สร้างแถว `STAFF` ที่ `is_override = true` · ยกเลิก Override = ใส่ `STAFF.revoked_at` **ไม่ลบแถว** (เพราะ `approved_by`, `inspected_by`,ยังอ้างถึงอยู่) แล้วกลับไปใช้บทบาทเดิมที่ระบบกำหนด · Override ใช้ได้ทางเดียวคือขึ้นเป็นเจ้าหน้าที่ (ไม่มี Override ลดเป็นผู้ยืม)
- ให้สิทธิ์ใหม่แก่ผู้ที่เคยถูกยกเลิก = อัปเดตแถวเดิม ล้าง `revoked_at` และเขียน `assigned_by` / `assigned_at` ใหม่ · `revoked_at` มีค่าได้เฉพาะเมื่อ `is_override = true` (CHECK constraint)
- **สิทธิ์ยืม:** ผู้ที่ได้รับ Override (`STAFF.is_override = true`) ต้องมีแถว `BORROWER` ด้วย (สร้างตอน login ครั้งแรก UC-15) จึงยืมได้และสลับโหมดได้ (ยกเว้นผู้ที่ขอตอนกรอกข้อมูลครั้งแรกและได้รับอนุมัติ ที่เป็นเจ้าหน้าที่อย่างเดียว) · เจ้าหน้าที่ที่ระบบกำหนดโดยตรง (`is_override = false`) มีแต่แถว `STAFF` ไม่มีแถว `BORROWER` จึงไม่มีสิทธิ์ยืม (ตะกร้า คำขอยืม คิว เสนอแนะ แจ้งชำรุด อ้าง `BORROWER` เท่านั้น)
- ยกเลิก Override ของอีเมลที่ตั้งล่วงหน้าและยังไม่เคย login (ยังไม่มีแถว `BORROWER`) ให้ลบแถว `USER` ที่สร้างไว้ล่วงหน้าด้วย เพื่อไม่ให้ผิด Total participation
- ตั้ง Role Override ล่วงหน้าให้อีเมลที่ยังไม่เคย login ได้ โดยสร้าง `USER` + `STAFF` ไว้ก่อน และสร้าง `BORROWER` ภายหลังเมื่อกรอกข้อมูลครั้งแรก (UC-15)
- `USER.phone` บังคับกรอกทั้งผู้ยืมและเจ้าหน้าที่ (UC-15, UC-13) · ผู้ยืมที่ยังไม่มีเบอร์ส่งคำขอยืมไม่ได้ (UC-06)
- **ระงับเฉพาะสิทธิ์การยืม:** ระงับและปลดสิทธิ์ได้เฉพาะแอดมิน (UC-27, UC-32) เจ้าหน้าที่ดูสถานะได้อย่างเดียว (UC-26) · ใช้กับผู้ที่มีแถว `BORROWER` เท่านั้น เจ้าหน้าที่ที่ระบบกำหนดโดยตรงและไม่มีแถว `BORROWER` จึงระงับไม่ได้ · ผู้ที่ถูกระงับยังเข้าสู่ระบบได้ (รวมถึงทำงานเจ้าหน้าที่ถ้าได้รับ Override) แต่ส่งคำขอยืมไม่ได้ (UC-06) · เมื่อ `blocked = true` ต้องมี `block_reason` และ `blocked_by_admin` · เมื่อ `blocked = false` ทั้งสองคอลัมน์ต้องเป็น `NULL` (CHECK constraint)
- **ห้ามลบผู้ใช้ (UC-32):** ระบบไม่มีการลบ `USER` / `BORROWER` / `STAFF` / `ADMIN` ผ่านหน้าจอ ใช้ระงับสิทธิ์การยืมแทน · FK ทุกตัวที่ชี้ไป `USER`, `BORROWER`, `STAFF`, `ADMIN` ตั้ง `ON DELETE PROTECT` เพื่อรักษาประวัติยืม ค่าปรับ ค่าชดใช้ รีวิว และคิว · ข้อยกเว้นเดียวคือระบบลบแถว `USER` + `STAFF` ที่สร้างล่วงหน้าเองเมื่อแอดมินยกเลิก Override ก่อนผู้ใช้ login ครั้งแรก (ตามกฎข้างต้น)
- **ADMIN (UC-15, UC-32):** แอดมินเป็นตารางเดี่ยว ไม่อยู่ใน ISA ของ `USER` (ไม่มีแถว `USER`/`BORROWER`/`STAFF`) · login ด้วย Django ไม่ผ่าน Google จึงไม่บังคับอีเมล และไม่มี `first_login` · `username` กับ `password` (hash) เก็บจริงที่ `auth_user` · `createsuperuser` สร้างแถว `ADMIN` ให้อัตโนมัติ
- **อีเมล:** ผู้ที่มีแถว `BORROWER` หรือ `STAFF` ต้องมีอีเมลจากบัญชี Google (ตรวจระดับโปรแกรม)
- **ขอสิทธิ์เจ้าหน้าที่ (UC-39, UC-40):** ขอได้ 2 ทาง แยกด้วย `STAFF_REQUEST.at_signup` · **(ก) ตอนกรอกข้อมูลครั้งแรก (`at_signup = true`)** ถือเป็นเจ้าหน้าที่ที่รอการยืนยัน ระหว่างรอเข้าได้เฉพาะหน้ารอยืนยันสิทธิ์ (มีปุ่มยกเลิกคำขอ) เมื่ออนุมัติเป็นเจ้าหน้าที่อย่างเดียว ไม่มีโหมดผู้ยืมและปุ่มสลับ · **(ข) ผู้ยืมที่ใช้งานอยู่ขอจากหน้าโปรไฟล์ (`at_signup = false`)** ระหว่างรอใช้งานเป็นผู้ยืมต่อได้ (มีแบนเนอร์รอพิจารณา ยกเลิกได้จากการ์ดในโปรไฟล์) เมื่ออนุมัติเป็นทั้งผู้ยืมและเจ้าหน้าที่ สลับโหมดได้ · มีคำขอ `PENDING` ได้ครั้งละ 1 ใบต่อผู้ใช้ (UNIQUE ตามเงื่อนไข `status = PENDING`) · ผู้ที่มีสิทธิ์เจ้าหน้าที่อยู่ (มีแถว `STAFF` ที่ `revoked_at` เป็น `NULL`) ขอไม่ได้ ผู้ที่ถูกยกเลิกสิทธิ์แล้วขอใหม่ได้ · `reason` ไม่บังคับกรอก · แอดมินอนุมัติ = สร้างแถว `STAFF` (`is_override = true`, `assigned_by` = แอดมินผู้อนุมัติ · เหตุผลที่ขอคงอยู่ใน `STAFF_REQUEST.reason`) · แอดมินปฏิเสธ = `status = REJECTED` (`reject_reason` ใส่หรือไม่ก็ได้) ผู้ขอกลับใช้งานเป็นผู้ยืมตามปกติและขอใหม่ได้ (สร้างแถวใหม่ ไม่แก้แถวเดิม) · ผู้ขอยกเลิกเองขณะรอ = `status = CANCELLED` (ไม่ต้องมี `decided_by`) ขอใหม่ได้ · `decided_by` และ `decided_at` ต้องมีค่าเมื่อ `status` เป็น `APPROVED` หรือ `REJECTED`
- เมื่อแอดมินยกเลิกสิทธิ์เจ้าหน้าที่ของผู้ที่ได้จากคำขอ (UC-33) ให้ใส่ `STAFF.revoked_at` และคำขอเดิมคงสถานะ `APPROVED` ไว้เป็นประวัติ · ถ้าอนุมัติคำขอของผู้ที่เคยถูกยกเลิก ให้เปิดสิทธิ์ในแถวเดิม ไม่สร้างแถวใหม่
- `STAFF.assigned_by`, `STAFF.assigned_at` มีค่าได้เฉพาะเมื่อ `is_override = true` · เมื่อเป็น `false` ต้องเป็น `NULL` ทั้งสองคอลัมน์ (CHECK constraint) เลือกเก็บในตาราง `STAFF` เดียวแทนการแยกตารางย่อย

## โครงสร้าง ISA ของสิ่งของ (Generalization / Specialization)

Mermaid วาดสัญลักษณ์สามเหลี่ยม ISA ไม่ได้ จึงแทนด้วยเส้น `ITEM ||--o| <Subtype> : "ISA"` (1 แถวใน `ITEM` มีแถวใน subtype ได้ไม่เกิน 1 แถว) เมื่อวาดเป็นแผนภาพ Chen ในเล่มให้ใช้สัญลักษณ์ ISA ตามรายละเอียดด้านล่าง

```
                    ITEM (supertype)
                         │
                       [ d ]   ← Disjoint, Total (เส้นคู่), ตัวแยกประเภท = item_type
          ┌──────────────┼──────────────┐
      MATERIAL    DURABLE_MATERIAL    EQUIPMENT (1 แถว = ครุภัณฑ์ 1 ชิ้นตาม asset_tag)
```

| หัวข้อ | รายละเอียด |
| :--- | :--- |
| **Supertype** | `ITEM` เก็บ attribute ที่ทั้ง 3 ประเภทใช้ร่วมกัน (name, location, unit, purchase_price, base_status, description, image) |
| **Subtype** | `MATERIAL` (นับจำนวน, ไม่ต้องคืน), `DURABLE_MATERIAL` (นับจำนวน, ต้องคืน, มีค่าปรับ), `EQUIPMENT` (ครุภัณฑ์รายชิ้นตาม `asset_tag`, ต้องคืน, มีค่าปรับ, มีสถานะของตัวเอง, มีผู้รับผิดชอบ `custodian`) |
| **Disjoint (d)** | สิ่งของ 1 รายการเป็นได้เพียง 1 ประเภทเท่านั้น |
| **Total participation** | ทุกแถวใน `ITEM` ต้องมีแถวคู่ใน subtype ที่ตรงกับ `item_type` เสมอ |
| **Primary key ของ subtype** | `item_id` เป็นทั้ง PK และ FK อ้างถึง `ITEM.id` (shared primary key) |
| **ครุภัณฑ์รายชิ้น** | `ITEM` + `EQUIPMENT` 1 แถว = ครุภัณฑ์ 1 ชิ้น เช่น โปรเจกเตอร์ 3 เครื่องคือ 3 แถว (`UBU-EQ-001-01`, `-02`, `-03`) แต่ละชิ้นมีสถานะของตัวเอง (`EQUIPMENT.status`) |
| **การอ้างอิงจากตารางอื่น** | `CART_ITEM`, `BORROW_ITEM`, `DAMAGE_REPORT` อ้าง `ITEM.id` ผ่าน `item_id` คอลัมน์เดียว (กรณีครุภัณฑ์ `item_id` ชี้ไปที่ชิ้นนั้นโดยตรง) · `QUEUE.item_id` อ้าง `EQUIPMENT.item_id` เพราะจองคิวได้เฉพาะครุภัณฑ์ · `REVIEW` อ้างแค่ `borrow_item_id` แล้วหาผู้รีวิว/สิ่งของผ่าน `BORROW_ITEM` (ดูหัวข้อ REVIEW ด้านล่าง) |

**กฎทางธุรกิจที่ต้องตรวจในระดับโปรแกรม (เพราะ FK ชี้ไปที่ supertype):**
- `CART_ITEM` และ `BORROW_ITEM` ของ `EQUIPMENT` ต้องมี `qty = 1` เสมอ (UC-03, UC-05)
- `BORROW_ITEM.current_location` / `moved_at` ใช้เฉพาะครุภัณฑ์และวัสดุคงทนที่ยังไม่คืน (วัสดุคงทนเก็บ 1 ที่ตั้งต่อรายการยืม) ผู้ยืมแจ้งย้ายที่ตั้งได้ (UC-09) เจ้าหน้าที่ดูได้ใน UC-19 · ผู้ยืมทั่วไปไม่เห็นที่ตั้งปัจจุบันของผู้อื่น
- `RETURN_ITEM` ใช้ได้เฉพาะ `item_type` = `DURABLE_MATERIAL` หรือ `EQUIPMENT` (วัสดุสิ้นเปลืองไม่ต้องคืน)
- `RETURN_ITEM.declared_condition` เก็บสภาพที่ผู้ยืมแจ้ง ไม่ถูกเขียนทับ · `condition_status` เป็นผลตรวจสุดท้ายของเจ้าหน้าที่ (ใช้ตัดสินสต็อก สถานะครุภัณฑ์ และค่าชดใช้) · ตอนผู้ยืมแจ้งคืนยังเป็น `NULL` จนกว่าเจ้าหน้าที่จะตรวจรับ และ `condition_status` กับ `fine` ต้องมีค่าเมื่อใบแจ้งคืนเป็น `RETURNED` (ตรวจในระดับโปรแกรมตอนเจ้าหน้าที่ยืนยันรับคืน เพราะต้องดูข้ามตาราง) · หน้ารับคืนแสดงเทียบ "ผู้ยืมแจ้ง → ตรวจจริง" (UC-18) · หมายเหตุอาการชำรุดของครุภัณฑ์ในแท็บ "ครุภัณฑ์เสียหายในคลัง" (UC-35) ดึงจาก `inspect_note` ล่าสุดของชิ้นนั้น
- `RETURN_ITEM.lost_compensation` มีค่าได้เฉพาะเมื่อ `condition_status = LOST` (CHECK constraint) · ค่าเริ่มต้นของ `lost_compensation` = ราคาจัดซื้อ × จำนวน เจ้าหน้าที่ปรับแก้ได้ (UC-18)
- `RETURN_REQUEST.status`: ผู้ยืมยกเลิกการแจ้งคืนได้ขณะ `RETURN_PENDING` → `CANCELLED` และใบยืมกลับเป็น `BORROWING` (UC-08) · ไม่มีการปฏิเสธใบแจ้งคืน (เจ้าหน้าที่รับคืนเฉพาะชิ้นที่นำมาจริง ชิ้นที่ขาดคงเป็น `BORROWING` ตาม UC-18)
- `QUEUE` จองได้เฉพาะครุภัณฑ์ เป็นคิวรายชิ้น (`item_id` ของชิ้นที่ถูกยืมอยู่) วัสดุคงทนและวัสดุสิ้นเปลืองจองคิวไม่ได้ (UC-10)
- **กันของให้ผู้ถึงคิว:** ครุภัณฑ์ชิ้นที่มีแถวคิว `NOTIFIED` หรือ `CLAIMED` ที่ยังไม่ได้ส่งคำขอยืม ยืมได้เฉพาะเจ้าของคิวนั้น ผู้ยืมคนอื่นจองคิวต่อได้ · เมื่อคิวเป็น `EXPIRED` หรือ `CANCELLED` จึงส่งต่อคนถัดไป หรือเปิดให้ยืมทั่วไปถ้าไม่มีคิวเหลือ · "ส่งคำขอแล้ว" ตรวจจาก `BORROW_REQUEST` ของผู้ยืมที่มี `BORROW_ITEM` เป็นครุภัณฑ์ชิ้นนั้นและ `created_at` หลัง `QUEUE.notified_at` (ไม่ต้องเก็บคอลัมน์เพิ่ม) · ไม่แจ้งคิวถัดไประหว่างที่มีคำขอของชิ้นนั้นรอตรวจ (`PENDING`)
- `QUEUE.status = NOTIFIED` เมื่อถึงคิวและระบบแจ้งเตือนแล้ว ผู้ยืมมีเวลา 1 วันหลัง `notified_at` ในการกด "ยืนยันยืมของชิ้นนี้" หากไม่กดยืนยัน หรือกดแล้วแต่ไม่ส่งคำขอยืม ภายใน 1 วันหลัง `notified_at` เปลี่ยนเป็น `EXPIRED` และเลื่อนคิวถัดไป · เมื่อผู้ยืมกด "ยืนยันยืมของชิ้นนี้" ภายใน 1 วัน เปลี่ยนเป็น `CLAIMED` (ใช้สิทธิ์แล้ว) และระบบพาไปหน้าส่งคำขอยืมทันที ตัวตั้งเวลาข้ามแถว `CLAIMED` ที่ส่งคำขอแล้ว · ลำดับคิวนับเฉพาะ `WAITING` และ `NOTIFIED` · หลังเป็น `CLAIMED` แล้ว หากคำขอยืมถูกยกเลิกหรือปฏิเสธ ไม่คืนสิทธิ์ในคิว ผู้ยืมต้องเข้าคิวใหม่ (UC-10)
- `EQUIPMENT.status = LOST` ใช้เมื่อตรวจรับคืนแล้วพบว่าครุภัณฑ์สูญหาย (UC-18) แยกจาก `RETIRED` ที่ใช้กับการปลดระวางตามปกติ (UC-23)
- `ITEM.base_status` ใช้เฉพาะวัสดุคงทน (`AVAILABLE` / `DAMAGED` / `MAINTENANCE` ตาม UC-23) · ครุภัณฑ์ใช้ `EQUIPMENT.status` และวัสดุสิ้นเปลืองไม่มีสถานะนี้ จึงเป็น `NULL` (ตรวจในระดับโปรแกรม · ระบบเก็บสถานะพื้นฐานของสิ่งของทุกชนิดไว้ที่ `base_status` เพื่อใช้ซ่อนสิ่งของที่ปิดการใช้งาน จึงยังไม่ตั้ง CHECK ที่ฐานข้อมูล) · ปลดระวาง (`RETIRED`) ทำได้เฉพาะครุภัณฑ์ · ความพร้อมยืมดูจาก `qty_available` (วัสดุ) หรือ `EQUIPMENT.status` (ครุภัณฑ์)
- **การ denormalize ครุภัณฑ์ (ตั้งใจ):** ครุภัณฑ์รุ่นเดียวกันหลายชิ้นเก็บเป็นคนละแถว ข้อมูลรุ่น (name, purchase_price, image, max_borrow_days, fine_rate_per_day) จึงซ้ำกันในแต่ละชิ้น ไม่แยกตารางรุ่น เพื่อให้ 1 แถว = 1 ชิ้นที่มีสถานะ ผู้รับผิดชอบ และประวัติยืมของตัวเอง ยอมรับข้อมูลซ้ำแลกกับความเรียบง่าย · เมื่อแก้ข้อมูลรุ่นต้องแก้ทุกชิ้นให้ตรงกัน (หน้าจอแก้ไขควรมีปุ่ม "แก้ทั้งรุ่น" ที่อัปเดตทุกชิ้นพร้อมกัน)
- **เป็นไปตาม UC (ตั้งใจ):** คิวเป็นรายชิ้น ผู้เข้าคิวชิ้นหนึ่งไม่ได้รับแจ้งเมื่อชิ้นอื่นรุ่นเดียวกันว่าง (UC-10) และรีวิวแยกตามชิ้น ไม่รวมเป็นคะแนนต่อรุ่น (UC-14, UC-37)
- `DAMAGE_REPORT.item_name` กรอกเฉพาะเมื่อ `item_id` เป็น `NULL` (สิ่งของที่ไม่มีในระบบ) ถ้ามี `item_id` ให้ดึงชื่อจาก `ITEM.name` · ที่ตั้งเดิมในคลังไม่เก็บในใบแจ้งชำรุด ดึงจาก `ITEM.location` ผ่าน `item_id` ตอนแสดงผล (`DAMAGE_REPORT.location` คือสถานที่ที่พบความชำรุด)
- `SUGGESTION` ไม่มีสถานะ: เจ้าหน้าที่ดูข้อเสนอแนะได้อย่างเดียว ไม่มีการรับทราบหรือปฏิเสธ (UC-28)
- **ค่าที่ห้ามซ้ำ (UNIQUE constraint):** `CART_ITEM (cart_id, item_id)` · `RETURN_ITEM (return_request_id, borrow_item_id)` · `QUEUE (item_id, user_id)` เฉพาะแถวที่สถานะ `WAITING` หรือ `NOTIFIED` (คิวเก่าที่จบแล้วไม่กันการจองใหม่ · ตรวจในระดับโปรแกรมตอนจองคิว จะตั้งเป็น UNIQUE ที่ฐานข้อมูลเมื่อเปิดฟังก์ชันคิวกลับมา)

## REVIEW แบบ 3NF

`REVIEW` เก็บเฉพาะ `borrow_item_id` (UK) เพราะผู้รีวิวและสิ่งของ หาได้จาก `BORROW_ITEM` อยู่แล้ว การเก็บซ้ำจะเป็น transitive dependency (`REVIEW.id → borrow_item_id → item_id`) ซึ่งขัดกับ 3NF

| ต้องการข้อมูล | หาจาก |
| :--- | :--- |
| ผู้รีวิว | `REVIEW → BORROW_ITEM → BORROW_REQUEST.user_id` |
| สิ่งของ / ครุภัณฑ์รายชิ้นที่รีวิว (UC-37) | `REVIEW → BORROW_ITEM.item_id` |

**สิทธิ์รีวิว (UC-14):** รีวิวได้เฉพาะครุภัณฑ์ ครั้งเดียวต่อ `BORROW_ITEM`

| ชนิด | รีวิวได้เมื่อ |
| :--- | :--- |
| ครุภัณฑ์ | `BORROW_ITEM` นั้นมี `RETURN_ITEM` ที่อยู่ในใบแจ้งคืนสถานะ `RETURNED` แล้ว |
| วัสดุคงทน / วัสดุสิ้นเปลือง | รีวิวไม่ได้ |

## กำหนดคืนและค่าปรับรายชิ้น

ของแต่ละชิ้นในใบยืมเดียวกันมีกำหนดคืนต่างกันได้ เพราะ `max_borrow_days` ต่างกัน จึงเก็บ `due_date` ไว้ที่ `BORROW_ITEM` แทน `BORROW_REQUEST`

| ขั้นตอน | การคำนวณ |
| :--- | :--- |
| **ปล่อยของ (UC-17)** | `BORROW_ITEM.due_date` = วันที่ปล่อยของ + `max_borrow_days` ของสิ่งของชิ้นนั้น · ถ้า `is_special` ให้ใช้วันที่คืนที่เจ้าหน้าที่อนุมัติกับทุกรายการในใบ · วัสดุสิ้นเปลืองเป็น `NULL` |
| **ตรวจรับคืน (UC-18)** | `RETURN_ITEM.fine` = max(0, วันที่แจ้งคืน − `BORROW_ITEM.due_date`) × `fine_rate_per_day` × `qty_returned` · **วันที่แจ้งคืน = วันที่ของ `RETURN_REQUEST.created_at`** ไม่ใช่วันที่เจ้าหน้าที่ตรวจรับ (ถ้าเจ้าหน้าที่ตรวจช้า ผู้ยืมไม่ถูกปรับเพิ่ม) · ชิ้นที่ `condition_status = LOST` ไม่คิดค่าปรับเกินกำหนด (`fine = 0.00`) คิดเฉพาะ `lost_compensation` |
| **ยอดเรียกเก็บของรอบคืน (UC-36)** | ถ้า `RETURN_REQUEST.custom_fine` เป็น `NULL` ใช้ SUM(`RETURN_ITEM.fine`) ของรอบนั้น · เจ้าหน้าที่แก้เป็นยอดอื่นหรือ 0 ได้ |
| **ยอดค่าปรับรวมของใบยืม** | SUM ยอดเรียกเก็บของทุก `RETURN_REQUEST` ในใบยืมนั้น |
| **กำหนดคืนที่แสดงบนการ์ดคำขอ (UC-09)** | MIN(`due_date`) ของรายการที่ยังคืนไม่ครบ |
