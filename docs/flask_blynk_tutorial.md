# คู่มือสอน: สิ่งที่เพิ่มจาก OpenCV — Flask Dashboard & Blynk IoT

> เอกสารนี้อธิบาย **ทุกบรรทัด ทุกฟังก์ชัน** ของโค้ดที่เพิ่มเข้าไปจากโปรแกรม OpenCV เดิม  
> ครอบคลุม 2 ระบบ: **Flask Dashboard** (เปิดดูบน Browser) และ **Blynk IoT** (ดูบนมือถือ)

---

## สารบัญ

1. [ภาพรวมสถาปัตยกรรม](#1-ภาพรวมสถาปัตยกรรม)
2. [Flask Dashboard — ฝั่งโปรแกรมหลัก (air_pump_nolog.py)](#2-flask-dashboard--ฝั่งโปรแกรมหลัก)
3. [Flask Dashboard — ฝั่ง Web Server (dashboard.py)](#3-flask-dashboard--ฝั่ง-web-server)
4. [Flask Dashboard — ฝั่งหน้าเว็บ (dashboard.html)](#4-flask-dashboard--ฝั่งหน้าเว็บ)
5. [Blynk IoT — ฝั่งโปรแกรมหลัก (air_pump_blynk.py)](#5-blynk-iot--ฝั่งโปรแกรมหลัก)
6. [เปรียบเทียบ Flask vs Blynk](#6-เปรียบเทียบ-flask-vs-blynk)
7. [วิธีตั้งค่า Blynk Cloud](#7-วิธีตั้งค่า-blynk-cloud)

---

## 1. ภาพรวมสถาปัตยกรรม

### โปรแกรม OpenCV เดิม (ก่อนเพิ่ม)

```
air_pump_nolog.py
    ↓ อ่านกล้อง
    ↓ MediaPipe ตรวจมือ
    ↓ อ่าน ESP32 Serial
    ↓ วาด UI บน cv2.imshow()
    ↓ จบ — ข้อมูลไม่ออกไปไหน
```

ปัญหา: **ดูได้แค่บนคอมที่รัน** ไม่สามารถเปิดดูบนมือถือหรือคอมเครื่องอื่นได้

### หลังเพิ่ม Flask Dashboard

```
Terminal 1:  air_pump_nolog.py
                ↓ เขียนข้อมูลลงไฟล์ JSON + ภาพ JPEG
                ↓
             dashboard_data.json   ←── ข้อมูลตัวเลข (FSR, state, score ...)
             dashboard_frame.jpg   ←── ภาพจากกล้อง (อัปเดตทุกเฟรม)
                ↑
Terminal 2:  dashboard.py (Flask Web Server)
                ↓ อ่านไฟล์ JSON + JPEG
                ↓ ส่งผ่าน HTTP API
                ↓
             Browser (มือถือ/คอม)  ←── เปิด http://localhost:5555
```

**หลักการ:** 2 โปรแกรมสื่อสารผ่าน **ไฟล์** (JSON + JPEG)

### หลังเพิ่ม Blynk IoT

```
Terminal 1:  air_pump_blynk.py
                ↓ ส่งข้อมูลผ่าน HTTP API โดยตรง
                ↓
             Blynk Cloud (Internet)
                ↑
             Blynk IoT App (มือถือ) ←── เปิดแอป Blynk ดู real-time
```

**หลักการ:** ส่ง HTTP Request ตรงไปที่ Blynk Cloud (**ไม่ต้องรัน server เอง**)

---

## 2. Flask Dashboard — ฝั่งโปรแกรมหลัก

> ไฟล์: `flask_dashboard/air_pump_nolog.py` (บรรทัด 278-320)

### 2.1 Import ที่เพิ่ม

```python
import cv2, mediapipe as mp, serial, time, random, math, json, os
#                                                        ↑↑↑   ↑↑
#                                                        json   os
```

| Library | ทำไมต้องเพิ่ม |
|---------|--------------|
| `json` | เขียนข้อมูลเป็น JSON ลงไฟล์ (เช่น `{"state": "WAITING", "fsr_all": [100,200,...]}`) |
| `os` | สร้าง path ไฟล์ + rename ไฟล์แบบ atomic |

**โค้ดเดิม (ก่อนเพิ่ม):** ไม่มี `json` กับ `os` เลย เพราะไม่ต้องเขียนไฟล์

---

### 2.2 ตั้งค่า Path ไฟล์

```python
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# ↑ หาโฟลเดอร์ที่ไฟล์นี้อยู่
#   __file__           = "air_pump_nolog.py"
#   os.path.abspath()  = "/full/path/to/flask_dashboard/air_pump_nolog.py"
#   os.path.dirname()  = "/full/path/to/flask_dashboard"

DASHBOARD_FILE = os.path.join(SCRIPT_DIR, "dashboard_data.json")
# ↑ ต่อ path → "/full/path/to/flask_dashboard/dashboard_data.json"
#   ไฟล์นี้เก็บข้อมูลตัวเลข: สถานะ, FSR, คะแนน, ครั้ง ฯลฯ

FRAME_FILE = os.path.join(SCRIPT_DIR, "dashboard_frame.jpg")
# ↑ ต่อ path → "/full/path/to/flask_dashboard/dashboard_frame.jpg"
#   ไฟล์นี้เก็บภาพจากกล้อง (JPEG)
```

**ทำไมใช้ `os.path.join()` ?**
- ทำงานได้ทุก OS (Windows ใช้ `\`, Mac/Linux ใช้ `/`)
- ถ้าเขียน path ตรงๆ เช่น `"./dashboard_data.json"` จะพังถ้ารันจากโฟลเดอร์อื่น

**ทำไมใช้ `os.path.abspath(__file__)` ?**
- `__file__` คือชื่อไฟล์ Python ที่กำลังรัน
- `abspath()` แปลงเป็น path เต็ม เพื่อให้ได้โฟลเดอร์ที่ถูกต้องเสมอ

---

### 2.3 ฟังก์ชัน `save_dashboard_data(frame)` — **หัวใจของ Flask**

ฟังก์ชันนี้ถูกเรียก **ทุกเฟรม (25 ครั้ง/วินาที)** ในทุก state ของโปรแกรม

```python
def save_dashboard_data(frame=None):
```
- `frame=None` = พารามิเตอร์ทางเลือก ถ้าส่งภาพมา จะบันทึกลง JPEG ด้วย
- ถ้าไม่ส่ง (เรียกแค่ `save_dashboard_data()`) จะบันทึกแค่ JSON

#### ส่วนที่ 1: สร้าง Dictionary ข้อมูล

```python
    data = {
        "timestamp": time.time(),
```
- `time.time()` = เวลาปัจจุบัน (ตัวเลข Unix เช่น `1710000000.5`)
- Dashboard ใช้ตรวจว่าข้อมูลเก่าไหม: ถ้า `time.time() - timestamp > 5` = **offline**

```python
        "state": state,
```
- สถานะปัจจุบัน: `"MODE_SELECT"`, `"WAITING"`, `"HOLDING"`, `"GAME_PLAYING"` ฯลฯ
- Dashboard ใช้แสดงสถานะบนกล่อง Status

```python
        "game_mode": game_mode,
```
- โหมด: `"TRAINING"` หรือ `"GAME"`
- Dashboard ใช้ตัดสินว่าจะแสดงกล่อง Training หรือ Game

```python
        "use_glove": use_glove,
```
- `True` = ใช้ถุงมือ (มี FSR + ปั๊ม), `False` = มือเปล่า
- Dashboard ใช้แสดงไอคอนถุงมือ/มือเปล่า

```python
        "fsr_all": list(fsr_all),
```
- ค่า FSR 5 นิ้ว: `[100, 200, 150, 180, 120]` = [โป้ง, ชี้, กลาง, นาง, ก้อย]
- **ทำไมต้อง `list()` ครอบ?** เพราะ `json.dump()` ต้องการ list ธรรมดา ไม่ใช่ reference
- Dashboard ใช้วาดกราฟแท่ง FSR 5 นิ้ว + กราฟเส้นประวัติ

```python
        "fsr_baselines": list(fsr_baselines),
```
- ค่าฐาน 5 นิ้ว: `[50, 60, 55, 58, 48]` = ค่าตอนไม่กด (ได้จาก Calibrate)
- Dashboard ใช้เปรียบเทียบกับค่าปัจจุบัน

```python
        "fsr_pinky": fsr_pinky,
```
- ค่า FSR นิ้วก้อยตัวเดียว (เก็บไว้ใช้ย้อนหลัง)

```python
        "fsr_threshold": FIST_THRESHOLD,
```
- ค่า threshold กำมือ: ค่าที่ได้จาก Calibrate (เช่น 60)
- ถ้า FSR > threshold = **กำมือ**
- Dashboard ใช้วาดเส้นขีด threshold บนกราฟ

```python
        "current_set": current_set,
        "total_sets": TOTAL_SETS,
        "current_rep": current_rep,
        "reps_per_set": REPS_PER_SET,
```
- ข้อมูล Training: เซตที่เท่าไหร่ จากทั้งหมดกี่เซต, ครั้งที่เท่าไหร่ ทั้งหมดกี่ครั้ง
- Dashboard ใช้แสดง progress bar

```python
        "current_phase": current_phase,
```
- ท่าปัจจุบัน: `"OPEN"` (แบมือ) หรือ `"CLOSE"` (กำมือ)
- Dashboard ใช้แสดงไอคอนมือ

```python
        "total_reps_done": total_reps_done,
```
- จำนวนครั้งที่สำเร็จรวม (ทุกเซต)

```python
        "game_score": game_score,
        "game_combo": game_combo,
        "game_max_combo": game_max_combo,
        "total_catches": total_catches,
```
- ข้อมูลเกม: คะแนน, คอมโบ, คอมโบสูงสุด, จับได้กี่ตัว
- Dashboard ใช้แสดงสถิติเกม

```python
        "hold_time": HOLD_TIME,
        "pump_assist": pump_assist,
    }
```
- เวลาค้างท่า (วินาที) และ สถานะปั๊มช่วย (เปิด/ปิด)

#### ส่วนที่ 2: เขียน JSON ลงไฟล์

```python
    try:
        with open(DASHBOARD_FILE, "w") as f:
```
- `open(..., "w")` = เปิดไฟล์แบบเขียน (write) — สร้างใหม่ทุกครั้ง
- `with ... as f:` = ปิดไฟล์อัตโนมัติเมื่อจบบล็อก (ไม่ลืมปิด)

```python
            json.dump(data, f)
```
- `json.dump()` = แปลง dictionary → ข้อความ JSON แล้วเขียนลงไฟล์
- ผลลัพธ์ในไฟล์: `{"timestamp": 1710000000.5, "state": "WAITING", ...}`

```python
    except:
        pass
```
- **ทำไมต้องมี try/except?**
  - ไฟล์อาจถูก dashboard.py อ่านอยู่ พร้อมกัน → เขียนไม่ได้ → ข้ามไป
  - ดิสก์เต็ม หรือ permission error → ไม่ให้โปรแกรมตาย

#### ส่วนที่ 3: เขียนภาพ JPEG (Atomic Write)

```python
    if frame is not None:
```
- ตรวจว่ามีภาพส่งมาไหม (บางที่เรียก `save_dashboard_data()` โดยไม่ส่งภาพ)

```python
        try:
            tmp = FRAME_FILE + ".tmp"
```
- สร้างชื่อไฟล์ชั่วคราว: `dashboard_frame.jpg.tmp`
- **ทำไมต้องเขียน .tmp ก่อน?** → เพื่อป้องกัน **race condition**

```python
            cv2.imwrite(tmp, frame)
```
- `cv2.imwrite()` = บันทึกภาพเป็น JPEG ลง `.tmp`
- ระหว่างเขียน ไฟล์ `.tmp` ยังเขียนไม่เสร็จ ← ถ้า dashboard อ่านตอนนี้จะได้ภาพเสีย!

```python
            os.replace(tmp, FRAME_FILE)
```
- `os.replace()` = **เปลี่ยนชื่อไฟล์แบบ atomic** (ทันทีในครั้งเดียว)
- `.tmp` → `dashboard_frame.jpg` — **ไม่มีจังหวะที่ไฟล์เสีย!**
- นี่คือเทคนิค **Atomic Write** ที่ใช้กันในระบบจริง

```python
        except:
            pass
```
- ข้ามถ้าเขียนไม่ได้ (เช่น permission error)

> **สรุป Atomic Write:**
> ```
> ❌ วิธีเดิม: cv2.imwrite("frame.jpg", frame)
>    → Dashboard อาจอ่านตอนเขียนยังไม่เสร็จ → ภาพเสีย กระพริบ!
> 
> ✅ วิธีใหม่: เขียน .tmp ก่อน แล้ว rename
>    → Dashboard อ่านได้ frame.jpg ที่สมบูรณ์เสมอ
> ```

---

### 2.4 การเรียกใช้ `save_dashboard_data()` ในโปรแกรม

ฟังก์ชันนี้ถูกเรียก **ก่อน `cv2.imshow()` เสมอ** ในทุก state:

```python
# ตัวอย่างใน state MODE_SELECT (บรรทัด ~407)
save_dashboard_data(frame)            # ← เรียกก่อน imshow เสมอ!
cv2.imshow("Hand Rehab", frame)
```

**ทำไมต้องเรียกทุก state?**
- ถ้าไม่เรียกใน state ใด state หนึ่ง → `timestamp` จะหยุดอัปเดต
- Dashboard เช็ค `time.time() - timestamp > 5` → **แสดง OFFLINE**
- **Bug เดิม:** ลืมเรียกใน `MODE_SELECT`, `HAND_SELECT` → Dashboard แสดง Offline ตลอด!

**State ทั้ง 9 ที่ต้องเรียก:**

| # | State | อธิบาย |
|---|-------|--------|
| 1 | `MODE_SELECT` | หน้าเลือก Training/Game |
| 2 | `HAND_SELECT` | หน้าเลือก ถุงมือ/มือเปล่า |
| 3 | `TRAINING_SETTINGS` | หน้าตั้งค่า Set/Rep/Hold |
| 4 | `CAL_OPEN` | Calibrate แบมือ |
| 5 | `CAL_FIST` | Calibrate กำมือ |
| 6 | `WAITING` / `HOLDING` | Training กำลังทำ |
| 7 | `GAME_PLAYING` | Game กำลังเล่น |
| 8 | `GAME_OVER` | สรุปเกม |
| 9 | `COMPLETE` | สรุป Training |

---

## 3. Flask Dashboard — ฝั่ง Web Server

> ไฟล์: `flask_dashboard/dashboard.py` (118 บรรทัด)

### 3.1 Flask คืออะไร?

**Flask** = เครื่องมือ Python สำหรับสร้าง Web Server (เว็บเซิร์ฟเวอร์)
- เหมือนร้านอาหาร: ลูกค้า (Browser) สั่ง → Flask รับออเดอร์ → เสิร์ฟข้อมูล
- เปิดดูได้จากทุกเครื่องในเครือข่ายเดียวกัน (WiFi เดียวกัน)

### 3.2 Import

```python
from flask import Flask, jsonify, render_template, Response
import json, os, time
```

| สิ่งที่ import | ทำหน้าที่ |
|---------------|----------|
| `Flask` | สร้างแอพ Web Server |
| `jsonify` | แปลง dictionary Python → JSON Response (ส่งให้ Browser) |
| `render_template` | เรนเดอร์หน้า HTML จากไฟล์ template |
| `Response` | สร้าง Response แบบกำหนดเอง (ใช้กับ video stream) |
| `json` | อ่านไฟล์ JSON |
| `os` | สร้าง path ไฟล์ |
| `time` | ตรวจเวลา (offline detection) |

### 3.3 สร้าง Flask App

```python
app = Flask(__name__)
```
- `Flask(__name__)` = สร้าง Flask application
- `__name__` = ชื่อ module ปัจจุบัน (`"__main__"` เมื่อรันโดยตรง)
- Flask ใช้ `__name__` เพื่อหาโฟลเดอร์ `templates/` อัตโนมัติ

### 3.4 ตั้งค่า Path

```python
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DASHBOARD_FILE = os.path.join(SCRIPT_DIR, "dashboard_data.json")
FRAME_FILE = os.path.join(SCRIPT_DIR, "dashboard_frame.jpg")
```
- เหมือนกับฝั่ง `air_pump_nolog.py` — ทั้ง 2 ไฟล์ชี้ไปที่ **ไฟล์เดียวกัน**
- โปรแกรมหลักเขียน → dashboard อ่าน

### 3.5 เก็บประวัติ FSR

```python
fsr_history = []
MAX_HISTORY = 100
```
- `fsr_history` = ลิสต์เก็บค่า FSR 100 จุดล่าสุด
- ใช้สำหรับ **กราฟเส้น** บน Dashboard
- แต่ละจุด: `{"time": 1710000000.5, "fsr": [100, 200, 150, 180, 120]}`

### 3.6 Route `/` — หน้าแรก

```python
@app.route("/")
def index():
    return render_template("dashboard.html")
```

- `@app.route("/")` = **decorator** บอก Flask: ถ้า Browser เข้า `http://localhost:5555/` → เรียกฟังก์ชันนี้
- `render_template("dashboard.html")` = อ่านไฟล์ `templates/dashboard.html` แล้วส่งกลับ
- Flask หาไฟล์ HTML ในโฟลเดอร์ `templates/` อัตโนมัติ

### 3.7 Route `/video_feed` — ส่งภาพกล้องแบบ Live

```python
@app.route("/video_feed")
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')
```

- **MJPEG Stream** = ส่งภาพ JPEG ต่อเนื่องเป็น stream (เหมือนวิดีโอ)
- `mimetype='multipart/x-mixed-replace; boundary=frame'` = บอก Browser ว่า: นี่คือ MJPEG stream ใช้ `--frame` เป็นตัวคั่น
- Browser จะอัปเดตภาพอัตโนมัติ **ไม่ต้อง refresh**

#### ฟังก์ชัน `gen_frames()` — สร้าง MJPEG stream

```python
def gen_frames():
    last_frame = None
```
- `gen_frames()` เป็น **generator function** (ใช้ `yield` แทน `return`)
- Generator = ฟังก์ชันที่ "หยุดแล้วส่งค่าออกมาเรื่อยๆ" ไม่ได้ return ทีเดียวจบ
- `last_frame` = เก็บ frame ล่าสุดที่ใช้ได้ (เป็น cache ป้องกันหน้าเว็บว่าง)

```python
    while True:
        try:
            with open(FRAME_FILE, "rb") as f:
                frame_data = f.read()
```
- วน loop ตลอด: อ่านไฟล์ JPEG ทุก 50ms
- `"rb"` = อ่านแบบ binary (ภาพ = binary data ไม่ใช่ข้อความ)
- `f.read()` = อ่านไฟล์ทั้งหมดเป็น bytes

```python
            if len(frame_data) > 100 and frame_data[:2] == b'\xff\xd8':
                last_frame = frame_data
```
- **ตรวจ JPEG จริงเหรอ?**
  - `len() > 100` = ไฟล์ต้องใหญ่กว่า 100 bytes (ภาพเสียมักเล็กมาก)
  - `frame_data[:2] == b'\xff\xd8'` = 2 byte แรกต้องเป็น `FF D8` (JPEG header)
  - ถ้าผ่านทั้ง 2 เงื่อนไข → เก็บเป็น `last_frame` (frame ดี)
  - ถ้าไม่ผ่าน → ใช้ `last_frame` เดิม (frame เก่าที่ยังดีอยู่)

```python
        except:
            pass
```
- ไฟล์อาจกำลังถูกเขียน → อ่านไม่ได้ → ข้าม (ใช้ frame เก่า)

```python
        if last_frame:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + last_frame + b'\r\n')
```
- `yield` = ส่ง frame ออกจาก generator
- **MJPEG Protocol:**
  ```
  --frame\r\n                        ← ตัวคั่น (boundary)
  Content-Type: image/jpeg\r\n\r\n   ← บอกว่าข้อมูลถัดไปเป็น JPEG
  [binary JPEG data]                 ← ภาพจริง
  \r\n                               ← จบ frame
  ```
- Browser จะแสดงภาพ JPEG ใหม่ทุกครั้งที่ได้ frame → เห็นเป็น **วิดีโอ live**

```python
        time.sleep(0.05)
```
- หน่วงเวลา 50ms = **~20 fps** (พอดีสำหรับดูสด)

### 3.8 Route `/api/data` — ส่งข้อมูลแบบ JSON

```python
@app.route("/api/data")
def api_data():
    global fsr_history
```
- Dashboard (JavaScript) เรียก `fetch("/api/data")` **ทุก 200ms** (5 ครั้ง/วิ)
- `global fsr_history` = ใช้ตัวแปรกลาง (เก็บประวัติ FSR) เพื่อให้ข้อมูลอยู่ข้าม request

#### อ่าน JSON

```python
    try:
        with open(DASHBOARD_FILE, "r") as f:
            data = json.load(f)
```
- `json.load(f)` = อ่าน JSON จากไฟล์ แปลงเป็น dictionary Python
- ถ้า `air_pump_nolog.py` ยังไม่สร้างไฟล์ → จะเข้า except

#### ตรวจ Online/Offline

```python
        age = time.time() - data.get("timestamp", 0)
        data["online"] = age < 5
```
- `data.get("timestamp", 0)` = ดึง timestamp ถ้าไม่มีใช้ 0
- `age` = เวลาที่ผ่านไปตั้งแต่ข้อมูลถูกเขียน (วินาที)
- ถ้า `age < 5` (ข้อมูลใหม่กว่า 5 วิ) → **online** = `True`
- ถ้า `age >= 5` (ข้อมูลเก่ากว่า 5 วิ) → **online** = `False` → Dashboard แสดง **OFFLINE**

#### เก็บประวัติ FSR

```python
        fsr_history.append({
            "time": round(time.time(), 1),
            "fsr": data.get("fsr_all", [0,0,0,0,0])
        })
        if len(fsr_history) > MAX_HISTORY:
            fsr_history = fsr_history[-MAX_HISTORY:]
```
- เพิ่มจุดใหม่ลงประวัติ: `{"time": 1710000000.5, "fsr": [100, ...]}`
- ถ้าเกิน 100 จุด → ตัดเอาแค่ 100 จุดล่าสุด (ใช้ slice `[-100:]`)
- ส่วนนี้สร้างข้อมูลสำหรับ **กราฟเส้น Chart.js** บน Dashboard

```python
        data["fsr_history"] = fsr_history
        return jsonify(data)
```
- ยัดประวัติ FSR เข้าไปใน data
- `jsonify()` = แปลง dictionary → JSON Response (ส่งให้ Browser)

#### กรณีเปิดยังไม่มีไฟล์

```python
    except (FileNotFoundError, json.JSONDecodeError):
        return jsonify({
            "online": False,
            "state": "MODE_SELECT",
            ...
        })
```
- ถ้ายังไม่มีไฟล์ JSON (โปรแกรมหลักยังไม่ทำงาน) → ส่ง **ค่า default**
- Dashboard จะแสดง **OFFLINE** + ค่าเริ่มต้นทั้งหมด
- **ทำไมต้อง catch `json.JSONDecodeError`?** → ถ้าไฟล์เขียนค้าง (เปล่าหรือเสีย)

### 3.9 รัน Server

```python
if __name__ == "__main__":
    print("=" * 50)
    print("  Hand Rehab Dashboard")
    print("  เปิด Browser → http://localhost:5555")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5555, debug=True)
```

- `if __name__ == "__main__":` = ทำงานเมื่อรัน `python dashboard.py` โดยตรงเท่านั้น
- `host="0.0.0.0"` = **เปิดให้ทุกเครื่องในเครือข่ายเข้าถึงได้** (ไม่ใช่แค่ localhost)
  - ถ้าใช้ `"127.0.0.1"` → เปิดได้แค่เครื่องนี้เท่านั้น
  - `"0.0.0.0"` **สำคัญมาก** ถ้าอยากเปิดบนมือถือ!
- `port=5555` = ใช้พอร์ต 5555 (ไม่ชนกับเว็บอื่น)
- `debug=True` = ถ้าแก้โค้ด ← Server restart อัตโนมัติ (สะดวกตอน dev)

**วิธีเปิดบนมือถือ (WiFi เดียวกัน):**
1. หา IP คอม: `ifconfig` → เช่น `192.168.1.50`
2. เปิด Browser มือถือ → `http://192.168.1.50:5555`

---

## 4. Flask Dashboard — ฝั่งหน้าเว็บ

> ไฟล์: `flask_dashboard/templates/dashboard.html`

### 4.1 หลักการทำงาน

```
JavaScript ----------------------→ Flask Server
    ↓ fetch("/api/data") ทุก 200ms       ↓ อ่าน JSON ไฟล์
    ↓                                    ↓
    ↓ ←–––––– JSON Response ←–––––––––––↙
    ↓
    ↓ อัปเดต HTML elements
    ↓ อัปเดต Chart.js กราฟ
    ↓ เช็ค online/offline
    ↓
    ↓ <img src="/video_feed">  ←– MJPEG stream อัตโนมัติ
```

### 4.2 JavaScript หลัก

```javascript
setInterval(() => {
    fetch('/api/data')
        .then(r => r.json())
        .then(data => {
            // อัปเดตทุก element บนหน้าเว็บ
        });
}, 200);  // ทุก 200ms = 5 ครั้ง/วินาที
```

- `setInterval(fn, 200)` = เรียก function ทุก 200ms
- `fetch('/api/data')` = ส่ง request ไป Flask ขอข้อมูล JSON
- `.then(r => r.json())` = แปลง response เป็น JSON
- `.then(data => { ... })` = รับข้อมูลมาอัปเดตหน้าเว็บ

---

## 5. Blynk IoT — ฝั่งโปรแกรมหลัก

> ไฟล์: `blynk_iot/air_pump_blynk.py` (บรรทัด 280-318)

### 5.1 Blynk คืออะไร?

**Blynk** = แพลตฟอร์ม IoT ที่ให้สร้าง Dashboard บนมือถือ **โดยไม่ต้องเขียนแอพ**
- ข้อมูลส่งผ่าน **Internet** ไปที่ Blynk Cloud
- เปิดแอพ Blynk IoT บนมือถือ → ดู real-time ได้ทุกที่ในโลก
- **ไม่ต้อง WiFi เดียวกัน** (ต่างจาก Flask)

### 5.2 Import ที่เพิ่ม

```python
import urllib.request, urllib.error
```

| Library | ทำหน้าที่ |
|---------|----------|
| `urllib.request` | ส่ง HTTP request ไป Blynk Cloud (ไม่ต้องลง library เพิ่ม — มาพร้อม Python!) |
| `urllib.error` | จัดการ error เวลาส่ง request ไม่สำเร็จ |

**ทำไมไม่ใช้ `requests`?**
- `requests` ต้อง `pip install` แยก
- `urllib` มาพร้อม Python **ทุกเครื่อง** ไม่ต้องลงอะไรเพิ่ม = ง่ายกว่า!

### 5.3 ตั้งค่า Blynk

```python
BLYNK_AUTH_TOKEN = "YOUR_BLYNK_TOKEN_HERE"
```
- **Auth Token** = รหัสผ่านของอุปกรณ์ที่สร้างใน Blynk Console
- ได้จาก: Blynk Console → Device → Auth Token → คัดลอก
- **ต้องเปลี่ยนจาก `"YOUR_BLYNK_TOKEN_HERE"` เป็น Token จริง!**

```python
# Datastreams ที่ต้องสร้างใน Blynk:
# V0=FSR โป้ง, V1=FSR ชี้, V2=FSR กลาง, V3=FSR นาง, V4=FSR ก้อย
# V5=State, V6=Set, V7=Rep, V8=Score, V9=Combo
```
- **Virtual Pin (V)** = ช่องทางข้อมูลใน Blynk
- ต้องสร้าง Datastream ใน Blynk Console ก่อน (V0-V9)
- แต่ละ V เก็บค่าตัวเลข 1 ตัว

```python
BLYNK_URL = "https://blynk.cloud/external/api"
```
- URL ของ Blynk HTTP API
- ใช้สำหรับส่งข้อมูลผ่าน Internet

```python
_last_blynk_send = 0
```
- เก็บเวลาที่ส่ง Blynk ล่าสุด (ใช้ควบคุมความถี่)
- ชื่อขึ้นต้นด้วย `_` = ตัวแปรภายใน (convention ของ Python)

### 5.4 ฟังก์ชัน `_blynk_update(pin, value)` — ส่งค่า 1 ค่า

```python
def _blynk_update(pin, value):
    try:
        url = f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&{pin}={value}"
        urllib.request.urlopen(url, timeout=2)
    except:
        pass
```

**อธิบายทุกบรรทัด:**

1. `def _blynk_update(pin, value):` — ฟังก์ชันส่งค่าไป Blynk 1 ค่า
   - `pin` = ชื่อ Virtual Pin เช่น `"V0"`, `"V5"`
   - `value` = ค่าที่จะส่ง เช่น `100`, `"WAITING"`

2. `url = f"..."` — สร้าง URL ของ Blynk API
   - ตัวอย่าง URL จริง:
     ```
     https://blynk.cloud/external/api/update?token=abc123def&V0=100
     ```
   - `f"..."` = f-string (แทรกตัวแปรลงใน string)
   - `{pin}={value}` → `V0=100`

3. `urllib.request.urlopen(url, timeout=2)` — ส่ง HTTP GET request
   - `timeout=2` = ถ้าไม่ตอบใน 2 วิ → ยกเลิก (ไม่ให้โปรแกรมค้าง)
   - เหมือนเปิด URL ในเว็บ แต่ทำในโค้ด

4. `except: pass` — ถ้าส่งไม่ได้ (ไม่มี internet, timeout) → ข้ามไป

**Blynk HTTP API ทำงานอย่างไร:**
```
Python → GET https://blynk.cloud/external/api/update?token=xxx&V0=100
                            ↓
                     Blynk Cloud (เก็บค่า V0 = 100)
                            ↓
                     Blynk App (แสดงค่า 100 บนมือถือ)
```

### 5.5 ฟังก์ชัน `send_to_blynk(frame)` — ส่งข้อมูลทั้งชุด

```python
def send_to_blynk(frame=None):
    global _last_blynk_send
    now = time.time()
```
- `frame=None` = พารามิเตอร์เสริม (Blynk ไม่ส่งภาพ เพราะ HTTP API ไม่รับภาพ)
- `global _last_blynk_send` = ใช้ตัวแปรกลางเพื่อจำเวลาส่งล่าสุด

```python
    if now - _last_blynk_send < 1.0:
        return
```
- **Rate Limiting** = ส่งไม่ถี่กว่า 1 วินาที
- **ทำไม?** → Blynk Free plan จำกัด request → ส่งบ่อยเกินจะถูก block
- `now - _last_blynk_send` = เวลาที่ผ่านไปตั้งแต่ส่งล่าสุด
- ถ้า < 1.0 วิ → **ข้ามไป** ไม่ส่ง

```python
    if BLYNK_AUTH_TOKEN == "YOUR_BLYNK_TOKEN_HERE":
        return
```
- ถ้ายังไม่ใส่ Token → **ข้ามไป** (ไม่ส่ง ไม่ให้ error)
- ป้องกัน request ไปชนกับ server โดยไม่มี Token

```python
    _last_blynk_send = now
```
- จำเวลาส่งล่าสุด (ให้ rate limiting ทำงาน)

```python
    # FSR 5 นิ้ว → V0-V4
    for i in range(5):
        _blynk_update(f"V{i}", fsr_all[i])
```
- วน loop 5 รอบ (นิ้ว 0-4):
  - `i=0` → `_blynk_update("V0", fsr_all[0])` → FSR โป้ง
  - `i=1` → `_blynk_update("V1", fsr_all[1])` → FSR ชี้
  - `i=2` → `_blynk_update("V2", fsr_all[2])` → FSR กลาง
  - `i=3` → `_blynk_update("V3", fsr_all[3])` → FSR นาง
  - `i=4` → `_blynk_update("V4", fsr_all[4])` → FSR ก้อย

```python
    # สถานะ → V5
    _blynk_update("V5", state)
```
- ส่งสถานะ เช่น `"WAITING"`, `"GAME_PLAYING"` ไปที่ V5

```python
    # Training → V6, V7
    _blynk_update("V6", current_set)
    _blynk_update("V7", current_rep)
```
- V6 = เซตที่กำลังทำ (1, 2, 3)
- V7 = ครั้งที่กำลังทำ (1, 2, ... 10)

```python
    # Game → V8, V9
    _blynk_update("V8", game_score)
    _blynk_update("V9", game_combo)
```
- V8 = คะแนนเกม
- V9 = คอมโบปัจจุบัน

**สรุป: ส่งทั้งหมด 10 ค่า (V0-V9) ต่อ 1 ครั้ง (ทุก 1 วินาที)**

---

## 6. เปรียบเทียบ Flask vs Blynk

| หัวข้อ | Flask Dashboard | Blynk IoT |
|--------|----------------|-----------|
| **วิธีส่งข้อมูล** | เขียนไฟล์ JSON + JPEG | ส่ง HTTP GET request |
| **ต้องรัน Server?** | ✅ ต้องรัน `dashboard.py` | ❌ ไม่ต้อง (Blynk Cloud ทำให้) |
| **จำนวน Terminal** | 2 (โปรแกรมหลัก + dashboard) | 1 (โปรแกรมหลักอย่างเดียว) |
| **เห็นภาพกล้อง?** | ✅ ดูได้ผ่าน MJPEG stream | ❌ ไม่ได้ (Blynk ส่งแค่ตัวเลข) |
| **ดูจากมือถือ?** | ✅ WiFi เดียวกัน | ✅ ทุกที่ในโลก (ผ่าน Internet) |
| **ต้องลง Library?** | ✅ `pip install flask` | ❌ ใช้ `urllib` (มาพร้อม Python) |
| **ออกแบบ UI เอง?** | ✅ เต็มที่ (HTML/CSS/JS) | 〰️ ลากวาง widget ใน Blynk App |
| **Offline ทำงาน?** | ✅ ได้ (ทุกอย่างอยู่ในเครื่อง) | ❌ ต้องมี Internet |
| **ค่าใช้จ่าย** | ฟรี 100% | ฟรี (มีข้อจำกัด) / มีแพลนเสียเงิน |
| **ความถี่อัปเดต** | ~25 fps (25 ครั้ง/วิ) | 1 ครั้ง/วินาที (rate limit) |

---

## 7. วิธีตั้งค่า Blynk Cloud

### ขั้นตอนที่ 1: สร้างบัญชี
1. ไปที่ [blynk.cloud](https://blynk.cloud)
2. สมัครบัญชี (ใช้ email)
3. เข้าสู่ระบบ

### ขั้นตอนที่ 2: สร้าง Template
1. ไปหน้า **Templates** → **New Template**
2. ตั้งชื่อ: `Hand Rehab`
3. Hardware: `Other`
4. Connection: `WiFi`

### ขั้นตอนที่ 3: สร้าง Datastreams (10 ตัว)
เข้าไปใน Template → **Datastreams** → สร้างทีละตัว:

| Virtual Pin | ชื่อ | ประเภท | Min | Max |
|-------------|------|--------|-----|-----|
| V0 | FSR Thumb | Integer | 0 | 4095 |
| V1 | FSR Index | Integer | 0 | 4095 |
| V2 | FSR Middle | Integer | 0 | 4095 |
| V3 | FSR Ring | Integer | 0 | 4095 |
| V4 | FSR Pinky | Integer | 0 | 4095 |
| V5 | State | String | - | - |
| V6 | Current Set | Integer | 0 | 10 |
| V7 | Current Rep | Integer | 0 | 20 |
| V8 | Game Score | Integer | 0 | 999 |
| V9 | Game Combo | Integer | 0 | 99 |

### ขั้นตอนที่ 4: สร้าง Device
1. ไปหน้า **Devices** → **New Device**
2. เลือก **From Template** → เลือก `Hand Rehab`
3. **คัดลอก Auth Token** (สำคัญมาก!)

### ขั้นตอนที่ 5: ใส่ Token ในโค้ด
เปิดไฟล์ `blynk_iot/air_pump_blynk.py` บรรทัด 284:
```python
BLYNK_AUTH_TOKEN = "xxxxxxxxxxxxxxxx"   # ← ใส่ Token ตรงนี้!
```

### ขั้นตอนที่ 6: ออกแบบ Dashboard บนมือถือ
1. เปิดแอพ **Blynk IoT** บนมือถือ
2. เลือก Device → แตะไอคอนเครื่องมือ (🔧)
3. เพิ่ม Widget:
   - **Gauge** × 5 → เชื่อม V0-V4 (FSR 5 นิ้ว)
   - **Value Display** → เชื่อม V5 (State)
   - **Value Display** → เชื่อม V6 (Set), V7 (Rep)
   - **Value Display** → เชื่อม V8 (Score), V9 (Combo)

### ขั้นตอนที่ 7: ทดสอบ
```bash
cd blynk_iot
python air_pump_blynk.py
```
- ดูแอพ Blynk → ข้อมูลจะอัปเดตทุก 1 วินาที!

---

## สรุป: สิ่งที่เพิ่มจาก OpenCV เดิม

### Flask Dashboard เพิ่ม:
1. **`json` + `os` import** — สำหรับเขียนไฟล์
2. **`DASHBOARD_FILE` + `FRAME_FILE`** — path ไฟล์ JSON + JPEG
3. **`save_dashboard_data()`** — เขียนข้อมูล + ภาพทุกเฟรม (atomic write)
4. **`dashboard.py`** — Flask web server ทั้งไฟล์ (118 บรรทัด)
5. **`dashboard.html`** — หน้าเว็บ HTML + JavaScript + Chart.js

### Blynk IoT เพิ่ม:
1. **`urllib.request` import** — สำหรับส่ง HTTP
2. **`BLYNK_AUTH_TOKEN` + `BLYNK_URL`** — ตั้งค่า Blynk
3. **`_blynk_update()`** — ส่งค่า 1 ค่าไป Blynk Cloud
4. **`send_to_blynk()`** — ส่งข้อมูล 10 ค่าพร้อมกัน (rate limited 1 วิ)

### จำนวนบรรทัดที่เพิ่ม:

| ส่วน | บรรทัด |
|------|--------|
| `save_dashboard_data()` ใน air_pump_nolog.py | ~42 บรรทัด |
| `dashboard.py` (Flask server ทั้งไฟล์) | 118 บรรทัด |
| `dashboard.html` (หน้าเว็บ) | ~500 บรรทัด |
| Blynk section ใน air_pump_blynk.py | ~40 บรรทัด |
| **รวม** | **~700 บรรทัด** |
