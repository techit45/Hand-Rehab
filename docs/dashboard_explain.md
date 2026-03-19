# 📚 คู่มือสอน: ระบบ IoT Dashboard สำหรับ Hand Rehabilitation

> เอกสารนี้อธิบายตั้งแต่พื้นฐานจนถึงทุกบรรทัดของระบบ Dashboard แบบละเอียด เหมาะสำหรับนำไปสอนนักเรียน

---

# 🧱 บทที่ 0: ความรู้พื้นฐาน (ต้องเข้าใจก่อน)

## 0.1 IoT คืออะไร?

**IoT** ย่อมาจาก **Internet of Things** แปลว่า "อินเทอร์เน็ตของสิ่งของ"

```
ปกติ: คนใช้อินเทอร์เน็ต → เปิดเว็บ, ดู YouTube

IoT:  "สิ่งของ" ก็ใช้อินเทอร์เน็ตได้ → เซ็นเซอร์ส่งข้อมูล, ไฟเปิด-ปิดผ่านมือถือ
```

**ตัวอย่างในชีวิตจริง:**

| สิ่งของ | ทำอะไรได้ |
|--------|----------|
| 🌡️ เทอร์โมมิเตอร์อัจฉริยะ | วัดอุณหภูมิ → ส่งค่าขึ้นเว็บ → ดูผ่านมือถือ |
| 💡 หลอดไฟอัจฉริยะ | เปิด-ปิดผ่านแอป → ไม่ต้องกดสวิตช์ |
| 🖐️ ถุงมือฝึกมือของเรา | อ่านแรงกดนิ้ว → ส่งไป Dashboard → หมอดูผ่าน Browser |

**หลักการ IoT มี 3 ส่วน:**

```
┌─────────────┐        ┌─────────────┐        ┌─────────────┐
│   เซ็นเซอร์   │  ────▶  │   ตัวประมวล   │  ────▶  │   หน้าจอ     │
│  (วัดข้อมูล)   │        │  (ส่ง/เก็บ)   │        │  (แสดงผล)    │
└─────────────┘        └─────────────┘        └─────────────┘

ตัวอย่างของเรา:
   FSR Sensor   →    Python + ESP32    →    Dashboard (Browser)
```

---

## 0.2 Web Server (เว็บเซิร์ฟเวอร์) คืออะไร?

**Web Server** = คอมพิวเตอร์ที่ **รอรับคำขอ** แล้ว **ส่งข้อมูลกลับ**

**เปรียบเทียบง่ายๆ:**
```
ร้านอาหาร:
  ลูกค้า (Browser) → สั่งอาหาร (Request) → พ่อครัว (Server) → เสิร์ฟอาหาร (Response)

เว็บ:
  Browser → พิมพ์ URL → Server → ส่งหน้าเว็บกลับมา
```

**ขั้นตอนจริง:**

```
1. คุณพิมพ์ http://localhost:5555 ใน Browser
2. Browser ส่งคำขอ (Request) ไปที่ Server
3. Server (dashboard.py) ได้รับคำขอ
4. Server หาไฟล์ dashboard.html
5. Server ส่ง HTML กลับไป (Response)
6. Browser แสดงหน้าเว็บ
```

**คำศัพท์สำคัญ:**

| คำ | หมายถึง | เปรียบเทียบ |
|----|---------|-------------|
| **Server** | เครื่องที่ให้บริการ | พ่อครัว |
| **Client** | เครื่องที่ขอบริการ | ลูกค้า |
| **Request** | คำขอจาก Client | สั่งอาหาร |
| **Response** | คำตอบจาก Server | เสิร์ฟอาหาร |
| **URL** | ที่อยู่บนเว็บ | ที่อยู่ร้านอาหาร |
| **Port** | ช่องทางเข้า Server | เลขโต๊ะ |
| **localhost** | เครื่องตัวเอง | "ที่นี่เลย" |

---

## 0.3 JSON คืออะไร?

**JSON** ย่อมาจาก **JavaScript Object Notation** = วิธีเขียนข้อมูลที่ **คนอ่านได้** และ **คอมพิวเตอร์อ่านได้**

**เหมือนกับ:** ตารางข้อมูลที่เขียนเป็นข้อความ

```
สมุดประจำตัวนักเรียน (แบบปกติ):
┌──────────┬──────────┐
│ ชื่อ      │ สมชาย    │
│ อายุ      │ 12       │
│ ชั้น      │ ป.6      │
└──────────┴──────────┘

สมุดประจำตัวนักเรียน (แบบ JSON):
{
    "name": "สมชาย",
    "age": 12,
    "class": "ป.6"
}
```

**กฎของ JSON:**

| กฎ | ตัวอย่าง | อธิบาย |
|----|---------|--------|
| ข้อมูลอยู่ใน `{ }` | `{ ... }` | ปีกกาเปิด-ปิด |
| คู่ key:value | `"name": "สมชาย"` | ชื่อ: ค่า |
| key ต้องใส่ `" "` | `"age"` ✅, `age` ❌ | เครื่องหมายคำพูดคู่เท่านั้น |
| คั่นด้วย `,` | `"a": 1, "b": 2` | เครื่องหมายจุลภาค |
| ตัวเลขไม่ใส่ `" "` | `"age": 12` | 12 ไม่มีเครื่องหมายคำพูด |
| list ใช้ `[ ]` | `[1, 2, 3]` | สี่เหลี่ยมเปิด-ปิด |
| True/False ตัวเล็ก | `true`, `false` | ไม่ใช่ `True` แบบ Python |

**ตัวอย่าง JSON ของ Dashboard เรา:**

```json
{
    "timestamp": 1710751200.5,
    "state": "HOLDING",
    "fsr_all": [120, 350, 280, 190, 85],
    "use_glove": true,
    "current_set": 2,
    "game_score": 0
}
```

**Python ↔ JSON:**

```python
import json

# Python dict → JSON string (เขียน)
data = {"name": "สมชาย", "age": 12}
json_text = json.dumps(data)        # '{"name": "สมชาย", "age": 12}'

# JSON string → Python dict (อ่าน)
loaded = json.loads(json_text)       # {"name": "สมชาย", "age": 12}

# Python dict → JSON file (เขียนลงไฟล์)
with open("data.json", "w") as f:
    json.dump(data, f)

# JSON file → Python dict (อ่านจากไฟล์)
with open("data.json", "r") as f:
    loaded = json.load(f)
```

| ฟังก์ชัน | ทำอะไร | จำง่ายๆ |
|---------|--------|--------|
| `json.dumps(dict)` | dict → JSON string | **dump** + **s**tring |
| `json.loads(str)` | JSON string → dict | **load** + **s**tring |
| `json.dump(dict, file)` | dict → เขียนลงไฟล์ | **dump** ลงไฟล์ |
| `json.load(file)` | อ่านจากไฟล์ → dict | **load** จากไฟล์ |

---

## 0.4 API คืออะไร?

**API** ย่อมาจาก **Application Programming Interface** = กฏกติกาในการ **คุยกัน** ระหว่างโปรแกรม

**เปรียบเทียบง่ายๆ:**

```
ร้านอาหาร:
  - เมนู = API specification (บอกว่าสั่งอะไรได้บ้าง)
  - "ขอข้าวผัดกุ้ง 1 จาน" = API Request
  - ข้าวผัดกุ้ง 1 จาน = API Response

Dashboard ของเรา:
  - สิ่งที่สั่งได้:  GET /api/data
  - คำขอ:          Browser เรียก http://localhost:5555/api/data
  - คำตอบ:         JSON ข้อมูลเซ็นเซอร์
```

**API ของ Dashboard เรามี 2 รายการ:**

| URL | วิธี | ส่งอะไรกลับ |
|-----|------|------------|
| `/` | GET | หน้าเว็บ HTML (Dashboard) |
| `/api/data` | GET | ข้อมูล JSON (ค่า FSR, สถานะ, คะแนน) |

**GET คืออะไร?** = วิธีขอข้อมูล (แค่ขอดู ไม่ได้แก้ไขอะไร)

---

## 0.5 HTML คืออะไร?

**HTML** ย่อมาจาก **HyperText Markup Language** = ภาษาสร้าง **โครงสร้าง** หน้าเว็บ

**เหมือนกับ:** โครงกระดูกของร่างกาย — กำหนดว่ามีอะไรอยู่ตรงไหน

```html
<!DOCTYPE html>           ← บอกว่านี่คือไฟล์ HTML
<html>                    ← เริ่มต้นหน้าเว็บ
  <head>                  ← ส่วนหัว (ไม่แสดงบนจอ)
    <title>ชื่อหน้า</title>  ← ชื่อบน tab เบราว์เซอร์
  </head>
  <body>                  ← ส่วนเนื้อหา (แสดงบนจอ)
    <h1>หัวข้อใหญ่</h1>      ← ตัวหนังสือใหญ่
    <p>ข้อความ</p>          ← ย่อหน้า
  </body>
</html>
```

**Tag (แท็ก) หลักที่ใช้ใน Dashboard:**

| Tag | ทำอะไร | ตัวอย่าง |
|-----|--------|---------|
| `<div>` | กล่องใส่ของ (ไม่มีหน้าตาอะไร) | `<div class="card">...</div>` |
| `<span>` | กล่องเล็กๆ ใส่ข้อความ | `<span id="score">0</span>` |
| `<h1>` | หัวข้อใหญ่ | `<h1>Dashboard</h1>` |
| `<canvas>` | พื้นที่วาดรูป (Chart.js ใช้) | `<canvas id="chart"></canvas>` |
| `<script>` | โค้ด JavaScript | `<script>alert("hi")</script>` |
| `<style>` | โค้ด CSS | `<style>body{color:red}</style>` |

**Attribute (คุณสมบัติ) ที่สำคัญ:**

| Attribute | ทำอะไร | ตัวอย่าง |
|-----------|--------|---------|
| `id` | ชื่อเฉพาะ (ไม่ซ้ำกัน) | `id="statusBadge"` |
| `class` | กลุ่ม (ซ้ำได้) | `class="card"` |
| `style` | ตกแต่งเฉพาะจุด | `style="color: red"` |
| `src` | ที่อยู่ไฟล์ | `src="chart.js"` |

**ทำไมต้องมี `id`?**
- เพื่อให้ JavaScript **หา element นั้นเจอ** แล้วเปลี่ยนค่าได้

```html
<span id="score">0</span>                           ← HTML สร้าง

<script>
document.getElementById("score").textContent = 99;   ← JS เปลี่ยนเป็น 99
</script>
```

---

## 0.6 CSS คืออะไร?

**CSS** ย่อมาจาก **Cascading Style Sheets** = ภาษา **ตกแต่ง** หน้าเว็บ

**เหมือนกับ:** เสื้อผ้าของร่างกาย — HTML กำหนดโครงสร้าง, CSS กำหนดหน้าตา

```
HTML (โครงสร้าง) + CSS (ตกแต่ง) = หน้าเว็บสมบูรณ์

เหมือน:
โครงกระดูก + เสื้อผ้า = คนที่แต่งตัวแล้ว
```

**รูปแบบการเขียน CSS:**

```css
selector {
    property: value;
}
```

| ส่วน | หมายถึง | ตัวอย่าง |
|------|---------|---------|
| **selector** | เลือก element ไหน | `.card` (class), `#score` (id), `h1` (tag) |
| **property** | จะแต่งอะไร | `color`, `background`, `font-size` |
| **value** | แต่งเป็นอะไร | `red`, `#ff6b6b`, `16px` |

**ตัวอย่าง CSS ที่ใช้ใน Dashboard:**

```css
/* 1. สีพื้นหลัง — ไล่สีแบบ gradient */
body {
    background: linear-gradient(135deg, #0f0c29, #1a1a3e, #24243e);
    /* linear-gradient = ไล่สีเป็นเส้นตรง
       135deg = มุม 135 องศา (เฉียง)
       สีม่วงเข้ม → น้ำเงินเข้ม → ม่วงเทา */
}

/* 2. สีตัวหนังสือ */
.card-title {
    color: #888;           /* สีเทา */
    font-size: 0.8rem;     /* ขนาดตัวหนังสือ 80% ของปกติ */
    text-transform: uppercase;  /* ตัวพิมพ์ใหญ่ทั้งหมด */
}

/* 3. มุมโค้ง */
.card {
    border-radius: 16px;   /* โค้ง 16px */
}

/* 4. แอนิเมชัน hover (เมื่อเลื่อนเมาส์ไปวาง) */
.card:hover {
    transform: translateY(-2px);  /* ขยับขึ้น 2px */
    box-shadow: 0 8px 30px rgba(0,0,0,0.3);  /* เงา */
}
```

**สีในโค้ด:**

| รูปแบบ | ตัวอย่าง | อธิบาย |
|--------|---------|--------|
| ชื่อสี | `red` | สีแดง |
| Hex | `#ff6b6b` | `ff`=แดง, `6b`=เขียว, `6b`=น้ำเงิน |
| rgba | `rgba(255,255,255,0.04)` | Red,Green,Blue,ความโปร่งใส |

---

## 0.7 JavaScript คืออะไร?

**JavaScript** = ภาษาที่ทำให้หน้าเว็บ **มีชีวิต** (เปลี่ยนแปลงได้)

```
HTML = โครง (ร่างกาย)
CSS  = หน้าตา (เสื้อผ้า)
JS   = พฤติกรรม (การเคลื่อนไหว)
```

**ตัวอย่างสิ่งที่ JavaScript ทำได้:**
- เปลี่ยนข้อความบนหน้าเว็บ
- ดึงข้อมูลจาก API
- วาดกราฟ
- ทำให้ปุ่มกดได้

**คำสั่ง JavaScript ที่ใช้ใน Dashboard:**

### 1. หา Element:
```javascript
document.getElementById("score")
// หา element ที่มี id="score"
// เหมือน: หาคนที่ชื่อ "score" ในห้อง
```

### 2. เปลี่ยนข้อความ:
```javascript
document.getElementById("score").textContent = 99;
// เปลี่ยนข้อความใน element ที่หาเจอ เป็น "99"
```

### 3. เปลี่ยน CSS:
```javascript
document.getElementById("bar").style.width = "50%";
// เปลี่ยนความกว้างของ element เป็น 50%
```

### 4. เปลี่ยน class:
```javascript
document.getElementById("badge").className = "online";
// เปลี่ยน class CSS (เปลี่ยนหน้าตาทั้งชุด)
```

### 5. ดึงข้อมูลจาก API (fetch):
```javascript
fetch('/api/data')               // เรียก URL นี้
    .then(r => r.json())         // แปลง response เป็น JSON
    .then(data => {              // ใช้ data ทำอะไรสักอย่าง
        console.log(data);
    });
```

**`fetch()` คืออะไร?**
```
fetch('/api/data')  →  ส่ง Request ไป Server
       ↓
Server ประมวลผล
       ↓
ได้ Response กลับมา  →  .then(r => r.json())  →  แปลงเป็น JSON
       ↓
ได้ data  →  .then(data => {...})  →  เอา data ไปใช้
```

เหมือน: **สั่งของออนไลน์**
1. สั่งของ (`fetch`)
2. รอของส่ง (`.then`)
3. ของมาถึง (`data`)

### 6. ทำซ้ำทุก X มิลลิวินาที:
```javascript
setInterval(updateDashboard, 200);
// เรียก updateDashboard() ทุก 200ms (5 ครั้ง/วินาที)
// เหมือน: ตั้งนาฬิกาปลุกทุก 0.2 วินาที
```

### 7. Arrow Function (ฟังก์ชันย่อ):
```javascript
// แบบปกติ:
function add(a, b) { return a + b; }

// แบบ Arrow (ย่อ):
const add = (a, b) => a + b;

// .then(r => r.json()) หมายถึง:
// .then(function(r) { return r.json(); })
```

---

## 0.8 Flask คืออะไร?

**Flask** = เครื่องมือ Python สำหรับสร้าง **Web Server** แบบง่ายๆ

**เปรียบเทียบ:**
```
Flask เหมือน "เตาแก๊ส" — เครื่องมือที่ทำให้ Python ปรุงอาหาร (สร้างเว็บ) ได้
```

**โค้ด Flask ง่ายที่สุดในโลก (5 บรรทัด):**

```python
from flask import Flask          # 1. นำเข้า Flask
app = Flask(__name__)            # 2. สร้างเว็บเซิร์ฟเวอร์

@app.route("/")                  # 3. ถ้าใครเข้า /
def hello():                     # 4. ให้ทำฟังก์ชันนี้
    return "สวัสดีครับ!"           # 5. ส่งข้อความกลับ

app.run(port=5555)               # 6. เปิด Server ที่ port 5555
```

**ผลลัพธ์:** เปิด http://localhost:5555 → เห็นข้อความ "สวัสดีครับ!"

**คำศัพท์ Flask:**

| คำ | หมายถึง | เปรียบเทียบ |
|----|---------|-------------|
| `@app.route("/path")` | กำหนดว่า path ไหนทำอะไร | เมนูอาหาร: เมนูที่ 1 = ข้าวผัด |
| `return` | ส่งข้อมูลกลับ Client | เสิร์ฟอาหาร |
| `render_template("file.html")` | ส่งไฟล์ HTML กลับ | เสิร์ฟอาหารจานสวย |
| `jsonify(dict)` | ส่ง JSON กลับ | เสิร์ฟข้อมูลดิบ |
| `app.run()` | เปิด Server | เปิดร้าน! |

---

## 0.9 ทุกอย่างมาเชื่อมกันอย่างไร?

```
เซ็นเซอร์ FSR (ฮาร์ดแวร์)             เว็บ Browser (ลูกค้า)
     │                                     │
     │ ค่าตัวเลข                             │ พิมพ์ URL
     ▼                                     ▼
┌──────────┐   เขียน JSON   ┌──────────┐   ส่ง HTML    ┌──────────┐
│  ESP32   │ ──────────▶   │  Python  │ ◀──────────  │  Flask   │
│(Arduino) │   Serial      │ (หลัก)   │   อ่าน JSON   │ (Server) │
└──────────┘               └──────────┘              └──────────┘
                                │                        │
                                ▼                        ▼
                        dashboard_data.json      dashboard.html
                        (ไฟล์ข้อมูลกลาง)          (หน้าเว็บสวยๆ)
```

**สรุป: ใครทำอะไร**

| ตัว | ภาษา | ทำอะไร |
|-----|------|--------|
| ESP32 | C++ (Arduino) | อ่าน FSR → ส่ง Serial |
| air_pump_nolog.py | Python | อ่าน Serial → ประมวลผล → เขียน JSON |
| dashboard.py | Python (Flask) | อ่าน JSON → ส่ง API + HTML |
| dashboard.html | HTML + CSS + JS | แสดงผลสวยๆ บน Browser |


---

# 🌐 ภาพรวมทั้งระบบ (เจาะลึกเข้าโค้ด)

ระบบ IoT Dashboard ประกอบด้วย **3 ส่วน** ที่ทำงานร่วมกัน:

```
┌─────────────────────┐
│  air_pump_nolog.py   │  ← โปรแกรมหลัก (ฝึกมือ + อ่านเซ็นเซอร์)
│  เขียน JSON ทุกเฟรม   │
└──────────┬──────────┘
           │  เขียนไฟล์
           ▼
┌─────────────────────┐
│ dashboard_data.json  │  ← ไฟล์ JSON (ข้อมูลกลาง)
│ เก็บสถานะล่าสุด       │
└──────────┬──────────┘
           │  อ่านไฟล์
           ▼
┌─────────────────────┐
│   dashboard.py       │  ← Flask Server (ส่งข้อมูลให้เว็บ)
│   ส่ง HTML + API     │
└──────────┬──────────┘
           │  HTTP
           ▼
┌─────────────────────┐
│  dashboard.html      │  ← หน้าเว็บ (แสดงผลใน Browser)
│  ดึง API ทุก 200ms   │
└─────────────────────┘
```

**หลักการง่ายๆ:**
- โปรแกรมฝึกมือ **เขียน** ข้อมูลลงไฟล์
- Dashboard **อ่าน** ข้อมูลจากไฟล์ แล้ว**แสดง**บน Browser

---

## 📂 ไฟล์ทั้งหมดที่เกี่ยวข้อง

```
Hand/
├── air_pump_nolog.py           ← โปรแกรมหลัก (แก้ไข +35 บรรทัด)
├── dashboard.py                ← Flask Server (ไฟล์ใหม่ 93 บรรทัด)
├── templates/
│   └── dashboard.html          ← หน้าเว็บ Dashboard (ไฟล์ใหม่)
└── dashboard_data.json         ← ไฟล์ข้อมูล (สร้างอัตโนมัติตอนรัน)
```

---

# ส่วนที่ 1: แก้ไข air_pump_nolog.py

## 1.1 เพิ่ม import

```python
import cv2, mediapipe as mp, serial, time, random, math, json, os
```

| ชื่อ | ทำอะไร |
|------|--------|
| `json` | อ่าน/เขียนข้อมูลแบบ JSON (JavaScript Object Notation) |
| `os` | จัดการไฟล์ เช่น หาที่อยู่ของไฟล์ |

**ทำไมต้องใช้ JSON?**
- JSON คือรูปแบบข้อมูลที่ **ทุกภาษา** อ่านได้ (Python, JavaScript, ...)
- มีลักษณะแบบ `{"key": "value"}` — เหมือน Dictionary ของ Python
- เป็นมาตรฐานในโลก IoT สำหรับแลกเปลี่ยนข้อมูลระหว่างอุปกรณ์

---

## 1.2 กำหนดที่อยู่ไฟล์ JSON

```python
DASHBOARD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard_data.json")
```

**ทีละส่วน:**

| โค้ด | ความหมาย | ตัวอย่าง |
|------|----------|---------|
| `__file__` | ชื่อไฟล์ Python ที่กำลังรัน | `air_pump_nolog.py` |
| `os.path.abspath(__file__)` | เปลี่ยนเป็นที่อยู่เต็ม | `/Users/techit/.../air_pump_nolog.py` |
| `os.path.dirname(...)` | เอาแค่โฟลเดอร์ (ไม่เอาชื่อไฟล์) | `/Users/techit/.../Hand/` |
| `os.path.join(..., "dashboard_data.json")` | ต่อชื่อไฟล์เข้าไป | `/Users/techit/.../Hand/dashboard_data.json` |

**ทำไมต้องทำซับซ้อนขนาดนี้?**
- เพื่อให้ไฟล์ JSON อยู่ **ข้างๆ โปรแกรม** เสมอ ไม่ว่าจะรันจากโฟลเดอร์ไหน

---

## 1.3 ฟังก์ชัน save_dashboard_data()

```python
def save_dashboard_data():
```

ฟังก์ชันนี้ **เก็บสถานะทุกอย่าง** ของโปรแกรมลงไฟล์ JSON

### ข้อมูลที่เก็บ:

```python
    data = {
        "timestamp": time.time(),
```
- `time.time()` = เวลาปัจจุบัน เป็นตัวเลข เช่น `1710751200.5`
- ใช้ตรวจว่าโปรแกรมยัง **online** อยู่ไหม (ถ้าค่านี้เก่าเกิน 5 วิ = offline)

```python
        "state": state,
```
- สถานะปัจจุบันของโปรแกรม เช่น:
  - `"MODE_SELECT"` = เลือกโหมด
  - `"WAITING"` = รอทำท่า
  - `"HOLDING"` = ค้างท่าอยู่
  - `"GAME_PLAYING"` = กำลังเล่นเกม

```python
        "game_mode": game_mode,
```
- โหมด: `"TRAINING"` (ฝึก) หรือ `"GAME"` (เกม)

```python
        "use_glove": use_glove,
```
- ใช้ถุงมือไหม? `True` = ใช้ถุงมือ, `False` = มือเปล่า

```python
        "fsr_all": list(fsr_all),
```
- ค่าเซ็นเซอร์แรงกด (FSR) ทั้ง 5 นิ้ว เช่น `[120, 350, 280, 190, 85]`
- ลำดับ: `[โป้ง, ชี้, กลาง, นาง, ก้อย]`
- ค่า 0 = ไม่กด, ค่า 1023 = กดแรงสุด
- `list()` = แปลงให้เป็น list ธรรมดา (JSON เขียน list ได้ แต่เขียน array แบบ Python ไม่ได้)

```python
        "fsr_baselines": list(fsr_baselines),
```
- ค่าฐาน (ค่าตอนไม่กดเลย) ของ FSR แต่ละนิ้ว
- ใช้คำนวณ "แรงจริง" = ค่าปัจจุบัน - ค่าฐาน

```python
        "fsr_pinky": fsr_pinky,
```
- ค่า FSR นิ้วก้อยโดยเฉพาะ (ใช้เป็นตัวอ้างอิงหลัก)

```python
        "fsr_threshold": FIST_THRESHOLD,
```
- ค่าขั้นต่ำที่นับว่า "กำมือ" เช่น `120`
- ถ้า FSR > 120 = กำมือ, FSR < 120 = แบมือ

```python
        "current_set": current_set,
        "total_sets": TOTAL_SETS,
```
- เซตปัจจุบัน / เซตทั้งหมด เช่น เซต `2` จาก `3`

```python
        "current_rep": current_rep,
        "reps_per_set": REPS_PER_SET,
```
- ครั้งปัจจุบัน / ครั้งต่อเซต เช่น ครั้งที่ `5` จาก `10`

```python
        "current_phase": current_phase,
```
- ท่าปัจจุบัน: `"OPEN"` (แบมือ) หรือ `"CLOSE"` (กำมือ)

```python
        "total_reps_done": total_reps_done,
```
- จำนวนครั้งที่ทำสำเร็จรวมทุกเซต

```python
        "game_score": game_score,
        "game_combo": game_combo,
        "game_max_combo": game_max_combo,
        "total_catches": total_catches,
```
- ข้อมูลเกม: คะแนน, คอมโบปัจจุบัน, คอมโบสูงสุด, จับตัวตุ๋นได้กี่ตัว

```python
        "hold_time": HOLD_TIME,
```
- เวลาที่ต้องค้างท่า (วินาที) เช่น `5`

```python
        "pump_assist": pump_assist,
```
- ปั๊มลมช่วยเหลือเปิดอยู่ไหม? `True`/`False`

### การเขียนลงไฟล์:

```python
    try:
        with open(DASHBOARD_FILE, "w") as f:
            json.dump(data, f)
    except:
        pass
```

| โค้ด | ความหมาย |
|------|----------|
| `try:` | ลอง... |
| `open(DASHBOARD_FILE, "w")` | เปิดไฟล์ mode "w" = write (เขียนทับ) |
| `as f` | เรียกไฟล์ว่า `f` |
| `json.dump(data, f)` | แปลง dict เป็น JSON แล้วเขียนลง f |
| `except: pass` | ถ้าเขียนไม่ได้ (เช่น disk เต็ม) → ข้ามไป ไม่ crash |

---

## 1.4 เรียกฟังก์ชัน (1 บรรทัด)

```python
        save_dashboard_data()                    # ← เพิ่มบรรทัดนี้
        cv2.imshow("Hand Rehab", frame)          # โค้ดเดิม
```

- เรียกก่อน `cv2.imshow()` = **เขียน JSON ก่อนแสดงจอ** ทุกเฟรม
- ทำให้ Dashboard ได้ข้อมูลล่าสุดเสมอ

---

# ส่วนที่ 2: dashboard.py (Flask Server)

## ภาพรวม

ไฟล์นี้เป็น **เว็บเซิร์ฟเวอร์** ที่ทำ 2 อย่าง:
1. ส่งหน้าเว็บ Dashboard (HTML)
2. ส่งข้อมูล JSON ให้เว็บ (API)

---

## 2.1 Import

```python
from flask import Flask, jsonify, render_template
import json, os, time
```

| ชื่อ | ทำอะไร |
|------|--------|
| `Flask` | ตัวสร้างเว็บเซิร์ฟเวอร์ |
| `jsonify` | แปลง dict เป็น JSON response (ส่งตอบเว็บ) |
| `render_template` | โหลดไฟล์ HTML จากโฟลเดอร์ `templates/` |
| `json` | อ่านไฟล์ JSON |
| `os` | จัดการ path ไฟล์ |
| `time` | ดูเวลาปัจจุบัน |

---

## 2.2 สร้าง Flask app

```python
app = Flask(__name__)
```

- `Flask(__name__)` = สร้างเว็บเซิร์ฟเวอร์ใหม่
- `__name__` = "ชื่อโปรแกรมนี้" — Flask ใช้หาโฟลเดอร์ `templates/`

---

## 2.3 กำหนดค่าคงที่

```python
DASHBOARD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard_data.json")
```
- ที่อยู่ไฟล์ JSON ที่โปรแกรมฝึกมือเขียน (เหมือนใน air_pump_nolog.py)

```python
fsr_history = []
MAX_HISTORY = 100
```
- `fsr_history` = list เก็บค่า FSR ย้อนหลัง (สำหรับวาดกราฟ)
- `MAX_HISTORY` = เก็บสูงสุด 100 จุด (ไม่ให้ memory เยอะเกินไป)

---

## 2.4 Route "/" — หน้าแรก

```python
@app.route("/")
def index():
    return render_template("dashboard.html")
```

**ทำอะไร:** เมื่อเปิด `http://localhost:5555/` → ส่งไฟล์ `templates/dashboard.html`

**อธิบาย:**
| โค้ด | ความหมาย |
|------|----------|
| `@app.route("/")` | ถ้ามีคนเข้าเว็บที่ path "/" (หน้าแรก) |
| `def index():` | ให้ทำฟังก์ชันนี้ |
| `render_template("dashboard.html")` | ส่งไฟล์ HTML จาก `templates/` กลับไป |

---

## 2.5 Route "/api/data" — API ส่งข้อมูล

```python
@app.route("/api/data")
def api_data():
    global fsr_history
```

**ทำอะไร:** เมื่อเว็บเรียก `/api/data` → อ่าน JSON + ส่งข้อมูลกลับ

- `global fsr_history` = ใช้ตัวแปร `fsr_history` จากข้างนอกฟังก์ชัน
  (เพราะต้องเก็บประวัติไว้ข้ามรอบ)

### อ่านไฟล์ JSON:

```python
    try:
        with open(DASHBOARD_FILE, "r") as f:
            data = json.load(f)
```
- `open(..., "r")` = เปิดอ่าน (read)
- `json.load(f)` = แปลง JSON → dict Python

### ตรวจ Online/Offline:

```python
        age = time.time() - data.get("timestamp", 0)
        data["online"] = age < 5
```
| โค้ด | ความหมาย |
|------|----------|
| `time.time()` | เวลาปัจจุบัน |
| `data.get("timestamp", 0)` | เวลาที่โปรแกรมเขียนข้อมูล (ถ้าไม่มี = 0) |
| `age` | อายุข้อมูล = ปัจจุบัน - ตอนเขียน |
| `age < 5` | ถ้าน้อยกว่า 5 วินาที = online (`True`) |

### เก็บประวัติ FSR:

```python
        fsr_history.append({
            "time": round(time.time(), 1),
            "fsr": data.get("fsr_all", [0,0,0,0,0])
        })
        if len(fsr_history) > MAX_HISTORY:
            fsr_history = fsr_history[-MAX_HISTORY:]
```
| โค้ด | ความหมาย |
|------|----------|
| `fsr_history.append({...})` | เพิ่มข้อมูลใหม่เข้า list |
| `"time": round(time.time(), 1)` | เวลา ปัดทศนิยม 1 ตำแหน่ง |
| `"fsr": data.get(...)` | ค่า FSR 5 นิ้ว |
| `if len(...) > MAX_HISTORY` | ถ้ามีเกิน 100 จุด |
| `fsr_history[-MAX_HISTORY:]` | เก็บแค่ 100 จุดสุดท้าย |

### ส่งข้อมูลกลับ:

```python
        data["fsr_history"] = fsr_history
        return jsonify(data)
```
- ใส่ประวัติ FSR เข้าไปใน data
- `jsonify(data)` = แปลง dict → JSON แล้วส่งกลับ Browser

### กรณีไม่มีไฟล์:

```python
    except (FileNotFoundError, json.JSONDecodeError):
        return jsonify({
            "online": False,
            "state": "MODE_SELECT",
            ...
        })
```
- ถ้ายังไม่มีไฟล์ JSON (โปรแกรมฝึกมือยังไม่ได้เปิด)
- → ส่ง demo data กลับไป (ให้หน้าเว็บแสดงอะไรสักอย่างได้)

---

## 2.6 รัน Server

```python
if __name__ == "__main__":
    print("=" * 50)
    print("  Hand Rehab Dashboard")
    print("  เปิด Browser → http://localhost:5555")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5555, debug=True)
```

| โค้ด | ความหมาย |
|------|----------|
| `if __name__ == "__main__":` | ถ้ารันไฟล์นี้โดยตรง (ไม่ใช่ import) |
| `app.run(...)` | เริ่มเว็บเซิร์ฟเวอร์ |
| `host="0.0.0.0"` | รับ connection จากทุก IP (ไม่ใช่แค่ localhost) |
| `port=5555` | ใช้ port 5555 (port 5000 ถูก macOS AirPlay ใช้) |
| `debug=True` | โหมด debug (แก้โค้ดแล้ว refresh ได้เลย) |

---

# ส่วนที่ 3: dashboard.html (หน้าเว็บ)

## ภาพรวม

ไฟล์ HTML นี้แบ่งออกเป็น 3 ส่วน:

```
┌─────────────────────────────────────┐
│            <head>                    │  ← CSS + โหลด Chart.js
├─────────────────────────────────────┤
│            <body>                    │  ← HTML (โครงสร้างหน้าเว็บ)
├─────────────────────────────────────┤
│            <script>                  │  ← JavaScript (ดึง API + อัปเดต)
└─────────────────────────────────────┘
```

---

## 3.1 Head — โหลดเครื่องมือ

```html
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
```
- โหลด **Chart.js** จาก CDN (Content Delivery Network)
- Chart.js = ไลบรารีวาดกราฟ (เส้น, แท่ง, วงกลม) บน HTML
- ใช้ CDN = ไม่ต้อง download ไฟล์มาเอง

```html
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
```
- โหลดฟอนต์ **Inter** จาก Google Fonts (ฟอนต์สวย อ่านง่าย)

---

## 3.2 CSS — ตกแต่งหน้าเว็บ

### Glassmorphism (กระจกฝ้า):
```css
.card {
    background: rgba(255,255,255,0.04);   /* พื้นหลังขาว 4% (แทบมองไม่เห็น) */
    border: 1px solid rgba(255,255,255,0.08); /* ขอบขาว 8% */
    backdrop-filter: blur(10px);          /* เบลอพื้นหลัง 10px = เอฟเฟกต์กระจกฝ้า */
    border-radius: 16px;                  /* มุมโค้ง */
}
```

### Grid (จัดเรียง Card):
```css
.grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 20px;
}
```
- `display: grid` = จัดเรียงแบบตาราง
- `repeat(auto-fit, minmax(320px, 1fr))` = ใส่ได้หลายคอลัมน์ (แต่ละอันกว้างอย่างน้อย 320px)
- `gap: 20px` = ระยะห่างระหว่าง card

### Gradient text (ข้อความไล่สี):
```css
.header h1 {
    background: linear-gradient(90deg, #64dfdf, #80ffdb, #48bfe3);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
```
- สร้างข้อความที่มีสี **ไล่จากฟ้า → เขียว → ฟ้า**

---

## 3.3 Body — โครงสร้าง HTML

### Header:
```html
<div class="header">
    <h1>🖐️ Hand Rehab Dashboard</h1>
    <span id="statusBadge" class="status-badge status-offline">⏳ Waiting...</span>
</div>
```
- `id="statusBadge"` = ให้ JavaScript เข้าถึงได้ (เปลี่ยนข้อความ Online/Offline)

### Card: FSR 5 นิ้ว
```html
<div class="fsr-bar-wrapper">
    <div class="fsr-value" id="fsr0">0</div>          <!-- ค่าตัวเลข -->
    <div class="fsr-bar-track">                        <!-- แท่งพื้นหลัง -->
        <div class="fsr-bar" id="fsrBar0"              <!-- แท่งที่เปลี่ยนความสูง -->
             style="height:0; background: linear-gradient(to top, #ff6b6b, #ff8e8e);">
        </div>
    </div>
    <div class="fsr-label">👍 โป้ง</div>                <!-- ชื่อนิ้ว -->
</div>
```
- มี 5 ชุด (0-4) สำหรับ 5 นิ้ว
- JavaScript จะเปลี่ยน `height` ของ `.fsr-bar` ตามค่า FSR

### Card: Training Progress
```html
<div class="progress-bar">
    <div id="setProgress" class="progress-fill"
         style="width: 33%; background: linear-gradient(90deg, #06d6a0, #64dfdf);">
    </div>
</div>
<span id="setText" class="progress-text">1/3</span>
```
- `width: 33%` = ความกว้างของแถบ progress
- JavaScript จะเปลี่ยน `width` ตาม set/rep ปัจจุบัน

### กราฟ Chart.js:
```html
<canvas id="fsrChart"></canvas>
```
- `<canvas>` = พื้นที่วาดรูป (Chart.js ใช้ canvas ในการวาดกราฟ)

---

## 3.4 JavaScript — ดึงข้อมูล + อัปเดตหน้าเว็บ

### สร้างกราฟ Chart.js:

```javascript
const ctx = document.getElementById('fsrChart').getContext('2d');
```
- หา `<canvas>` ที่มี id=`fsrChart` → เอา context แบบ 2D มา (สำหรับวาดรูป)

```javascript
const fsrChart = new Chart(ctx, {
    type: 'line',                // กราฟเส้น
    data: {
        labels: [],              // แกน X (จะใส่ทีหลัง)
        datasets: [
            { label: 'โป้ง',  data: [], borderColor: '#ff6b6b', ... },
            { label: 'ชี้',    data: [], borderColor: '#fca311', ... },
            { label: 'กลาง',  data: [], borderColor: '#06d6a0', ... },
            { label: 'นาง',   data: [], borderColor: '#118ab2', ... },
            { label: 'ก้อย',   data: [], borderColor: '#7b2ff7', ... },
        ]
    },
    options: {
        animation: { duration: 0 },     // ปิดอนิเมชัน (ให้เร็ว)
        scales: {
            y: { min: 0, max: 1023 },    // แกน Y: 0-1023 (ค่า FSR)
        }
    }
});
```
- สร้างกราฟเส้น 5 เส้น (5 นิ้ว) แต่ละเส้นสีต่างกัน

### ฟังก์ชัน updateDashboard():

```javascript
function updateDashboard() {
    fetch('/api/data')                      // ← เรียก API
        .then(r => r.json())                // ← แปลงเป็น JSON
        .then(data => {
            // อัปเดตทุกอย่างตามข้อมูลที่ได้
        });
}
```

**`fetch()` คืออะไร?**
- คำสั่ง JavaScript สำหรับ **ดึงข้อมูลจาก URL**
- `fetch('/api/data')` = เรียก  `http://localhost:5555/api/data`
- `.then(r => r.json())` = พอได้ response กลับมา → แปลงเป็น JSON
- `.then(data => {...})` = พอแปลงเสร็จ → ทำอะไรกับข้อมูล

### อัปเดต Online/Offline:

```javascript
const badge = document.getElementById('statusBadge');
if (data.online) {
    badge.className = 'status-badge status-online';
    badge.textContent = '🟢 Online';
} else {
    badge.className = 'status-badge status-offline';
    badge.textContent = '🔴 Offline';
}
```
- `document.getElementById('statusBadge')` = หา element ที่มี id นั้น
- `badge.className = ...` = เปลี่ยน class CSS (เปลี่ยนสี)
- `badge.textContent = ...` = เปลี่ยนข้อความ

### อัปเดต FSR bars:

```javascript
const fsr = data.fsr_all || [0,0,0,0,0];   // ค่า FSR 5 นิ้ว
for (let i = 0; i < 5; i++) {
    document.getElementById('fsr' + i).textContent = fsr[i];   // ค่าตัวเลข
    const pct = Math.min(100, (fsr[i] / 1023) * 100);          // % ของค่าสูงสุด
    document.getElementById('fsrBar' + i).style.height = pct + '%';  // ความสูงแท่ง
}
```
- วน 5 รอบ (5 นิ้ว)
- แปลงค่า FSR (0-1023) เป็น % (0-100)
- เปลี่ยนความสูงของแท่งกราฟ

### อัปเดต Training Progress:

```javascript
const setPct = (data.current_set / data.total_sets) * 100;
document.getElementById('setProgress').style.width = setPct + '%';
document.getElementById('setText').textContent = data.current_set + '/' + data.total_sets;
```
- คำนวณ % = เซตปัจจุบัน / เซตทั้งหมด × 100
- เปลี่ยน `width` ของ progress bar

### อัปเดตกราฟ:

```javascript
const history = data.fsr_history || [];
if (history.length > 0) {
    fsrChart.data.labels = history.map((_, i) => i);          // แกน X: 0, 1, 2, ...
    for (let f = 0; f < 5; f++) {
        fsrChart.data.datasets[f].data = history.map(h => h.fsr[f]);  // ค่า FSR
    }
    fsrChart.update();                                        // วาดกราฟใหม่
}
```
- `history.map((_, i) => i)` = สร้าง array [0, 1, 2, ...] สำหรับแกน X
- `history.map(h => h.fsr[f])` = ดึงค่า FSR นิ้วที่ f จากทุกจุด
- `fsrChart.update()` = สั่ง Chart.js วาดกราฟใหม่

### วนทุก 200ms:

```javascript
setInterval(updateDashboard, 200);
updateDashboard();
```
- `setInterval(fn, 200)` = เรียก `updateDashboard()` ทุก 200 มิลลิวินาที (5 ครั้ง/วินาที)
- `updateDashboard()` บรรทัดสุดท้าย = เรียก 1 ครั้งทันทีตอนเปิดหน้า (ไม่ต้องรอ 200ms)

---

# 🚀 วิธีรันทั้งระบบ

### ขั้นที่ 1: ติดตั้ง Flask (ทำครั้งเดียว)
```bash
pip install flask
```

### ขั้นที่ 2: เปิด Terminal 2 หน้าต่าง

**Terminal 1 — โปรแกรมฝึกมือ:**
```bash
python air_pump_nolog.py
```

**Terminal 2 — Dashboard:**
```bash
python dashboard.py
```

### ขั้นที่ 3: เปิด Browser
```
http://localhost:5555
```

---

# 📝 สรุป Flow ทั้งระบบ

```
1. air_pump_nolog.py อ่านค่า FSR จาก ESP32 ทุก 30ms
       ↓
2. ประมวลผล (ตรวจท่า, คำนวณคะแนน, สั่งปั๊ม)
       ↓
3. เรียก save_dashboard_data() → เขียนลง dashboard_data.json
       ↓
4. dashboard.py (Flask) อ่าน JSON เมื่อเว็บเรียก /api/data
       ↓
5. dashboard.html (JavaScript) เรียก fetch('/api/data') ทุก 200ms
       ↓
6. อัปเดต HTML: สถานะ, FSR bars, Training progress, Game stats, กราฟ
       ↓
7. แสดงผลบน Browser — ผู้ใช้เห็นข้อมูล real-time!
```
