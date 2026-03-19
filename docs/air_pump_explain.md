# 📖 อธิบายโค้ด air_pump_nolog.py แบบละเอียดทุกบรรทัด

เอกสารนี้อธิบายการทำงานของโปรแกรมบริหารมือ (Hand Rehab)
เขียนให้เข้าใจง่าย เหมือนอธิบายให้เด็กประถมฟัง

---

# 🗺️ ภาพรวมระบบ

```
┌──────────────────────────────────────────────────────────┐
│                    โปรแกรมบริหารมือ                         │
│                                                          │
│  กล้อง Webcam ──→ MediaPipe (AI ตรวจมือ)                  │
│                                                          │
│  ESP32 ──→ FSR 5 นิ้ว (เซ็นเซอร์แรงกด)                   │
│       ──→ ปั๊มลม 2 ตัว (เติมลม/ดูดลม)                     │
│       ──→ เซอร์โว 2 ตัว (หมุนกล้องตามมือ)                 │
│                                                          │
│  มี 2 โหมด:                                               │
│     [1] Training Mode = ฝึกแบ-กำมือ ตามเวลา               │
│     [2] Game Mode     = เล่นเกมจับตัวตุ๋น                  │
└──────────────────────────────────────────────────────────┘
```

---

# 🔄 Flow การทำงาน (ลำดับขั้นตอน)

```
เริ่มโปรแกรม
     │
     ▼
① เปิด Serial เชื่อมต่อ ESP32
② เปิดกล้อง Webcam
③ เปิด MediaPipe (AI ตรวจมือ)
     │
     ▼
┌─── MODE_SELECT ───┐
│ เลือกโหมด:        │
│ [1] Training      │
│ [2] Game          │
└─────┬─────────────┘
      │
      ▼
┌─── HAND_SELECT ───┐
│ เลือกวิธีใช้:      │
│ [A] ถุงมือ+ปั๊มลม  │
│ [B] มือเปล่า       │
└─────┬─────────────┘
      │
      ├── Training ──→ TRAINING_SETTINGS ──→ CAL_OPEN ──→ CAL_FIST ──→ ฝึก
      │
      └── Game ──→ CAL_OPEN ──→ CAL_FIST ──→ เล่นเกม
```

---

# 📦 ส่วนที่ 1: นำเข้าไลบรารี (บรรทัด 1-5)

```python
import cv2          # ไลบรารีกล้อง + วาดภาพ (OpenCV)
import mediapipe    # ไลบรารี AI ตรวจจับมือ (Google)
import serial       # ไลบรารีสื่อสารกับ ESP32 ผ่านสาย USB
import time         # ไลบรารีจับเวลา
import random       # ไลบรารีสุ่มตัวเลข (ใช้ในเกม)
import math         # ไลบรารีคำนวณ (มุม, ระยะทาง)
```

**ทำไมต้องใช้?**

- `cv2` = อ่านภาพจากกล้อง + วาดตัวอักษร/วงกลม/สี่เหลี่ยมบนจอ
- `mediapipe` = AI ที่มองภาพแล้วบอกว่า "มือตรงไหน นิ้วแบหรือกำ"
- `serial` = ส่งคำสั่ง "เติมลม" "ดูดลม" ไปให้ ESP32
- `time` = จับเวลาค้างท่า, นับถอยหลัง
- `random` = สุ่มตำแหน่งตัวตุ๋นในเกม
- `math` = คำนวณมุมนิ้ว (ROM) และระยะทาง (เกม)

---

# ⚙️ ส่วนที่ 2: ตั้งค่า (บรรทัด 7-24)

```python
SERIAL_PORT = "/dev/cu.usbserial-0001"  # ชื่อสาย USB ที่ต่อ ESP32
BAUD_RATE = 115200                      # ความเร็วสื่อสาร (ต้องตรงกับ ESP32)

HOLD_TIME = 5           # ค้างท่ากี่วินาที (เช่น แบมือค้างไว้ 5 วิ)
REPS_PER_SET = 10       # ทำกี่ครั้งต่อเซต
TOTAL_SETS = 3          # ทำกี่เซต
REST_BETWEEN_SETS = 15  # พักระหว่างเซตกี่วินาที

GAME_DURATION = 60      # เวลาเล่นเกม (วินาที)
CATCH_RADIUS = 80       # ระยะจับตัวตุ๋น (พิกเซล)
COMBO_TIMEOUT = 3.0     # ถ้าจับภายใน 3 วิ = combo ต่อเนื่อง

IDLE_DEFLATE = 50       # ความเร็วดูดลมตอนว่าง
IDLE_INFLATE = 80       # ความเร็วเติมลมตอนว่าง
FIST_THRESHOLD = 120    # ค่าแรงกดขั้นต่ำที่นับว่า "กำมือ" (Calibrate จะคำนวณใหม่)
CAL_DURATION = 3        # เวลา Calibrate กี่วินาที
FSR_TO_GRAM = 4.9       # ตัวคูณแปลงค่า ADC → กรัม
```

---

# 🔌 ส่วนที่ 3: เชื่อมต่อ ESP32 (บรรทัด 26-36)

```python
ser = None              # ตัวแปรเก็บการเชื่อมต่อ Serial
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)       # รอ 2 วินาทีให้ ESP32 เริ่มทำงาน
    print("Serial OK")
except:
    print("No Serial (Demo Mode)")  # ถ้าต่อไม่ได้ ก็ทำงานแบบไม่มี ESP32
```

**ทำไมต้องรอ 2 วินาที?**
เพราะ ESP32 จะ reboot (เริ่มใหม่) ทุกครั้งที่เปิด Serial
ต้องรอให้มันพร้อมก่อนถึงจะส่งคำสั่งได้

---

# 📊 ส่วนที่ 4: ตัวแปรทั้งหมด (บรรทัด 38-87)

## ตัวแปร FSR (เซ็นเซอร์แรงกด)

```python
fsr_pinky = 0                       # ค่า FSR นิ้วก้อย
fsr_all = [0, 0, 0, 0, 0]          # ค่า FSR ทั้ง 5 นิ้ว [โป้ง, ชี้, กลาง, นาง, ก้อย]
fsr_baseline = 0                    # ค่าตอนไม่กด (ค่าฐาน) ของนิ้วก้อย
fsr_baselines = [0, 0, 0, 0, 0]    # ค่าฐานทั้ง 5 นิ้ว
```

## ตัวแปรสถานะ (state)

```python
state = "MODE_SELECT"    # สถานะปัจจุบัน (เริ่มที่หน้าเลือกโหมด)
game_mode = ""           # โหมดที่เลือก: "TRAINING" หรือ "GAME"
use_glove = True         # ใช้ถุงมือหรือมือเปล่า
```

## ตัวแปร Training

```python
current_set = 1          # เซตที่กำลังทำ
current_rep = 0          # ครั้งที่กำลังทำ (ในเซตนี้)
current_phase = "OPEN"   # ท่าปัจจุบัน: "OPEN" (แบมือ) หรือ "CLOSE" (กำมือ)
total_reps_done = 0      # จำนวนครั้งทั้งหมดที่ทำสำเร็จ
session_start_time = None # เวลาที่เริ่มฝึก
step_start_time = None   # เวลาที่เริ่มค้างท่า
```

## ตัวแปร Game

```python
char_x = 0               # ตำแหน่ง X ของตัวตุ๋น
char_y = 0               # ตำแหน่ง Y ของตัวตุ๋น
game_score = 0            # คะแนน
game_combo = 0            # คอมโบปัจจุบัน
total_catches = 0         # จำนวนครั้งที่จับได้
```

## ตัวแปร Metrics (ข้อมูลสรุปผล)

```python
metrics_reaction_times = []              # เวลาตอบสนองแต่ละรอบ
metrics_max_forces = []                  # แรงกดสูงสุดแต่ละรอบ
metrics_hold_durations = []              # เวลาค้างท่าแต่ละรอบ
metrics_finger_forces = [[], [], [], [], []]  # แรงกดแต่ละนิ้ว
metrics_rom_open = []                    # มุมนิ้วตอนแบ (องศา)
metrics_rom_close = []                   # มุมนิ้วตอนกำ (องศา)
metrics_phase_times = []                 # เวลาเปลี่ยนท่า (วินาที)
```

---

# 🔧 ส่วนที่ 5: ฟังก์ชัน (เครื่องมือ) — อธิบายละเอียดทุกบรรทัด

---

## 5.1 read_fsr() — อ่านค่าเซ็นเซอร์แรงกด

### 🌟 ภาพรวม (อธิบายง่ายๆ)

ลองนึกว่า ESP32 เหมือน **เพื่อนที่ส่ง SMS มาบอกว่ากดนิ้วแรงแค่ไหน** ทุก 50 มิลลิวินาที
ฟังก์ชันนี้ไปเปิดกล่อง SMS แล้วอ่านข้อมูลล่าสุด

- **เรียกเมื่อไหร่:** ทุกเฟรม (~25 ครั้ง/วินาที) ตลอดเวลาที่ฝึกหรือเล่นเกม
- **ทำไมต้องใช้:** เซ็นเซอร์บอกว่า "ผู้ใช้กดนิ้วแรงแค่ไหน" → ใช้ตรวจว่ากำมือหรือยัง

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def read_fsr():                                    # สร้างฟังก์ชันชื่อ read_fsr
    global fsr_pinky, fsr_all                      # บอกว่าจะใช้ตัวแปรที่อยู่ข้างนอกฟังก์ชัน
                                                   # (ไม่งั้น Python จะสร้างตัวแปรใหม่ข้างใน ข้างนอกไม่เปลี่ยน)
    count = 0                                      # นับจำนวนครั้งที่อ่านข้อมูล (เริ่มที่ 0)
    try:                                           # "ลองทำ" ถ้าเกิดข้อผิดพลาดจะไม่พัง
        while ser and ser.in_waiting > 0 and count < 10:
        # ↑ วนลูปถ้า: (1) ต่อ Serial อยู่ (2) มี SMS รอ (3) อ่านไม่เกิน 10 ครั้ง
        # ทำไมจำกัด 10? → ถ้า SMS เยอะมาก วนอ่านไม่จบ กล้องจะค้าง!

            line = ser.readline().decode(errors="ignore").strip()
            # ↑ ser.readline() = อ่าน 1 บรรทัด (เช่น "1023,530,440,520,1023\n")
            # ↑ .decode()      = แปลงจาก bytes เป็นข้อความ
            # ↑ .strip()       = ลบ \n ออก → "1023,530,440,520,1023"

            parts = line.split(",")                # แยกด้วยเครื่องหมาย ,
                                                   # → ["1023", "530", "440", "520", "1023"]

            if len(parts) == 5:                    # ตรวจว่าได้ 5 ค่าพอดี (5 นิ้ว)
                values = []                        # สร้างลิสต์ว่าง
                for x in parts:                    # วนทีละค่า: "1023", "530", ...
                    values.append(int(x))          # แปลงเป็นตัวเลข แล้วเพิ่มเข้าลิสต์
                                                   # → [1023, 530, 440, 520, 1023]
                fsr_all = values                   # เก็บค่า 5 นิ้ว [โป้ง, ชี้, กลาง, นาง, ก้อย]
                fsr_pinky = fsr_all[4]             # เก็บค่านิ้วก้อย (ตัวที่ 5)
            count = count + 1                      # นับ +1
    except:                                        # ถ้าเกิดข้อผิดพลาด (เช่น สายหลุด)
        pass                                       # ไม่ทำอะไร ข้ามไปเลย
    return fsr_pinky                               # ส่งค่านิ้วก้อยกลับ
```

---

## 5.2 adc_to_g() — แปลงค่า ADC เป็นกรัม

### 🌟 ภาพรวม

เซ็นเซอร์ FSR อ่านค่าเป็น **ตัวเลข ADC (0-1023)** ซึ่งไม่มีหน่วย
ฟังก์ชันนี้แปลงตัวเลขนั้นเป็น **กรัม** เพื่อให้อ่านง่ายขึ้น — เหมือนแปลงหน่วยจาก "ฟุต" เป็น "เซนติเมตร"

- **เรียกเมื่อไหร่:** ตอนแสดงรายงานสรุป (REHABILITATION REPORT / GAME REPORT)
- **ทำไมต้องใช้:** "ค่า 200" ไม่มีความหมาย แต่ "980 กรัม" เข้าใจง่าย

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def adc_to_g(val):                                 # รับค่า ADC เข้ามา (เช่น 200)
    grams = int(val * FSR_TO_GRAM)                 # คูณด้วย 4.9 แล้วปัดเศษ
                                                   # เช่น 200 × 4.9 = 980.0 → 980
    return grams                                   # ส่งค่ากรัมกลับ (980)
```

---

## 5.3 send_pump() — ส่งคำสั่งปั๊มลม

### 🌟 ภาพรวม

เหมือน **รีโมทควบคุมปั๊มลม** — กดปุ่มเติมลม กดปุ่มดูดลม กดปุ่มหยุด
แต่มีกฎสำคัญ: **ถ้ากดปุ่มเดิมซ้ำ → ไม่ส่ง** (ป้องกัน Serial ล้น)

- **เรียกเมื่อไหร่:** ตอนต้องเติมลม, ดูดลม, หรือหยุดปั๊ม
- **คำสั่ง:** `"INFLATE,200"` = เติมลม, `"DEFLATE,255"` = ดูดลม, `"STOP,0"` = หยุด

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def send_pump(cmd):                                # รับคำสั่ง เช่น "INFLATE,200"
    global last_pump_cmd                           # ใช้ตัวแปร last_pump_cmd ข้างนอก
    if cmd == last_pump_cmd:                       # ถ้าคำสั่งเดิม (เช่น ส่ง INFLATE,200 ซ้ำ)
        return                                     # ออกเลย ไม่ทำอะไร (ส่งซ้ำไม่มีประโยชน์)
    last_pump_cmd = cmd                            # จำคำสั่งใหม่ไว้
    if use_glove and ser:                          # ถ้าใช้ถุงมือ + ต่อ Serial อยู่
        try:                                       # ลองส่ง
            ser.write((cmd + "\n").encode())        # แปลง "INFLATE,200\n" เป็น bytes แล้วส่ง
        except:                                    # ถ้าส่งไม่ได้ (สายหลุด)
            pass                                   # ข้ามไป ไม่ให้โปรแกรมพัง
```

---

## 5.4 send_servo() — ส่งคำสั่งเซอร์โว

### 🌟 ภาพรวม

เหมือน **หมุนหัวกล้องวงจรปิด** — หมุนตามมือผู้ใช้ซ้าย-ขวา, ขึ้น-ลง
ใช้เซอร์โว 2 ตัว: PAN = ซ้าย/ขวา, TILT = ขึ้น/ลง
มุม 90° = ตรงกลาง (หยุดหมุน)

- **เรียกเมื่อไหร่:** ทุกเฟรมที่ MediaPipe เจอมือ (ยกเว้น CLOSE+ถุงมือ → เซอร์โวหยุด)

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def send_servo(cmd):                               # รับคำสั่ง เช่น "PAN,120"
    global last_servo_cmd                          # ใช้ตัวแปรข้างนอก
    if cmd == last_servo_cmd:                      # คำสั่งเดิม → ไม่ส่งซ้ำ
        return
    last_servo_cmd = cmd                           # จำคำสั่งใหม่
    if ser:                                        # ถ้าต่อ Serial อยู่
                                                   # (ส่งเซอร์โวเสมอ ไม่ว่าถุงมือหรือไม่)
        try:
            ser.write((cmd + "\n").encode())        # ส่ง "PAN,120\n" ไป ESP32
        except:
            pass
```

---

## 5.5 finger_curl_angle() — คำนวณมุมนิ้ว (ROM)

### 🌟 ภาพรวม

ลองนึกว่า **นิ้วมือเหมือนไม้บรรทัดที่พับได้** ถ้าเหยียดตรง = 180° ถ้างอ = มุมน้อยลง
ฟังก์ชันนี้วัดว่า "นิ้วงอแค่ไหน" โดยดูจุด 3 จุด: **โคนนิ้ว → ข้อนิ้ว → ปลายนิ้ว**

```
นิ้วเหยียด (180°):     นิ้วงอ (90°):
โคน ── ข้อ ── ปลาย    โคน ── ข้อ
                              │
                             ปลาย
```

- **เรียกเมื่อไหร่:** ทุกเฟรมที่เจอมือ (Training) → เก็บค่า ROM
- **ทำไมต้องใช้:** วัด Range of Motion ว่าผู้ป่วยเหยียด-งอได้กี่องศา

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def finger_curl_angle(hand):                       # รับข้อมูลมือจาก MediaPipe
    angles = []                                    # ลิสต์เก็บมุมของแต่ละนิ้ว
    finger_ids = [(5,6,8), (9,10,12), (13,14,16), (17,18,20)]
    # ↑ 4 นิ้ว (ชี้, กลาง, นาง, ก้อย) — แต่ละตัว = (โคน, ข้อ, ปลาย)
    # ↑ เลข 5,6,8 = จุดนิ้วชี้ ตาม MediaPipe (ดูแผนที่จุด 21 จุด)

    for mcp, pip, tip in finger_ids:               # วน 4 นิ้ว
        a = hand.landmark[mcp]                     # จุดโคนนิ้ว (เช่น จุด 5)
        b = hand.landmark[pip]                     # จุดข้อนิ้ว (เช่น จุด 6) ← จุดกลาง
        c = hand.landmark[tip]                     # จุดปลายนิ้ว (เช่น จุด 8)

        ba = (a.x - b.x, a.y - b.y)               # เวกเตอร์จาก ข้อ → โคน
        bc = (c.x - b.x, c.y - b.y)               # เวกเตอร์จาก ข้อ → ปลาย

        dot = ba[0]*bc[0] + ba[1]*bc[1]            # dot product = วัดความสัมพันธ์ทิศทาง
        mag_ba = max(0.001, math.sqrt(ba[0]**2 + ba[1]**2))  # ความยาว ba
        mag_bc = max(0.001, math.sqrt(bc[0]**2 + bc[1]**2))  # ความยาว bc
        # ↑ max(0.001, ...) = ป้องกันหาร 0 (ถ้าจุดทับกัน)

        cos_angle = max(-1, min(1, dot / (mag_ba * mag_bc)))  # cos ของมุม
        # ↑ max(-1, min(1, ...)) = ป้องกันค่าเกินขอบเขต

        angles.append(math.degrees(math.acos(cos_angle)))
        # ↑ math.acos = หามุมจาก cos
        # ↑ math.degrees = แปลง radian → องศา

    return round(sum(angles) / len(angles), 1)     # เฉลี่ย 4 นิ้ว ปัดทศนิยม 1 ตำแหน่ง
    # เช่น [170.5, 165.2, 168.0, 160.3] → เฉลี่ย = 166.0°
```

---

## 5.6 check_hand_open() — ตรวจว่ามือแบหรือกำ

### 🌟 ภาพรวม

เหมือน **นับนิ้ว** — ถ้ายกนิ้วตั้งขึ้น ≥ 3 นิ้ว = "มือแบ" ✋
ถ้ายกไม่ถึง 3 นิ้ว = "กำมือ" ✊

**หลักการ:**

- **นิ้วชี้-ก้อย:** ถ้าปลายนิ้ว **สูงกว่า** ข้อนิ้ว (y น้อยกว่า) = เหยียด
- **นิ้วโป้ง:** ชี้ออกข้าง ดังนั้นดู **แกน X** แทน (ซ้ายกว่าข้อ = เหยียด)

> 💡 ทำไม y น้อยกว่า = สูงกว่า? เพราะในภาพ y=0 อยู่ **บนสุด** y=480 อยู่ **ล่างสุด** (กลับกับที่เราคุ้น!)

- **เรียกเมื่อไหร่:** ทุกเฟรมที่ MediaPipe เจอมือ
- **ทำไมต้องใช้:** ตรวจท่าแบมือใน Training + ตรวจกำมือใน Bare Hand Mode

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def check_hand_open(hand):                         # รับข้อมูลมือจาก MediaPipe
    count = 0                                      # นับนิ้วที่เหยียด (เริ่ม 0)

    # --- นิ้วโป้ง (เช็คแกน X เพราะชี้ออกข้าง) ---
    if hand.landmark[4].x < hand.landmark[3].x:    # ปลายนิ้ว(4) อยู่ซ้ายกว่าข้อ(3)?
        count = count + 1                          # ใช่ = เหยียดออก → นับ +1

    # --- นิ้วชี้ (เช็คแกน Y) ---
    if hand.landmark[8].y < hand.landmark[6].y:    # ปลาย(8) สูงกว่าข้อ(6)?
        count = count + 1                          # ↑ y น้อยกว่า = สูงกว่า

    # --- นิ้วกลาง ---
    if hand.landmark[12].y < hand.landmark[10].y:  # ปลาย(12) สูงกว่าข้อ(10)?
        count = count + 1

    # --- นิ้วนาง ---
    if hand.landmark[16].y < hand.landmark[14].y:  # ปลาย(16) สูงกว่าข้อ(14)?
        count = count + 1

    # --- นิ้วก้อย ---
    if hand.landmark[20].y < hand.landmark[18].y:  # ปลาย(20) สูงกว่าข้อ(18)?
        count = count + 1

    # --- ตัดสิน ---
    if count >= 3:                                 # เหยียด ≥ 3 นิ้ว?
        return True                                # มือแบ ✋
    else:
        return False                               # มือกำ ✊
```

---

## 5.7 start_training() — เริ่มฝึก

### 🌟 ภาพรวม

เหมือน **รีเซ็ตนาฬิกาจับเวลาก่อนวิ่ง** — ตั้งทุกอย่างกลับเป็นศูนย์
เคลียร์ข้อมูลเก่าทิ้ง เริ่มจับเวลาใหม่ เริ่มเซต 1 ท่าแบมือ

- **เรียกเมื่อไหร่:** กด Enter หน้าตั้งค่า / Calibrate เสร็จ (Training Mode)

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def start_training():
    global state, current_set, current_rep, current_phase
    global total_reps_done, session_start_time, step_start_time
    global metrics_phase_start, session_end_time
    # ↑ ประกาศตัวแปรภายนอกทั้งหมดที่จะเปลี่ยนค่า

    state = "WAITING"                              # สถานะ = รอทำท่า
    current_set = 1                                # เริ่มเซต 1
    current_rep = 0                                # ยังไม่ได้ทำสักครั้ง
    current_phase = "OPEN"                         # เริ่มด้วยท่าแบมือ
    total_reps_done = 0                            # นับรวม = 0
    session_start_time = time.time()               # จับเวลาเริ่มต้น
    session_end_time = 0                           # ยังไม่จบ (0 = ยังไม่เซ็ต)
    step_start_time = None                         # ยังไม่เริ่มค้างท่า

    # ล้างข้อมูลสถิติทั้งหมด เริ่มนับใหม่
    metrics_reaction_times.clear()                 # ล้างเวลาตอบสนอง
    metrics_max_forces.clear()                     # ล้างแรงกดสูงสุด
    metrics_hold_durations.clear()                 # ล้างเวลาค้างท่า
    for i in range(5):                             # วน 5 นิ้ว
        metrics_finger_forces[i].clear()           # ล้างแรงกดแต่ละนิ้ว
    metrics_rom_open.clear()                       # ล้างมุมตอนแบ
    metrics_rom_close.clear()                      # ล้างมุมตอนกำ
    metrics_phase_times.clear()                    # ล้างเวลาเปลี่ยนท่า
    metrics_phase_start = time.time()              # เริ่มจับเวลา phase แรก
```

---

## 5.8 start_game() — เริ่มเกม

### 🌟 ภาพรวม

เหมือน **กดปุ่ม New Game** — ตั้งคะแนน = 0, สุ่มตัวตุ๋นไว้บนจอ, เริ่มจับเวลา
ถ้าใช้ถุงมือ: เติมลมก่อน → อ่านค่า FSR 10 ครั้ง → คำนวณค่าฐานใหม่
(ต้อง recalibrate เพราะพอเติมลม ถุงมือพอง ค่า FSR เปลี่ยน)

- **เรียกเมื่อไหร่:** หลัง Calibrate เสร็จ (Game Mode) หรือเลือก Bare Hand

### 📝 อธิบายโค้ดทุกบรรทัด

```python
def start_game(w, h):                             # รับขนาดจอ (กว้าง, สูง)
    global state, game_score, game_combo, game_max_combo
    global total_catches, last_catch_time, catch_effect_time
    global was_gripping, game_start_time, char_x, char_y
    global fsr_baselines, fsr_baseline, last_pump_cmd

    state = "GAME_PLAYING"                         # เริ่มเล่นเกม!
    game_score = 0                                 # คะแนน = 0
    game_combo = 0                                 # คอมโบ = 0
    game_max_combo = 0                             # คอมโบสูงสุด = 0
    total_catches = 0                              # จำนวนจับได้ = 0
    last_catch_time = 0                            # ยังไม่เคยจับ
    catch_effect_time = 0                          # ยังไม่มี effect
    was_gripping = False                           # ยังไม่ได้กำมือ
    metrics_game_forces.clear()                    # ล้างข้อมูลแรงกด
    metrics_game_catch_times.clear()               # ล้างเวลาจับ
    metrics_game_scores.clear()                    # ล้างลำดับคะแนน

    # --- Recalibrate FSR (เฉพาะถุงมือ) ---
    if use_glove and ser:                          # ถ้าใช้ถุงมือ + ต่อ Serial
        last_pump_cmd = ""                         # ← รีเซ็ต (บังคับให้ส่งคำสั่งใหม่)
        send_pump("INFLATE," + str(IDLE_INFLATE))  # ← เรียก send_pump() เติมลม
        time.sleep(1.0)                            # รอ 1 วินาทีให้ลมเข้าเต็มถุงมือ

        # เก็บค่า FSR 10 ครั้ง เพื่อเฉลี่ย
        samples = [[], [], [], [], []]             # 5 ลิสต์ว่าง (5 นิ้ว)
        for i in range(10):                        # ทำ 10 ครั้ง
            time.sleep(0.05)                       # รอ 50ms
            read_fsr()                             # ← เรียก read_fsr() อ่านค่า
            for j in range(5):                     # วน 5 นิ้ว
                samples[j].append(fsr_all[j])      # เก็บตัวอย่างค่านิ้ว j

        # คำนวณเฉลี่ย → baseline ใหม่
        for j in range(5):                         # วน 5 นิ้ว
            total = 0
            for val in samples[j]:                 # รวมค่าทั้งหมด
                total = total + val
            fsr_baselines[j] = total // len(samples[j])  # เฉลี่ย (หารจำนวนเต็ม)
        fsr_baseline = fsr_baselines[4]            # ค่าฐานนิ้วก้อย
        print("Game baselines=" + str(fsr_baselines))

    game_start_time = time.time()                  # เริ่มจับเวลาเกม!
    char_x = random.randint(100, w - 100)          # สุ่มตำแหน่ง X ตัวตุ๋น (ห่างจากขอบ 100px)
    char_y = random.randint(150, h - 100)          # สุ่มตำแหน่ง Y ตัวตุ๋น
```

---

## 5.9 ฟังก์ชัน UI (วาดหน้าจอ)

### 🌟 ภาพรวม

ฟังก์ชันเหล่านี้คือ **เครื่องมือวาดรูป** — วาดข้อความ, แถบ progress, วงกลมจับเวลา, ตัวตุ๋น ฯลฯ
เหมือน **กล่องสี** ที่ดึงมาใช้ตอนต้องการวาดจอ

### 📝 อธิบายแต่ละฟังก์ชัน

```python
def txt(frame, text, y, size, color, thick=2):     # เขียนข้อความ "กลางจอ"
    h, w, _ = frame.shape                          # ดูขนาดภาพ (สูง, กว้าง)
    tw = cv2.getTextSize(text, ...)[0][0]          # วัดความกว้างข้อความ (พิกเซล)
    cv2.putText(frame, text, ((w-tw)//2, y), ...)  # วางตรงกลาง
    # ↑ x = (กว้างจอ - กว้างข้อความ) ÷ 2 = ตรงกลาง

def bar(frame, progress, y, color):                # วาด progress bar
    # 1. วาดกรอบสีเทา (เต็มแถบ)
    # 2. วาดสีทับตาม progress (เช่น 60% = เติมสี 60%)
    # 3. วาดขอบ
    # progress = 0.0-1.0 (0% ถึง 100%)

def arc(frame, cx, cy, r, progress, color):        # วาดวงกลมจับเวลา
    # 1. วาดวงกลมเทาเต็มวง (360°)
    # 2. วาดสีทับตาม progress (เช่น 50% = ครึ่งวง)
    # เริ่มจากด้านบน (-90°) วนตามเข็มนาฬิกา

def darken(frame, amt):                            # ทำพื้นหลังมืด
    # สร้างชั้นสีดำ → ผสมกับภาพจริง
    # amt = 0.7 → มืด 70%, เหลือภาพจริง 30%
    # ใช้ตอนแสดง overlay (หน้าเมนู, หน้าสรุป)

def footer(frame, text):                           # แถบข้อมูลด้านล่าง
    # วาดแถบสีเทาเข้มด้านล่างจอ → เขียนข้อความตรงกลาง
    # ใช้แสดง FSR, Force, Threshold ระหว่างฝึก

def draw_character(frame, x, y, s=40, happy=False):  # วาดตัวตุ๋น 🟢
    # 1. วาดวงกลมใหญ่ (ตัว) สีเขียวอ่อน
    # 2. วาดวงกลมเล็ก (ตา) 2 ข้าง สีดำ + จุดไฮไลท์ขาว
    # 3. วาดวงกลมเล็ก (แก้ม) 2 ข้าง สีชมพูอ่อน
    # 4. happy=True → ปากยิ้ม (ครึ่งวงกลม)
    #    happy=False → ปากปกติ (เส้นโค้ง)

def fmt_time(sec):                                 # แปลงวินาที → "นาที:วินาที"
    # เช่น 109 → "1:49"
    # นาที = 109 ÷ 60 = 1, วินาที = 109 % 60 = 49

def draw_btn(frame, y, text, color):               # วาดปุ่มกด
    # 1. วาดสี่เหลี่ยมสีเข้ม (พื้นปุ่ม)
    # 2. วาดขอบสีสว่าง
    # 3. เขียนข้อความตรงกลางปุ่ม
```

---

# 🎮 ส่วนที่ 6: สถานะทั้งหมด (State Machine)

โปรแกรมมี 13 สถานะ เปลี่ยนไปมาตามเงื่อนไข:

```
MODE_SELECT ──→ HAND_SELECT ──→ TRAINING_SETTINGS ──→ CAL_OPEN ──→ CAL_FIST
                                                                      │
                    ┌─────────────────────────────────────────────────┘
                    │
                    ├── Training: WAITING ⟷ HOLDING → RELEASING → RESTING → COMPLETE
                    │
                    └── Game: GAME_PLAYING → GAME_OVER
```

## 6.1 MODE_SELECT — หน้าเลือกโหมด

- แสดงปุ่ม [1] Training Mode [2] Game Mode
- กด 1 → ไป HAND_SELECT (เซต game_mode = "TRAINING")
- กด 2 → ไป HAND_SELECT (เซต game_mode = "GAME")

## 6.2 HAND_SELECT — หน้าเลือกถุงมือ/มือเปล่า

- แสดงปุ่ม [A] Glove [B] Bare Hand
- กด A → ใช้ถุงมือ → ไป TRAINING_SETTINGS (ถ้า training) หรือ CAL_OPEN (ถ้า game)
- กด B → มือเปล่า → ไป TRAINING_SETTINGS หรือเริ่มเกมเลย

## 6.3 TRAINING_SETTINGS — หน้าตั้งค่า Set/Rep

- แสดงค่าปัจจุบัน: Sets, Reps, Hold Time
- กด W/S = เพิ่ม/ลด Sets
- กด A/D = เพิ่ม/ลด Reps
- กด Z/X = เพิ่ม/ลด Hold Time
- กด R = ค่าแนะนำ (3×10×5s)
- กด Enter = เริ่ม (ไป Calibrate ถ้าใช้ถุงมือ)

## 6.4 CAL_OPEN — Calibrate แบมือ (3 วินาที)

- บอกผู้ใช้ "แบมือ" → เก็บค่า FSR ตอนไม่กด → ได้ค่าฐาน

## 6.5 CAL_FIST — Calibrate กำมือ (3 วินาที)

- บอกผู้ใช้ "กำมือ" → เก็บค่า FSR ตอนกด
- **คำนวณ threshold** = (ค่าต่างสูงสุดระหว่างแบ-กำ) ÷ 2
- เช่น แบ=500 กำ=800 → ต่าง=300 → threshold=150

## 6.6 WAITING — รอทำท่า (Training)

- แสดง "Please OPEN your hand" หรือ "Please CLOSE your fist"
- ถ้าทำท่าถูก → ไป HOLDING
- ถ้าท่ายังไม่ถูก:
  - ท่าแบมือ + ถุงมือ → ปั๊มเติมลมช่วยแบ
  - ท่ากำมือ + ถุงมือ → ปั๊มดูดลมช่วยกำ (ยิ่งห่างจาก threshold → ช่วยเยอะ)

## 6.7 HOLDING — ค้างท่า (Training)

- แสดงตัวนับถอยหลัง 5...4...3...2...1
- ถ้าทำผิดระหว่างค้าง → กลับไป WAITING
- ถ้าค้างครบเวลา (5 วิ):
  - ท่าแบมือ → เปลี่ยนเป็นท่ากำมือ (RELEASING ถ้าใช้ถุงมือ)
  - ท่ากำมือ → นับ rep +1 → ถ้าครบเซต → RESTING หรือ COMPLETE

## 6.8 RELEASING — ปล่อยลม (Training, เฉพาะถุงมือ)

- ดูดลมออก 2 วินาที
- หลังปล่อยลมเสร็จ → **Recalibrate** FSR (อ่านค่าใหม่ เป็นค่าฐานใหม่)
- → กลับไป WAITING

**ทำไมต้อง Recalibrate?**
ตอนเติมลม ถุงมือพอง → FSR โดนกดจากลม → ค่าเปลี่ยน
ต้องอ่านค่าใหม่หลังลมออก ไม่งั้นจะตรวจจับผิด

## 6.9 RESTING — พักระหว่างเซต (Training)

- แสดง "REST" + นับถอยหลัง 15 วินาที
- หมดเวลาพัก → ขึ้นเซตใหม่ → WAITING

## 6.10 COMPLETE — ฝึกเสร็จ (Training)

- แสดง **REHABILITATION REPORT**
- แบ่งเป็น 4 ส่วน:
  1. **Session Overview** = Sets, Reps, เวลา, อัตราสำเร็จ
  2. **Timing Analysis** = เวลาตอบสนอง, เวลาค้าง, ความเร็วกำ-แบ
  3. **Grip Force Analysis** = แรงกดสูงสุด/เฉลี่ย (กรัม), ความเหนื่อยล้า
  4. **Range of Motion** = มุมแบ/กำ (องศา)

## 6.11 GAME_PLAYING — เล่นเกม

- ตัวตุ๋นปรากฏบนจอ → เอามือไปจับ → กำมือเพื่อบีบ
- จับได้ = +คะแนน (combo ยิ่งเยอะ ยิ่งได้คะแนนมาก)
- หมดเวลา 60 วินาที → GAME_OVER

## 6.12 GAME_OVER — เกมจบ

- แสดง **GAME REPORT**
  1. **Performance** = คะแนน, จำนวนจับ, max combo
  2. **Timing** = เวลาเฉลี่ยต่อครั้ง, จำนวนจับ/นาที
  3. **Grip Analysis** = แรงกดสูงสุด/เฉลี่ย (กรัม)

---

# 🏋️ ส่วนที่ 7: Flow การฝึก (Training) แบบละเอียด

```
เริ่มฝึก
│
▼
เซต 1, ครั้งที่ 0, ท่า = "OPEN"
│
▼
┌──── Loop ทุกเฟรม (~25 ครั้ง/วิ) ──────────────────────┐
│                                                         │
│  ① อ่านภาพจากกล้อง                                      │
│  ② ส่งภาพให้ MediaPipe AI ตรวจมือ                        │
│  ③ อ่านค่า FSR จาก ESP32 (ถ้าใช้ถุงมือ)                  │
│                                                         │
│  ④ ตรวจท่า:                                              │
│     ท่า OPEN  → เช็คจากกล้อง (MediaPipe เห็นมือแบ?)      │
│     ท่า CLOSE → เช็คจาก FSR (แรงกด > threshold?)        │
│        (ถุงมือ: ปิดกล้องตอน CLOSE เพื่อกันมือคนอื่น)     │
│                                                         │
│  ⑤ State Machine:                                       │
│     WAITING → ทำถูก → HOLDING (เริ่มนับ 5 วิ)           │
│     HOLDING → ครบ 5 วิ → เปลี่ยนท่า                     │
│     HOLDING → ทำผิด → กลับ WAITING                      │
│                                                         │
│  ⑥ ปั๊มลมช่วย:                                          │
│     ท่า OPEN  → เติมลม (ช่วยแบมือ)                      │
│     ท่า CLOSE → ดูดลม (ช่วยกำมือ)                       │
│        - ยังกำไม่ถึง → ดูดแรง (ช่วยเยอะ)               │
│        - กำถึงแล้ว → ดูดเบาๆ (ประคองไว้)               │
│                                                         │
│  ⑦ เก็บข้อมูล Metrics:                                   │
│     - เวลาตอบสนอง, แรงกดสูงสุด, เวลาค้าง               │
│     - มุมนิ้ว (ROM), แรงกดแต่ละนิ้ว                      │
│                                                         │
│  ⑧ แสดง UI: ชื่อท่า, นับถอยหลัง, progress bar            │
│                                                         │
│  ⑨ กด 'q' = ออก                                         │
│                                                         │
└─────────────────────────────────────────────────────────┘
│
▼
ครบ reps × sets → แสดง REHABILITATION REPORT
```

---

# 🎮 ส่วนที่ 8: Flow เกม (Game Mode) แบบละเอียด

```
เริ่มเกม (60 วินาที)
│
▼
┌──── Loop ทุกเฟรม ──────────────────────────────────────┐
│                                                         │
│  ① ตัวตุ๋นอยู่บนจอ (สุ่มตำแหน่ง)                        │
│                                                         │
│  ② ผู้เล่นเอามือไปใกล้ตัวตุ๋น                            │
│     → ถ้าระยะ < 80 px = อยู่ในระยะจับ                   │
│                                                         │
│  ③ ผู้เล่นกำมือ (บีบตัวตุ๋น)                              │
│     → ตรวจจาก FSR (ถุงมือ) หรือ MediaPipe (มือเปล่า)   │
│                                                         │
│  ④ จับได้!                                               │
│     → คะแนน +combo                                      │
│     → combo +1 (ถ้าจับภายใน 3 วิ)                      │
│     → สุ่มตำแหน่งตัวตุ๋นใหม่                              │
│     → เติมลม (ช่วยแบมือเพื่อจับตัวถัดไป)                │
│                                                         │
│  ⑤ หมดเวลา 60 วิ → GAME_OVER                           │
│                                                         │
└─────────────────────────────────────────────────────────┘
│
▼
แสดง GAME REPORT
```

---

# 📐 ส่วนที่ 9: วิธีคำนวณ Metrics (ตัวชี้วัดเชิงปริมาณ)

## 9.1 Reaction Time (เวลาตอบสนอง)

```
เวลาที่เริ่มค้างท่า - เวลาที่เริ่มบอกให้ทำท่า = เวลาตอบสนอง
```

## 9.2 Grip Force (แรงกด)

```
แรงกด = |ค่า FSR ปัจจุบัน - ค่าฐาน| × 4.9 = กรัม
```

## 9.3 Fatigue Index (ดัชนีเหนื่อยล้า)

```
เฉลี่ยครึ่งแรก vs เฉลี่ยครึ่งหลัง
ถ้าครึ่งหลังแรงน้อยลง = เหนื่อย (ค่า +)
ถ้าครึ่งหลังแรงมากขึ้น = ไม่เหนื่อย (ค่า -)
```

## 9.4 ROM - Range of Motion (พิสัยการเคลื่อนไหว)

```
ROM Open  = มุมนิ้วเฉลี่ยตอนแบ (ใกล้ 180° = เหยียดตรง)
ROM Close = มุมนิ้วเฉลี่ยตอนกำ (น้อยลง = งอได้มาก)
ROM Range = |ROM Open - ROM Close| = ช่วงที่เคลื่อนได้
```

## 9.5 Open/Close Speed (ความเร็วกำ-แบ)

```
จับเวลาตั้งแต่เริ่มทำท่าจนเปลี่ยนท่า = เวลาเปลี่ยน phase
ค่ายิ่งน้อย = ทำได้เร็ว
```

---

# 🖥️ ส่วนที่ 10: ฟังก์ชัน UI (วาดหน้าจอ)

| ฟังก์ชัน           | หน้าที่                | เรียกตอน             |
| ------------------ | ---------------------- | -------------------- |
| `txt()`            | เขียนข้อความกลางจอ     | ทุกหน้า              |
| `bar()`            | วาด progress bar       | ตอนค้างท่า (HOLDING) |
| `arc()`            | วาดวงกลมนับเวลา        | ตอน Calibrate, พัก   |
| `darken()`         | ทำพื้นหลังมืด          | หน้าสรุป, หน้าเลือก  |
| `footer()`         | แถบข้อมูลด้านล่าง      | ระหว่างฝึก/เล่น      |
| `draw_character()` | วาดตัวตุ๋น             | เกม (GAME_PLAYING)   |
| `draw_btn()`       | วาดปุ่ม                | หน้าเลือกโหมด        |
| `fmt_time()`       | แปลงวินาที→นาที:วินาที | หน้าสรุป             |

---

# 🔚 ส่วนที่ 11: ปิดโปรแกรม (บรรทัดสุดท้าย)

```python
send_pump("STOP,0")          # หยุดปั๊มลม
send_servo("PAN,90")         # เซอร์โวกลับกลาง
send_servo("TILT,90")        # เซอร์โวกลับกลาง
if ser: ser.close()          # ปิดการเชื่อมต่อ Serial
cap.release()                # ปิดกล้อง
cv2.destroyAllWindows()      # ปิดหน้าต่างทั้งหมด
print("Done")                # แสดงว่าจบแล้ว
```

**ทำไมต้องหยุดปั๊มก่อนปิด?**
ถ้าไม่หยุด ปั๊มจะทำงานต่อแม้ปิดโปรแกรมแล้ว → อันตราย!

---

# 💻 ส่วนที่ 12: อธิบายโค้ดทุกบรรทัด

## บรรทัด 1-5: หัวโปรแกรม + นำเข้า

```python
# บรรทัด 1: อธิบายว่าโปรแกรมนี้คือ "โปรแกรมบริหารมือ"
# โปรแกรมบริหารมือ (Hand Rehab)

# บรรทัด 2-3: อธิบายว่ามี 2 โหมดและ 2 วิธีใช้
# [1] Training Mode  [2] Game Mode
# [A] Glove (pump)   [B] Bare Hand (camera only)

# บรรทัด 5: นำเข้าเครื่องมือทั้งหมดที่ต้องใช้
import cv2, mediapipe as mp, serial, time, random, math
# cv2       = กล้อง + วาดภาพบนจอ
# mediapipe = AI ตรวจมือ (Google สร้าง)
# serial    = สื่อสารกับ ESP32 ผ่าน USB
# time      = จับเวลา
# random    = สุ่มตัวเลข (ใช้ในเกม)
# math      = คำนวณมุม + ระยะทาง
```

## บรรทัด 7-24: ตั้งค่าคงที่

```python
# บรรทัด 8: ชื่อสาย USB ที่ต่อ ESP32 (พอร์ต)
SERIAL_PORT = "/dev/cu.usbserial-0001"

# บรรทัด 9: ความเร็วสื่อสาร (ต้องตรงกับ ESP32)
BAUD_RATE = 115200

# บรรทัด 11-14: ตั้งค่าการฝึก
HOLD_TIME = 5           # ค้างท่ากี่วินาที
REPS_PER_SET = 10       # ทำกี่ครั้งต่อ 1 เซต
TOTAL_SETS = 3          # ทำทั้งหมดกี่เซต
REST_BETWEEN_SETS = 15  # พักระหว่างเซตกี่วินาที

# บรรทัด 16-18: ตั้งค่าเกม
GAME_DURATION = 60      # เวลาเล่นเกม 60 วินาที
CATCH_RADIUS = 80       # ต้องเอามือไปใกล้ตัวตุ๋นภายใน 80 พิกเซล
COMBO_TIMEOUT = 3.0     # จับตัวถัดไปภายใน 3 วิ = คอมโบ

# บรรทัด 20-24: ตั้งค่าปั๊มและเซ็นเซอร์
IDLE_DEFLATE = 50       # ความเร็วดูดลมตอนว่าง (เบาๆ)
IDLE_INFLATE = 80       # ความเร็วเติมลมตอนว่าง
FIST_THRESHOLD = 120    # แรงกดขั้นต่ำที่นับว่า "กำมือ" (Calibrate จะคำนวณใหม่)
CAL_DURATION = 3        # Calibrate 3 วินาที
FSR_TO_GRAM = 4.9       # ตัวคูณแปลง ADC → กรัม
```

## บรรทัด 26-36: เชื่อมต่อ ESP32 + MediaPipe

```python
# บรรทัด 27: สร้างตัวแปรเก็บการเชื่อมต่อ (ยังว่างอยู่)
ser = None

# บรรทัด 28-33: ลองเชื่อมต่อ ESP32
try:
    # บรรทัด 29: เปิดสาย USB เชื่อมต่อ ESP32
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    # บรรทัด 30: รอ 2 วินาที (ESP32 กำลัง reboot)
    time.sleep(2)
    # บรรทัด 31: ต่อได้! แสดงข้อความ
    print("Serial OK")
except:
    # บรรทัด 33: ต่อไม่ได้ → ทำงานแบบไม่มี ESP32 (ทดสอบ)
    print("No Serial (Demo Mode)")

# บรรทัด 35-36: เตรียม AI ตรวจมือ
mp_hands = mp.solutions.hands       # เครื่องมือตรวจมือ
mp_draw = mp.solutions.drawing_utils # เครื่องมือวาดจุดมือบนจอ
```

## บรรทัด 38-87: ตัวแปรทั้งหมด

```python
# --- ตัวแปร FSR (เซ็นเซอร์แรงกด 5 นิ้ว) ---
fsr_pinky = 0                       # ค่านิ้วก้อย
fsr_all = [0, 0, 0, 0, 0]          # ค่า 5 นิ้ว [โป้ง, ชี้, กลาง, นาง, ก้อย]
fsr_baseline = 0                    # ค่าฐาน (ตอนไม่กด) นิ้วก้อย
fsr_baselines = [0, 0, 0, 0, 0]    # ค่าฐาน 5 นิ้ว

# --- สถานะโปรแกรม ---
state = "MODE_SELECT"    # สถานะเริ่มต้น = หน้าเลือกโหมด
game_mode = ""           # จะเป็น "TRAINING" หรือ "GAME"
use_glove = True         # ใช้ถุงมือ? True = ใช้, False = มือเปล่า

# --- Calibrate ---
cal_start_time = None    # เวลาเริ่ม calibrate
cal_open_values = []     # เก็บค่า FSR ตอนแบมือ
cal_fist_values = []     # เก็บค่า FSR ตอนกำมือ

# --- Training ---
current_set = 1          # เซตที่กำลังทำ (เริ่มเซต 1)
current_rep = 0          # ครั้งที่กำลังทำ (เริ่ม 0)
current_phase = "OPEN"   # ท่าปัจจุบัน: "OPEN" หรือ "CLOSE"
total_reps_done = 0      # รวมทั้งหมดที่ทำสำเร็จ
session_start_time = None # เวลาเริ่มฝึก
step_start_time = None   # เวลาเริ่มค้างท่า
last_correct_time = 0    # เวลาล่าสุดที่ทำท่าถูก (ใช้กับ grace period)

# --- Game ---
char_x = 0               # ตำแหน่ง X ตัวตุ๋นบนจอ
char_y = 0               # ตำแหน่ง Y ตัวตุ๋นบนจอ
hand_px = 0              # ตำแหน่ง X มือผู้เล่น (พิกเซล)
hand_py = 0              # ตำแหน่ง Y มือผู้เล่น (พิกเซล)
game_score = 0           # คะแนนเกม
game_combo = 0           # คอมโบปัจจุบัน
game_max_combo = 0       # คอมโบสูงสุดที่เคยทำได้
game_start_time = None   # เวลาเริ่มเกม
last_catch_time = 0      # เวลาที่จับตัวตุ๋นล่าสุด
catch_effect_time = 0    # เวลาแสดงเอฟเฟกต์จับได้
total_catches = 0        # จำนวนครั้งจับได้ทั้งหมด
was_gripping = False     # เฟรมก่อนกำมืออยู่ไหม? (ป้องกันนับซ้ำ)
pump_assist = True       # เปิดปั๊มช่วยไหม?

# --- Metrics (ข้อมูลสรุปผล) ---
metrics_reaction_times = []         # เวลาตอบสนองแต่ละรอบ (วินาที)
metrics_max_forces = []             # แรงกดสูงสุดแต่ละรอบ (ADC)
metrics_hold_durations = []         # เวลาค้างท่าสำเร็จแต่ละรอบ (วินาที)
metrics_rep_start_time = 0          # เวลาเริ่มรอบปัจจุบัน
metrics_current_max_force = 0       # แรงกดสูงสุดรอบปัจจุบัน
metrics_game_forces = []            # แรงกดทุกครั้งที่จับได้ (เกม)
metrics_game_catch_times = []       # เวลาทุกครั้งที่จับได้ (เกม)
metrics_finger_forces = [[], [], [], [], []]  # แรงกดแต่ละนิ้ว (5 ลิสต์)
metrics_rom_open = []               # มุมนิ้วตอนแบมือ (ROM)
metrics_rom_close = []              # มุมนิ้วตอนกำมือ (ROM)
metrics_phase_times = []            # เวลาเปลี่ยนท่าแต่ละครั้ง
metrics_phase_start = 0             # เวลาเริ่ม phase ปัจจุบัน
metrics_game_scores = []            # คะแนนเกมตามเวลา
```

## บรรทัด 91-109: ฟังก์ชัน read_fsr()

```python
def read_fsr():
    # ※ เรียกทุกเฟรม ตอนฝึกและเล่นเกม
    # ※ ไปอ่านค่า FSR 5 นิ้ว จาก ESP32 ผ่าน Serial
    global fsr_pinky, fsr_all          # ใช้ตัวแปรข้างนอกฟังก์ชัน
    count = 0                          # นับจำนวนครั้งที่อ่าน
    try:
        # วนอ่านตราบที่: ต่อ Serial อยู่ + มีข้อมูลรอ + ไม่เกิน 10 ครั้ง
        while ser and ser.in_waiting > 0 and count < 10:
            line = ser.readline().decode(errors="ignore").strip()
            # อ่าน 1 บรรทัด เช่น "1023,530,440,520,1023"
            parts = line.split(",")    # แยกด้วย , → ["1023","530","440","520","1023"]
            if len(parts) == 5:        # ต้องได้ 5 ค่าพอดี
                values = []
                for x in parts:        # วนทีละตัว
                    values.append(int(x))  # แปลงเป็นตัวเลข
                fsr_all = values       # เก็บค่า 5 นิ้ว
                fsr_pinky = fsr_all[4] # เก็บค่านิ้วก้อย
            count = count + 1
    except:
        pass                           # ถ้าเกิด error ข้ามไป
    return fsr_pinky                   # ส่งค่านิ้วก้อยกลับ
```

## บรรทัด 112-143: ฟังก์ชัน adc_to_g, send_pump, send_servo

```python
def adc_to_g(val):
    # ※ เรียกตอนแสดงรายงานสรุป → แปลง ADC เป็นกรัม
    grams = int(val * FSR_TO_GRAM)     # คูณด้วย 4.9
    return grams                       # เช่น 200 × 4.9 = 980g

def send_pump(cmd):
    # ※ เรียกเมื่อต้องการควบคุมปั๊มลม
    # ※ เช่น เติมลม, ดูดลม, หยุด
    global last_pump_cmd
    if cmd == last_pump_cmd:           # ถ้าคำสั่งเดิม
        return                         # ไม่ต้องส่งซ้ำ
    last_pump_cmd = cmd                # จำคำสั่งใหม่
    if use_glove and ser:              # ถ้าใช้ถุงมือ + ต่อ Serial อยู่
        try:
            ser.write((cmd + "\n").encode())  # ส่งคำสั่งไป ESP32
        except:
            pass

def send_servo(cmd):
    # ※ เรียกเมื่อต้องการหมุนเซอร์โว (ตามมือ)
    # ※ เช่น "PAN,120" = หมุนซ้าย-ขวา ไปมุม 120°
    global last_servo_cmd
    if cmd == last_servo_cmd:          # คำสั่งเดิม → ไม่ส่ง
        return
    last_servo_cmd = cmd
    if ser:
        try:
            ser.write((cmd + "\n").encode())
        except:
            pass
```

## บรรทัด 145-190: ฟังก์ชัน finger_curl_angle + check_hand_open

```python
def finger_curl_angle(hand):
    # ※ เรียกทุกเฟรมที่เจอมือ (Training)
    # ※ คำนวณมุมเฉลี่ยของ 4 นิ้ว (ชี้-ก้อย)
    # ※ 180° = นิ้วเหยียดตรง, 0° = นิ้วงอสุด
    angles = []
    # 4 นิ้ว: (โคนนิ้ว, ข้อนิ้ว, ปลายนิ้ว)
    finger_ids = [(5,6,8), (9,10,12), (13,14,16), (17,18,20)]
    for mcp, pip, tip in finger_ids:
        a = hand.landmark[mcp]        # จุดโคนนิ้ว
        b = hand.landmark[pip]        # จุดข้อนิ้ว (จุดกลาง)
        c = hand.landmark[tip]        # จุดปลายนิ้ว
        # คำนวณเวกเตอร์ (ทิศทาง) จากข้อ→โคน และ ข้อ→ปลาย
        ba = (a.x - b.x, a.y - b.y)
        bc = (c.x - b.x, c.y - b.y)
        # คำนวณมุมด้วย dot product
        dot = ba[0]*bc[0] + ba[1]*bc[1]
        mag_ba = max(0.001, math.sqrt(ba[0]**2 + ba[1]**2))
        mag_bc = max(0.001, math.sqrt(bc[0]**2 + bc[1]**2))
        cos_angle = max(-1, min(1, dot / (mag_ba * mag_bc)))
        angles.append(math.degrees(math.acos(cos_angle)))
    # เฉลี่ย 4 นิ้ว → ปัดทศนิยม 1 ตำแหน่ง
    return round(sum(angles) / len(angles), 1)

def check_hand_open(hand):
    # ※ เรียกทุกเฟรมที่ MediaPipe เจอมือ
    # ※ ตรวจว่ามือแบ (≥3 นิ้วเหยียด) หรือกำ (<3 นิ้ว)
    count = 0
    # นิ้วโป้ง: ปลาย(4) อยู่ซ้ายกว่าข้อ(3) = เหยียด
    if hand.landmark[4].x < hand.landmark[3].x:
        count = count + 1
    # นิ้วชี้: ปลาย(8) สูงกว่าข้อ(6) = เหยียด
    if hand.landmark[8].y < hand.landmark[6].y:
        count = count + 1
    # นิ้วกลาง: ปลาย(12) สูงกว่าข้อ(10) = เหยียด
    if hand.landmark[12].y < hand.landmark[10].y:
        count = count + 1
    # นิ้วนาง: ปลาย(16) สูงกว่าข้อ(14) = เหยียด
    if hand.landmark[16].y < hand.landmark[14].y:
        count = count + 1
    # นิ้วก้อย: ปลาย(20) สูงกว่าข้อ(18) = เหยียด
    if hand.landmark[20].y < hand.landmark[18].y:
        count = count + 1
    # ถ้า ≥ 3 นิ้ว = มือแบ
    if count >= 3:
        return True     # มือแบ ✋
    else:
        return False    # มือกำ ✊
```

## บรรทัด 192-253: ฟังก์ชัน start_training + start_game

```python
def start_training():
    # ※ เรียกตอน: กด Enter หน้าตั้งค่า / Calibrate เสร็จ
    # ※ ตั้งค่าทุกอย่างเป็นค่าเริ่มต้นเพื่อเริ่มฝึกใหม่
    state = "WAITING"              # สถานะ = รอทำท่า
    current_set = 1                # เริ่มเซต 1
    current_rep = 0                # ยังไม่ได้ทำสักครั้ง
    current_phase = "OPEN"         # เริ่มด้วยท่าแบมือ
    session_start_time = time.time()  # จับเวลาเริ่มต้น
    session_end_time = 0           # ยังไม่จบ
    # ล้างข้อมูล metrics ทั้งหมด (เริ่มนับใหม่)
    metrics_reaction_times.clear()
    metrics_max_forces.clear()
    metrics_hold_durations.clear()
    for i in range(5):
        metrics_finger_forces[i].clear()  # ล้างแรงกดแต่ละนิ้ว

def start_game(w, h):
    # ※ เรียกตอน: Calibrate เสร็จ (Game Mode)
    # ※ ตั้งค่าเกมใหม่ทั้งหมด
    game_score = 0                 # คะแนน = 0
    game_combo = 0                 # ไม่มีคอมโบ
    total_catches = 0              # ยังไม่จับตัวตุ๋นได้
    # ถ้าใช้ถุงมือ → Recalibrate FSR กับปั๊มเปิด
    if use_glove and ser:
        send_pump("INFLATE," + str(IDLE_INFLATE))  # เติมลมก่อน
        time.sleep(1.0)            # รอ 1 วิ ให้ลมเข้า
        # เก็บค่า FSR 10 ครั้ง แล้วเฉลี่ย → baseline ใหม่
        samples = [[], [], [], [], []]
        for i in range(10):
            time.sleep(0.05)
            read_fsr()             # ← เรียก read_fsr() อ่านค่า
            for j in range(5):
                samples[j].append(fsr_all[j])
        for j in range(5):
            total = 0
            for val in samples[j]:
                total = total + val
            fsr_baselines[j] = total // len(samples[j])  # ค่าเฉลี่ย
    game_start_time = time.time()  # เริ่มจับเวลาเกม
    char_x = random.randint(100, w - 100)  # สุ่มตำแหน่ง X ตัวตุ๋น
    char_y = random.randint(150, h - 100)  # สุ่มตำแหน่ง Y ตัวตุ๋น
```

## บรรทัด 255-311: ฟังก์ชัน UI (วาดหน้าจอ)

```python
def txt(frame, text, y, size, color, thick=2):
    # เขียนข้อความ "กลางจอ" ที่ตำแหน่ง y
    # คำนวณความกว้างข้อความ แล้ววางไว้ตรงกลาง

def bar(frame, progress, y, color):
    # วาด progress bar (แถบความคืบหน้า)
    # progress = 0.0 ถึง 1.0 (0% ถึง 100%)

def arc(frame, cx, cy, r, progress, color):
    # วาดวงกลมนับเวลา (เหมือนนาฬิกาจับเวลา)
    # progress = 0.0 ถึง 1.0

def darken(frame, amt):
    # ทำพื้นหลังมืดลง (ใช้ตอนแสดง overlay เช่น หน้าเมนู)
    # amt = 0.0-1.0 (ยิ่งมาก ยิ่งมืด)

def footer(frame, text):
    # แถบข้อมูลด้านล่างจอ (แถบสีเทาเข้ม + ข้อความ)

def draw_character(frame, x, y, s=40, happy=False):
    # วาดตัวตุ๋น (ใช้ในเกม)
    # ตัวกลม + ตา + แก้ม + ปาก
    # happy=True → ปากยิ้ม (ตอนถูกจับ)

def fmt_time(sec):
    # แปลงวินาที → "นาที:วินาที" เช่น 109 → "1:49"

def draw_btn(frame, y, text, color):
    # วาดปุ่มกดบนจอ (สี่เหลี่ยม + ข้อความ)
```

## บรรทัด 315-324: เปิดกล้อง + เริ่ม Loop หลัก

```python
cap = cv2.VideoCapture(0)          # เปิดกล้อง Webcam

# เปิด AI ตรวจมือ (สูงสุด 1 มือ, ความมั่นใจ 50%)
with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5) as hands:
    while cap.isOpened():          # ← วน Loop ตลอดเวลา ★
        ok, frame = cap.read()     # อ่านภาพ 1 เฟรมจากกล้อง
        if not ok:
            continue               # อ่านไม่ได้? ข้ามไป
        frame = cv2.flip(frame, 1) # พลิกซ้าย-ขวา (เหมือนกระจก)
        h, w, _ = frame.shape      # ขนาดภาพ (สูง, กว้าง)
        # ส่งภาพให้ AI วิเคราะห์ (ต้องแปลง BGR→RGB ก่อน)
        results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
```

> **★ Loop หลัก** วนประมาณ 25 ครั้ง/วินาที
> ทุกรอบจะ: อ่านกล้อง → AI ตรวจมือ → ตรวจสถานะ → วาดจอ

## บรรทัด 327-382: หน้าเลือกโหมด + เลือกถุงมือ

```python
# === MODE_SELECT: หน้าเลือกโหมด ===
if state == "MODE_SELECT":
    darken(frame, 0.7)             # พื้นหลังมืด 70%
    txt(frame, "HAND REHAB", ...)  # เขียนชื่อโปรแกรม
    draw_btn(frame, ..., "[1] Training Mode", ...)  # ปุ่ม 1
    draw_btn(frame, ..., "[2] Game Mode", ...)      # ปุ่ม 2
    cv2.imshow("Hand Rehab", frame)  # แสดงจอ
    key = cv2.waitKey(1) & 0xFF    # รอกดปุ่ม
    if key == ord("1"):            # กด 1 → Training
        game_mode = "TRAINING"
        state = "HAND_SELECT"      # ไปหน้าเลือกถุงมือ
    if key == ord("2"):            # กด 2 → Game
        game_mode = "GAME"
        state = "HAND_SELECT"

# === HAND_SELECT: หน้าเลือกถุงมือ/มือเปล่า ===
if state == "HAND_SELECT":
    # แสดงปุ่ม [A] Glove  [B] Bare Hand
    if key == ord("a"):            # กด A → ถุงมือ
        use_glove = True
        # Training → ไปตั้งค่า Set/Rep
        # Game → ไป Calibrate
    if key == ord("b"):            # กด B → มือเปล่า
        use_glove = False
        # Training → ไปตั้งค่า
        # Game → เริ่มเล่นเลย
```

## บรรทัด 384-427: หน้าตั้งค่า Training

```python
# === TRAINING_SETTINGS ===
if state == "TRAINING_SETTINGS":
    # แสดงค่า Sets / Reps / Hold Time
    # กด W = เพิ่ม Sets, S = ลด Sets
    # กด D = เพิ่ม Reps, A = ลด Reps
    # กด X = เพิ่ม Hold, Z = ลด Hold
    # กด R = ค่าแนะนำ (3 เซต × 10 ครั้ง × 5 วินาที)
    # กด Enter = เริ่มฝึก
    #   ถ้าถุงมือ → ไป Calibrate ก่อน
    #   ถ้ามือเปล่า → เรียก start_training() เลย
```

## บรรทัด 429-508: Calibrate (CAL_OPEN + CAL_FIST)

```python
# === CAL_OPEN: แบมือ 3 วินาที ===
if state == "CAL_OPEN":
    read_fsr()                     # ← อ่านค่า FSR
    # เก็บค่า fsr_all ทุกเฟรม → cal_open_values
    # ครบ 3 วิ → ไป CAL_FIST

# === CAL_FIST: กำมือ 3 วินาที ===
if state == "CAL_FIST":
    read_fsr()                     # ← อ่านค่า FSR
    # เก็บค่า fsr_all ทุกเฟรม → cal_fist_values
    # ครบ 3 วิ → คำนวณ:
    #   1. เฉลี่ยค่าตอนแบ (avg_open) = ค่าฐาน
    #   2. เฉลี่ยค่าตอนกำ (avg_fist)
    #   3. หาผลต่างสูงสุด 5 นิ้ว
    #   4. threshold = ผลต่าง ÷ 2
    #   5. เรียก start_training() หรือ start_game()
```

## บรรทัด 510-631: Game Mode (GAME_PLAYING)

```python
if state == "GAME_PLAYING":
    remaining_game = 60 - เวลาที่ผ่านไป  # เวลาที่เหลือ
    if remaining_game <= 0:
        state = "GAME_OVER"        # หมดเวลา!

    read_fsr()                     # ← อ่านค่า FSR
    # คำนวณ fsr_force = แรงกดสูงสุด 5 นิ้ว
    # ตรวจว่ากำมือ: fsr_force > threshold?

    # MediaPipe ตรวจมือ → หาตำแหน่งมือ (hand_px, hand_py)
    # คำนวณระยะ = √((hand_x - char_x)² + (hand_y - char_y)²)

    # ถ้าระยะ < 80 + กำมือ + ไม่ได้กำอยู่ก่อน = จับได้!
    if dist < CATCH_RADIUS and is_gripping and not was_gripping:
        game_combo = game_combo + 1    # คอมโบ +1
        game_score = game_score + game_combo  # คะแนน +combo
        total_catches = total_catches + 1
        # สุ่มตำแหน่งตัวตุ๋นใหม่
        char_x = random.randint(100, w-100)
        char_y = random.randint(150, h-100)
        send_pump("INFLATE,180")   # ← เติมลม (ช่วยแบมือ)

    # ปั๊มช่วยเหลือ: ตอนไม่กำ → เติมลม, ตอนกำ → ดูดลม
```

## บรรทัด 633-679: Game Over (GAME_OVER)

```python
if state == "GAME_OVER":
    # วาดกรอบพาเนลสีเข้ม + ขอบสีฟ้าเขียว
    # แสดง "GAME REPORT" หัวข้อทอง
    # แบ่งเป็น 3 ส่วน:
    #   Performance: คะแนน, จำนวนจับ, max combo
    #   Timing: เวลาเฉลี่ยต่อครั้ง, จำนวน/นาที
    #   Grip Analysis: แรงกดสูงสุด/เฉลี่ย(กรัม), Score Rate
    #     ← เรียก adc_to_g() แปลงเป็นกรัม
    # กด R = เล่นอีก, M = เมนูหลัก, Q = ออก
```

## บรรทัด 681-761: Training Complete (COMPLETE)

```python
if state == "COMPLETE":
    send_pump("DEFLATE,...")       # ← ดูดลมออก
    if session_end_time == 0:
        session_end_time = time.time()  # จำเวลาจบ (แค่ครั้งแรก)
    session_time = session_end_time - session_start_time  # เวลาทั้งหมด

    # วาดกรอบพาเนล + "REHABILITATION REPORT"
    # แบ่ง 4 ส่วน:
    #   Session Overview: Sets, Reps, เวลา, อัตราสำเร็จ
    #   Timing Analysis: Avg Reaction, Avg Hold, Open/Close Speed
    #   Grip Force Analysis:
    #     - Max/Avg Grip Force ← เรียก adc_to_g()
    #     - Fatigue Index = เปรียบเทียบครึ่งแรก vs ครึ่งหลัง
    #     - Per-Finger = แรงกดสูงสุดแต่ละนิ้ว (กรัม)
    #   Range of Motion: ROM Open, Close, Range (องศา)
```

## บรรทัด 763-784: Rest (RESTING)

```python
if state == "RESTING":
    send_pump("DEFLATE,...")       # ← ดูดลม (พัก)
    remaining = 15 - เวลาที่ผ่านไป  # เวลาพักที่เหลือ
    if remaining <= 0:
        current_set = current_set + 1  # ขึ้นเซตใหม่
        current_rep = 0            # เริ่มครั้งที่ 0
        state = "WAITING"          # กลับไปรอทำท่า
    else:
        # แสดง "REST" + นับถอยหลัง + วงกลม progress
```

## บรรทัด 786-1010: Training Loop (WAITING → HOLDING → RELEASING)

```python
# === ส่วนออกกำลัง (ทุกเฟรม) ===

# 1. ตั้งสี: OPEN = เขียว, CLOSE = ส้ม
# 2. วาด Header: Set/Rep/ชื่อท่า
# 3. อ่าน FSR (ถ้าถุงมือ)
# 4. ตรวจมือด้วย MediaPipe (ยกเว้น CLOSE+ถุงมือ ← ปิดกล้อง)
# 5. คำนวณ fsr_force (เฉพาะ CLOSE+ถุงมือ)
# 6. เก็บแรงกดแต่ละนิ้ว → metrics_finger_forces

# === ตรวจท่า ===
if current_phase == "OPEN":
    correct = hand_detected and hand_is_open   # กล้องเห็นมือแบ?
else:  # CLOSE
    if use_glove:
        correct = fsr_force > FIST_THRESHOLD   # FSR > threshold?
    else:
        correct = hand_detected and not hand_is_open  # กล้องเห็นมือกำ?

# === Grace Period (ตอน CLOSE) ===
# ถ้า force ตกชั่วคราว < 1 วินาที → ยังนับว่าถูกอยู่

# === State Machine ===
if state == "WAITING":
    if correct:                    # ทำถูก!
        state = "HOLDING"          # เริ่มค้างท่า
        step_start_time = time.time()  # เริ่มจับเวลา
        if current_phase == "OPEN":
            send_pump("INFLATE,200")   # ← เติมลมเต็มแรง
        else:
            send_pump("DEFLATE,80")    # ← ดูดลมเบาๆ ประคอง
    else:                          # ยังทำไม่ถูก
        if current_phase == "CLOSE" and use_glove:
            # ดูดลมช่วยกำ (ยิ่งห่างจาก threshold → ช่วยเยอะ)
            ratio = 1.0 - fsr_force / threshold
            speed = 100 + ratio × 155  # 100-255
            send_pump("DEFLATE," + str(speed))  # ← ดูดลมช่วย

if state == "HOLDING":
    elapsed = เวลาที่ผ่านไป
    if not correct:                # ทำผิดระหว่างค้าง!
        state = "WAITING"          # กลับไปรอ
    if correct and elapsed >= HOLD_TIME:   # ค้างครบ 5 วิ!
        if current_phase == "OPEN":
            current_phase = "CLOSE"        # เปลี่ยนเป็นกำมือ
            if use_glove:
                state = "RELEASING"        # ปล่อยลม 2 วิ ก่อน
                send_pump("DEFLATE,255")   # ← ดูดลมเต็มแรง
            else:
                state = "WAITING"
        else:  # CLOSE เสร็จ = จบ 1 rep
            current_rep = current_rep + 1
            # เก็บ metrics: reaction time, max force, hold duration
            if current_rep >= REPS_PER_SET:
                if current_set >= TOTAL_SETS:
                    state = "COMPLETE"     # ฝึกเสร็จ!
                else:
                    state = "RESTING"      # พักระหว่างเซต
            else:
                current_phase = "OPEN"     # กลับไปท่าแบ
                state = "WAITING"

if state == "RELEASING":
    elapsed = เวลาที่ผ่านไป
    if elapsed < 2.0:
        send_pump("DEFLATE,...")   # ← ดูดลมต่อ 2 วิ
    else:
        send_pump("DEFLATE,50")   # ← ลดความเร็วดูดลม
        # Recalibrate FSR (อ่านค่า 10 ครั้ง → baseline ใหม่)
        state = "WAITING"          # กลับไปรอทำท่า

# === วาด UI ===
# WAITING → "Please OPEN your hand" หรือ "Good! Hold it..."
# HOLDING → ตัวเลขนับถอยหลัง 5,4,3,2,1 + progress bar
# RELEASING → "Releasing air..." + progress bar
# Footer → แสดงค่า FSR ดิบ + Force + Threshold
```

## บรรทัด 1038-1046: ปิดโปรแกรม

```python
send_pump("STOP,0")               # ← หยุดปั๊มลม (สำคัญ! กันอันตราย)
send_servo("PAN,90")              # ← เซอร์โวกลับกลาง 90°
send_servo("TILT,90")             # ← เซอร์โวกลับกลาง 90°
if ser: ser.close()                # ← ปิดสาย Serial
cap.release()                      # ← ปิดกล้อง
cv2.destroyAllWindows()            # ← ปิดหน้าต่างทั้งหมด
print("Done")                      # ← แสดง "Done" บน terminal
```
