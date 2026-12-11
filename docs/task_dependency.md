# ลำดับพึ่งพาของฟังก์ชัน YuemDee

อ่านลูกศร `A --> B` ว่า **ต้องมี A ก่อนจึงทำ B ได้** · งานรายข้ออยู่ที่ [sprint_plan.md](sprint_plan.md)

## ฟังก์ชันของระบบ (34 Use Case)

สีเขียว = ทำแล้ว · สีส้ม = ต้องแก้หรือเพิ่ม · สีแดง = ยังไม่เริ่ม

```mermaid
flowchart LR
    subgraph R1["ครั้งที่ 1 · บัญชีผู้ใช้"]
        UC15["UC-15 เข้าสู่ระบบ"]
        UC42["UC-42 ออกจากระบบ"]
        UC13["UC-13 โปรไฟล์"]
        UC39["UC-39 ขอสิทธิ์เจ้าหน้าที่"]
        UC40["UC-40 พิจารณาคำขอสิทธิ์"]
        UC43["UC-43 สลับโหมด"]
        UC32["UC-32 จัดการผู้ใช้"]
        UC33["UC-33 กำหนดบทบาท"]
        UC27["UC-27 ระงับสิทธิ์การยืม"]
        UC26["UC-26 รายชื่อผู้ยืม"]
    end
    subgraph R21["ครั้งที่ 2.1 · จัดการคลัง"]
        UC20["UC-20 เพิ่ม/แก้ไขสิ่งของ"]
        UC22["UC-22 ลบวัสดุ"]
        UC23["UC-23 เปลี่ยนสถานะ"]
        UC01["UC-01 ดูรายการ"]
        UC02["UC-02 ค้นหาและกรอง"]
        UC03["UC-03 รายละเอียดสิ่งของ"]
    end
    subgraph R22["ครั้งที่ 2.2 · CSV"]
        UC24["UC-24 นำเข้า CSV"]
        UC21["UC-21 ภาพรวมคลังและส่งออก CSV"]
    end
    subgraph R3["ครั้งที่ 3 · ยืม-คืน"]
        UC05["UC-05 ตะกร้า"]
        UC06["UC-06 ส่งคำขอยืม"]
        UC07["UC-07 ยกเลิกคำขอ"]
        UC17["UC-17 ตรวจและปล่อยของ"]
        UC10["UC-10 จองคิว"]
        UC08["UC-08 แจ้งคืน"]
        UC18["UC-18 ตรวจรับคืน"]
        UC09["UC-09 สถานะการยืม"]
        UC11["UC-11 ประวัติของตนเอง"]
        UC16["UC-16 แดชบอร์ด"]
        UC19["UC-19 ประวัติทั้งระบบ"]
        UC41["UC-41 ของที่กำลังยืม"]
    end
    subgraph R4["ครั้งที่ 4 · งานเสริม"]
        UC38["UC-38 แจ้งชำรุด"]
        UC35["UC-35 ของเสียหายและงานซ่อม"]
        UC12["UC-12 เสนอแนะสิ่งของ"]
        UC28["UC-28 ดูข้อเสนอแนะ"]
    end

    UC15 --> UC42 & UC13 & UC39 & UC32 & UC26 & UC20 & UC38 & UC12
    UC39 --> UC40 --> UC43
    UC32 --> UC33 & UC27
    UC33 --> UC43

    UC20 --> UC24 & UC21 & UC22 & UC23 & UC01
    UC01 --> UC02 & UC03 & UC05

    UC13 --> UC06
    UC05 --> UC06 --> UC07 & UC17 & UC09 & UC11 & UC16 & UC19
    UC17 --> UC08 & UC10 & UC41
    UC08 --> UC18

    UC18 & UC38 --> UC35
    UC12 --> UC28

    classDef done fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef fix fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef todo fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class UC42,UC13,UC39,UC40,UC43,UC01,UC02,UC03,UC05,UC06,UC07,UC17,UC09,UC11,UC16,UC41,UC35,UC12,UC28,UC18 done
    class UC15,UC20,UC21,UC22,UC23,UC10,UC08,UC19,UC38 fix
    class UC32,UC33,UC27,UC26,UC24 todo
```
