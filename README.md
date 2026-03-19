# การตรวจจับมือด้วย MediaPipe Hand Landmarker

## MediaPipe คืออะไร?

MediaPipe เป็นไลบรารีจาก Google สำหรับงาน Machine Learning บนอุปกรณ์ (On-device ML)
ใช้ตรวจจับมือ, ใบหน้า, ท่าทาง, วัตถุ ฯลฯ แบบ Real-time

---

## จุด Landmark บนมือ

MediaPipe ตรวจจับ **21 จุด** บนมือแต่ละข้าง:

```
        8   12  16  20       ← ปลายนิ้ว (TIP)
        |   |   |   |
    4   7   11  15  19       ← ข้อที่ 1 (DIP)
    |   |   |   |   |
    3   6   10  14  18       ← ข้อที่ 2 (PIP)
    |   |   |   |   |
    2   5   9   13  17       ← โคนนิ้ว (MCP)
     \ /    |   |  /
      1     |   | /
       \    |   |/
        --- 0 ---            ← ข้อมือ (WRIST)
```

| จุด | ชื่อ              | ตำแหน่ง      |
| --- | ----------------- | ------------ |
| 0   | WRIST             | ข้อมือ       |
| 4   | THUMB_TIP         | ปลายนิ้วโป้ง |
| 8   | INDEX_FINGER_TIP  | ปลายนิ้วชี้  |
| 12  | MIDDLE_FINGER_TIP | ปลายนิ้วกลาง |
| 16  | RING_FINGER_TIP   | ปลายนิ้วนาง  |
| 20  | PINKY_TIP         | ปลายนิ้วก้อย |

แต่ละจุดมีค่า:

- **x** = ตำแหน่งซ้าย-ขวา (0.0 ถึง 1.0)
- **y** = ตำแหน่งบน-ล่าง (0.0 ถึง 1.0)
- **z** = ความลึก (ใกล้/ไกลกล้อง)

---

## การเขียนโค้ด (ทีละขั้นตอน)

### ขั้นที่ 1: Import

```python
import cv2
import mediapipe as mp
```

### ขั้นที่ 2: สร้าง Hand Landmarker

```python
# ฟังก์ชัน callback — จะถูกเรียกเมื่อตรวจจับเสร็จ
latest_result = None

def on_result(result, image, timestamp_ms):
    global latest_result
    latest_result = result

# สร้าง landmarker
landmarker = mp.tasks.vision.HandLandmarker.create_from_options(
    mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path="hand_landmarker.task"),
        running_mode=mp.tasks.vision.RunningMode.LIVE_STREAM,
        num_hands=2,                         # ตรวจจับกี่มือ
        min_hand_detection_confidence=0.5,   # ความมั่นใจขั้นต่ำ
        result_callback=on_result,           # ฟังก์ชัน callback
    )
)
```

**Running Mode มี 3 แบบ:**
| Mode | ใช้กับ | ลักษณะ |
|------|--------|--------|
| `IMAGE` | ภาพนิ่ง | รอผลเสร็จแล้วค่อยทำต่อ |
| `VIDEO` | ไฟล์วิดีโอ | รอผลเสร็จแล้วค่อยทำต่อ |
| `LIVE_STREAM` | กล้อง Webcam | ส่งภาพไป ไม่ต้องรอ (เร็วที่สุด) |

### ขั้นที่ 3: ส่งภาพจากกล้องไปวิเคราะห์

```python
cap = cv2.VideoCapture(0)
timestamp = 0

while cap.isOpened():
    ok, frame = cap.read()
    frame = cv2.flip(frame, 1)  # พลิกเป็นกระจก

    # แปลงสี BGR → RGB (MediaPipe ใช้ RGB)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

    # ส่งภาพไปวิเคราะห์ (ไม่บล็อก)
    timestamp += 33
    landmarker.detect_async(mp_image, timestamp)
```

### ขั้นที่ 4: อ่านผลลัพธ์

```python
    if latest_result and latest_result.hand_landmarks:
        for i, hand in enumerate(latest_result.hand_landmarks):

            # ดึงตำแหน่งจุดใดก็ได้ เช่น ข้อมือ (จุด 0)
            wrist_x = hand[0].x  # 0.0 - 1.0
            wrist_y = hand[0].y  # 0.0 - 1.0

            # ดูว่ามือซ้ายหรือขวา
            label = latest_result.handedness[i][0].category_name  # "Left" / "Right"
```

### ขั้นที่ 5: วาดลงบนภาพ

```python
            h, w, _ = frame.shape

            # วาดจุด
            for pt in hand:
                cx, cy = int(pt.x * w), int(pt.y * h)
                cv2.circle(frame, (cx, cy), 5, (0, 255, 0), -1)

    cv2.imshow("Hand", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break
```

---

## ไฟล์ในโปรเจกต์นี้

| ไฟล์                   | คำอธิบาย                                           |
| ---------------------- | -------------------------------------------------- |
| `mediapipe_test.py`    | ทดสอบจับมือจากกล้อง (แสดงผลอย่างเดียว)             |
| `hand_serial.py`       | ส่งค่า 0/1 สลับไป Arduino ผ่าน Serial              |
| `hand_pantilt.py`      | ส่งตำแหน่งมือไป Arduino เพื่อควบคุม Servo Pan-Tilt |
| `hand_landmarker.task` | ไฟล์ Model สำหรับ MediaPipe                        |

---

## การติดตั้ง

```bash
# สร้าง Virtual Environment
python3 -m venv .venv
source .venv/bin/activate

# ติดตั้ง Library
pip install mediapipe opencv-python pyserial

# ดาวน์โหลด Model
curl -L -o hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
```

---

## การสื่อสารผ่าน Serial (Python ↔ Arduino)

### Serial คืออะไร?

Serial (UART) คือการสื่อสารแบบส่งข้อมูลทีละบิต ผ่านสาย USB ระหว่างคอมพิวเตอร์กับ Arduino
ใช้ไลบรารี **pyserial** ในฝั่ง Python

```
 Python (คอมพิวเตอร์)           Arduino
┌─────────────────┐   USB   ┌─────────────┐
│  serial.write() │ ──TX──→ │ Serial.read()│
│  serial.read()  │ ←──RX── │Serial.print()│
└─────────────────┘         └─────────────┘
```

### ขั้นที่ 1: เชื่อมต่อ (Python)

```python
import serial
import time

# เปิดการเชื่อมต่อ
ser = serial.Serial(
    port="/dev/cu.usbmodem14101",  # แก้ให้ตรงกับ Arduino
    baudrate=9600,                 # ต้องตรงกับ Arduino
    timeout=1                      # รอรับข้อมูลสูงสุด 1 วินาที
)
time.sleep(2)  # รอ Arduino รีเซ็ตตัวเอง (สำคัญมาก!)
```

**วิธีหา Port:**
| OS | วิธี |
|----|------|
| Mac | `ls /dev/cu.*` ในเทอร์มินัล |
| Windows | ดูจาก Arduino IDE → Tools → Port (เช่น `COM3`) |
| Linux | `ls /dev/ttyUSB*` หรือ `ls /dev/ttyACM*` |

### ขั้นที่ 2: ส่งข้อมูล (Python → Arduino)

```python
# ส่งตัวเลข
ser.write(b"1\n")            # ส่งเลข 1

# ส่งตัวแปร
value = 90
ser.write(f"{value}\n".encode())  # ส่งเลข 90

# ส่งหลายค่า (คั่นด้วยจุลภาค)
pan, tilt = 45, 120
ser.write(f"{pan},{tilt}\n".encode())  # ส่ง "45,120"
```

### ขั้นที่ 3: รับข้อมูล (Arduino)

```cpp
void setup() {
  Serial.begin(9600);  // baudrate ต้องตรงกับ Python
}

void loop() {
  if (Serial.available() > 0) {
    // อ่านค่าตัวเลข
    int value = Serial.parseInt();

    // หรืออ่านหลายค่า เช่น "45,120"
    // int pan = Serial.parseInt();
    // int tilt = Serial.parseInt();
  }
}
```

### ขั้นที่ 4: ส่งข้อมูลกลับ (Arduino → Python)

```cpp
// ฝั่ง Arduino: ส่งข้อมูลกลับ
Serial.println("OK");
Serial.println(value);
```

```python
# ฝั่ง Python: รับข้อมูลจาก Arduino
response = ser.readline().decode().strip()
print(response)  # "OK"
```

### ขั้นที่ 5: ปิดการเชื่อมต่อ (Python)

```python
ser.close()
```

### รูปแบบข้อมูลที่นิยม

| รูปแบบ     | ตัวอย่าง     | ใช้กับ         |
| ---------- | ------------ | -------------- |
| ค่าเดียว   | `"1\n"`      | เปิด/ปิด LED   |
| คั่นจุลภาค | `"90,45\n"`  | Servo Pan-Tilt |
| คำสั่ง     | `"LED:ON\n"` | ระบุอุปกรณ์    |

### ข้อควรระวัง

1. **baudrate ต้องตรงกัน** — Python กับ Arduino ต้องใช้ค่าเดียวกัน (เช่น 9600)
2. **รอ Arduino รีเซ็ต** — หลังเปิด Serial ต้อง `time.sleep(2)` เสมอ
3. **ลงท้ายด้วย `\n`** — ช่วยให้ Arduino รู้ว่าข้อมูลจบแล้ว
4. **ปิด Serial Monitor** — เปิด Serial Monitor ใน Arduino IDE พร้อมกับ Python ไม่ได้

---

## Servo Pan-Tilt ติดตามมือ

### Pan-Tilt คืออะไร?

Pan-Tilt คือแท่นที่ใช้ Servo 2 ตัว หมุนกล้องหรือวัตถุได้ 2 แกน:

```
         Tilt (บน-ล่าง)
            ↑
            |
   Pan ←────●────→ Pan (ซ้าย-ขวา)
            |
            ↓
         Tilt
```

| Servo | แกน      | หมุน      | ขา Arduino |
| ----- | -------- | --------- | ---------- |
| Pan   | ซ้าย-ขวา | 0° - 180° | D9         |
| Tilt  | บน-ล่าง  | 0° - 180° | D10        |

### การต่อวงจร

```
Arduino          Servo Pan         Servo Tilt
┌──────┐        ┌─────────┐       ┌──────────┐
│   D9 ├───────→│ Signal   │      │ Signal   │
│  D10 ├────────┼──────────┼─────→│          │
│   5V ├───────→│ VCC (แดง)├─────→│ VCC (แดง)│
│  GND ├───────→│ GND (ดำ) ├─────→│ GND (ดำ) │
└──────┘        └─────────┘       └──────────┘
```

> ⚠️ ถ้า Servo กระตุก ให้ต่อไฟเลี้ยง Servo แยก (ไม่ใช้ 5V จาก Arduino)

### หลักการทำงาน

MediaPipe ให้ตำแหน่งมือเป็นค่า **0.0 - 1.0** → แปลงเป็นองศา **0° - 180°** แล้วส่งให้ Servo

```
ตำแหน่งมือ (0.0 - 1.0)     องศา Servo (0 - 180)

 0.0                         0°
  |    x = 0.25      →       45°
  |    x = 0.50      →       90° (กลาง)
  |    x = 0.75      →       135°
 1.0                         180°

 สูตร:  องศา = ตำแหน่ง × 180
```

### โค้ด Python (hand_pantilt.py)

**จุดสำคัญ** — ใช้จุดที่ 9 (โคนนิ้วกลาง) เป็นจุดอ้างอิง เพราะอยู่ **กลางมือ**:

```python
hand = latest_result.hand_landmarks[0]

# อ่านตำแหน่งจุดกลางมือ
cx = hand[9].x  # 0.0 (ซ้าย) → 1.0 (ขวา)
cy = hand[9].y  # 0.0 (บน) → 1.0 (ล่าง)

# แปลงเป็นองศา servo
pan  = int(cx * 180)  # 0° - 180°
tilt = int(cy * 180)  # 0° - 180°

# ส่งไป Arduino เป็น "pan,tilt\n"
ser.write(f"{pan},{tilt}\n".encode())
```

### โค้ด Arduino (hand_pantilt_arduino.ino)

```cpp
#include <Servo.h>

Servo panServo;
Servo tiltServo;

void setup() {
  Serial.begin(9600);
  panServo.attach(9);    // ขา D9
  tiltServo.attach(10);  // ขา D10
  panServo.write(90);    // เริ่มที่กลาง
  tiltServo.write(90);
}

void loop() {
  if (Serial.available() > 0) {
    // อ่านค่า "pan,tilt"
    int pan  = Serial.parseInt();   // อ่านเลขก่อน comma
    int tilt = Serial.parseInt();   // อ่านเลขหลัง comma

    // จำกัดค่า 0-180
    pan  = constrain(pan, 0, 180);
    tilt = constrain(tilt, 0, 180);

    // หมุน servo
    panServo.write(pan);
    tiltServo.write(tilt);
  }
}
```

**`Serial.parseInt()` ทำงานอย่างไร?**

- อ่านตัวเลขจาก Serial จนเจอตัวอักษรที่ไม่ใช่เลข (เช่น `,` หรือ `\n`)
- เรียก 2 ครั้ง = อ่าน 2 ค่า จากข้อความ `"90,45\n"`

### ขั้นตอนการทำงานทั้งหมด

```
1. กล้อง Webcam จับภาพ
          ↓
2. MediaPipe ตรวจจับมือ → ได้ตำแหน่ง (x, y)
          ↓
3. แปลง x → pan (0-180°), y → tilt (0-180°)
          ↓
4. Python ส่ง "pan,tilt\n" ผ่าน Serial
          ↓
5. Arduino รับค่า → หมุน Servo 2 ตัว
          ↓
6. กล้อง/วัตถุบน Pan-Tilt หมุนตามมือ
```

### เทคนิคการปรับจูน

**1. กลับทิศ Servo** (ถ้าหมุนสลับทาง):

```python
pan = 180 - int(cx * 180)  # กลับทิศซ้าย-ขวา
```

**2. จำกัดมุมหมุน** (ไม่ให้หมุนสุด):

```python
pan  = int(cx * 120) + 30   # จำกัด 30° - 150°
tilt = int(cy * 120) + 30
```

**3. ทำให้เคลื่อนที่นุ่มนวล** (ลด jitter):

```python
smooth = 0.3  # 0.0 = ไม่ขยับ, 1.0 = ตามทันที
prev_pan = prev_pan + (pan - prev_pan) * smooth
```

---

## เทคนิคเพิ่มเติม

### นับนิ้วที่ยกขึ้น

```python
def count_fingers(hand):
    fingers = 0

    # นิ้วโป้ง: เทียบ x
    if hand[4].x < hand[3].x:
        fingers += 1

    # นิ้วชี้-ก้อย: ปลายนิ้วสูงกว่าข้อกลาง = ยกขึ้น
    for tip, pip in [(8,6), (12,10), (16,14), (20,18)]:
        if hand[tip].y < hand[pip].y:
            fingers += 1

    return fingers
```

### หาระยะห่างระหว่าง 2 จุด

```python
import math

def distance(hand, a, b):
    dx = hand[a].x - hand[b].x
    dy = hand[a].y - hand[b].y
    return math.sqrt(dx*dx + dy*dy)

# ตัวอย่าง: ระยะห่างระหว่างนิ้วโป้งกับนิ้วชี้
d = distance(hand, 4, 8)
```
