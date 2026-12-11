/* ============================================================================
 * YuemDee · shared.js
 * Mock data + localStorage helpers + session/role helpers ใช้ร่วมกันทุกหน้า
 * ระบบจริง: Django ORM + session (เข้าสู่ระบบด้วย Google)
 *
 * ใช้ร่วมกันโดย: index.html (shell) และทุกไฟล์ใน pages/*.html
 * โหลดผ่าน: <script src="shared.js"></script> (จาก index.html) หรือ
 *          <script src="../shared.js"></script> (จากภายใน pages/)
 * ==========================================================================*/

const LS_PREFIX = "yuemdee_";

/* ---------------------------- Seed Mock Data ---------------------------- */

const SEED_ROOMS = [
  {
    id: 1,
    code: "EN6-101",
    name: "ห้องคลังพัสดุกลาง (Central Storage & Counter)",
    building: "อาคารวิศวกรรมศาสตร์ 6 (EN6)",
    floor: "ชั้น 1",
    location_detail: "ทางเข้าทิศเหนือ ติดโถงลิฟต์กลาง ตรงข้ามห้องธุรการ",
    type: "storage",
    image: "🏢",
    counter_name: "เคาน์เตอร์เจ้าหน้าที่ตรวจรับของ",
    door_name: "ประตูทางเข้าหลัก (ทิศเหนือ)",
    cabinets: ["ตู้ A1", "ตู้ A2", "ตู้ B1"]
  },
  {
    id: 2,
    code: "EN6-205",
    name: "ห้องปฏิบัติการระบบไฟฟ้าและอิเล็กทรอนิกส์ (EE Lab)",
    building: "อาคารวิศวกรรมศาสตร์ 6 (EN6)",
    floor: "ชั้น 2",
    location_detail: "ปีกตะวันออก ติดบันไดหนีไฟ ตรงข้ามห้องพักอาจารย์",
    type: "lab",
    image: "🔬",
    counter_name: "โต๊ะผู้ดูแลห้องปฏิบัติการ",
    door_name: "ประตูทางเข้าห้องแล็บ",
    cabinets: ["ตู้ E1", "ตู้ E2"]
  },
  {
    id: 3,
    code: "EN6-302",
    name: "ห้องสตูดิโอและโสตทัศนูปกรณ์ (Media Studio)",
    building: "อาคารวิศวกรรมศาสตร์ 6 (EN6)",
    floor: "ชั้น 3",
    location_detail: "ปีกตะวันตก โซนห้องเก็บเสียง",
    type: "studio",
    image: "🎥",
    counter_name: "โต๊ะควบคุมมิกเซอร์และระบบเสียง",
    door_name: "ประตูกันเสียงห้องสตู",
    cabinets: ["ตู้ M1", "ตู้ M2"]
  }
];

const SEED_POSITIONS = [
  // ห้อง EN6-101: คลังกลาง
  { id: 1, room_id: 1, cabinet: "ตู้ A1", shelf: 2, shelf_name: "ชั้นที่ 2 (ชั้นกลาง)", name: "ห้อง EN6-101 · ตู้ A1 ชั้น 2" },
  { id: 2, room_id: 1, cabinet: "ตู้ A2", shelf: 2, shelf_name: "ชั้นที่ 2 (ชั้นกลาง)", name: "ห้อง EN6-101 · ตู้ A2 ชั้น 2" },
  { id: 3, room_id: 1, cabinet: "ตู้ A1", shelf: 1, shelf_name: "ชั้นที่ 1 (ล่างสุด)", name: "ห้อง EN6-101 · ตู้ A1 ชั้น 1" },
  { id: 4, room_id: 1, cabinet: "ตู้ B1", shelf: 2, shelf_name: "ชั้นที่ 2 (ชั้นกลาง)", name: "ห้อง EN6-101 · ตู้ B1 ชั้น 2" },
  { id: 8, room_id: 1, cabinet: "ตู้ B1", shelf: 1, shelf_name: "ชั้นที่ 1 (ล่างสุด)", name: "ห้อง EN6-101 · ตู้ B1 ชั้น 1" },
  { id: 9, room_id: 1, cabinet: "ตู้ A2", shelf: 1, shelf_name: "ชั้นที่ 1 (ล่างสุด)", name: "ห้อง EN6-101 · ตู้ A2 ชั้น 1" },

  // ห้อง EN6-205: แล็บไฟฟ้า
  { id: 5, room_id: 2, cabinet: "ตู้ E1", shelf: 2, shelf_name: "ชั้นที่ 2 (ชั้นกลาง)", name: "ห้อง EN6-205 · ตู้ E1 ชั้น 2" },
  { id: 10, room_id: 2, cabinet: "ตู้ E1", shelf: 1, shelf_name: "ชั้นที่ 1 (ล่างสุด)", name: "ห้อง EN6-205 · ตู้ E1 ชั้น 1" },
  { id: 11, room_id: 2, cabinet: "ตู้ E2", shelf: 2, shelf_name: "ชั้นที่ 2 (ชั้นกลาง)", name: "ห้อง EN6-205 · ตู้ E2 ชั้น 2" },

  // ห้อง EN6-302: สตูดิโอมีเดีย
  { id: 6, room_id: 3, cabinet: "ตู้ M1", shelf: 3, shelf_name: "ชั้นที่ 3 (บนสุด)", name: "ห้อง EN6-302 · ตู้ M1 ชั้น 3" },
  { id: 7, room_id: 3, cabinet: "ตู้ M1", shelf: 2, shelf_name: "ชั้นที่ 2 (ชั้นกลาง)", name: "ห้อง EN6-302 · ตู้ M1 ชั้น 2" },
  { id: 12, room_id: 3, cabinet: "ตู้ M2", shelf: 1, shelf_name: "ชั้นที่ 1 (ล่างสุด)", name: "ห้อง EN6-302 · ตู้ M2 ชั้น 1" },
];

const SEED_ITEM_STATUSES = ["พร้อมให้ยืม", "ชำรุด", "เลิกใช้งาน", "ปลดระวาง"]; // สถานะพื้นฐานของสิ่งของ (ตั้งค่าได้ที่ WarehouseSettings)

// type: "material" (วัสดุสิ้นเปลือง เบิกใช้แล้วหมดไป ไม่ต้องคืน) | "durable_material" (วัสดุคงทน ยืม-คืน นับจำนวนรวม) | "equipment" (ครุภัณฑ์ ยืม-คืน มีรหัสประจำชิ้น)
const SEED_ITEMS = [
  { id: 1, name: "โปรเจกเตอร์ Epson EB-X400", type: "equipment", position_id: 1, location: "ห้อง EN6-101 · ตู้ A1 ชั้น 2", custodian: "นายสมศักดิ์ รักงาน (เจ้าหน้าที่พัสดุ)", qty_total: 2, qty_available: 1, max_borrow_days: 7, fine_rate_per_day: 20, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1535016120720-40c646be5580?w=400", price: 18500, unit: "เครื่อง" },
  { id: 2, name: "กล้อง DSLR Canon EOS 200D", type: "equipment", position_id: 6, location: "ห้อง EN6-302 · ตู้ M1 ชั้น 3", custodian: "อ.สมหญิง ดูแลดี (อาจารย์ประจำสาขา)", qty_total: 2, qty_available: 1, max_borrow_days: 5, fine_rate_per_day: 20, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=400", price: 23900, unit: "เครื่อง" },
  { id: 3, name: "ขาตั้งกล้อง Tripod", type: "equipment", position_id: 2, location: "ห้อง EN6-101 · ตู้ A2 ชั้น 2", custodian: "นายสมศักดิ์ รักงาน (เจ้าหน้าที่พัสดุ)", qty_total: 2, qty_available: 1, max_borrow_days: 5, fine_rate_per_day: 20, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1584714268709-c3dd9c92b378?w=400", price: 2500, unit: "ตัว" },
  { id: 4, name: "สาย HDMI 5 เมตร", type: "durable_material", position_id: 3, location: "ห้อง EN6-101 · ตู้ A1 ชั้น 1", custodian: "นายสมศักดิ์ รักงาน (เจ้าหน้าที่พัสดุ)", qty_total: 10, qty_available: 6, max_borrow_days: 7, fine_rate_per_day: 10, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=400", price: 350, unit: "เส้น" },
  { id: 5, name: "มัลติมิเตอร์ดิจิทัล", type: "equipment", position_id: 5, location: "ห้อง EN6-205 · ตู้ E1 ชั้น 2", custodian: "นายวิชาญ ช่างทอง (เจ้าหน้าที่ห้องแล็บ)", qty_total: 2, qty_available: 1, max_borrow_days: 3, fine_rate_per_day: 20, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=400", price: 1200, unit: "เครื่อง" },
  { id: 7, name: "กระดาษ A4 80 แกรม", type: "material", position_id: 4, location: "ห้อง EN6-101 · ตู้ B1 ชั้น 2", custodian: "นางสาวพัชรี พัสดุ (เจ้าหน้าที่คลัง)", qty_total: 50, qty_available: 35, max_borrow_days: null, fine_rate_per_day: null, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1586075010923-2dd4570fb338?w=400", price: 135, unit: "รีม" },
  { id: 10, name: "ลำโพงพกพา Bluetooth", type: "equipment", position_id: 7, location: "ห้อง EN6-302 · ตู้ M1 ชั้น 2", custodian: "อ.สมหญิง ดูแลดี (อาจารย์ประจำสาขา)", qty_total: 2, qty_available: 1, max_borrow_days: 5, fine_rate_per_day: 20, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1545454675-3531b543be5d?w=400", price: 3200, unit: "ตัว" },
  { id: 16, name: "จอคอมพิวเตอร์ Dell 24 นิ้ว (Full HD)", type: "equipment", position_id: 1, location: "ห้อง EN6-101 · ตู้ A1 ชั้น 2", custodian: "นายสมศักดิ์ รักงาน (เจ้าหน้าที่พัสดุ)", qty_total: 2, qty_available: 1, max_borrow_days: 14, fine_rate_per_day: 20, base_status: "พร้อมให้ยืม", image: "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=400", price: 6900, unit: "เครื่อง" },
];

const SEED_STUDENTS = [
  { id: "S001", name: "สมชาย ใจดี", email: "s001@example.com", phone: "0812345678", first_login: "2026-06-01 09:12", last_login: "2026-07-22 14:03", blocked: false, block_reason: "" },
  { id: "S002", name: "สมหญิง มีดี", email: "s002@example.com", phone: "0898765432", first_login: "2026-06-03 10:00", last_login: "2026-07-20 08:40", blocked: true, block_reason: "ค้างคืนครุภัณฑ์เกินกำหนดหลายครั้ง" },
  { id: "S003", name: "วิชัย ตั้งใจ", email: "s003@example.com", phone: "0823456789", first_login: "2026-07-01 11:20", last_login: "2026-07-21 16:10", blocked: false, block_reason: "", staff_requested: true, staff_reason: "ผู้ช่วยดูแลห้องปฏิบัติการคอมพิวเตอร์ ตึก EN6", staff_request_status: "PENDING", staff_requested_at: "2026-07-21 16:20" },
];

const SEED_STAFFS = [
  { id: "T001", name: "อ.สมหญิง ดูแลดี", email: "staff1@example.com", phone: "0891112222" },
  { id: "T002", name: "สมชาย ใจดี", email: "s001@example.com", phone: "0812345678" },
];

const SEED_ADMINS = [
  { id: "A001", name: "ผู้ดูแลระบบ (Django Superuser)", username: "admin", email: "admin@localhost" },
];

const SEED_WHITELIST_STUDENT = ["s001@example.com", "s002@example.com", "s003@example.com"];
const SEED_WHITELIST_STAFF = ["staff1@example.com"];


const SEED_ROLE_OVERRIDES = [
  { email: "s004@example.com", role: "staff", active: true },
];

// สถานะคำขอ: PENDING (รอตรวจของหน้าเคาน์เตอร์), BORROWING (กำลังยืม), RETURN_PENDING (รอเจ้าหน้าที่ตรวจรับคืน), REJECTED,
// RETURNED (คืนสำเร็จ), ISSUED, CANCELLED
const SEED_REQUESTS = [
  {
    id: 105,
    student_id: "S001",
    items: [
      { item_id: 16, qty: 1, asset_tag: "UBU-EQ-016-01", due_date: "2026-08-05", current_location: "ตึก EN6 ชั้น 2 ห้องพักสาขา EN6-204 (โต๊ะโครงงาน 1)", moved_at: "2026-07-22 10:15" },
      { item_id: 4, qty: 2, due_date: "2026-07-29", current_location: "ตึก EN6 ชั้น 2 ห้องพักสาขา EN6-204", moved_at: "2026-07-22 10:15" }
    ],
    status: "BORROWING",
    created_at: "2026-07-22 09:00",
    approved_by: "T001", approved_at: "2026-07-22 09:30",
    due_date: "2026-08-05",
    reject_reason: ""
  },
  // ตัวอย่างที่ 1: คำขอแจ้งคืนปกติตามกำหนดเวลา (ทั้งครุภัณฑ์และวัสดุคงทน)
  {
    id: 106,
    student_id: "S003",
    items: [
      {
        item_id: 3,
        qty: 1,
        asset_tag: "UBU-EQ-003-04",
        due_date: "2026-07-25",
        initial_photo: "https://images.unsplash.com/photo-1584714268709-c3dd9c92b378?w=400",
        current_location: "ห้องสตูดิโอ EN6-302",
        moved_at: "2026-07-20 13:00",
        returned: false,
        pending_return: true,
        pending_condition: "normal",
        pending_qty: 1,
        pending_photo: "https://images.unsplash.com/photo-1584714268709-c3dd9c92b378?w=500"
      },
      {
        item_id: 4,
        qty: 2,
        due_date: "2026-07-27",
        current_location: "ห้องสตูดิโอ EN6-302",
        moved_at: "2026-07-20 13:00",
        returned: false,
        pending_return: true,
        pending_condition: "normal",
        pending_qty: 2,
        pending_photo: "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=500"
      }
    ],
    status: "RETURN_PENDING",
    created_at: "2026-07-20 09:00",
    approved_by: "T001", approved_at: "2026-07-20 09:20",
    updated_at: "2026-07-23 10:15",
    due_date: "2026-07-25",
    reject_reason: ""
  },
  // ตัวอย่างที่ 2: คำขอแจ้งคืนที่เกินกำหนดคืน (Overdue 3 วัน) + เคยคืนบางส่วนแล้ว (1/3 ชิ้น) + มีแจ้งสภาพชำรุด
  {
    id: 104,
    student_id: "S001",
    items: [
      {
        item_id: 5,
        qty: 1,
        asset_tag: "UBU-EQ-005-01",
        due_date: "2026-07-20",
        initial_photo: "https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=300",
        current_location: "ตึก EN6 ชั้น 2 ห้องพักสาขา EN6-204",
        moved_at: "2026-07-16 09:30",
        returned: false,
        pending_return: true,
        pending_condition: "normal",
        pending_qty: 1,
        pending_photo: "https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=500"
      },
      {
        item_id: 4,
        qty: 1,
        due_date: "2026-07-19",
        initial_photo: "https://images.unsplash.com/photo-1558494949-ef010cbdcc31?w=300",
        current_location: "ตึก EN6 ชั้น 2 ห้องพักสาขา EN6-204",
        moved_at: "2026-07-16 09:30",
        returned: true,
        qty_returned: 1,
        returned_qty: 1,
        returned_at: "2026-07-19 14:00"
      },
      {
        item_id: 10,
        qty: 1,
        asset_tag: "UBU-EQ-010-01",
        due_date: "2026-07-21",
        initial_photo: "https://images.unsplash.com/photo-1545454675-3531b543be5d?w=300",
        current_location: "หอพักสุขใจ ซ.2 ต.เมืองศรีไค (ย้ายหนีน้ำท่วม)",
        moved_at: "2026-07-22 18:45",
        returned: false,
        pending_return: true,
        pending_condition: "damaged",
        pending_qty: 1,
        pending_photo: "https://images.unsplash.com/photo-1545454675-3531b543be5d?w=500",
        pending_note: "ปุ่มเพิ่มเสียงด้านบนกดติดยาก น่าจะเกิดจากความชื้นตอนฝนตกครับ"
      }
    ],
    status: "RETURN_PENDING",
    created_at: "2026-07-15 09:00",
    approved_by: "T001", inspected_by: "T001", approved_at: "2026-07-15 13:00",
    updated_at: "2026-07-23 11:05",
    due_date: "2026-07-20",
    return_summary: "คืนแล้วบางส่วน (1/3 ชิ้น)",
    reject_reason: ""
  },
  { id: 101, student_id: "S001", items: [{ item_id: 1, qty: 1, initial_photo: "https://images.unsplash.com/photo-1535016120720-40c646be5580?w=300" }, { item_id: 4, qty: 2 }, { item_id: 3, qty: 1 }], status: "PENDING", created_at: "2026-07-23 08:30", approved_at: null, reject_reason: "", pickup_photo: "https://images.unsplash.com/photo-1535016120720-40c646be5580?w=300" },
  { id: 103, student_id: "S002", items: [{ item_id: 2, qty: 1, asset_tag: "UBU-EQ-002-01", due_date: "2026-08-02", current_location: "ห้องสโมสรนักศึกษา ชั้น 1 ตึก EN6", moved_at: "2026-07-15 10:00" }], status: "BORROWING", created_at: "2026-07-12 09:00", approved_by: "T001", approved_at: "2026-07-13 09:00", due_date: "2026-08-02", reject_reason: "" },
  // ตัวอย่างที่ 3: รายการที่คืนแล้วแต่ยังค้างชำระค่าปรับและค่าชดใช้ของสูญหาย (แสดงในแท็บ ค้างชำระ)
  {
    id: 111,
    student_id: "S002",
    items: [
      { item_id: 4, qty: 1, due_date: "2026-07-14", returned: true, qty_returned: 1, condition: "lost" },
      { item_id: 3, qty: 1, due_date: "2026-07-14", returned: true, qty_returned: 1, condition: "normal" }
    ],
    status: "RETURNED",
    created_at: "2026-07-09 09:00",
    approved_by: "T001", inspected_by: "T001", approved_at: "2026-07-09 10:00",
    due_date: "2026-07-14",
    returned_at: "2026-07-18 15:30",
    reject_reason: ""
  },
  { id: 107, student_id: "S001", items: [{ item_id: 3, qty: 1 }], status: "RETURNED", created_at: "2026-06-05 09:00", approved_by: "T001", inspected_by: "T001", approved_at: "2026-06-05 13:00", due_date: "2026-06-13", returned_at: "2026-06-12 15:00", reject_reason: "" },
  { id: 108, student_id: "S001", items: [{ item_id: 7, qty: 5 }], status: "ISSUED", created_at: "2026-06-01 09:00", approved_by: "T001", approved_at: "2026-06-01 13:00", reject_reason: "" },
];

/* รอบคืน (RETURN_REQUEST + RETURN_ITEM): ค่าปรับและค่าชดใช้เก็บที่นี่ที่เดียว */
const SEED_RETURN_REQUESTS = [
  { id: 1, borrow_request_id: 104, inspected_by: "T001", status: "RETURNED", created_at: "2026-07-19 14:00", returned_at: "2026-07-19 14:00",
    custom_fine: null, fine_reason: null, paid: false,
    items: [{ item_id: 4, item: "สาย HDMI 5 เมตร", qty_returned: 1, condition_status: "NORMAL", fine: 0, lost_compensation: null }] },
  { id: 2, borrow_request_id: 111, inspected_by: "T001", status: "RETURNED", created_at: "2026-07-18 15:00", returned_at: "2026-07-18 15:30",
    custom_fine: null, fine_reason: null, paid: false,
    items: [
      { item_id: 3, item: "ขาตั้งกล้อง Tripod", qty_returned: 1, condition_status: "NORMAL", fine: 40, late_days: 4, rate: 10, lost_compensation: null },
      { item_id: 4, item: "สาย HDMI 5 เมตร", qty_returned: 1, condition_status: "LOST", fine: 0, lost_compensation: 350 }
    ] },
  { id: 3, borrow_request_id: 107, inspected_by: "T001", status: "RETURNED", created_at: "2026-06-12 14:50", returned_at: "2026-06-12 15:00",
    custom_fine: null, fine_reason: null, paid: false,
    items: [{ item_id: 3, item: "ขาตั้งกล้อง Tripod", qty_returned: 1, condition_status: "NORMAL", fine: 0, lost_compensation: null }] },
];

const _now_ts = Date.now();
const SEED_QUEUE = [
  // (ก) NOTIFIED เหลือเวลาหลายชั่วโมง (~20 ชม.) สำหรับ S001 (สีเขียว)
  {
    id: 1,
    item_id: 2,
    equipment_id: 2,
    asset_tag: "UBU-EQ-002-01",
    student_id: "S001",
    status: "NOTIFIED",
    joined_at: new Date(_now_ts - 28 * 3600 * 1000).toISOString(),
    notified_at: new Date(_now_ts - 4 * 3600 * 1000).toISOString(),
    expired_at: null
  },
  // (ข) NOTIFIED เหลือไม่ถึง 1 ชั่วโมง (~45 นาที) สำหรับ S001 (สีแดง)
  {
    id: 2,
    item_id: 10,
    equipment_id: 10,
    asset_tag: "UBU-EQ-010-01",
    student_id: "S001",
    status: "NOTIFIED",
    joined_at: new Date(_now_ts - 30 * 3600 * 1000).toISOString(),
    notified_at: new Date(_now_ts - (23 * 3600 + 15 * 60) * 1000).toISOString(),
    expired_at: null
  },
  // (ค) NOTIFIED ที่เลยกำหนดแล้ว เพื่อทดสอบการหมดเวลา สำหรับ S001
  {
    id: 3,
    item_id: 5,
    equipment_id: 5,
    asset_tag: "UBU-EQ-005-01",
    student_id: "S001",
    status: "NOTIFIED",
    joined_at: new Date(_now_ts - 48 * 3600 * 1000).toISOString(),
    notified_at: new Date(_now_ts - 25 * 3600 * 1000).toISOString(),
    expired_at: null
  },
  // คิวถัดไปของ Item 5 (asset_tag: "UBU-EQ-005-01") รอรับช่วงต่อเมื่อ id 3 หมดอายุ
  {
    id: 4,
    item_id: 5,
    equipment_id: 5,
    asset_tag: "UBU-EQ-005-01",
    student_id: "S002",
    status: "WAITING",
    joined_at: new Date(_now_ts - 20 * 3600 * 1000).toISOString(),
    notified_at: null,
    expired_at: null
  },
  // คิวปกติ WAITING ของ S001 เพื่อทดสอบคิวที่รออยู่
  {
    id: 5,
    item_id: 1,
    equipment_id: 1,
    asset_tag: "UBU-EQ-001-01",
    student_id: "S001",
    status: "WAITING",
    joined_at: new Date(_now_ts - 10 * 3600 * 1000).toISOString(),
    notified_at: null,
    expired_at: null
  }
];

const SEED_SUGGESTIONS = [
  { id: 1, student_id: "S001", name: "เก้าอี้เกมมิ่งสำหรับห้องซ้อม", detail: "อยากให้จัดซื้อเก้าอี้เกมมิ่งไว้ใช้ในห้องซ้อมกิจกรรม เพราะเก้าอี้เดิมชำรุด", created_at: "2026-07-20 09:00" },
  { id: 2, student_id: "S002", name: "จอมอนิเตอร์เพิ่มเติม", detail: "ต้องการจอมอนิเตอร์เพิ่มสำหรับงานตัดต่อวิดีโอ", created_at: "2026-07-10 09:00" },
  { id: 3, student_id: "S003", name: "โดรนถ่ายภาพมุมสูง", detail: "ใช้สำหรับถ่ายทำกิจกรรมของคณะ", created_at: "2026-06-15 09:00" },
];

const SEED_DAMAGE_REPORTS = [
  {
    id: 1,
    student_id: "S001",
    student_name: "สมชาย ใจดี",
    equipment_id: 16,
    durable_material_id: null,
    asset_tag: "UBU-EQ-016-01",
    item_name: "จอคอมพิวเตอร์ Dell 24 นิ้ว (Full HD)",
    location: "ห้องแล็บโปรเจกต์ EN6-304",
    symptom: "หน้าจอไม่แสดงผล / ภาพกระพริบ — สาย HDMI หลวม ภาพติดๆ ดับๆ",
    photo: "https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=300",
    status: "PENDING",
    created_at: "2026-07-23 10:30"
  },
  {
    id: 2,
    student_id: "S003",
    student_name: "วิชัย ตั้งใจ",
    equipment_id: 1,
    durable_material_id: null,
    asset_tag: "UBU-EQ-001-03",
    item_name: "โปรเจกเตอร์ Epson EB-X400",
    location: "ห้อง EN6-101 · ตู้ A1 ชั้น 1",
    symptom: "เครื่องทำงานผิดปกติ / มีเสียงดัง / ร้อนจัด — หลอดภาพแสงดรอปและพัดลมดังผิดปกติ",
    photo: "https://images.unsplash.com/photo-1535016120720-40c646be5580?w=300",
    status: "IN_PROGRESS",
    created_at: "2026-07-20 14:15"
  }
];

const SEED_EVAL_FORM = {
  published: true,
  questions: [
    { id: 1, text: "ความพึงพอใจต่อสภาพของสิ่งของที่ยืม", type: "rating" },
    { id: 2, text: "ความรวดเร็วในการยืม-คืน", type: "rating" },
    { id: 3, text: "ข้อเสนอแนะเพิ่มเติม", type: "text" },
  ],
};

const SEED_EVAL_RESPONSES = [];

const SEED_SETTINGS = {
  fine_rate_per_day: 10, // อัตราค่าปรับยืมเกินกำหนด (บาท/วัน)
};

const SEED_UNITS = [
  { 
    asset_tag: "UBU-EQ-001-01", item_id: 1, status: "AVAILABLE", note: "", rating: 5, 
    reviews: [
      { student_name: "สมชาย ใจดี", rating: 5, comment: "สภาพดีเยี่ยม จอสว่างชัดเจนมาก พัดลมระบายอากาศเงียบ ใช้งานนำเสนอผ่านราบรื่น", created_at: "2026-06-12" },
      { student_name: "กิตติศักดิ์ มั่นคง", rating: 5, comment: "สีสด คมชัดมากครับ ความสว่างสู้แสงห้องประชุมได้ดีเยี่ยม", created_at: "2026-07-05" }
    ] 
  },
  { 
    asset_tag: "UBU-EQ-001-03", item_id: 1, status: "DAMAGED", note: "หลอดภาพเสื่อมสภาพจากการยืม", rating: 2, 
    reviews: [
      { student_name: "สมหญิง มีดี", rating: 2, comment: "จอภาพสีเพี้ยนออกโทนเหลือง และหลอดภาพติดๆ ดับๆ แสงดรอปมาก", created_at: "2026-07-15" }
    ] 
  },
  { 
    asset_tag: "UBU-EQ-002-01", item_id: 2, status: "BORROWED", current_request_id: 103, note: "ยืมโดย S002", rating: 5, 
    reviews: [
      { student_name: "สมชาย ใจดี", rating: 5, comment: "เลนส์สะอาด ไร้ฝุ่น แบตเตอรี่อึดมาก ถ่ายภาพงานกิจกรรมได้ทั้งวัน", created_at: "2026-06-20" }
    ] 
  },
  { 
    asset_tag: "UBU-EQ-002-02", item_id: 2, status: "AVAILABLE", note: "", rating: 4, 
    reviews: [
      { student_name: "วิชัย ตั้งใจ", rating: 4, comment: "บอดี้มีรอยขีดข่วนตามการใช้งานเล็กน้อย แต่ระบบโฟกัสและชัตเตอร์ทำงานปกติทุกอย่าง", created_at: "2026-07-05" }
    ] 
  },
  { 
    asset_tag: "UBU-EQ-003-01", item_id: 3, status: "AVAILABLE", note: "", rating: 5, 
    reviews: [
      { student_name: "สมชาย ใจดี", rating: 5, comment: "ขาตั้งมั่นคง ล็อกขาแน่นดีมาก หมุนหัวเพลทได้นุ่มลื่นไม่ติดขัด", created_at: "2026-06-10" }
    ] 
  },
  { asset_tag: "UBU-EQ-003-04", item_id: 3, status: "BORROWED", current_request_id: 106, note: "ยืมโดย S003 (รอตรวจรับคืน)", rating: 5, reviews: [] },
  { 
    asset_tag: "UBU-EQ-005-01", item_id: 5, status: "BORROWED", current_request_id: 104, note: "ยืมโดย S001", rating: 5, 
    reviews: [
      { student_name: "กิตติศักดิ์ มั่นคง", rating: 5, comment: "ใช้งานได้ดีมาก วัดค่ากระแสและแรงดันได้เสถียร", created_at: "2026-06-28" }
    ] 
  },
  { asset_tag: "UBU-EQ-005-02", item_id: 5, status: "AVAILABLE", note: "", rating: 4, reviews: [{ student_name: "สมชาย ใจดี", rating: 4, comment: "วัดแรงดันไฟฟ้าแม่นยำ สายโพรบสภาพดี", created_at: "2026-06-15" }] },
  { asset_tag: "UBU-EQ-010-01", item_id: 10, status: "BORROWED", current_request_id: 104, note: "ยืมโดย S001", rating: 4, reviews: [] },
  { asset_tag: "UBU-EQ-010-02", item_id: 10, status: "AVAILABLE", note: "", rating: 5, reviews: [{ student_name: "สมชาย ใจดี", rating: 5, comment: "ลำโพงเสียงใส เบสแน่น เชื่อมต่อบลูทูธได้เร็วมาก", created_at: "2026-06-25" }] },
  { asset_tag: "UBU-EQ-016-01", item_id: 16, status: "BORROWED", current_request_id: 105, note: "ยืมโดย S001", rating: 5, reviews: [{ student_name: "สมชาย ใจดี", rating: 5, comment: "จอภาพคมชัด สีตรง ใช้ทำโครงงานดีมาก", created_at: "2026-07-10" }] },
  { asset_tag: "UBU-EQ-016-03", item_id: 16, status: "AVAILABLE", note: "", rating: 5, reviews: [] },
];

/* ------------------------------ localStorage ----------------------------- */

const DB_VERSION = "2026-12-02-staff-only-v21";

function checkDbVersion() {
  try {
    const currentVer = localStorage.getItem(LS_PREFIX + "db_version");
    if (currentVer !== DB_VERSION) {
      const keepKeys = [LS_PREFIX + "current_role", LS_PREFIX + "current_user"];
      Object.keys(localStorage)
        .filter(k => k.startsWith(LS_PREFIX) && !keepKeys.includes(k))
        .forEach(k => localStorage.removeItem(k));
      localStorage.setItem(LS_PREFIX + "db_version", DB_VERSION);
    }
  } catch (e) {}
}
checkDbVersion();

function loadData(key, fallback) {
  const safeFallback = fallback !== undefined ? fallback : [];
  const raw = localStorage.getItem(LS_PREFIX + key);
  if (!raw) return JSON.parse(JSON.stringify(safeFallback));
  try { return JSON.parse(raw); } catch (e) { return JSON.parse(JSON.stringify(safeFallback)); }
}
function saveData(key, data) {
  localStorage.setItem(LS_PREFIX + key, JSON.stringify(data));
}
function db(key) {
  const map = {
    rooms: SEED_ROOMS,
    positions: SEED_POSITIONS, items: SEED_ITEMS, units: SEED_UNITS,
    students: SEED_STUDENTS, staffs: SEED_STAFFS, admins: SEED_ADMINS,
    whitelist_student: SEED_WHITELIST_STUDENT, whitelist_staff: SEED_WHITELIST_STAFF,
    role_overrides: SEED_ROLE_OVERRIDES, requests: SEED_REQUESTS, queue: SEED_QUEUE,
    suggestions: SEED_SUGGESTIONS,
    eval_form: SEED_EVAL_FORM, eval_responses: SEED_EVAL_RESPONSES,
    cart: [], item_statuses: SEED_ITEM_STATUSES,    settings: SEED_SETTINGS,
    damage_reports: SEED_DAMAGE_REPORTS,
    return_requests: SEED_RETURN_REQUESTS, return_items: [], reviews: [],
  };
  return loadData(key, map[key]);
}
function dbSave(key, data) { saveData(key, data); }

function addDamageReport(report) {
  const list = db("damage_reports") || [];
  const newId = nextId(list);
  const stu = currentStudent();
  const curUid = currentUserId() || "S001";
  const sym = report.symptom || report.damage_detail || "";
  const newReport = {
    id: newId,
    user_id: curUid,
    equipment_id: report.equipment_id !== undefined ? report.equipment_id : null,
    durable_material_id: report.durable_material_id !== undefined ? report.durable_material_id : null,
    item_name: report.item_name || "",
    location: report.location || "",
    symptom: sym,
    photo: report.photo || null,
    status: "PENDING",
    created_at: new Date().toISOString().replace('T', ' ').slice(0, 19),
    // Fallback for legacy mockup compatibility:
    student_id: curUid,
    student_name: stu ? stu.name : "ผู้ยืม",
    damage_detail: sym,
    ...report
  };
  newReport.symptom = sym;
  list.unshift(newReport);
  dbSave("damage_reports", list);
  return newReport;
}

function resetAllData() {
  const keepKeys = [LS_PREFIX + "current_role", LS_PREFIX + "current_user"];
  Object.keys(localStorage).filter(k => k.startsWith(LS_PREFIX) && !keepKeys.includes(k))
    .forEach(k => localStorage.removeItem(k));
  localStorage.setItem(LS_PREFIX + "db_version", DB_VERSION);
  alert("รีเซ็ตข้อมูลตัวอย่างเรียบร้อยแล้ว");
  location.reload();
}

/* --------------------------------- Session -------------------------------- */

function getRole() { return localStorage.getItem(LS_PREFIX + "current_role"); }
function setRole(role, userId) {
  let uid = userId;
  if (!uid) {
    const curEmail = (currentStudent()?.email || currentStaff()?.email || "").toLowerCase();
    if (role === "student") {
      const match = db("students").find(s => s.email?.toLowerCase() === curEmail);
      uid = match ? match.id : "S001";
    } else if (role === "staff") {
      const match = db("staffs").find(t => t.email?.toLowerCase() === curEmail);
      uid = match ? match.id : "T001";
    } else {
      uid = "A001";
    }
  }
  localStorage.setItem(LS_PREFIX + "current_role", role);
  localStorage.setItem(LS_PREFIX + "current_user", uid);
}
/* สต็อกตัดตอนส่งคำขอ (UC-06) · คืนสต็อกเมื่อยกเลิก (UC-07) / ปฏิเสธ / ติ๊กออก / ลดจำนวนตอนปล่อยของ (UC-17)
 * ทำกับอาร์เรย์ items ที่ส่งเข้ามา แล้วให้ผู้เรียกเป็นคน dbSave("items", items) */
function giveBackStock(items, itemId, qty) {
  const item = items.find(i => i.id === Number(itemId));
  if (!item || !(qty > 0)) return;
  const cap = item.qty_total !== undefined ? item.qty_total : Infinity;
  item.qty_available = Math.min(cap, (item.qty_available || 0) + qty);
}

function currentUserId() { return localStorage.getItem(LS_PREFIX + "current_user"); }
function currentStudent() { return db("students").find(s => s.id === currentUserId()); }
function currentStaff() { return db("staffs").find(s => s.id === currentUserId()) || SEED_STAFFS[0]; }

/* จัดการคลังสิ่งของได้: เจ้าหน้าที่และผู้ดูแลระบบ */
function canManageItems() { return getRole() === "staff" || getRole() === "admin"; }

function isDualRole() {
  const currentEmail = (currentStudent()?.email || currentStaff()?.email || "").toLowerCase();
  if (!currentEmail) return false;
  // ได้สิทธิ์เจ้าหน้าที่จากการอนุมัติคำขอ (UC-40): ขอตอนสมัคร → เจ้าหน้าที่อย่างเดียว · ขอจากโปรไฟล์ → สลับโหมดได้
  const stu = currentStudent();
  if (stu && stu.staff_request_status === "APPROVED") return !stu.staff_request_at_signup;
  const inStudents = db("students").some(s => s.email?.toLowerCase() === currentEmail);
  const inStaffs = db("staffs").some(t => t.email?.toLowerCase() === currentEmail);
  return inStudents && inStaffs;
}

/* --------------------------------- Helpers -------------------------------- */

function notifyParentPage(stateKey) {
  try {
    if (window.parent && window.parent !== window) {
      window.parent.postMessage({ type: "yuemdee-page", page: stateKey }, "*");
    }
  } catch (e) { /* standalone open ไม่มี parent - เงียบไว้ */ }
}

function qparam(name) { return (window.currentParams && window.currentParams[name] !== undefined) ? window.currentParams[name] : new URLSearchParams(location.search).get(name); }

function fmtDate(d) {
  if (!d) return "-";
  return d;
}

function daysLeft(dueDateStr) {
  const due = new Date(dueDateStr + "T00:00:00");
  const today = new Date("2026-07-23T00:00:00"); // "วันนี้" จำลองของระบบ ให้ตรงกับ current date จริงของสภาพแวดล้อม
  return Math.round((due - today) / 86400000);
}

function calcDueDateStr(baseDateStr, days) {
  const d = new Date((baseDateStr || "2026-07-23") + "T00:00:00");
  d.setDate(d.getDate() + Number(days || 7));
  return d.toISOString().slice(0, 10);
}

function getBorrowItemDueDate(req, it) {
  const itemObj = itemById(it?.item_id);
  if (itemObj && itemObj.type === "material") return null;
  if (it?.due_date) return it.due_date;
  if (req?.is_special && req?.custom_due_date) return req.custom_due_date;
  return req?.due_date || null;
}

/* กำหนดคืนคิดจากรายชิ้น (BORROW_ITEM.due_date) เฉพาะของที่ต้องคืนและยังไม่คืน
 * เกินกำหนดไม่นับชิ้นที่ผู้ยืมแจ้งคืนแล้ว (รอเจ้าหน้าที่ตรวจ) */
function getDueSummary(req) {
  const open = (req?.items || [])
    .filter(it => !it.returned)
    .map(it => ({ it, item: itemById(it.item_id), due: getBorrowItemDueDate(req, it) }))
    .filter(x => x.due)
    .sort((a, b) => a.due.localeCompare(b.due));
  const waiting = open.filter(x => !x.it.pending_return);
  const next = waiting[0] || open[0] || null;
  const active = req?.status === "BORROWING" || req?.status === "RETURN_PENDING";
  const overdueDays = active ? waiting.reduce((max, x) => Math.max(max, -daysLeft(x.due)), 0) : 0;
  return { next, overdueDays, isOverdue: overdueDays > 0 };
}

/* approved_by / inspected_by เก็บรหัสผู้ใช้ (STAFF.user_id) ชื่อดึงจาก USER.name */
function staffLabelHtml(userId) {
  if (!userId) return "-";
  const user = (db("staffs") || []).find(s => s.id === userId) || (db("students") || []).find(s => s.id === userId);
  if (!user) return userId;
  return `${user.name}<span class="map-tag">USER.name</span> (${userId}<span class="map-tag">USER.id</span>)`;
}

/* ---------------- ยอดค่าปรับและค่าชดใช้ต่อรอบคืน (UC-36) ----------------
 * ค่าปรับของรอบ = custom_fine ถ้าเจ้าหน้าที่แก้ ไม่เช่นนั้น SUM(RETURN_ITEM.fine) */
function roundFine(rr) {
  if (rr.custom_fine !== null && rr.custom_fine !== undefined) return Number(rr.custom_fine);
  return (rr.items || []).reduce((sum, i) => sum + Number(i.fine || 0), 0);
}
function roundLost(rr) {
  return (rr.items || []).reduce((sum, i) => sum + Number(i.lost_compensation || 0), 0);
}
function roundDue(rr) {
  // ชำระพร้อมกันทั้งใบ (RETURN_REQUEST.paid)
  return rr.paid ? 0 : roundFine(rr) + roundLost(rr);
}
/* รอบที่มีเงินเกี่ยวข้อง (รวมที่ยกเว้นให้) */
function hasCharges(rr) {
  return (rr.items || []).some(i => i.fine > 0 || i.lost_compensation > 0 || i.condition_status === "LOST") || roundFine(rr) > 0;
}
/* มีรายการค่าใช้จ่าย แต่ยกเว้นจนยอดเป็น 0 */
function isWaived(rr) {
  return hasCharges(rr) && roundFine(rr) + roundLost(rr) === 0;
}
function allRounds() {
  return (db("return_requests") || []).filter(rr => rr.status === "RETURNED");
}
function roundOwnerId(rr) {
  return (db("requests") || []).find(r => r.id === rr.borrow_request_id)?.student_id;
}
/* รอบที่ยังรอตรวจรับ (RETURN_PENDING) ยังไม่มีค่าใช้จ่าย */
function unpaidRounds(userId) {
  return allRounds().filter(rr => roundDue(rr) > 0 && (!userId || roundOwnerId(rr) === userId));
}
/* รายการค่าใช้จ่ายของรอบ ใช้ร่วมกันทั้งหน้าเจ้าหน้าที่และผู้ยืม */
function roundLinesHtml(rr) {
  const tag = c => `<span class="map-tag">${c}</span>`;
  const line = (label, amount, tags) => `<div class="flex justify-between gap-3 py-0.5"><span>${label}</span><span class="font-mono">${amount.toLocaleString()} บาท${tags}</span></div>`;
  const overridden = rr.custom_fine !== null && rr.custom_fine !== undefined;
  let html = "";
  (rr.items || []).forEach(i => {
    if (!(i.fine > 0)) return;
    const label = `ค่าปรับล่าช้า · ${i.item}${i.late_days ? ` (${i.late_days} วัน × ${i.rate})` : ""}`;
    // เมื่อแก้ยอดแล้ว บรรทัดเดิมไม่ถูกนำมารวม จึงขีดฆ่า
    html += overridden
      ? `<div class="text-gray-400">${line(`ยอดคำนวณเดิม · <s>${label}</s>`, Number(i.fine), tag("RETURN_ITEM.fine"))}</div>`
      : line(label, Number(i.fine), tag("RETURN_ITEM.fine"));
  });
  if (overridden) html += line("ค่าปรับที่เรียกเก็บจริง", Number(rr.custom_fine), tag("RETURN_REQUEST.custom_fine"));
  (rr.items || []).forEach(i => {
    if (i.lost_compensation > 0 || i.condition_status === "LOST") html += line(`ค่าชดใช้สูญหาย · ${i.item} × ${i.qty_returned}`, Number(i.lost_compensation || 0), tag("RETURN_ITEM.lost_compensation"));
  });
  if (rr.fine_reason) html += `<p class="text-xs text-amber-700 py-0.5">เหตุผลการปรับยอด: ${rr.fine_reason}${tag("RETURN_REQUEST.fine_reason")}</p>`;
  return html;
}

function getFineRatePerDay(req) {
  if (req && Array.isArray(req.items)) {
    const allItems = db("items");
    let totalRate = 0;
    req.items.forEach(it => {
      if (it.returned) return;
      const itemObj = allItems.find(x => x.id === Number(it.item_id));
      if (!itemObj || itemObj.type === "material") return;
      const rate = itemObj.fine_rate_per_day !== undefined && itemObj.fine_rate_per_day !== null
        ? Number(itemObj.fine_rate_per_day)
        : (itemObj.type === "equipment" ? 20 : 10);
      const unreturnedQty = Math.max(1, (Number(it.qty) || 1) - (Number(it.qty_returned) || Number(it.returned_qty) || 0));
      totalRate += rate * unreturnedQty;
    });
    if (totalRate > 0) return totalRate;
  }
  return 20;
}

function calculateOverdueFine(req) {
  if (!req) return 0;
  if (req.status !== "BORROWING" && req.status !== "RETURN_PENDING") return 0; // ประมาณการเฉพาะของที่ยังไม่คืน
  const items = Array.isArray(req.items) ? req.items : [];
  if (items.length > 0) {
    const allItems = db("items");
    let totalFine = 0;
    items.forEach(it => {
      if (it.returned) return;
      const itemObj = allItems.find(x => x.id === Number(it.item_id));
      if (!itemObj || itemObj.type === "material") return;
      const dueStr = getBorrowItemDueDate(req, it);
      if (!dueStr) return;
      const left = daysLeft(dueStr);
      if (left < 0) {
        const overdueDays = Math.abs(left);
        const rate = itemObj.fine_rate_per_day !== undefined && itemObj.fine_rate_per_day !== null
          ? Number(itemObj.fine_rate_per_day)
          : (itemObj.type === "equipment" ? 20 : 10);
        const unreturnedQty = Math.max(1, (Number(it.qty) || 1) - (Number(it.qty_returned) || Number(it.returned_qty) || 0));
        totalFine += overdueDays * rate * unreturnedQty;
      }
    });
    return totalFine;
  }
  if (!req.due_date) return 0;
  const left = daysLeft(req.due_date);
  return left < 0 ? Math.abs(left) * getFineRatePerDay(req) : 0;
}

function getOverdueDays(req) {
  if (!req) return 0;
  const items = Array.isArray(req.items) ? req.items : [];
  let maxOverdue = 0;
  items.forEach(it => {
    if (it.returned) return;
    const dueStr = getBorrowItemDueDate(req, it);
    if (!dueStr) return;
    const left = daysLeft(dueStr);
    if (left < 0) maxOverdue = Math.max(maxOverdue, Math.abs(left));
  });
  if (maxOverdue > 0) return maxOverdue;
  if (!req.due_date) return 0;
  const left = daysLeft(req.due_date);
  return left < 0 ? Math.abs(left) : 0;
}

function getUnitsByItemId(itemId) {
  return db("units").filter(u => u.item_id === Number(itemId));
}

function getUnitByAssetTag(assetTag) {
  return db("units").find(u => u.asset_tag === assetTag);
}

function addUnitReview(assetTag, studentName, rating, comment) {
  const units = db("units");
  const unit = units.find(u => u.asset_tag === assetTag);
  if (unit) {
    unit.reviews = unit.reviews || [];
    unit.reviews.unshift({ student_name: studentName, rating: Number(rating), comment: comment, created_at: "2026-07-23" });
    // Recalculate average rating
    const total = unit.reviews.reduce((acc, r) => acc + r.rating, 0);
    unit.rating = Math.round(total / unit.reviews.length);
    dbSave("units", units);
  }
}

function isPieceEvaluated(requestId, origItemIdx, assetTag) {
  const evals = db("eval_responses") || [];
  return evals.some(e => {
    if (e.request_id !== Number(requestId)) return false;
    if (assetTag && e.asset_tag && e.asset_tag === assetTag) return true;
    if (origItemIdx !== undefined && origItemIdx !== null && e.orig_item_idx === Number(origItemIdx)) return true;
    return false;
  });
}

function getPieceEvaluation(requestId, origItemIdx, assetTag) {
  const evals = db("eval_responses") || [];
  return evals.find(e => {
    if (e.request_id !== Number(requestId)) return false;
    if (assetTag && e.asset_tag && e.asset_tag === assetTag) return true;
    if (origItemIdx !== undefined && origItemIdx !== null && e.orig_item_idx === Number(origItemIdx)) return true;
    return false;
  });
}

function getRequestEvaluationProgress(requestId) {
  const reqs = db("requests") || [];
  const r = reqs.find(x => x.id === Number(requestId));
  if (!r) return { evaluated: 0, total: 0, allDone: false };
  // รีวิวได้เฉพาะครุภัณฑ์
  let total = 0;
  let evaluated = 0;
  (r.items || []).forEach((it, idx) => {
    if (itemById(it.item_id)?.type !== "equipment") return;
    total++;
    if (isPieceEvaluated(r.id, idx, it.asset_tag)) evaluated++;
  });
  return { evaluated, total, allDone: total > 0 && evaluated >= total };
}

const STATUS_LABEL = {
  PENDING: "รอเจ้าหน้าที่ตรวจของ", REJECTED: "ปฏิเสธแล้ว",
  BORROWING: "กำลังยืม", RETURN_PENDING: "รอเจ้าหน้าที่ตรวจรับคืน",
  RETURNED: "คืนสำเร็จ", ISSUED: "เบิกสำเร็จ", CANCELLED: "ยกเลิกแล้ว",
  APPROVED: "อนุมัติแล้ว",
  RETIRED: "ปลดระวาง",
};
const STATUS_COLOR = {
  PENDING: "amber", REJECTED: "red",
  BORROWING: "yellow", RETURN_PENDING: "amber", RETURNED: "green", ISSUED: "green",
  CANCELLED: "gray", APPROVED: "green",
  RETIRED: "gray",
};
function badgeHtml(statusKey) {
  const label = STATUS_LABEL[statusKey] || statusKey;
  const color = STATUS_COLOR[statusKey] || "gray";
  return `<span class="inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold bg-${color}-100 text-${color}-700">${label}</span>`;
}

const TYPE_LABEL = {
  material: "วัสดุสิ้นเปลือง (เบิกใช้)",
  durable_material: "วัสดุคงทน (ยืม-คืน)",
  equipment: "ครุภัณฑ์ (ยืม-คืน)",
};
function typeBadgeHtml(type) {
  if (type === "durable_material") {
    return `<span class="inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold bg-sky-50 text-sky-800 border border-sky-200">วัสดุคงทน (ยืม-คืน)</span>`;
  }
  if (type === "equipment") {
    return `<span class="inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold bg-indigo-50 text-indigo-700 border border-indigo-200">ครุภัณฑ์ (ยืม-คืน)</span>`;
  }
  return `<span class="inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold bg-teal-50 text-teal-700 border border-teal-200">วัสดุสิ้นเปลือง (เบิกใช้)</span>`;
}

function roomById(id) { return db("rooms").find(r => r.id === Number(id)); }
function itemById(id) { return db("items").find(i => i.id === Number(id)); }
function positionById(id) { return db("positions").find(p => p.id === Number(id)); }
function studentById(id) { return db("students").find(s => s.id === id); }

function toastBanner(msg, type) {
  type = type || "success";
  const colors = { success: "bg-green-50 border-green-300 text-green-800", error: "bg-red-50 border-red-300 text-red-800", info: "bg-blue-50 border-blue-300 text-blue-800" };
  let host = document.getElementById("toast-host");
  if (!host) {
    host = document.createElement("div");
    host.id = "toast-host";
    host.className = "fixed top-4 right-4 z-50 flex flex-col gap-2";
    document.body.appendChild(host);
  }
  const el = document.createElement("div");
  el.className = "border rounded-xl shadow-lg px-4 py-3 text-sm font-medium " + colors[type];
  el.textContent = msg;
  host.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function nextId(arr) { return arr.length ? Math.max(...arr.map(x => x.id)) + 1 : 1; }

/* ------------------------- Config: เมนู/หน้าแรกต่อ role ------------------------- */

function getActiveBorrowItemLocation(assetTag, itemId) {
  const reqs = db("requests") || [];
  for (const r of reqs) {
    if (r.status === "BORROWING" || r.status === "RETURN_PENDING") {
      for (const it of (r.items || [])) {
        if (!it.returned && ((assetTag && it.asset_tag === assetTag) || (!assetTag && it.item_id === Number(itemId)))) {
          return {
            request_id: r.id,
            student_id: r.student_id,
            current_location: it.current_location || "",
            moved_at: it.moved_at || ""
          };
        }
      }
    }
  }
  return null;
}

/* -------------------- ระบบคำนวณวันประมาณการพร้อมยืมสำหรับคิว -------------------- */
function getQueueEstimate(itemId, assetTag, position = 1) {
  const requests = db("requests") || [];
  const items = db("items") || [];
  const units = db("units") || [];
  const item = items.find(i => i.id === Number(itemId));
  const maxDays = (item && item.max_borrow_days) ? item.max_borrow_days : 7;

  let activeReq = null;
  let unit = null;

  if (assetTag) {
    unit = units.find(u => u.asset_tag === assetTag);
    if (unit && unit.current_request_id) {
      activeReq = requests.find(r => r.id === unit.current_request_id);
    }
    if (!activeReq) {
      activeReq = requests.find(r => (r.status === "BORROWING" || r.status === "PENDING") && r.items && r.items.some(it => it.asset_tag === assetTag && !it.returned));
    }
  }

  if (!activeReq && itemId) {
    activeReq = requests.find(r => (r.status === "BORROWING" || r.status === "PENDING") && r.items && r.items.some(it => it.item_id === Number(itemId) && !it.returned));
  }

  let baseDueDateStr = "";
  let isSpecialLongBorrow = false;
  let borrowerDueDays = 0;

  const activeItem = (activeReq?.items || []).find(it => assetTag ? it.asset_tag === assetTag : it.item_id === Number(itemId));
  const activeDue = activeItem ? getBorrowItemDueDate(activeReq, activeItem) : activeReq?.due_date;
  if (activeDue) {
    baseDueDateStr = activeDue;
    const startDate = activeReq.approved_at || activeReq.created_at;
    if (startDate) {
      const d1 = new Date(startDate.slice(0, 10));
      const d2 = new Date(activeDue);
      borrowerDueDays = Math.round((d2 - d1) / (1000 * 60 * 60 * 24));
      if (borrowerDueDays > maxDays) {
        isSpecialLongBorrow = true;
      }
    }
  } else {
    // Current simulated date is in late July 2026 (2026-07-23)
    const base = new Date("2026-07-23");
    base.setDate(base.getDate() + maxDays);
    baseDueDateStr = base.toISOString().slice(0, 10);
  }

  const baseDate = new Date(baseDueDateStr);
  const additionalDays = 1 + (Math.max(1, Number(position)) - 1) * maxDays;
  const estDate = new Date(baseDate);
  estDate.setDate(estDate.getDate() + additionalDays);

  const thaiMonths = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."];
  const dateFormatted = `${estDate.getDate()} ${thaiMonths[estDate.getMonth()]} ${estDate.getFullYear()}`;
  const baseDueDateFormatted = `${baseDate.getDate()} ${thaiMonths[baseDate.getMonth()]} ${baseDate.getFullYear()}`;

  let reasonNote = "";
  if (isSpecialLongBorrow) {
    reasonNote = `ผู้ยืมปัจจุบันได้รับอนุมัติยืมนานพิเศษ (${borrowerDueDays} วัน · กำหนดคืน: ${baseDueDateFormatted})`;
  } else if (activeReq && activeReq.due_date) {
    reasonNote = `คำนวณจากกำหนดคืนของผู้ยืมปัจจุบัน (${baseDueDateFormatted})`;
  } else {
    reasonNote = `ประมาณการจากระยะเวลายืมปกติ (${maxDays} วัน)`;
  }

  if (position > 1) {
    reasonNote += ` + รอคิวก่อนหน้า ${position - 1} คน (คนละไม่เกิน ${maxDays} วัน)`;
  }

  return {
    estimatedDate: estDate.toISOString().slice(0, 10),
    dateFormatted,
    baseDueDate: baseDueDateStr,
    baseDueDateFormatted,
    isSpecialLongBorrow,
    borrowerDueDays,
    maxDays,
    position,
    activeReq,
    reasonNote
  };
}

function itemThumbHtml(img, cls = "w-9 h-9 rounded-lg object-cover border border-gray-200 shrink-0 inline-block align-middle") {
  if (img && (img.startsWith("http") || img.startsWith("/") || img.startsWith(".") || img.endsWith(".png") || img.endsWith(".jpg") || img.endsWith(".webp"))) {
    return `<img src="${img}" alt="" class="${cls}">`;
  }
  return `<span class="inline-flex items-center justify-center bg-gray-100 text-gray-500 rounded-lg border border-gray-200 text-sm shrink-0 ${cls}">${img || "📦"}</span>`;
}

function showQueueSuccessModal({ item, assetTag, position, estimate, onDone }) {
  let existingModal = document.getElementById("queue-success-modal");
  if (existingModal) existingModal.remove();

  const modal = document.createElement("div");
  modal.id = "queue-success-modal";
  modal.className = "fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4";
  modal.innerHTML = `
    <div class="bg-white rounded-3xl max-w-md w-full shadow-2xl border border-gray-100 overflow-hidden transform transition-all p-6 space-y-4">
      <div class="text-center">
        <div class="w-14 h-14 bg-amber-100 text-amber-600 rounded-2xl flex items-center justify-center text-3xl mx-auto mb-3 shadow-inner">
          ⏳
        </div>
        <h3 class="text-lg font-bold text-gray-900">จองคิวสำเร็จ!</h3>
        <p class="text-xs text-gray-500 mt-1">คุณได้เข้าสู่คิวการยืมเรียบร้อยแล้ว</p>
      </div>

      <div class="bg-gray-50 rounded-2xl p-4 border border-gray-200/80 space-y-3">
        <div class="flex items-center gap-3">
          ${itemThumbHtml(item?.image, "w-12 h-12 rounded-xl object-cover border border-gray-200 shrink-0")}
          <div class="flex-1 min-w-0">
            <h4 class="font-bold text-sm text-gray-900 truncate">${item?.name || 'สิ่งของ'}</h4>
            <div class="flex items-center gap-2 mt-0.5 flex-wrap">
              ${assetTag ? `<span class="bg-indigo-50 text-indigo-700 font-mono text-[11px] font-bold px-2 py-0.5 rounded border border-indigo-200">🏷️ ${assetTag}</span>` : ''}
              <span class="bg-blue-100 text-blue-800 text-xs font-semibold px-2.5 py-0.5 rounded-full">
                ลำดับคิวของคุณ: <span class="font-bold">ที่ ${position}</span>
              </span>
            </div>
          </div>
        </div>

        <!-- Estimated Date Highlight -->
        <div class="bg-white rounded-xl p-3 border border-blue-200 shadow-2xs">
          <div class="flex items-center gap-2 text-xs text-blue-900 font-semibold mb-1">
            <span class="text-base">📅</span>
            <span>ประมาณการวันที่คาดว่าจะได้ยืม:</span>
          </div>
          <div class="text-xl font-extrabold text-blue-700 ml-6 tracking-wide">
            ${estimate.dateFormatted}
          </div>
          <div class="text-[11px] text-gray-600 mt-1.5 ml-6 leading-relaxed">
            ${estimate.isSpecialLongBorrow ? '<div class="inline-flex items-center gap-1 font-semibold text-amber-800 bg-amber-100 px-2 py-0.5 rounded-md mb-1 text-[11px]">⚠️ ผู้ยืมปัจจุบันขอยืมนานพิเศษ</div><br>' : ''}
            <span>${estimate.reasonNote}</span>
          </div>
        </div>

        <p class="text-[11px] text-gray-400 text-center leading-tight">
          * วันที่ดังกล่าวเป็นเพียงการประมาณการเบื้องต้น หากผู้ยืมส่งคืนก่อนหรือหลังกำหนด ระบบจะอัปเดตสถานะและแจ้งเตือนคุณทันทีที่ของพร้อมยืม
        </p>
      </div>

      <div class="flex flex-col sm:flex-row gap-2 pt-1">
        <button id="qsm-btn-view" class="flex-1 bg-blue-600 hover:bg-blue-700 active:scale-[0.98] text-white font-semibold text-xs py-3 px-4 rounded-xl shadow-sm transition-all cursor-pointer text-center">
          📋 ไปที่หน้ารายการคิวของฉัน
        </button>
        <button id="qsm-btn-close" class="bg-gray-100 hover:bg-gray-200 text-gray-700 font-semibold text-xs py-3 px-4 rounded-xl transition-all cursor-pointer text-center">
          ตกลง / ปิด
        </button>
      </div>
    </div>
  `;

  document.body.appendChild(modal);

  document.getElementById("qsm-btn-view").onclick = () => {
    modal.remove();
    navigate("queue-list");
  };
  document.getElementById("qsm-btn-close").onclick = () => {
    modal.remove();
    if (typeof onDone === "function") onDone();
  };
}

/* -------------------- ฟังก์ชันจัดการคิวและเคลียร์คิวอัตโนมัติ (UC-10) -------------------- */
function cancelQueuesForItem(itemId, assetTag, reason = "สิ่งของชำรุดหรือถูกปรับสถานะ") {
  let queues = db("queue") || [];
  let updated = false;
  queues.forEach(q => {
    const qItemId = q.equipment_id || q.durable_material_id || q.item_id;
    const match = assetTag 
      ? (q.asset_tag === assetTag) 
      : (itemId && Number(qItemId) === Number(itemId));
    if (match && (isActiveQueue(q) || isHoldingQueue(q))) {
      q.status = "CANCELLED";
      q.cancelled_at = new Date().toISOString();
      q.cancel_reason = reason;
      updated = true;
    }
  });
  if (updated) {
    dbSave("queue", queues);
  }
  return updated;
}

function promoteNextInQueue(currentQ, allQueues) {
  const targetItemId = currentQ.equipment_id || currentQ.durable_material_id || currentQ.item_id;
  const nextQ = allQueues.find(x => 
    x.status === "WAITING" &&
    (currentQ.asset_tag 
      ? (x.asset_tag === currentQ.asset_tag) 
      : ((x.equipment_id || x.durable_material_id || x.item_id) === targetItemId && !x.asset_tag))
  );
  if (nextQ) {
    nextQ.status = "NOTIFIED";
    nextQ.notified_at = new Date().toISOString();
    return nextQ;
  }
  return null;
}

/* คิว (UC-10)
 * รอคิวอยู่ = WAITING / NOTIFIED (ใช้นับลำดับและกันจองซ้ำ)
 * ถือสิทธิ์อยู่ = NOTIFIED หรือ CLAIMED ที่ยังไม่ส่งคำขอ (ยืมได้เฉพาะเจ้าของ ภายใน 24 ชม. นับจาก notified_at)
 * claim_used เป็นตัวช่วยของ mockup เท่านั้น ระบบจริงตรวจจาก BORROW_REQUEST ที่ส่งหลัง notified_at */
function isActiveQueue(q) {
  return q.status === "WAITING" || q.status === "NOTIFIED";
}

function isHoldingQueue(q) {
  return q.status === "NOTIFIED" || (q.status === "CLAIMED" && !q.claim_used);
}

function sameQueueUnit(q, itemId, assetTag) {
  return (q.equipment_id || q.item_id) === itemId && (!assetTag || !q.asset_tag || q.asset_tag === assetTag);
}

function expireNotifiedQueues() {
  const all = db("queue") || [];
  const expired = [];
  all.forEach(q => {
    if (isHoldingQueue(q) && q.notified_at && Date.now() >= new Date(q.notified_at).getTime() + 24 * 3600 * 1000) {
      q.status = "EXPIRED";
      q.expired_at = new Date().toISOString();
      expired.push(q);
      promoteNextInQueue(q, all);
    }
  });
  if (expired.length) dbSave("queue", all);
  return expired;
}

function isReservedForOther(itemId, assetTag) {
  expireNotifiedQueues();
  const me = currentUserId();
  return (db("queue") || []).some(q =>
    isHoldingQueue(q) && sameQueueUnit(q, itemId, assetTag) && (q.user_id || q.student_id) !== me);
}

/* แจ้งถึงคิวได้เมื่อของว่างจริง: ไม่มีใครถือสิทธิ์ และไม่มีคำขอของชิ้นนี้รอตรวจ */
function canNotifyQueue(q) {
  const itemId = q.equipment_id || q.item_id;
  const unit = (db("units") || []).find(u => u.asset_tag === q.asset_tag);
  if (!unit || unit.status !== "AVAILABLE") return false;
  if ((db("queue") || []).some(x => x.id !== q.id && isHoldingQueue(x) && sameQueueUnit(x, itemId, q.asset_tag))) return false;
  return !(db("requests") || []).some(r => r.status === "PENDING" && (r.items || []).some(it => it.asset_tag === q.asset_tag));
}

/* ส่งคำขอแล้ว = สิทธิ์คิวของครุภัณฑ์ชิ้นนั้นถูกใช้ */
function useQueueClaims(cart) {
  const me = currentUserId();
  const all = db("queue") || [];
  all.forEach(q => {
    if (isHoldingQueue(q) && (q.user_id || q.student_id) === me && cart.some(c => c.asset_tag && c.asset_tag === q.asset_tag)) {
      q.status = "CLAIMED";
      q.claim_used = true;
    }
  });
  dbSave("queue", all);
}

const RESERVED_LABEL = "กันไว้ให้ผู้ถึงคิว";

/* รายการในตะกร้าที่ส่งคำขอไม่ได้ (ถูกยืม ชำรุด กันไว้ให้คนอื่น หรือจำนวนไม่พอ) */
function isCartEntryUnavailable(c) {
  const item = itemById(c.item_id);
  if (!item) return false;
  if (item.type === "equipment") {
    const u = c.asset_tag ? (db("units") || []).find(x => x.asset_tag === c.asset_tag) : null;
    if (u && (u.status === "BORROWED" || u.status === "DAMAGED")) return true;
    return isReservedForOther(item.id, c.asset_tag);
  }
  if (item.type === "durable_material" && item.base_status && item.base_status !== "พร้อมให้ยืม") return true;
  return item.qty_available <= 0 || c.qty > item.qty_available;
}

const MENU = {
  student: [
    { key: "request-list", label: "หน้าหลัก", icon: "🏠" },
    { key: "profile", label: "โปรไฟล์ส่วนตัว", icon: "👤" },
    { key: "item-list", label: "รายการวัสดุ/ครุภัณฑ์", icon: "📋" },
    { key: "cart", label: "ตะกร้า", icon: "🛒" },
    { key: "queue-list", label: "คิวของฉัน", icon: "⏳" },
    { key: "history", label: "ประวัติการยืม", icon: "📜" },
    { key: "report-damage", label: "แจ้งอุปกรณ์ชำรุด", icon: "🛠️" },
    { key: "suggestion", label: "เสนอแนะสิ่งของ", icon: "💡" },
  ],
  staff: [
    { key: "staff-dashboard", label: "แดชบอร์ด", icon: "📊" },
    { key: "profile", label: "โปรไฟล์ส่วนตัว", icon: "👤" },
    { group: "การยืม-คืน" },
    { key: "pending-requests", label: "คำขอรออนุมัติ", icon: "✅" },
    { key: "borrowing", label: "กำลังยืม", icon: "📤" },
    { key: "return-list", label: "รับคืนครุภัณฑ์", icon: "↩️" },
    { key: "all-history", label: "ประวัติทั้งระบบ", icon: "📜" },
    { key: "fines", label: "ค่าปรับและค่าชดใช้", icon: "💰" },
    { group: "คลังสิ่งของ" },
    { key: "item-overview", label: "จัดการคลังสิ่งของ", icon: "📦" },
    { key: "damaged-equipment", label: "ครุภัณฑ์เสียหาย", icon: "⚠️" },
    { key: "suggestion-review", label: "คำเสนอแนะสิ่งของ", icon: "💡" },
    { group: "ผู้ใช้" },
    { key: "student-list", label: "รายชื่อผู้ยืม", icon: "👤" },
  ],
  admin: [
    { key: "user-list", label: "จัดการบัญชีและสิทธิ์ผู้ใช้", icon: "👥" },
    { key: "item-overview", label: "จัดการคลังสิ่งของ", icon: "📦" },
    { key: "staff-requests", label: "คำขอสิทธิ์เจ้าหน้าที่", icon: "📨" },
    { key: "all-history", label: "ประวัติการยืม-คืนทั้งระบบ", icon: "📜" },
  ],
};
const ROLE_LABEL = { student: "ผู้ยืม", staff: "เจ้าหน้าที่", admin: "ผู้ดูแลระบบ" };
const HOME_PAGE = { student: "request-list", staff: "staff-dashboard", admin: "user-list" };

window.currentPageKey = window.currentPageKey || null;
window.currentParams = window.currentParams || {};

/* ----------------------------------------------------------------------------
 * navigate() — ใช้เรียกจากภายในหน้า pages/*.html เท่านั้น
 * ---------------------------------------------------------------------------- */
function navigate(pageKey, params = {}) {
  window.currentParams = params || {};
  const qs = params && Object.keys(params).length ? "?" + new URLSearchParams(params).toString() : "";
  const cacheBuster = (qs ? "&" : "?") + "v=" + Date.now();
  window.location.href = "page-" + pageKey + ".html" + qs + cacheBuster;
}

/* ----------------------------------------------------------------------------
 * Auth guard ระดับหน้า — ทำงานเฉพาะไฟล์ pages/page-<key>.html (ไม่ทำงานใน index.html)
 * ถ้ายังไม่ล็อกอินและพยายามเปิดหน้าที่ไม่ใช่ login/onboarding โดยตรง → เด้งกลับ login
 * ---------------------------------------------------------------------------- */
(function enforcePageAuthGuard() {
  const m = location.pathname.match(/\/page-([a-zA-Z0-9_-]+)\.html$/);
  if (!m) return;
  const pageKey = m[1];
  if (pageKey !== "login" && pageKey !== "onboarding" && !getRole()) {
    window.location.href = "page-login.html";
    return;
  }
  // ขอสิทธิ์เจ้าหน้าที่ตอนสมัครแล้วยังรอพิจารณา (UC-39) → เข้าได้เฉพาะหน้ารอยืนยันสิทธิ์ (ผู้ยืมที่ขอจากโปรไฟล์ไม่ถูกกัน)
  if (getRole() === "student" && !["login", "onboarding", "staff-waiting"].includes(pageKey)) {
    const stu = currentStudent();
    if (stu && stu.staff_request_at_signup && (stu.staff_request_status || (stu.staff_requested ? "PENDING" : "")) === "PENDING") {
      window.location.href = "page-staff-waiting.html";
    }
  }
})();

/* ----------------------------------------------------------------------------
 * Data mapping: ป้าย <span class="map-tag">TABLE.column</span> ในหน้า pages/
 * สไตล์และการซ่อน/แสดงอยู่ที่นี่ที่เดียว · ปุ่มสลับอยู่ที่ footer ของ index.html
 * ---------------------------------------------------------------------------- */
function mapCalc(sources, note) {
  return `<span class="map-tag map-calc" title="${note}">${sources}</span>`;
}

function isMappingShown() {
  return localStorage.getItem(LS_PREFIX + "show_mapping") !== "0";
}

function applyMappingVisibility() {
  document.documentElement.classList.toggle("hide-mapping", !isMappingShown());
}

(function initMappingTags() {
  const style = document.createElement("style");
  style.textContent = `
    /* ป้ายเล็กวางในบรรทัด ไม่ทับข้อมูล · ชื่อยาวในช่องแคบตัดขึ้นบรรทัดใหม่ได้ */
    .map-tag { display: inline-block; flex-shrink: 0; margin-left: 2px; padding: 0 2px; border: 1px solid #f0abfc; border-radius: 3px; background: #fdf4ff; color: #a21caf; font-family: 'IBM Plex Mono', monospace !important; font-size: 9px; font-weight: 500; line-height: 11px; letter-spacing: 0; text-transform: none; text-decoration: none; white-space: nowrap; vertical-align: middle; }
    /* แถวแบบ flex ที่มีป้ายให้ตัดขึ้นบรรทัดใหม่ได้ แทนการบีบข้อความ */
    html:not(.hide-mapping) :is(.flex, .inline-flex):not(.flex-col):has(> .map-tag) { flex-wrap: wrap; row-gap: 2px; max-width: 100%; }
    /* ข้อความที่ถูกตัดด้วย ... ต้องคลี่ออกตอนแสดง mapping ไม่งั้นป้ายถูกตัดหาย */
    html:not(.hide-mapping) .truncate:has(> .map-tag) { white-space: normal; overflow: visible; }
    /* ค่าที่คำนวณ (ไม่มีคอลัมน์เก็บตรงๆ): สีส้ม บอกว่าคำนวณจากคอลัมน์ไหน ชี้เมาส์ดูเงื่อนไข */
    .map-tag.map-calc { border-color: #fdba74; background: #fff7ed; color: #c2410c; white-space: normal; text-align: left; cursor: help; }
    .map-tag.map-calc::before { content: "∑ "; }
    .hide-mapping .map-tag { display: none !important; }
  `;
  document.head.appendChild(style);
  applyMappingVisibility();
  window.addEventListener("message", (ev) => {
    if (ev.data && ev.data.type === "yuemdee-mapping") applyMappingVisibility();
  });
})();
