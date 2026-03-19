# คู่มือสอน Blynk IoT — อธิบายทุกบรรทัดโค้ดแบบละเอียด

> เอกสารนี้อธิบาย **ทุกบรรทัดโค้ดที่เพิ่มเข้ามา** สำหรับ Blynk IoT ในโปรเจกต์ Hand Rehab
> เทียบกับโปรแกรม OpenCV เดิมที่รันแค่บนเครื่องเดียว

---

## สารบัญ

1. [ทำไมต้อง Blynk? — ปัญหาของ OpenCV เดิม](#1-ทำไมต้อง-blynk)
2. [Blynk คืออะไร? — อธิบายแบบเข้าใจง่าย](#2-blynk-คืออะไร)
3. [สถาปัตยกรรมระบบ — ก่อน vs หลัง Blynk](#3-สถาปัตยกรรมระบบ)
4. [Blynk HTTP API — หลักการทำงานเบื้องหลัง](#4-blynk-http-api)
5. [โค้ดที่เพิ่ม — Import](#5-โค้ดที่เพิ่ม--import)
6. [โค้ดที่เพิ่ม — ตั้งค่า Blynk](#6-โค้ดที่เพิ่ม--ตั้งค่า-blynk)
7. [โค้ดที่เพิ่ม — ฟังก์ชัน _blynk_update()](#7-โค้ดที่เพิ่ม--ฟังก์ชัน-_blynk_update)
8. [โค้ดที่เพิ่ม — ฟังก์ชัน send_to_blynk()](#8-โค้ดที่เพิ่ม--ฟังก์ชัน-send_to_blynk)
9. [โค้ดที่เปลี่ยน — การเรียกใช้ในแต่ละ State](#9-โค้ดที่เปลี่ยน--การเรียกใช้ในแต่ละ-state)
10. [โค้ดที่ลบ — สิ่งที่ไม่ต้องใช้แล้ว](#10-โค้ดที่ลบ--สิ่งที่ไม่ต้องใช้แล้ว)
11. [สรุปไฟล์ทั้งหมดที่เกี่ยวข้อง](#11-สรุปไฟล์ทั้งหมดที่เกี่ยวข้อง)
12. [วิธีตั้งค่า Blynk Cloud — ขั้นตอนทั้งหมด](#12-วิธีตั้งค่า-blynk-cloud)
13. [การทดสอบและแก้ปัญหา](#13-การทดสอบและแก้ปัญหา)

---

## 1. ทำไมต้อง Blynk?

### ปัญหาของ OpenCV เดิม

โปรแกรม `air_pump_nolog.py` เดิม ใช้ **OpenCV (`cv2.imshow()`)** แสดงผลบนจอคอม:

```
กล้อง → MediaPipe ตรวจมือ → วาด UI → cv2.imshow() → จบ
```

**ข้อจำกัด:**
- ❌ ดูได้แค่บนจอคอมที่รันโปรแกรม
- ❌ เปิดดูบนมือถือไม่ได้
- ❌ อาจารย์/หมอ ดูจากห้องอื่นไม่ได้
- ❌ ไม่มี dashboard แยก ข้อมูลอยู่แค่ในหน้าต่าง OpenCV

### Blynk แก้ปัญหาอะไร?

- ✅ ดูข้อมูลบนมือถือได้ **ทุกที่ในโลก** (ผ่าน Internet)
- ✅ **ไม่ต้องเขียนแอพมือถือ** — ใช้แอพ Blynk IoT ที่มีอยู่แล้ว
- ✅ **ไม่ต้องรัน Server** — Blynk Cloud จัดการให้
- ✅ รัน **Terminal เดียว** จบ (ไม่ต้องรัน 2 โปรแกรมแบบ Flask)

---

## 2. Blynk คืออะไร?

### คำอธิบายแบบง่าย

ลองนึกภาพ **ไลน์** (LINE):
- คุณส่งข้อความ → ข้อความไปเก็บที่ **Server ของ LINE** → เพื่อนเปิดแอพ LINE อ่าน
- คุณไม่ต้องสร้าง Server เอง LINE จัดการให้

**Blynk ก็เหมือนกัน:**
- โปรแกรม Python ส่ง**ข้อมูลเซ็นเซอร์** → ไปเก็บที่ **Blynk Cloud** → เปิด**แอพ Blynk** ดูบนมือถือ
- คุณไม่ต้องสร้าง Server เอง Blynk จัดการให้

### ส่วนประกอบของ Blynk (3 ส่วน)

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   Python Script  │────→│   Blynk Cloud    │←────│   Blynk App      │
│  (คอมพิวเตอร์)    │     │  (Internet)      │     │  (มือถือ)         │
│                  │     │                  │     │                  │
│ air_pump_blynk.py│     │ blynk.cloud      │     │ Blynk IoT App   │
│ ส่งข้อมูล HTTP   │     │ เก็บข้อมูล        │     │ แสดงข้อมูล       │
└──────────────────┘     └──────────────────┘     └──────────────────┘
    ส่วนที่ 1:                ส่วนที่ 2:               ส่วนที่ 3:
    เราเขียนโค้ด              Blynk จัดการให้           ลากวาง Widget
```

### คำศัพท์สำคัญ

| คำศัพท์ | ความหมาย | เปรียบเทียบ |
|---------|----------|-------------|
| **Auth Token** | รหัสผ่านของอุปกรณ์ — ใช้ยืนยันตัวตนเมื่อส่งข้อมูล | เหมือนรหัส WiFi — ต้องใส่ถูกถึงจะเชื่อมต่อได้ |
| **Template** | พิมพ์เขียวของอุปกรณ์ — กำหนดว่ามี Datastream อะไรบ้าง | เหมือนแบบบ้าน — บอกว่าบ้านมีกี่ห้อง |
| **Device** | อุปกรณ์จริง 1 ตัว ที่สร้างจาก Template | เหมือนบ้าน 1 หลัง ที่สร้างจากแบบ |
| **Datastream** | ช่องทางข้อมูล 1 ช่อง (เช่น V0, V1, ...) | เหมือนท่อน้ำ 1 ท่อ — ส่งข้อมูลได้ 1 ค่า |
| **Virtual Pin** | หมายเลขของ Datastream (V0, V1, V2, ...) | เหมือนเบอร์ท่อน้ำ — ท่อ V0, ท่อ V1, ... |
| **Widget** | ตัวแสดงข้อมูลบนมือถือ (Gauge, Graph, Value) | เหมือนมิเตอร์น้ำ — ดูว่าท่อไหนมีน้ำเท่าไหร่ |

---

## 3. สถาปัตยกรรมระบบ

### ก่อนเพิ่ม Blynk (OpenCV อย่างเดียว)

```
┌─────────────────────────────────────────────────────────────┐
│  air_pump_nolog.py                                         │
│                                                             │
│  กล้อง → MediaPipe → อ่าน ESP32 → คำนวณ → วาด UI          │
│                                                   ↓         │
│                                            cv2.imshow()     │
│                                            (จอคอมเท่านั้น)    │
│                                                             │
│  ❌ ข้อมูลไม่ออกไปไหน                                       │
│  ❌ ดูจากมือถือไม่ได้                                        │
└─────────────────────────────────────────────────────────────┘
```

### หลังเพิ่ม Blynk

```
┌─────────────────────────────────────────────────────────────┐
│  air_pump_blynk.py                                         │
│                                                             │
│  กล้อง → MediaPipe → อ่าน ESP32 → คำนวณ → วาด UI          │
│                                                   ↓         │
│                                            cv2.imshow()     │
│                                            (จอคอมเหมือนเดิม) │
│                                                   ↓         │
│                                     ★ send_to_blynk() ★    │
│                                            ↓                │
│                       urllib.request → HTTP GET Request      │
│                                            ↓                │
│                       https://blynk.cloud/external/api      │
│                                            ↓                │
│                       Blynk Cloud เก็บข้อมูล V0-V9          │
│                                            ↓                │
│                       📱 แอพ Blynk IoT บนมือถือ              │
│                       ✅ ดูได้ทุกที่ในโลก!                    │
└─────────────────────────────────────────────────────────────┘
```

### ข้อมูลที่ส่งไป Blynk (10 ค่า)

```
V0 ← fsr_all[0]     → ค่าแรงกดนิ้วโป้ง    (0-4095)
V1 ← fsr_all[1]     → ค่าแรงกดนิ้วชี้     (0-4095)
V2 ← fsr_all[2]     → ค่าแรงกดนิ้วกลาง    (0-4095)
V3 ← fsr_all[3]     → ค่าแรงกดนิ้วนาง     (0-4095)
V4 ← fsr_all[4]     → ค่าแรงกดนิ้วก้อย    (0-4095)
V5 ← state          → สถานะ เช่น "WAITING" (ข้อความ)
V6 ← current_set    → เซตที่กำลังทำ        (1-10)
V7 ← current_rep    → ครั้งที่กำลังทำ       (0-20)
V8 ← game_score     → คะแนนเกม            (0-999)
V9 ← game_combo     → คอมโบปัจจุบัน        (0-99)
```

---

## 4. Blynk HTTP API — หลักการทำงานเบื้องหลัง

### HTTP คืออะไร?

**HTTP** = ภาษาที่ Browser ใช้คุยกับ Website

เวลาคุณพิมพ์ `google.com` ในเว็บ:
1. Browser ส่ง **HTTP GET Request** ไปที่ `https://google.com`
2. Google Server ตอบกลับด้วย **HTML** (หน้าเว็บ)

Blynk ก็ใช้หลักการเดียวกัน:
1. Python ส่ง **HTTP GET Request** ไปที่ `https://blynk.cloud/external/api/update?...`
2. Blynk Cloud รับข้อมูล → เก็บไว้ → ส่งต่อให้แอพมือถือ

### ตัวอย่าง URL จริง

ถ้าต้องการส่งค่า **V0 = 150** (นิ้วโป้ง FSR = 150):

```
https://blynk.cloud/external/api/update?token=abc123def456&V0=150
                                         ↑                ↑
                                    Auth Token         ค่าที่ส่ง
```

แยกส่วน URL:
```
https://blynk.cloud          ← เว็บไซต์ของ Blynk Cloud
/external/api                ← เส้นทาง API
/update                      ← คำสั่ง "อัปเดตค่า"
?token=abc123def456          ← Auth Token (รหัสอุปกรณ์)
&V0=150                      ← Virtual Pin V0 = 150
```

### ลองด้วยมือ (ทดสอบว่า Blynk ทำงาน)

เปิด Terminal แล้วพิมพ์:
```bash
curl "https://blynk.cloud/external/api/update?token=YOUR_TOKEN&V0=999"
```
ถ้าได้ **ไม่มี error** → Blynk Cloud ได้รับค่า V0 = 999 แล้ว!

---

## 5. โค้ดที่เพิ่ม — Import

### โค้ดเดิม (OpenCV อย่างเดียว)
```python
import cv2, mediapipe as mp, serial, time, random, math, json, os
```

### โค้ดใหม่ (เพิ่ม Blynk)
```python
import cv2, mediapipe as mp, serial, time, random, math, json, os
import urllib.request, urllib.error   # สำหรับส่งข้อมูลไป Blynk Cloud
```

### อธิบายทีละบรรทัด

```python
import urllib.request, urllib.error
```

**`import`** = นำเข้าเครื่องมือ (library) เข้ามาใช้ในโปรแกรม

**`urllib.request`** = เครื่องมือสำหรับ **ส่ง HTTP request** (เหมือนเปิดเว็บในโค้ด)
- `urllib` = ย่อมาจาก "URL Library" (เครื่องมือจัดการ URL)
- `.request` = ส่วนที่ทำหน้าที่ **ส่ง request** ออกไป
- มาพร้อมกับ Python **ทุกเครื่อง** (ไม่ต้อง `pip install` เพิ่มเลย!)
- ฟังก์ชันที่เราใช้: `urllib.request.urlopen(url)` = เปิด URL แล้วรอคำตอบ

**`urllib.error`** = เครื่องมือจัดการ **ข้อผิดพลาด** เวลาส่ง request
- ถ้า Internet ขาด → จะเกิด error ตัวนี้
- ถ้า Blynk Cloud ไม่ตอบ → จะเกิด error ตัวนี้
- เรา import ไว้เผื่อ แต่จริงๆ ใช้ `try/except` จับ error ทุกชนิดแทน

**ทำไมไม่ใช้ `requests` library?**
```python
# ❌ ต้อง pip install requests ก่อน (ยุ่งยาก)
import requests
requests.get("https://blynk.cloud/...")

# ✅ ไม่ต้องลงอะไรเพิ่ม มาพร้อม Python เลย!
import urllib.request
urllib.request.urlopen("https://blynk.cloud/...")
```

---

## 6. โค้ดที่เพิ่ม — ตั้งค่า Blynk

### โค้ดเดิม (OpenCV — ส่วนนี้ไม่มี)

ในไฟล์เดิม `air_pump_nolog.py` ส่วนนี้คือ `save_dashboard_data()` ที่เขียน JSON ลงไฟล์
ใน Blynk version เราลบส่วนนั้นออก แล้วเพิ่มโค้ดด้านล่างแทน:

### โค้ดใหม่ (Blynk) — อธิบายทุกบรรทัด

```python
# ============================================================
# Blynk Cloud (ส่งข้อมูลไป Blynk แทน Flask Dashboard)
# ============================================================
```
- **Comment หัวข้อ** = บอกว่าส่วนนี้เกี่ยวกับ Blynk
- ใช้ `====` ทำเส้นขั้น ให้อ่านง่าย

```python
# ★★★ ใส่ Token ของคุณตรงนี้ ★★★
BLYNK_AUTH_TOKEN = "YOUR_BLYNK_TOKEN_HERE"
```
- **`BLYNK_AUTH_TOKEN`** = ตัวแปรเก็บ Auth Token
- ชื่อตัวแปรเป็น **UPPER_CASE** = convention ของ Python สำหรับ **ค่าคงที่** (ค่าที่ไม่ควรเปลี่ยน)
- `"YOUR_BLYNK_TOKEN_HERE"` = **ค่าเริ่มต้น placeholder** — ต้องเปลี่ยนเป็น Token จริง!
- Token จริงจะหน้าตาเป็นแบบ: `"a1B2c3D4e5F6g7H8"`
- ได้จาก Blynk Console → Device → Auth Token

```python
# Datastreams ที่ต้องสร้างใน Blynk:
# V0=FSR โป้ง, V1=FSR ชี้, V2=FSR กลาง, V3=FSR นาง, V4=FSR ก้อย
# V5=State, V6=Set, V7=Rep, V8=Score, V9=Combo
```
- **Comment เอกสาร** = บอกว่าต้องสร้าง Datastream อะไรบ้างใน Blynk Console
- ทำหน้าที่เป็น "แบบฟอร์ม" สำหรับตั้งค่า Blynk
- V0-V4 = ข้อมูล FSR 5 นิ้ว (ตัวเลข)
- V5 = สถานะ (ข้อความ)
- V6-V9 = ข้อมูล Training + Game (ตัวเลข)

```python
BLYNK_URL = "https://blynk.cloud/external/api"
```
- **`BLYNK_URL`** = URL พื้นฐานของ Blynk HTTP API
- ทุก request จะต่อ URL จากตัวนี้ เช่น:
  - `BLYNK_URL + "/update?..."` → `https://blynk.cloud/external/api/update?...`
- เก็บเป็นตัวแปรแทนพิมพ์ซ้ำ → ถ้า Blynk เปลี่ยน URL แก้จุดเดียวจบ

```python
_last_blynk_send = 0
```
- **`_last_blynk_send`** = เก็บ **เวลาที่ส่ง Blynk ล่าสุด** (ตัวเลข Unix timestamp)
- เริ่มที่ `0` = "ยังไม่เคยส่ง" (เวลา 0 = ปี 1970 → น้อยมาก → ส่งได้ทันที)
- ชื่อขึ้นต้นด้วย `_` = **convention ของ Python** บอกว่า "ตัวแปรนี้ใช้ภายใน ไม่ควรเรียกจากข้างนอก"
- ใช้สำหรับ **Rate Limiting** (ควบคุมความถี่ส่ง — ส่งไม่ถี่กว่า 1 วินาที)
- **ทำไมต้อง Rate Limit?**
  1. Blynk Free plan จำกัดจำนวน request ต่อวัน
  2. ส่งถี่เกิน → Blynk Cloud **block** อุปกรณ์
  3. cv2.imshow() วน loop ~25 ครั้ง/วิ → ถ้าส่งทุกเฟรม = 25 request/วิ → เกินลิมิต!

**สรุป: ตัวแปรตั้งค่า 4 ตัว**
| ตัวแปร | ค่า | หน้าที่ |
|--------|-----|--------|
| `BLYNK_AUTH_TOKEN` | `"YOUR_BLYNK_TOKEN_HERE"` | รหัสอุปกรณ์ (ต้องเปลี่ยน!) |
| `BLYNK_URL` | `"https://blynk.cloud/external/api"` | URL ของ API |
| `_last_blynk_send` | `0` | เวลาส่งล่าสุด (rate limit) |

---

## 7. โค้ดที่เพิ่ม — ฟังก์ชัน `_blynk_update()`

### โค้ดทั้งหมด

```python
def _blynk_update(pin, value):                   # ส่งค่า 1 ค่าไป Blynk
    try:
        url = f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&{pin}={value}"
        urllib.request.urlopen(url, timeout=2)
    except:
        pass
```

### อธิบายทีละบรรทัด

#### บรรทัดที่ 1: ประกาศฟังก์ชัน

```python
def _blynk_update(pin, value):
```

- **`def`** = คำสั่งสร้างฟังก์ชัน (ย่อมาจาก "define" = กำหนด)
- **`_blynk_update`** = ชื่อฟังก์ชัน
  - ขึ้นต้นด้วย `_` = ใช้ภายในเท่านั้น (ไม่ได้ออกแบบให้เรียกจากข้างนอก)
  - `blynk` = ชื่อระบบ
  - `update` = หน้าที่ (อัปเดตค่า)
- **`pin`** = พารามิเตอร์ที่ 1 — ชื่อ Virtual Pin (เช่น `"V0"`, `"V5"`)
- **`value`** = พารามิเตอร์ที่ 2 — ค่าที่จะส่ง (เช่น `150`, `"WAITING"`)

**ตัวอย่างการเรียก:**
```python
_blynk_update("V0", 150)       # ส่ง FSR นิ้วโป้ง = 150
_blynk_update("V5", "WAITING") # ส่ง สถานะ = WAITING
_blynk_update("V8", 42)        # ส่ง คะแนนเกม = 42
```

#### บรรทัดที่ 2: เริ่ม try block

```python
    try:
```

- **`try:`** = "ลองทำ" — ถ้าเกิด error จะไม่ทำให้โปรแกรมตาย
- **ทำไมต้อง try?** เพราะส่ง HTTP ผ่าน Internet อาจล้มเหลวได้:
  - Internet ขาด → error!
  - WiFi หลุด → error!
  - Blynk Cloud ล่ม → error!
  - Token ผิด → error!
  - ส่งถี่เกิน → Blynk block → error!
- ถ้าไม่มี try → error ตัวเดียวทำให้ **โปรแกรมทั้งหมดหยุดทำงาน!**

#### บรรทัดที่ 3: สร้าง URL

```python
        url = f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&{pin}={value}"
```

- **`f"..."`** = **f-string** (f = format) — วิธีแทรกตัวแปรลงใน string
- ตัวแปรที่อยู่ใน `{ }` จะถูกแทนที่ด้วยค่าจริง

**ตัวอย่างค่าจริง:**

ถ้าเรียก `_blynk_update("V0", 150)`:
```
BLYNK_URL        = "https://blynk.cloud/external/api"
BLYNK_AUTH_TOKEN = "abc123def456"
pin              = "V0"
value            = 150

url = "https://blynk.cloud/external/api/update?token=abc123def456&V0=150"
      |_______________________________|______|______|____________|___|___|
              BLYNK_URL               /update ?token= AUTH_TOKEN & pin=value
```

**แยกส่วน URL:**
- `https://blynk.cloud/external/api` = ที่อยู่ Blynk API
- `/update` = บอกว่าต้องการ "อัปเดตค่า"
- `?` = เริ่มส่วน query parameters (ข้อมูลที่ส่งไปพร้อม URL)
- `token=abc123def456` = Auth Token (บอก Blynk ว่าเราเป็นอุปกรณ์ตัวไหน)
- `&` = ตัวคั่น parameters
- `V0=150` = อัปเดต Virtual Pin V0 เป็น 150

#### บรรทัดที่ 4: ส่ง HTTP Request

```python
        urllib.request.urlopen(url, timeout=2)
```

- **`urllib.request.urlopen()`** = ฟังก์ชันเปิด URL (ส่ง HTTP GET request)
- เหมือนเปิด Browser แล้วพิมพ์ URL เข้าไป แต่ทำในโค้ด
- **`url`** = URL ที่สร้างไว้ข้างบน
- **`timeout=2`** = ถ้า Blynk ไม่ตอบกลับภายใน **2 วินาที** → ยกเลิก
  - **ทำไมต้อง timeout?** ถ้าไม่ใส่ → โปรแกรมอาจค้างตลอดไปถ้า Internet ช้า!
  - 2 วินาที = นานพอสำหรับ Internet ปกติ + สั้นพอที่จะไม่ทำให้โปรแกรมกระตุก

**กระบวนการเบื้องหลัง:**
```
Python                          Blynk Cloud
  |                                 |
  |--- HTTP GET /update?V0=150 --->|  ← ส่ง request
  |                                 |  ← Blynk เก็บค่า V0 = 150
  |<--- HTTP 200 OK --------------|  ← ตอบกลับว่าสำเร็จ
  |                                 |
  |  (ถ้า timeout 2 วิ)            |
  |--- CANCEL! ←--- [no response] |  ← ยกเลิกถ้าไม่ตอบ
```

#### บรรทัดที่ 5-6: จัดการ error

```python
    except:
        pass
```

- **`except:`** = "ถ้าเกิด error" — จับ error ทุกชนิด
- **`pass`** = "ไม่ทำอะไร" → ข้ามไปทำต่อ

**ทำไมเลือก "ไม่ทำอะไร"?**
- ฟังก์ชันนี้ถูกเรียก **ทุก 1 วินาที** (10 ครั้ง × 10 ค่า = 10 request/วิ)
- ถ้า 1 request ล้มเหลว → ไม่เป็นไร ครั้งหน้าจะส่งค่าใหม่ทับ
- ถ้า print error → ข้อความจะท่วม Terminal ตอน Internet ขาด
- **ปลอดภัย** เพราะ Blynk เป็นแค่ "ส่วนเสริม" — โปรแกรมหลักต้องทำงานต่อได้เสมอ

---

## 8. โค้ดที่เพิ่ม — ฟังก์ชัน `send_to_blynk()`

### โค้ดทั้งหมด

```python
def send_to_blynk(frame=None):                   # ส่งข้อมูลทั้งชุดไป Blynk (ทุก 1 วินาที)
    global _last_blynk_send
    now = time.time()
    if now - _last_blynk_send < 1.0:             # ส่งไม่ถี่กว่า 1 วินาที
        return
    if BLYNK_AUTH_TOKEN == "YOUR_BLYNK_TOKEN_HERE":  # ยังไม่ใส่ Token
        return
    _last_blynk_send = now
    # FSR 5 นิ้ว → V0-V4
    for i in range(5):
        _blynk_update(f"V{i}", fsr_all[i])
    # สถานะ → V5
    _blynk_update("V5", state)
    # Training → V6, V7
    _blynk_update("V6", current_set)
    _blynk_update("V7", current_rep)
    # Game → V8, V9
    _blynk_update("V8", game_score)
    _blynk_update("V9", game_combo)
```

### อธิบายทีละบรรทัด

#### บรรทัดที่ 1: ประกาศฟังก์ชัน

```python
def send_to_blynk(frame=None):
```

- **`send_to_blynk`** = ชื่อฟังก์ชัน — "ส่งข้อมูลไป Blynk"
- **`frame=None`** = พารามิเตอร์ทางเลือก (optional parameter)
  - `= None` หมายความว่า ถ้าไม่ส่งค่ามา จะใช้ `None` (ว่าง) เป็นค่าเริ่มต้น
  - `frame` คือภาพจากกล้อง — แต่ **Blynk ไม่ได้ใช้ภาพ** (ส่งแค่ตัวเลข)
  - **ทำไมยังรับ `frame`?** → เพื่อให้ **เรียกแทนที่ `save_dashboard_data(frame)` ได้โดยตรง** โดยไม่ต้องแก้โค้ดทุกจุดที่เรียก
  - ตัวอย่าง: โค้ดเดิมเรียก `save_dashboard_data(frame)` → เปลี่ยนเป็น `send_to_blynk(frame)` ได้ทันที

#### บรรทัดที่ 2: ใช้ตัวแปร global

```python
    global _last_blynk_send
```

- **`global`** = บอก Python ว่า "ตัวแปร `_last_blynk_send` เป็นตัวแปรนอกฟังก์ชัน"
- **ทำไมต้อง global?** เพราะเราต้อง **เปลี่ยนค่า** `_last_blynk_send` ข้างในฟังก์ชัน
- ถ้าไม่ใส่ `global` → Python จะสร้าง **ตัวแปรใหม่** ชื่อเดียวกันในฟังก์ชัน → ค่าจะไม่ถูกเซฟ

```python
# ❌ ถ้าไม่ใส่ global:
def send_to_blynk(frame=None):
    _last_blynk_send = now  # ← สร้างตัวแปรใหม่ในฟังก์ชัน ไม่ได้แก้ตัวเดิม!

# ✅ ใส่ global:
def send_to_blynk(frame=None):
    global _last_blynk_send
    _last_blynk_send = now  # ← แก้ตัวแปรตัวเดิมที่อยู่ข้างนอก
```

#### บรรทัดที่ 3: จำเวลาปัจจุบัน

```python
    now = time.time()
```

- **`time.time()`** = เวลาปัจจุบัน (ตัวเลข Unix timestamp)
  - เช่น `1710849600.5` = 19 มี.ค. 2026 เวลา 10:00:00.5
- เก็บไว้ในตัวแปร `now` เพื่อใช้เปรียบเทียบกับเวลาส่งล่าสุด

#### บรรทัดที่ 4-5: Rate Limiting (กันส่งถี่เกิน)

```python
    if now - _last_blynk_send < 1.0:
        return
```

- **`now - _last_blynk_send`** = เวลาที่ผ่านไปตั้งแต่ส่งครั้งล่าสุด (วินาที)
- **`< 1.0`** = ถ้ายังไม่ถึง 1 วินาที
- **`return`** = ออกจากฟังก์ชันทันที (ไม่ส่ง!)

**ตัวอย่าง:**
```
เวลา 10:00:00.0  → _last_blynk_send = 0      → 10:00:00 - 0 = มากกว่า 1     → ส่ง!
เวลา 10:00:00.04 → _last_blynk_send = 10:00:00 → 0.04 วิ < 1.0             → ข้าม!
เวลา 10:00:00.08 → _last_blynk_send = 10:00:00 → 0.08 วิ < 1.0             → ข้าม!
...
เวลา 10:00:01.0  → _last_blynk_send = 10:00:00 → 1.0 วิ ≥ 1.0              → ส่ง!
```

**โปรแกรมวน loop 25 ครั้ง/วิ แต่ส่ง Blynk แค่ 1 ครั้ง/วิ!**

#### บรรทัดที่ 6-7: ตรวจ Token

```python
    if BLYNK_AUTH_TOKEN == "YOUR_BLYNK_TOKEN_HERE":
        return
```

- ตรวจว่ายังไม่ได้เปลี่ยน Token จาก placeholder หรือเปล่า
- ถ้ายังเป็น `"YOUR_BLYNK_TOKEN_HERE"` = **ยังไม่ได้ตั้งค่า** → ไม่ส่ง
- **ทำไม?** ถ้าส่ง request ด้วย Token ปลอม → Blynk จะ return error 401 ทุกครั้ง → เปลืองเน็ต

#### บรรทัดที่ 8: จำเวลาส่ง

```python
    _last_blynk_send = now
```

- เซฟเวลาปัจจุบันลง `_last_blynk_send`
- ครั้งหน้าที่เข้าฟังก์ชัน จะใช้ค่านี้ตรวจว่าผ่านไป 1 วินาทีหรือยัง

#### บรรทัดที่ 9-11: ส่ง FSR 5 นิ้ว

```python
    for i in range(5):
        _blynk_update(f"V{i}", fsr_all[i])
```

- **`for i in range(5):`** = วน loop 5 รอบ (i = 0, 1, 2, 3, 4)
- **`f"V{i}"`** = สร้างชื่อ pin:
  - i=0 → `"V0"` (นิ้วโป้ง)
  - i=1 → `"V1"` (นิ้วชี้)
  - i=2 → `"V2"` (นิ้วกลาง)
  - i=3 → `"V3"` (นิ้วนาง)
  - i=4 → `"V4"` (นิ้วก้อย)
- **`fsr_all[i]`** = ค่า FSR ของนิ้วที่ i
  - เช่น `fsr_all = [100, 200, 150, 180, 120]`
  - `fsr_all[0]` = 100 (โป้ง), `fsr_all[4]` = 120 (ก้อย)

**เทียบเท่ากับเขียนแบบนี้ (แต่ยาวกว่า):**
```python
_blynk_update("V0", fsr_all[0])  # นิ้วโป้ง
_blynk_update("V1", fsr_all[1])  # นิ้วชี้
_blynk_update("V2", fsr_all[2])  # นิ้วกลาง
_blynk_update("V3", fsr_all[3])  # นิ้วนาง
_blynk_update("V4", fsr_all[4])  # นิ้วก้อย
```

#### บรรทัดที่ 12-13: ส่งสถานะ

```python
    _blynk_update("V5", state)
```

- ส่งตัวแปร `state` (สถานะปัจจุบัน) ไป V5
- ค่าที่เป็นไปได้: `"MODE_SELECT"`, `"WAITING"`, `"HOLDING"`, `"GAME_PLAYING"` ฯลฯ
- Blynk แสดงเป็นข้อความบน Widget "Value Display"

#### บรรทัดที่ 14-16: ส่ง Training

```python
    _blynk_update("V6", current_set)
    _blynk_update("V7", current_rep)
```

- **V6** = `current_set` = เซตที่กำลังทำ (1, 2, 3)
- **V7** = `current_rep` = ครั้งที่กำลังทำ ในเซตนี้ (0, 1, 2, ..., 10)
- Blynk แสดงเป็นตัวเลขบน Widget "Gauge" หรือ "Value Display"

#### บรรทัดที่ 17-19: ส่ง Game

```python
    _blynk_update("V8", game_score)
    _blynk_update("V9", game_combo)
```

- **V8** = `game_score` = คะแนนเกม (0, 1, 3, 6, 10, ...)
- **V9** = `game_combo` = คอมโบปัจจุบัน (1, 2, 3, 4, ...)
- Blynk แสดงเป็นตัวเลขขนาดใหญ่บน Widget

**สรุป: ส่งทั้งหมด 10 HTTP requests ต่อ 1 ครั้ง (ทุก 1 วินาที)**

---

## 9. โค้ดที่เปลี่ยน — การเรียกใช้ในแต่ละ State

### สิ่งที่เปลี่ยน

ทุกที่ที่เคยเรียก `save_dashboard_data(frame)` → เปลี่ยนเป็น `send_to_blynk(frame)`

### ก่อน (Flask version)
```python
save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
cv2.imshow("Hand Rehab", frame)
```

### หลัง (Blynk version)
```python
send_to_blynk(frame)                  # ส่งข้อมูลไป Blynk
cv2.imshow("Hand Rehab", frame)
```

### ทำไมเปลี่ยนแค่ชื่อฟังก์ชัน?

เพราะ `send_to_blynk(frame)` ออกแบบให้รับ parameter เหมือนกัน:
- รับ `frame` = ภาพจากกล้อง (Flask ใช้บันทึก JPEG, Blynk ไม่ใช้แต่รับไว้เพื่อ compatibility)
- ถูกเรียกตำแหน่งเดียวกัน = ก่อน `cv2.imshow()` เสมอ

### State ทั้งหมด 10 จุดที่เรียก `send_to_blynk(frame)`

| # | State | บรรทัด | อธิบาย |
|---|-------|--------|--------|
| 1 | `MODE_SELECT` | ~405 | หน้าเลือก Training/Game |
| 2 | `HAND_SELECT` | ~434 | หน้าเลือกถุงมือ/มือเปล่า |
| 3 | `TRAINING_SETTINGS` | ~479 | หน้าตั้งค่า Set/Rep/Hold |
| 4 | `CAL_OPEN` | ~523 | Calibrate ขั้น 1 (แบมือ) |
| 5 | `CAL_FIST` | ~582 | Calibrate ขั้น 2 (กำมือ) |
| 6 | `GAME_PLAYING` | ~709 | กำลังเล่นเกม |
| 7 | `GAME_OVER` | ~760 | สรุปเกม |
| 8 | `COMPLETE` | ~843 | สรุป Training |
| 9 | `WAITING/HOLDING` | ~870 | Training กำลังทำ |
| 10 | Main loop bottom | ~1137 | จุดจบ loop (fallback) |

---

## 10. โค้ดที่ลบ — สิ่งที่ไม่ต้องใช้แล้ว

### ลบจาก Flask version → Blynk version:

```python
# ❌ ลบทั้งหมด (ไม่ต้องเขียนไฟล์ JSON + JPEG อีก):

DASHBOARD_FILE = os.path.join(...)           # ← ลบ: ไม่ต้องเขียน JSON แล้ว
FRAME_FILE = os.path.join(...)               # ← ลบ: ไม่ต้องเขียน JPEG แล้ว

def save_dashboard_data(frame=None):         # ← ลบทั้งฟังก์ชัน ~40 บรรทัด
    data = { "timestamp": ..., ... }         #    ไม่ต้องสร้าง dict 18 key
    json.dump(data, f)                       #    ไม่ต้องเขียน JSON
    cv2.imwrite(tmp, frame)                  #    ไม่ต้องเขียน JPEG
    os.replace(tmp, FRAME_FILE)              #    ไม่ต้อง atomic write
```

**ทำไมลบได้?**
- Flask ต้องสื่อสารผ่าน **ไฟล์** (JSON + JPEG) → ต้องเขียนไฟล์ทุกเฟรม
- Blynk ส่งผ่าน **HTTP** โดยตรง → ไม่ต้องเขียนไฟล์เลย
- ลดภาระ disk I/O (ไม่ต้องเขียนไฟล์ 25 ครั้ง/วิ)

---

## 11. สรุปไฟล์ทั้งหมดที่เกี่ยวข้อง

### Flask version (ต้อง 3 ไฟล์ + 2 Terminal)
```
flask_dashboard/
├── air_pump_nolog.py    ← โปรแกรมหลัก (เขียน JSON + JPEG)
├── dashboard.py         ← Flask Web Server (อ่าน JSON + JPEG)
└── templates/
    └── dashboard.html   ← หน้าเว็บ Dashboard
```

### Blynk version (ต้อง 1 ไฟล์ + 1 Terminal)
```
blynk_iot/
└── air_pump_blynk.py   ← โปรแกรมหลัก (ส่ง HTTP ไป Blynk Cloud)
```

### โค้ดที่เพิ่มใน Blynk version (รวม ~40 บรรทัด)

| ส่วน | บรรทัด | หน้าที่ |
|------|--------|--------|
| `import urllib.request, urllib.error` | 1 | นำเข้า HTTP library |
| ตัวแปรตั้งค่า (Token, URL, rate limit) | 5 | ตั้งค่า Blynk |
| Comment อธิบาย Datastreams | 3 | เอกสาร |
| `_blynk_update()` | 6 | ส่ง 1 ค่าไป Blynk |
| `send_to_blynk()` | 17 | ส่ง 10 ค่า + rate limit |
| Header comment | 4 | หัวข้อ Blynk version |
| **รวม** | **~36** | |

---

## 12. วิธีตั้งค่า Blynk Cloud

### ขั้นตอนที่ 1: สมัครบัญชี Blynk
1. เปิดเว็บ [blynk.cloud](https://blynk.cloud)
2. กด **Sign Up** → ใส่ email + password
3. ยืนยัน email → Login เข้าไป

### ขั้นตอนที่ 2: สร้าง Template
1. เมนูซ้าย → **Templates** → **+ New Template**
2. กรอก:
   - Name: `Hand Rehab`
   - Hardware: `Other`
   - Connection Type: `WiFi`
3. กด **Done**

### ขั้นตอนที่ 3: สร้าง Datastreams (10 ตัว)
1. เข้า Template `Hand Rehab` → แท็บ **Datastreams**
2. กด **+ New Datastream** → **Virtual Pin** → สร้างทีละตัว:

| ลำดับ | Virtual Pin | ชื่อ | Data Type | Min | Max |
|-------|-------------|------|-----------|-----|-----|
| 1 | V0 | FSR Thumb | Integer | 0 | 4095 |
| 2 | V1 | FSR Index | Integer | 0 | 4095 |
| 3 | V2 | FSR Middle | Integer | 0 | 4095 |
| 4 | V3 | FSR Ring | Integer | 0 | 4095 |
| 5 | V4 | FSR Pinky | Integer | 0 | 4095 |
| 6 | V5 | State | String | - | - |
| 7 | V6 | Current Set | Integer | 0 | 10 |
| 8 | V7 | Current Rep | Integer | 0 | 20 |
| 9 | V8 | Game Score | Integer | 0 | 999 |
| 10 | V9 | Game Combo | Integer | 0 | 99 |

### ขั้นตอนที่ 4: สร้าง Device
1. เมนูซ้าย → **Devices** → **+ New Device**
2. เลือก **From Template** → เลือก `Hand Rehab`
3. ตั้งชื่อ: `My Hand Rehab`
4. กด **Create**
5. **★ คัดลอก Auth Token!** (ในหน้า Device Info)

### ขั้นตอนที่ 5: ใส่ Token ในโค้ด

เปิดไฟล์ `blynk_iot/air_pump_blynk.py` บรรทัด ~284:

```python
# เปลี่ยนจาก:
BLYNK_AUTH_TOKEN = "YOUR_BLYNK_TOKEN_HERE"

# เป็น Token ที่คัดลอกมา:
BLYNK_AUTH_TOKEN = "a1B2c3D4e5F6g7H8"   # ← Token จริงของคุณ
```

### ขั้นตอนที่ 6: ออกแบบ Dashboard บนมือถือ
1. โหลดแอพ **Blynk IoT** (iOS / Android)
2. Login → เลือก Device `My Hand Rehab`
3. กดไอคอนเครื่องมือ (🔧) → เพิ่ม Widget:
   - **Gauge** × 5 → เชื่อม V0-V4 (FSR 5 นิ้ว)
   - **Value Display** → เชื่อม V5 (State)
   - **Value Display** → เชื่อม V6 (Set), V7 (Rep)
   - **Value Display** → เชื่อม V8 (Score), V9 (Combo)
   - **SuperChart** → เชื่อม V0-V4 (กราฟเส้น real-time)

### ขั้นตอนที่ 7: ทดสอบ!
```bash
cd blynk_iot
python air_pump_blynk.py
```
- เปิดแอพ Blynk บนมือถือ → ข้อมูลจะอัปเดตทุก 1 วินาที! 🎉

---

## 13. การทดสอบและแก้ปัญหา

### ทดสอบด้วย curl (ไม่ต้องรันโปรแกรม)
```bash
# ทดสอบส่งค่า V0 = 999
curl "https://blynk.cloud/external/api/update?token=YOUR_TOKEN&V0=999"

# ทดสอบอ่านค่า V0
curl "https://blynk.cloud/external/api/get?token=YOUR_TOKEN&V0"
```

### ปัญหาที่พบบ่อย

| ปัญหา | สาเหตุ | วิธีแก้ |
|-------|--------|--------|
| ข้อมูลไม่อัปเดตเลย | Token ยังเป็น placeholder | เปลี่ยน Token เป็นค่าจริง |
| ข้อมูลอัปเดตบางที | Internet ไม่เสถียร | ตรวจ WiFi / ใช้สาย LAN |
| ข้อมูลหยุดหลังจากสักพัก | เกิน Rate Limit ของ Blynk | เพิ่มเวลา rate limit จาก 1.0 เป็น 2.0 วิ |
| Error 401 Unauthorized | Token ผิด | ตรวจ Token อีกครั้ง (copy ใหม่จาก Blynk Console) |
| โปรแกรมค้าง | timeout น้อยเกินไป | เพิ่ม timeout จาก 2 เป็น 5 |
| Blynk แสดง Device is Offline | ไม่มี request ส่งมาเกิน 1 นาที | ตรวจว่าโปรแกรม Python ยังทำงานอยู่ |
