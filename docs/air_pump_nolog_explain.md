# อธิบายการทำงานของ air_pump_nolog.py (ฉบับละเอียด)

โปรแกรมนี้เป็น **ระบบบริหารมืออัจฉริยะ** ที่ใช้กล้อง (MediaPipe) ตรวจจับมือ และ เซ็นเซอร์ FSR วัดแรงกด ร่วมกับปั๊มลมช่วยบริหาร  
เปิดโปรแกรม → เลือกโหมด → เลือกแบบมือ → เล่น!

---

## 1. ภาพรวม Flow ทั้งหมด

```
เปิดโปรแกรม
    │
    ▼
MODE_SELECT (เลือกโหมด)
    ├── กด [1] → game_mode = "TRAINING"
    └── กด [2] → game_mode = "GAME"
    │
    ▼
HAND_SELECT (เลือกแบบมือ)
    ├── กด [A] Glove → CAL_OPEN → CAL_FIST → เริ่มเล่น
    └── กด [B] Bare Hand → ข้าม calibrate → เริ่มเล่นเลย
    │
    ▼
┌─────────────────────────────────────────────┐
│ Training Mode:                              │
│ WAITING → HOLDING → RELEASING →             │
│    ↑                    ↓                    │
│    └──── OPEN/CLOSE สลับ ───┘               │
│ ครบ rep → RESTING → เซตถัดไป               │
│ ครบ set → COMPLETE                          │
├─────────────────────────────────────────────┤
│ Game Mode:                                  │
│ GAME_PLAYING (60 วินาที)                    │
│     → โยกมือไปหาตัวตุ๋น + กำมือจับ         │
│     → GAME_OVER (สรุปคะแนน)                │
└─────────────────────────────────────────────┘
    │
    ▼
กด [r] = เล่นใหม่ → HAND_SELECT
กด [m] = กลับเมนู → MODE_SELECT
กด [q] = ออก
```

---

## 2. Import และ Library ที่ใช้

```python
import cv2, mediapipe as mp, serial, time, random, math
```

| Library             | ใช้ทำอะไร                                      |
| ------------------- | ---------------------------------------------- |
| `cv2` (OpenCV)      | อ่านภาพจากกล้อง, วาดกราฟิกบนจอ, แสดงหน้าต่าง   |
| `mediapipe`         | AI ตรวจจับมือของ Google (21 จุดบนมือ)          |
| `serial` (PySerial) | สื่อสาร Serial กับ ESP32 ผ่าน USB              |
| `time`              | จับเวลา (countdown, hold time, rest)           |
| `random`            | สุ่มตำแหน่งตัวตุ๋นในเกม                        |
| `math`              | คำนวณระยะห่าง (math.sqrt) ระหว่างมือกับตัวตุ๋น |

---

## 3. ค่าคงที่ (Constants)

### 3.1 การเชื่อมต่อ

```python
SERIAL_PORT = "/dev/cu.usbserial-0001"  # พอร์ต USB ของ ESP32
BAUD_RATE = 115200                      # ความเร็ว Serial
```

### 3.2 Training Mode

```python
HOLD_TIME = 5           # ค้างท่ากี่วินาที (แบมือ/กำมือ)
REPS_PER_SET = 10       # จำนวนครั้ง (rep) ต่อเซต
TOTAL_SETS = 3          # จำนวนเซตทั้งหมด
REST_BETWEEN_SETS = 15  # พักระหว่างเซต (วินาที)
```

### 3.3 Game Mode

```python
GAME_DURATION = 60      # เวลาเล่นเกม (วินาที)
CATCH_RADIUS = 80       # ระยะจับตัวตุ๋น (pixel) — มืออยู่ภายในวงกลมนี้ถึงจะจับได้
COMBO_TIMEOUT = 3.0     # ถ้าจับตัวถัดไปภายใน 3 วิ = combo ต่อ
```

### 3.4 ปั๊มลม

```python
IDLE_DEFLATE = 50       # ความเร็วปล่อยลมตอนว่าง (ช้าๆ)
IDLE_INFLATE = 80       # ความเร็วเติมลมตอนรอแบมือ
FIST_THRESHOLD = 120    # ค่าเริ่มต้น — Auto Calibrate จะคำนวณใหม่ทุกครั้ง
CAL_DURATION = 3        # เวลาเก็บค่า calibrate (วินาที)
```

---

## 4. การเชื่อมต่อ ESP32

```python
ser = None
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)         # รอ ESP32 boot เสร็จ
    print("Serial OK")
except:
    print("No Serial (Demo Mode)")
```

**การทำงาน:**

1. พยายามเชื่อมต่อ Serial port
2. `time.sleep(2)` — รอ ESP32 boot (ส่ง garbage bytes ตอนเริ่ม)
3. ถ้าเชื่อมไม่ได้ → `ser = None` → โปรแกรมยังรันได้ (Demo Mode) แต่ไม่มีปั๊ม/เซอร์โว

---

## 5. ตัวแปรทั้งหมด (Global Variables)

### 5.1 FSR Sensor

| ตัวแปร         | ความหมาย                                           |
| -------------- | -------------------------------------------------- |
| `fsr_pinky`    | ค่า FSR นิ้วก้อย (ตัวเลขล่าสุด)                    |
| `fsr_all`      | ค่า FSR ทั้ง 5 นิ้ว `[โป้ง, ชี้, กลาง, นาง, ก้อย]` |
| `fsr_baseline` | ค่า FSR ตอนแบมือ (ค่าอ้างอิง 0 แรง)                |

### 5.2 สถานะโปรแกรม

| ตัวแปร      | ความหมาย                                                            |
| ----------- | ------------------------------------------------------------------- |
| `state`     | สถานะปัจจุบัน เช่น `"MODE_SELECT"`, `"WAITING"`, `"GAME_PLAYING"`   |
| `game_mode` | โหมดที่เลือก: `"TRAINING"` หรือ `"GAME"`                            |
| `use_glove` | `True` = ใช้ถุงมือ (ปั๊ม+FSR), `False` = มือเปล่า (กล้องอย่างเดียว) |

### 5.3 Calibration

| ตัวแปร            | ความหมาย                                 |
| ----------------- | ---------------------------------------- |
| `cal_start_time`  | เวลาเริ่ม calibrate (None = ยังไม่เริ่ม) |
| `cal_open_values` | ลิสต์ค่า FSR ตอนแบมือ (เก็บ 3 วินาที)    |
| `cal_fist_values` | ลิสต์ค่า FSR ตอนกำมือ (เก็บ 3 วินาที)    |

### 5.4 Training Mode

| ตัวแปร               | ความหมาย                                             |
| -------------------- | ---------------------------------------------------- |
| `current_set`        | เซตปัจจุบัน (1, 2, 3...)                             |
| `current_rep`        | rep ปัจจุบัน (0 = ยังไม่ได้ทำ)                       |
| `current_phase`      | ท่าปัจจุบัน: `"OPEN"` (แบมือ) หรือ `"CLOSE"` (กำมือ) |
| `total_reps_done`    | จำนวน rep ที่ทำได้ทั้ง session                       |
| `session_start_time` | เวลาเริ่ม session                                    |
| `step_start_time`    | เวลาเริ่มขั้นตอนปัจจุบัน (hold/rest/release)         |
| `last_correct_time`  | เวลาล่าสุดที่ทำท่าถูก (สำหรับ Grace Period)          |

### 5.5 Game Mode

| ตัวแปร              | ความหมาย                                             |
| ------------------- | ---------------------------------------------------- |
| `char_x, char_y`    | ตำแหน่งตัวตุ๋นบนจอ (pixel)                           |
| `hand_px, hand_py`  | ตำแหน่งมือบนจอ (pixel)                               |
| `game_score`        | คะแนนรวม                                             |
| `game_combo`        | combo ปัจจุบัน (1, 2, 3...)                          |
| `game_max_combo`    | combo สูงสุดที่เคยทำได้                              |
| `game_start_time`   | เวลาเริ่มเกม                                         |
| `last_catch_time`   | เวลาจับตัวตุ๋นล่าสุด (สำหรับ combo timeout)          |
| `catch_effect_time` | เวลาแสดง effect "+N"                                 |
| `total_catches`     | จำนวนครั้งที่จับตัวตุ๋นได้                           |
| `was_gripping`      | เฟรมก่อนหน้ากำมืออยู่ไหม (ป้องกันนับจับซ้ำตอนกดค้าง) |

---

## 6. ฟังก์ชันทั้งหมด (อธิบายละเอียด)

### 6.1 `read_fsr()` — อ่านค่าเซ็นเซอร์ FSR

```python
def read_fsr():
    global fsr_pinky, fsr_all
    count = 0
    try:
        while ser and ser.in_waiting > 0 and count < 10:
            line = ser.readline().decode(errors="ignore").strip()
            parts = line.split(",")
            if len(parts) == 5:
                fsr_all = [int(x) for x in parts]
                fsr_pinky = fsr_all[4]
            count = count + 1
    except:
        pass
    return fsr_pinky
```

**การทำงาน:**

1. ตรวจว่า Serial มีข้อมูลรอ (`ser.in_waiting > 0`)
2. อ่านทีละบรรทัด — ESP32 ส่งมาในรูปแบบ `"123,456,789,abc,def"` (5 ค่า คั่นด้วย `,`)
3. `decode(errors="ignore")` — ข้ามอักษรที่ไม่ใช่ UTF-8 (garbage bytes จาก ESP32 ตอน boot)
4. ถ้าได้ 5 ค่า → เก็บใน `fsr_all` และดึง `fsr_all[4]` (นิ้วก้อย) มาใช้
5. อ่านสูงสุด 10 บรรทัด/เฟรม เพื่อไม่ให้ช้า
6. return ค่า FSR นิ้วก้อย

**ถูกเรียกที่:** ทุก state ที่ต้องใช้ค่า FSR — `CAL_OPEN`, `CAL_FIST`, `GAME_PLAYING`, Training exercise

---

### 6.2 `send_pump(cmd)` — ส่งคำสั่งปั๊มลม

```python
def send_pump(cmd):
    if use_glove and ser:
        try: ser.write((cmd + "\n").encode())
        except: pass
```

**การทำงาน:**

1. **ตรวจ `use_glove`** — ถ้าเป็นมือเปล่า → ไม่ส่ง (return เลย)
2. **ตรวจ `ser`** — ถ้าไม่ได้เชื่อมต่อ → ไม่ส่ง
3. ส่ง string ไป ESP32 ผ่าน Serial เช่น `"INFLATE,200\n"`, `"DEFLATE,50\n"`

**คำสั่งที่ส่ง:**
| คำสั่ง | ความหมาย |
|--------|---------|
| `INFLATE,200` | เติมลมความเร็ว 200 (0-255) |
| `DEFLATE,50` | ปล่อยลมความเร็ว 50 |
| `STOP,0` | หยุดปั๊ม |

**ถูกเรียกที่:** ทุก state ที่ต้องควบคุมปั๊ม

---

### 6.3 `send_servo(cmd)` — ส่งคำสั่งเซอร์โว Pan-Tilt

```python
def send_servo(cmd):
    if ser:
        try: ser.write((cmd + "\n").encode())
        except: pass
```

**การทำงาน:**

- เหมือน `send_pump` แต่ **ไม่ตรวจ `use_glove`** → ส่งทุกโหมด
- ส่ง `"PAN,90\n"` หรือ `"TILT,45\n"` ให้กล้อง Pan-Tilt หมุนตามมือ

**ข้อสำคัญ:** ในโหมดเกม **ไม่เรียก send_servo** เพราะกล้องต้องอยู่นิ่ง (ถ้ากล้องหมุนตามมือ → มืออยู่กลางจอตลอด → จับตัวตุ๋นไม่ได้)

**ถูกเรียกที่:** Training exercise เท่านั้น (บรรทัด 476-477)

---

### 6.4 `check_hand_open(hand)` — ตรวจว่ามือแบหรือกำ

```python
def check_hand_open(hand):
    count = 0
    if hand.landmark[4].x < hand.landmark[3].x:   # นิ้วโป้ง
        count = count + 1
    for tip, pip in [(8,6),(12,10),(16,14),(20,18)]:  # ชี้,กลาง,นาง,ก้อย
        if hand.landmark[tip].y < hand.landmark[pip].y:
            count = count + 1
    return count >= 3
```

**การทำงาน:**

1. MediaPipe ให้ 21 จุดบนมือ (landmark 0-20)
2. **นิ้วโป้ง (landmark 4 vs 3):** ถ้าปลายนิ้ว (4) อยู่ซ้ายกว่าข้อ (3) → นิ้วชี้ออก
3. **นิ้วอื่น (tip vs pip):** ถ้าปลายนิ้ว (tip) อยู่สูงกว่าข้อ (pip) → นิ้วตั้ง
   - `(8,6)` = นิ้วชี้
   - `(12,10)` = นิ้วกลาง
   - `(16,14)` = นิ้วนาง
   - `(20,18)` = นิ้วก้อย
4. ถ้า **ตั้ง ≥ 3 นิ้ว** → แบมือ (`True`)
5. ถ้าตั้ง < 3 นิ้ว → กำมือ (`False`)

**ถูกเรียกที่:** `GAME_PLAYING` (ตรวจ is_gripping), Training exercise (ตรวจ correct)

---

### 6.5 `start_training()` — เริ่ม Training Mode ใหม่

```python
def start_training():
    global state, current_set, current_rep, current_phase
    global total_reps_done, session_start_time, step_start_time
    state = "WAITING"
    current_set = 1
    current_rep = 0
    current_phase = "OPEN"
    total_reps_done = 0
    session_start_time = time.time()
    step_start_time = None
```

**การทำงาน:**

- Reset ตัวแปรทั้งหมดของ Training
- ตั้ง state เป็น `"WAITING"` (รอแบมือ)
- เริ่มนับเวลา session

**ถูกเรียกที่:**

1. `HAND_SELECT` กด B (มือเปล่า) → เรียกเลย
2. `CAL_FIST` calibrate เสร็จ + game_mode == "TRAINING" → เรียก

---

### 6.6 `start_game(w, h)` — เริ่ม Game Mode ใหม่

```python
def start_game(w, h):
    global state, game_score, game_combo, game_max_combo
    global total_catches, last_catch_time, catch_effect_time
    global was_gripping, game_start_time, char_x, char_y
    state = "GAME_PLAYING"
    game_score = 0
    game_combo = 0
    game_max_combo = 0
    total_catches = 0
    last_catch_time = 0
    catch_effect_time = 0
    was_gripping = False
    game_start_time = time.time()
    char_x = random.randint(100, w - 100)
    char_y = random.randint(150, h - 100)
```

**การทำงาน:**

- Reset คะแนน, combo, จำนวนจับ
- สุ่มตำแหน่งตัวตุ๋นแรก (เว้นขอบจอ)
- ต้องรับ `w, h` เพื่อสุ่มตำแหน่งให้อยู่ในจอ

**ถูกเรียกที่:**

1. `HAND_SELECT` กด B (มือเปล่า) → เรียกเลย
2. `CAL_FIST` calibrate เสร็จ + game_mode == "GAME" → เรียก

---

## 7. ฟังก์ชัน UI (วาดกราฟิก)

### 7.1 `txt(frame, text, y, size, color, thick)` — วาดข้อความกลางจอ

**การทำงาน:**

1. คำนวณความกว้างข้อความ (`getTextSize`)
2. คำนวณ x ให้ข้อความอยู่กลาง: `x = (w - text_width) / 2`
3. วาดข้อความ

**ถูกเรียกที่:** ทุก state — title, subtitle, countdown, status

---

### 7.2 `bar(frame, progress, y, color)` — วาด Progress Bar

**การทำงาน:**

1. วาดพื้นหลังสีเทา (เต็มแถบ)
2. วาดแถบสีตาม `progress` (0.0 → 1.0)
3. วาดขอบ

**ถูกเรียกที่:** `HOLDING` (countdown ค้างท่า), `RELEASING` (countdown ปล่อยลม)

---

### 7.3 `arc(frame, cx, cy, r, progress, color)` — วาดวงกลม Progress

**การทำงาน:**

1. วาดวงกลมสีเทา (พื้นหลัง 360°)
2. วาด arc สีตาม progress (เช่น 50% = 180°)

**ถูกเรียกที่:** `CAL_OPEN`, `CAL_FIST` (countdown calibrate), `RESTING` (countdown พัก), Header Rep arc

---

### 7.4 `darken(frame, amt)` — ทำพื้นหลังมืด

**การทำงาน:**

1. สร้าง overlay สีดำทับ
2. `addWeighted` ผสมภาพ (amt = 0.7 → มืด 70%)

**ถูกเรียกที่:** ทุกหน้าเมนูและหน้าสรุป (MODE_SELECT, HAND_SELECT, CAL, RESTING, COMPLETE, GAME_OVER)

---

### 7.5 `footer(frame, text)` — วาดแถบข้อมูลด้านล่าง

**การทำงาน:** วาด overlay เข้มตรง bottom 45px แล้วใส่ข้อความเล็กๆ

**ถูกเรียกที่:** ทุก state — แสดง FSR/Force/Threshold หรือ Hand status

---

### 7.6 `draw_character(frame, x, y, s, happy)` — วาดตัวตุ๋น

**การทำงาน (วาดด้วย OpenCV):**

1. **ตัว:** วงกลมสีเหลือง (เขียวถ้า happy)
2. **แก้มแดง:** วงกลมเล็ก 2 ข้าง
3. **ตา:** วงกลมดำ + จุดขาว (ไฮไลท์)
4. **ปาก:** ellipse ยิ้ม (happy) หรือ ปากปกติ

**ถูกเรียกที่:** `GAME_PLAYING` — วาดทุกเฟรม, `excited=True` เมื่อเพิ่งจับได้ (0.5 วิ)

---

### 7.7 `fmt_time(sec)` — แปลงวินาทีเป็น "M:SS"

ตัวอย่าง: `fmt_time(125)` → `"2:05"`

---

### 7.8 `draw_btn(frame, y, text, color)` — วาดปุ่มเมนู

**การทำงาน:** วาดกล่องสี่เหลี่ยมพร้อมข้อความตรงกลาง

**ถูกเรียกที่:** `MODE_SELECT` (ปุ่ม Training/Game), `HAND_SELECT` (ปุ่ม Glove/Bare)

---

## 8. Main Loop (อธิบายทุก State)

### 8.0 เริ่มต้น Loop

```python
cap = cv2.VideoCapture(0)

with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5) as hands:
    while cap.isOpened():
        ok, frame = cap.read()
        frame = cv2.flip(frame, 1)        # กลับภาพซ้าย-ขวา (mirror)
        results = hands.process(...)       # ให้ AI ตรวจจับมือ
```

**ทุกเฟรม:**

1. อ่านภาพจากกล้อง
2. กลับภาพ (mirror) เพื่อให้ผู้ใช้เห็นเหมือนส่องกระจก
3. ให้ MediaPipe ตรวจจับมือ → ได้ `results`
4. เข้า if/elif ตาม `state` ปัจจุบัน

---

### 8.1 State: `MODE_SELECT` — หน้าเลือกโหมด

```
Flow: เริ่มที่นี่เสมอ ▸ กด 1 หรือ 2 ▸ ไป HAND_SELECT
```

**ฟังก์ชันที่เรียก:**

1. `darken(frame, 0.7)` — ทำพื้นหลังมืด
2. `txt(...)` — วาดชื่อโปรแกรม "HAND REHAB"
3. `draw_btn(...)` × 2 — วาดปุ่ม Training / Game
4. `cv2.imshow()` — แสดงผล
5. `cv2.waitKey(1)` — รอ input

**กด 1:** ตั้ง `game_mode = "TRAINING"`, เปลี่ยน state → `"HAND_SELECT"`  
**กด 2:** ตั้ง `game_mode = "GAME"`, เปลี่ยน state → `"HAND_SELECT"`

---

### 8.2 State: `HAND_SELECT` — เลือกถุงมือ/มือเปล่า

```
Flow: MODE_SELECT ▸ ที่นี่ ▸ กด A → CAL_OPEN | กด B → เริ่มเลย
```

**ฟังก์ชันที่เรียก:**

1. `darken()`, `txt()`, `draw_btn()` — วาด UI
2. **กด A:** `use_glove = True` → state = `"CAL_OPEN"` (ไป calibrate)
3. **กด B:** `use_glove = False` → เรียก `start_training()` หรือ `start_game(w, h)` ตาม game_mode
4. **กด M:** กลับ `"MODE_SELECT"`

---

### 8.3 State: `CAL_OPEN` — Calibrate แบมือ (3 วินาที)

```
Flow: HAND_SELECT ▸ ที่นี่ ▸ 3 วิ ▸ CAL_FIST
```

**ฟังก์ชันที่เรียก:**

1. `read_fsr()` — อ่านค่า FSR ทุกเฟรม
2. เก็บค่า `fsr_pinky` ลงใน `cal_open_values` ทุกเฟรม
3. `send_pump("DEFLATE,50")` — ปล่อยลมช้าๆ (ให้ถุงมือหยุด)
4. `darken()`, `arc()`, `txt()` — วาด UI (วงกลม countdown + "OPEN hand")
5. `footer()` — แสดงค่า FSR
6. ครบ 3 วินาที → state = `"CAL_FIST"`

**ข้อสำคัญ:** เก็บค่า FSR ตลอด 3 วินาที ตอนแบมือ → ได้ลิสต์ค่าเฉลี่ย baseline

---

### 8.4 State: `CAL_FIST` — Calibrate กำมือ (3 วินาที)

```
Flow: CAL_OPEN ▸ ที่นี่ ▸ 3 วิ ▸ คำนวณ threshold ▸ เริ่มเล่น
```

**ฟังก์ชันที่เรียก:**

1. `read_fsr()` — อ่านค่า FSR ทุกเฟรม
2. เก็บค่า `fsr_pinky` ลงใน `cal_fist_values`
3. ครบ 3 วินาที → **คำนวณ threshold:**

```python
avg_open = sum(cal_open_values) / len(cal_open_values)   # ค่าเฉลี่ยตอนแบมือ
avg_fist = sum(cal_fist_values) / len(cal_fist_values)   # ค่าเฉลี่ยตอนกำมือ
FIST_THRESHOLD = max(10, int(abs(avg_fist - avg_open) // 2))  # threshold = ครึ่งหนึ่งของ diff
fsr_baseline = int(avg_open)                              # baseline = ค่าตอนแบมือ
```

4. เรียก `start_training()` หรือ `start_game()` ตาม game_mode

---

### 8.5 State: `GAME_PLAYING` — เล่นเกมจับตัวตุ๋น

```
Flow: Calibrate/HAND_SELECT ▸ ที่นี่ ▸ 60 วิ ▸ GAME_OVER
```

**ขั้นตอนทุกเฟรม:**

1. **เช็คเวลา:** `remaining = 60 - (now - start)` → ถ้า ≤ 0 → `"GAME_OVER"`

2. **อ่าน FSR:**
   - ถุงมือ: `fsr_value = read_fsr()`, `fsr_force = |fsr_value - baseline|`
   - มือเปล่า: `fsr_value = 0`, `fsr_force = 0`

3. **ตรวจจับมือ:**
   - ถ้า MediaPipe เห็นมือ → `hand_detected = True`
   - เรียก `check_hand_open(hand)` → ได้ `hand_is_open`
   - คำนวณตำแหน่ง pixel: `hand_px, hand_py` จาก landmark 9 (กลางฝ่ามือ)
   - **ไม่ส่ง PAN/TILT** เพราะกล้องต้องนิ่ง

4. **ตรวจกำมือ:**
   - ถุงมือ: `is_gripping = fsr_force > FIST_THRESHOLD`
   - มือเปล่า: `is_gripping = hand_detected and not hand_is_open`

5. **วาด UI:**
   - Header: Score, Combo, Timer, Timer bar
   - `draw_character()` — วาดตัวตุ๋น
   - Cursor มือ (วงกลมเขียว/แดง)
   - เส้นเชื่อมมือ→ตัวตุ๋น + ข้อความ "GRIP!"

6. **ตรวจจับตัวตุ๋น:**

   ```python
   if dist < CATCH_RADIUS and is_gripping and not was_gripping:
   ```

   - ระยะ < 80px **และ** กำมือ **และ** เฟรมก่อนยังไม่ได้กำ (ป้องกันนับซ้ำ)
   - **Combo:** ถ้าจับภายใน 3 วิ → combo +1, ไม่ก็รีเซ็ตเป็น 1
   - **คะแนน:** `score += combo` (combo สูง = ได้เยอะ)
   - สุ่มตำแหน่งตัวตุ๋นใหม่
   - `send_pump("INFLATE,180")` — เติมลมนิดนึง (feedback)

7. **Effect "+N":** แสดง 0.8 วินาที พร้อม fade out

8. **ปั๊ม:** ถ้าไม่ได้กำมือ → `send_pump("DEFLATE,50")`

---

### 8.6 State: `GAME_OVER` — สรุปผลเกม

แสดง: Score, Catches, Max Combo, เวลาเฉลี่ยต่อตัว  
กด `r` → `HAND_SELECT` (เลือกมือใหม่)  
กด `m` → `MODE_SELECT`

---

### 8.7 State: `COMPLETE` — สรุปผล Training

แสดง: Sets, Reps, Time  
`send_pump("DEFLATE,50")` — ปล่อยลม  
กด `r` → `HAND_SELECT`  
กด `m` → `MODE_SELECT`

---

### 8.8 State: `RESTING` — พักระหว่างเซต

```
Flow: ครบ rep ▸ ที่นี่ (15 วิ) ▸ เซตถัดไป (WAITING)
```

- `send_pump("DEFLATE,50")` — ปล่อยลมตอนพัก
- วาด countdown วงกลม + "REST" + "Set X done!"
- ครบ 15 วิ → `current_set += 1`, `current_rep = 0`, state = `"WAITING"`

---

### 8.9 State: `WAITING` — รอผู้ใช้ทำท่าถูก

```
Flow: เริ่มเซต ▸ ที่นี่ ▸ ทำถูก ▸ HOLDING
```

**ตรวจท่า:**

- `current_phase == "OPEN"` → `correct = แบมือถูก` (MediaPipe)
- `current_phase == "CLOSE"` →
  - ถุงมือ: `correct = fsr_force > FIST_THRESHOLD`
  - มือเปล่า: `correct = กำมือ` (MediaPipe)

**ถ้า correct:**

- state = `"HOLDING"`, เริ่มจับเวลา
- OPEN: `send_pump("INFLATE,200")` — เติมลมเร็ว (ช่วยยืด)
- CLOSE: `send_pump("DEFLATE,speed")` — ปล่อยลมตามแรงกด

**ถ้ายังไม่ correct:**

- แสดง "Please OPEN/CLOSE"
- ปั๊มช่วย adaptive (ยิ่งแรงกดน้อย ยิ่งช่วยเยอะ)

---

### 8.10 State: `HOLDING` — ค้างท่า 5 วินาที

```
Flow: WAITING ▸ ที่นี่ (5 วิ) ▸ ท่าเสร็จ ▸ RELEASING/WAITING
```

- วาด countdown ตัวเลขใหญ่ (5, 4, 3, 2, 1) + progress bar
- **ถ้าหลุด (not correct):** กลับ `"WAITING"` เริ่มใหม่

- **ถ้าค้างครบ 5 วิ:**
  - **OPEN เสร็จ:**
    - เปลี่ยน `current_phase = "CLOSE"`
    - ถุงมือ → `"RELEASING"` (ปล่อยลม 2 วิ ก่อน)
    - มือเปล่า → `"WAITING"` ข้ามไปรอกำมือเลย
  - **CLOSE เสร็จ:**
    - `current_rep += 1` (1 rep เสร็จ!)
    - ครบ rep → `"RESTING"` หรือ `"COMPLETE"`
    - ยังไม่ครบ → เปลี่ยน phase เป็น OPEN, กลับ `"WAITING"`

**Grace Period:** ตอน CLOSE ถ้า FSR กระเพื่อม (หลุดไม่เกิน 1 วิ) → ไม่ reset

---

### 8.11 State: `RELEASING` — ปล่อยลม 2 วินาที (เฉพาะถุงมือ)

```
Flow: HOLDING OPEN เสร็จ ▸ ที่นี่ (2 วิ) ▸ Recalibrate ▸ WAITING (รอกำมือ)
```

- **0-2 วิ:** ปล่อยลมเร็ว (`DEFLATE` ตามแรงกด)
- **ครบ 2 วิ:**
  1. ปล่อยลมช้า
  2. **Recalibrate:** อ่าน FSR 10 ครั้ง (ทุกๆ 50ms) → เอาค่าเฉลี่ย → ตั้งเป็น `fsr_baseline` ใหม่
  3. state = `"WAITING"`

**สาเหตุที่ต้อง Recalibrate:** ค่า FSR drift ได้ตามเวลา → ต้อง update baseline ทุก cycle

---

## 9. วงจร 1 Rep (Training)

```
OPEN:   WAITING → (แบมือ) → HOLDING (5 วิ) → RELEASING (2 วิ) → Recalibrate
                                                     ↓
CLOSE:  WAITING → (กำมือ) → HOLDING (5 วิ) → rep += 1 → กลับ OPEN
```

1 Rep = แบมือค้าง 5 วิ + ปล่อยลม 2 วิ + กำมือค้าง 5 วิ = ประมาณ **12 วินาที**

---

## 10. Flow เต็ม Training Session

```
Set 1: Rep1, Rep2, Rep3, ..., Rep10
    ↓
RESTING (15 วิ)
    ↓
Set 2: Rep1, Rep2, ..., Rep10
    ↓
RESTING (15 วิ)
    ↓
Set 3: Rep1, Rep2, ..., Rep10
    ↓
COMPLETE!
```

เวลาทั้ง session ≈ 3 sets × (10 reps × 12 วิ + 15 วิ พัก) ≈ **6-7 นาที**

---

## 11. ปิดโปรแกรม

```python
send_pump("STOP,0")      # หยุดปั๊ม
if ser: ser.close()       # ปิด Serial
cap.release()             # ปิดกล้อง
cv2.destroyAllWindows()   # ปิดหน้าต่าง
print("Done")
```
