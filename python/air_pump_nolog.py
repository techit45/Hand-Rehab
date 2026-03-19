# โปรแกรมบริหารมือ (Hand Rehab)
# [1] Training Mode  [2] Game Mode
# [A] Glove (pump)   [B] Bare Hand (camera only)

# นำเข้าเครื่องมือทั้งหมดที่ต้องใช้
import cv2, mediapipe as mp, serial, time, random, math, json, os
# cv2       = กล้อง + วาดรูปบนจอ
# mediapipe = AI ตรวจมือ (Google สร้าง)
# serial    = สื่อสารกับ ESP32 ผ่าน USB
# time      = จับเวลา
# random    = สุ่มตัวเลข (ใช้ในเกม)
# math      = คำนวณมุม + ระยะทาง

# ============================================================
# ตั้งค่าคงที่ (ค่าที่ไม่เปลี่ยนระหว่างทำงาน)
# ============================================================
SERIAL_PORT = "/dev/cu.usbserial-0001"  # ชื่อสาย USB ที่ต่อ ESP32
BAUD_RATE = 115200                      # ความเร็วสื่อสาร (ต้องตรงกับ ESP32)

# ตั้งค่าการฝึก
HOLD_TIME = 5              # ค้างท่ากี่วินาที (เช่น แบมือค้าง 5 วิ)
REPS_PER_SET = 10          # ทำกี่ครั้งต่อ 1 เซต
TOTAL_SETS = 3             # ทำทั้งหมดกี่เซต
REST_BETWEEN_SETS = 15     # พักระหว่างเซตกี่วินาที

# ตั้งค่าเกม
GAME_DURATION = 60         # เวลาเล่นเกมทั้งหมด (60 วินาที)
CATCH_RADIUS = 80          # ระยะจับตัวตุ๋น ต้องเอามือไปใกล้ภายใน 80 พิกเซล
COMBO_TIMEOUT = 3.0        # จับตัวถัดไปภายใน 3 วินาที = คอมโบ

# ตั้งค่าปั๊มลม
IDLE_DEFLATE = 50          # ความเร็วดูดลมตอนว่าง (เบาๆ)
IDLE_INFLATE = 80          # ความเร็วเติมลมตอนว่าง
FIST_THRESHOLD = 120       # แรงกดขั้นต่ำที่นับว่า "กำมือ" (Calibrate จะคำนวณใหม่)
CAL_DURATION = 3           # Calibrate ใช้เวลา 3 วินาที
FSR_TO_GRAM = 4.9          # ตัวคูณแปลง ADC → กรัม (FSR 402 + 10kΩ)

# ============================================================
# เชื่อมต่อ ESP32 ผ่าน Serial (USB)
# ============================================================
ser = None                             # ตัวแปรเก็บการเชื่อมต่อ (ยังว่าง)
try:                                   # ลองเชื่อมต่อ
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)  # เปิดสาย USB
    time.sleep(2)                      # รอ 2 วิ (ESP32 กำลัง reboot)
    print("Serial OK")                 # เชื่อมต่อได้!
except:                                # เชื่อมไม่ได้
    print("No Serial (Demo Mode)")     # ทำงานแบบทดสอบ (ไม่มี ESP32)

# เตรียม AI ตรวจมือ (MediaPipe)
mp_hands = mp.solutions.hands          # เครื่องมือตรวจมือ
mp_draw = mp.solutions.drawing_utils   # เครื่องมือวาดจุดมือบนจอ

# ============================================================
# ตัวแปรทั้งหมด (เก็บข้อมูลที่เปลี่ยนระหว่างทำงาน)
# ============================================================

# --- ตัวแปร FSR (เซ็นเซอร์แรงกด 5 นิ้ว) ---
fsr_pinky = 0                          # ค่า FSR นิ้วก้อย (ตัวเดียว)
fsr_all = [0, 0, 0, 0, 0]             # ค่า FSR 5 นิ้ว [โป้ง, ชี้, กลาง, นาง, ก้อย]
fsr_baseline = 0                       # ค่าฐานนิ้วก้อย (ตอนไม่กด)
fsr_baselines = [0, 0, 0, 0, 0]       # ค่าฐาน 5 นิ้ว (ตอนไม่กด)

# --- ตัวแปรสถานะโปรแกรม ---
state = "MODE_SELECT"                  # สถานะปัจจุบัน (เริ่มที่หน้าเลือกโหมด)
game_mode = ""                         # โหมดที่เลือก: "TRAINING" หรือ "GAME"
use_glove = True                       # ใช้ถุงมือ? True = ใช้, False = มือเปล่า

# --- ตัวแปร Calibrate ---
cal_start_time = None                  # เวลาเริ่ม Calibrate
cal_open_values = []                   # เก็บค่า FSR ตอนแบมือ (ทุกเฟรม)
cal_fist_values = []                   # เก็บค่า FSR ตอนกำมือ (ทุกเฟรม)

# --- ตัวแปร Training ---
current_set = 1                        # เซตที่กำลังทำ (เริ่มเซต 1)
current_rep = 0                        # ครั้งที่กำลังทำในเซตนี้ (เริ่ม 0)
current_phase = "OPEN"                 # ท่าปัจจุบัน: "OPEN" (แบมือ) หรือ "CLOSE" (กำมือ)
total_reps_done = 0                    # จำนวนครั้งทั้งหมดที่ทำสำเร็จ
session_start_time = None              # เวลาที่เริ่มฝึก
step_start_time = None                 # เวลาที่เริ่มค้างท่า
last_correct_time = 0                  # เวลาล่าสุดที่ทำท่าถูก (ใช้กับ grace period)

# --- ตัวแปร Game ---
char_x = 0                            # ตำแหน่ง X ของตัวตุ๋นบนจอ
char_y = 0                            # ตำแหน่ง Y ของตัวตุ๋นบนจอ
hand_px = 0                           # ตำแหน่ง X มือผู้เล่น (พิกเซล)
hand_py = 0                           # ตำแหน่ง Y มือผู้เล่น (พิกเซล)
game_score = 0                         # คะแนนเกม
game_combo = 0                         # คอมโบปัจจุบัน
game_max_combo = 0                     # คอมโบสูงสุดที่เคยทำได้
game_start_time = None                 # เวลาเริ่มเกม
last_catch_time = 0                    # เวลาที่จับตัวตุ๋นล่าสุด
catch_effect_time = 0                  # เวลาที่แสดงเอฟเฟกต์จับได้
total_catches = 0                      # จำนวนครั้งที่จับตัวตุ๋นได้ทั้งหมด
was_gripping = False                   # เฟรมก่อนกำมืออยู่ไหม? (ป้องกันนับซ้ำ)
pump_assist = True                     # เปิดปั๊มช่วยไหม? (กด H เปิด/ปิด)

# --- ตัวแปร Metrics (เก็บข้อมูลสรุปผล) ---
metrics_reaction_times = []            # เวลาตอบสนองแต่ละรอบ (วินาที)
metrics_max_forces = []                # แรงกดสูงสุดแต่ละรอบ (ค่า ADC)
metrics_hold_durations = []            # เวลาค้างท่าสำเร็จแต่ละรอบ (วินาที)
metrics_rep_start_time = 0             # เวลาเริ่มรอบปัจจุบัน
metrics_current_max_force = 0          # แรงกดสูงสุดในรอบปัจจุบัน
metrics_game_forces = []               # แรงกดทุกครั้งที่จับตัวตุ๋นได้ (เกม)
metrics_game_catch_times = []          # เวลาที่จับตัวตุ๋นได้แต่ละครั้ง (เกม)
metrics_finger_forces = [[], [], [], [], []]  # แรงกดแต่ละนิ้ว (5 ลิสต์)
metrics_rom_open = []                  # มุมนิ้วเฉลี่ยตอนแบมือ (องศา)
metrics_rom_close = []                 # มุมนิ้วเฉลี่ยตอนกำมือ (องศา)
metrics_phase_times = []               # เวลาเปลี่ยนท่าแต่ละครั้ง (วินาที)
metrics_phase_start = 0                # เวลาเริ่ม phase ปัจจุบัน
metrics_game_scores = []               # คะแนนเกมตามเวลา [(เวลา, คะแนน), ...]

# --- ฟังก์ชัน ---

def read_fsr():
    # อ่านค่าเซ็นเซอร์แรงกด 5 นิ้ว จาก Serial
    global fsr_pinky, fsr_all
    count = 0
    try:
        while ser and ser.in_waiting > 0 and count < 10:
            line = ser.readline().decode(errors="ignore").strip()
            parts = line.split(",")
            if len(parts) == 5:
                # แปลงข้อความเป็นตัวเลข ทีละตัว
                values = []
                for x in parts:
                    values.append(int(x))
                fsr_all = values
                fsr_pinky = fsr_all[4]
            count = count + 1
    except:
         pass
    return fsr_pinky


def adc_to_g(val):
    # แปลงค่า ADC เป็นกรัม
    grams = int(val * FSR_TO_GRAM)
    return grams

last_pump_cmd = ""
last_servo_cmd = ""

def send_pump(cmd):
    # ส่งคำสั่งปั๊มลม (ส่งเฉพาะตอนเปลี่ยนคำสั่ง)
    global last_pump_cmd
    if cmd == last_pump_cmd:
        return
    last_pump_cmd = cmd
    if use_glove and ser:
        try:
            ser.write((cmd + "\n").encode())
        except:
            pass


def send_servo(cmd):
    # ส่งคำสั่งเซอร์โว (ส่งเฉพาะตอนเปลี่ยนคำสั่ง)
    global last_servo_cmd
    if cmd == last_servo_cmd:
        return
    last_servo_cmd = cmd
    if ser:
        try:
            ser.write((cmd + "\n").encode())
        except:
            pass

def finger_curl_angle(hand):
    """Average finger curl angle (degrees), 180=straight, 0=fully curled"""
    angles = []
    finger_ids = [(5,6,8), (9,10,12), (13,14,16), (17,18,20)]  # Index-Pinky MCP,PIP,TIP
    for mcp, pip, tip in finger_ids:
        a = hand.landmark[mcp]
        b = hand.landmark[pip]
        c = hand.landmark[tip]
        ba = (a.x - b.x, a.y - b.y)
        bc = (c.x - b.x, c.y - b.y)
        dot = ba[0]*bc[0] + ba[1]*bc[1]
        mag_ba = max(0.001, math.sqrt(ba[0]**2 + ba[1]**2))
        mag_bc = max(0.001, math.sqrt(bc[0]**2 + bc[1]**2))
        cos_angle = max(-1, min(1, dot / (mag_ba * mag_bc)))
        angles.append(math.degrees(math.acos(cos_angle)))
    return round(sum(angles) / len(angles), 1)

def check_hand_open(hand):
    # นับจำนวนนิ้วที่เหยียดออก (ถ้า >= 3 นิ้ว = มือแบ)
    count = 0

    # นิ้วโป้ง: ถ้าปลายนิ้วอยู่ซ้ายกว่าข้อ = เหยียด
    if hand.landmark[4].x < hand.landmark[3].x:
        count = count + 1

    # นิ้วชี้: ปลายนิ้ว(8) สูงกว่าข้อ(6) = เหยียด
    if hand.landmark[8].y < hand.landmark[6].y:
        count = count + 1

    # นิ้วกลาง: ปลายนิ้ว(12) สูงกว่าข้อ(10) = เหยียด
    if hand.landmark[12].y < hand.landmark[10].y:
        count = count + 1

    # นิ้วนาง: ปลายนิ้ว(16) สูงกว่าข้อ(14) = เหยียด
    if hand.landmark[16].y < hand.landmark[14].y:
        count = count + 1

    # นิ้วก้อย: ปลายนิ้ว(20) สูงกว่าข้อ(18) = เหยียด
    if hand.landmark[20].y < hand.landmark[18].y:
        count = count + 1

    # ถ้ามีนิ้วเหยียด 3 นิ้วขึ้นไป = มือแบ
    if count >= 3:
        return True
    else:
        return False

def start_training():
    global state, current_set, current_rep, current_phase
    global total_reps_done, session_start_time, step_start_time
    global metrics_phase_start, session_end_time
    state = "WAITING"
    current_set = 1
    current_rep = 0
    current_phase = "OPEN"
    total_reps_done = 0
    session_start_time = time.time()
    session_end_time = 0
    step_start_time = None
    metrics_reaction_times.clear()
    metrics_max_forces.clear()
    metrics_hold_durations.clear()
    # ล้างข้อมูลแรงกดแต่ละนิ้ว
    for i in range(5):
        metrics_finger_forces[i].clear()
    metrics_rom_open.clear()
    metrics_rom_close.clear()
    metrics_phase_times.clear()
    metrics_phase_start = time.time()

def start_game(w, h):
    global state, game_score, game_combo, game_max_combo
    global total_catches, last_catch_time, catch_effect_time
    global was_gripping, game_start_time, char_x, char_y
    global fsr_baselines, fsr_baseline, last_pump_cmd
    state = "GAME_PLAYING"
    game_score = 0
    game_combo = 0
    game_max_combo = 0
    total_catches = 0
    last_catch_time = 0
    catch_effect_time = 0
    was_gripping = False
    metrics_game_forces.clear()
    metrics_game_catch_times.clear()
    metrics_game_scores.clear()
    # Recalibrate กับ pump เปิด (ถุงมือ)
    if use_glove and ser:
        last_pump_cmd = ""  # reset เพื่อบังคับส่ง
        send_pump("INFLATE," + str(IDLE_INFLATE))
        time.sleep(1.0)
        # เก็บตัวอย่าง FSR 10 ครั้ง
        samples = [[], [], [], [], []]  # 5 นิ้ว
        for i in range(10):
            time.sleep(0.05)
            read_fsr()
            for j in range(5):
                samples[j].append(fsr_all[j])
        # คำนวณค่าเฉลี่ยแต่ละนิ้ว
        for j in range(5):
            total = 0
            for val in samples[j]:
                total = total + val
            fsr_baselines[j] = total // len(samples[j])
        fsr_baseline = fsr_baselines[4]
        print("Game baselines=" + str(fsr_baselines))
    game_start_time = time.time()
    char_x = random.randint(100, w - 100)
    char_y = random.randint(150, h - 100)

# ============================================================
# ฟังก์ชัน Dashboard (ส่งข้อมูลไป Dashboard)
# ============================================================

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Hand/
DASHBOARD_FILE = os.path.join(PROJECT_ROOT, "dashboard_data.json")
FRAME_FILE = os.path.join(PROJECT_ROOT, "dashboard_frame.jpg")

def save_dashboard_data(frame=None):              # เขียนข้อมูลลง JSON + ภาพ ให้ Dashboard อ่าน
    data = {
        "timestamp": time.time(),                # เวลาปัจจุบัน
        "state": state,                          # สถานะ เช่น WAITING, HOLDING
        "game_mode": game_mode,                  # TRAINING หรือ GAME
        "use_glove": use_glove,                  # ใช้ถุงมือ?
        "fsr_all": list(fsr_all),                # ค่า FSR 5 นิ้ว
        "fsr_baselines": list(fsr_baselines),    # ค่าฐาน 5 นิ้ว
        "fsr_pinky": fsr_pinky,                  # ค่า FSR นิ้วก้อย
        "fsr_threshold": FIST_THRESHOLD,          # threshold กำมือ
        "current_set": current_set,              # เซตปัจจุบัน
        "total_sets": TOTAL_SETS,                # เซตทั้งหมด
        "current_rep": current_rep,              # ครั้งปัจจุบัน
        "reps_per_set": REPS_PER_SET,            # ครั้งต่อเซต
        "current_phase": current_phase,          # OPEN หรือ CLOSE
        "total_reps_done": total_reps_done,      # ครั้งสำเร็จรวม
        "game_score": game_score,                # คะแนนเกม
        "game_combo": game_combo,                # คอมโบ
        "game_max_combo": game_max_combo,        # คอมโบสูงสุด
        "total_catches": total_catches,          # จับได้ทั้งหมด
        "hold_time": HOLD_TIME,                  # เวลาค้างท่า
        "pump_assist": pump_assist,              # ปั๊มช่วย?
    }
    try:
        with open(DASHBOARD_FILE, "w") as f:     # เปิดไฟล์เขียน
            json.dump(data, f)                   # เขียน JSON
    except:
        pass                                     # ถ้าเขียนไม่ได้ ข้ามไป
    if frame is not None:                        # ถ้ามีภาพ
        try:
            tmp = FRAME_FILE + ".tmp"            # ไฟล์ชั่วคราว
            cv2.imwrite(tmp, frame)              # เขียนลง tmp ก่อน
            os.replace(tmp, FRAME_FILE)          # rename (atomic — ไม่มีจังหวะที่ไฟล์เสีย)
        except:
            pass

# ============================================================
# ฟังก์ชัน UI (เครื่องมือวาดหน้าจอ)
# ============================================================

def txt(frame, text, y, size, color, thick=2):  # เขียนข้อความ "กลางจอ"
    h, w, _ = frame.shape                       # ดูขนาดภาพ (สูง, กว้าง)
    tw = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, size, thick)[0][0]  # วัดความกว้างข้อความ
    cv2.putText(frame, text, ((w - tw) // 2, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, thick)  # วางตรงกลาง

def bar(frame, progress, y, color):             # วาด progress bar (แถบความคืบหน้า)
    h, w, _ = frame.shape                       # ดูขนาดภาพ
    bw = int(w * 0.6)                           # ความกว้างแถบ = 60% ของจอ
    bx = (w - bw) // 2                          # ตำแหน่ง x เริ่มต้น (กลางจอ)
    cv2.rectangle(frame, (bx, y), (bx + bw, y + 30), (60, 60, 60), -1)             # พื้นเทาเข้ม
    cv2.rectangle(frame, (bx, y), (bx + int(bw * progress), y + 30), color, -1)     # สีเติมตาม progress
    cv2.rectangle(frame, (bx, y), (bx + bw, y + 30), (150, 150, 150), 2)           # ขอบเทาอ่อน

def arc(frame, cx, cy, r, progress, color):     # วาดวงกลมนับเวลา (เหมือนนาฬิกา)
    cv2.ellipse(frame, (cx, cy), (r, r), -90, 0, 360, (60, 60, 60), 4)  # วงกลมพื้นเทา (เต็มวง)
    a = int(360 * progress)                     # แปลง progress 0-1 เป็นมุม 0-360 องศา
    if a > 0:                                   # ถ้ามีความคืบหน้า
        cv2.ellipse(frame, (cx, cy), (r, r), -90, 0, a, color, 4)  # วาดสีทับตาม progress

def darken(frame, amt):                         # ทำพื้นหลังมืดลง (overlay)
    ov = frame.copy()                           # สำเนาภาพ
    cv2.rectangle(ov, (0, 0), (frame.shape[1], frame.shape[0]), (20, 20, 30), -1)  # วาดสี่เหลี่ยมมืด
    cv2.addWeighted(ov, amt, frame, 1 - amt, 0, frame)  # ผสม: amt=0.7 → มืด 70%

def footer(frame, text):                        # แถบข้อมูลด้านล่างจอ
    h, w, _ = frame.shape                       # ดูขนาดภาพ
    ov = frame.copy()                           # สำเนาภาพ
    cv2.rectangle(ov, (0, h - 45), (w, h), (20, 20, 30), -1)  # แถบสีเข้มด้านล่าง
    cv2.addWeighted(ov, 0.85, frame, 0.15, 0, frame)  # ผสมให้โปร่งใส 85%
    txt(frame, text, h - 15, 0.45, (140, 140, 140), 1)  # เขียนข้อความกลางแถบ

def draw_character(frame, x, y, s=40, happy=False):  # วาดตัวตุ๋น (ใช้ในเกม)
    color = (0, 255, 200) if happy else (0, 230, 255)  # สีตัว: เขียว(ถูกจับ) / เหลือง(ปกติ)
    cv2.circle(frame, (x, y), s, color, -1)      # วงกลมตัว (เต็ม)
    cv2.circle(frame, (x, y), s, (0, 180, 220), 3)  # ขอบตัว
    cv2.circle(frame, (x - s//2, y + s//6), s//5, (140, 160, 255), -1)  # แก้มซ้าย (สีชมพู)
    cv2.circle(frame, (x + s//2, y + s//6), s//5, (140, 160, 255), -1)  # แก้มขวา
    ey = y - s//5                                # ตำแหน่ง Y ตา
    cv2.circle(frame, (x - s//3, ey), s//4, (50,50,50), -1)  # ตาซ้าย (วงดำ)
    cv2.circle(frame, (x + s//3, ey), s//4, (50,50,50), -1)  # ตาขวา
    cv2.circle(frame, (x - s//3+3, ey-3), s//8, (255,255,255), -1)  # จุดไฮไลท์ตาซ้าย (ขาว)
    cv2.circle(frame, (x + s//3+3, ey-3), s//8, (255,255,255), -1)  # จุดไฮไลท์ตาขวา
    if happy:                                    # ถ้ากำลังดีใจ (ถูกจับ)
        cv2.ellipse(frame, (x, y+s//3), (s//4, s//5), 0, 0, 180, (50,50,50), -1)  # ปากยิ้มเปิด
    else:                                        # ปกติ
        cv2.ellipse(frame, (x, y+s//4), (s//3, s//6), 0, 10, 170, (50,50,50), 2)  # ปากเส้นโค้ง

def fmt_time(sec):                               # แปลงวินาที → "นาที:วินาที"
    return str(int(sec)//60) + ":" + str(int(sec)%60).zfill(2)  # เช่น 109 → "1:49"

def draw_btn(frame, y, text, color):             # วาดปุ่มกดบนจอ
    w = frame.shape[1]                           # ความกว้างจอ
    cv2.rectangle(frame, (w//2-200, y), (w//2+200, y+60), (40, 40, 50), -1)  # พื้นปุ่ม (เทาเข้ม)
    cv2.rectangle(frame, (w//2-200, y), (w//2+200, y+60), color, 2)          # ขอบปุ่ม (สี)
    txt(frame, text, y + 40, 0.65, color, 2)     # ข้อความกลางปุ่ม

# ============================================================
# เปิดกล้อง + เริ่ม Loop หลัก
# ============================================================

cap = cv2.VideoCapture(0)                        # เปิดกล้อง Webcam (กล้องตัวที่ 0)

# เปิด AI ตรวจมือ (สูงสุด 1 มือ, ความมั่นใจ 50%)
with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5) as hands:
    while cap.isOpened():                        # ★ วน Loop ตลอดเวลา (25 ครั้ง/วิ)
        ok, frame = cap.read()                   # อ่านภาพ 1 เฟรมจากกล้อง
        if not ok:                               # อ่านไม่ได้?
            continue                             # ข้ามไปอ่านใหม่
        frame = cv2.flip(frame, 1)               # พลิกซ้าย-ขวา (เหมือนกระจก)
        h, w, _ = frame.shape                    # ขนาดภาพ: h=สูง, w=กว้าง
        results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))  # ส่งภาพให้ AI วิเคราะห์มือ

        # === หน้าเลือกโหมด ===
        if state == "MODE_SELECT":
            darken(frame, 0.7)                   # พื้นหลังมืด 70%
            txt(frame, "HAND REHAB", h//2-120, 1.5, (100,220,255), 3)  # ชื่อโปรแกรม
            txt(frame, "Smart Rehabilitation", h//2-80, 0.6, (140,140,140), 2)  # คำอธิบาย
            draw_btn(frame, h//2-40, "[1]  Training Mode", (0, 255, 0))   # ปุ่ม Training (เขียว)
            draw_btn(frame, h//2+40, "[2]  Game Mode", (0, 200, 255))     # ปุ่ม Game (ฟ้า)
            txt(frame, "'q' = quit", h-30, 0.5, (100,100,100), 1)        # แสดงวิธีออก

            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)      # แสดงจอ
            key = cv2.waitKey(1) & 0xFF           # รอกดปุ่ม
            if key == ord("q"): break             # กด Q = ออกโปรแกรม
            if key == ord("1"):                   # กด 1 = เลือก Training
                game_mode = "TRAINING"            # เซตโหมด = Training
                state = "HAND_SELECT"             # ไปหน้าเลือกถุงมือ
            if key == ord("2"):                   # กด 2 = เลือก Game
                game_mode = "GAME"                # เซตโหมด = Game
                state = "HAND_SELECT"             # ไปหน้าเลือกถุงมือ
            continue                              # ข้ามไปเฟรมถัดไป (ไม่ทำอย่างอื่น)

        # === หน้าเลือกถุงมือ/มือเปล่า ===
        if state == "HAND_SELECT":
            darken(frame, 0.7)                   # พื้นหลังมืด
            if game_mode == "TRAINING":          # ถ้าเลือก Training
                mode_name = "Training Mode"      # ชื่อโหมด
            else:                                # ถ้าเลือก Game
                mode_name = "Game Mode"
            if game_mode == "TRAINING":          # สีของโหมด
                mode_color = (0,255,0)           # เขียว = Training
            else:
                mode_color = (0,200,255)         # ฟ้า = Game
            txt(frame, mode_name, h//2-120, 1.2, mode_color, 3)  # แสดงชื่อโหมด
            txt(frame, "Select input method", h//2-80, 0.6, (140,140,140), 2)  # คำอธิบาย
            draw_btn(frame, h//2-40, "[A]  Glove (pump + FSR)", (255, 200, 50))   # ปุ่ม ถุงมือ
            draw_btn(frame, h//2+40, "[B]  Bare Hand (camera)", (200, 150, 255))  # ปุ่ม มือเปล่า
            txt(frame, "'m' = back", h-30, 0.5, (100,100,100), 1)  # วิธีกลับ

            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)      # แสดงจอ
            key = cv2.waitKey(1) & 0xFF           # รอกดปุ่ม
            if key == ord("q"): break             # กด Q = ออก
            if key == ord("m"): state = "MODE_SELECT"  # กด M = กลับหน้าเลือกโหมด
            if key == ord("a"):                   # กด A = ถุงมือ
                use_glove = True                  # เปิดโหมดถุงมือ
                if game_mode == "TRAINING":       # Training → ไปตั้งค่า Set/Rep
                    state = "TRAINING_SETTINGS"
                else:                             # Game → ไป Calibrate ก่อน
                    state = "CAL_OPEN"            # เริ่ม Calibrate แบมือ
                    cal_start_time = None          # รีเซ็ตเวลา Calibrate
                    cal_open_values = []           # ล้างค่า Calibrate แบมือ
                    cal_fist_values = []           # ล้างค่า Calibrate กำมือ
            if key == ord("b"):                   # กด B = มือเปล่า
                use_glove = False                 # ปิดโหมดถุงมือ
                if game_mode == "TRAINING":       # Training → ไปตั้งค่า
                    state = "TRAINING_SETTINGS"
                else:                             # Game → เริ่มเล่นเลย (ไม่ต้อง Calibrate)
                    start_game(w, h)              # ← เรียก start_game()
            continue

        # === หน้าตั้งค่า Set/Rep/Hold ===
        if state == "TRAINING_SETTINGS":
            darken(frame, 0.7)                   # พื้นหลังมืด
            txt(frame, "Training Settings", 60, 1.2, (0,255,0), 3)  # หัวข้อ

            # แสดงค่า Sets (จำนวนเซต)
            cv2.putText(frame, "Sets:", (w//2-180, h//2-50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (140,140,140), 2)
            cv2.putText(frame, str(TOTAL_SETS), (w//2+50, h//2-50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 3)
            cv2.putText(frame, "[W/S]", (w//2+120, h//2-50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

            # แสดงค่า Reps (จำนวนครั้งต่อเซต)
            cv2.putText(frame, "Reps:", (w//2-180, h//2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (140,140,140), 2)
            cv2.putText(frame, str(REPS_PER_SET), (w//2+50, h//2), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 3)
            cv2.putText(frame, "[A/D]", (w//2+120, h//2), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

            # แสดงค่า Hold Time (เวลาค้างท่า)
            cv2.putText(frame, "Hold:", (w//2-180, h//2+50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (140,140,140), 2)
            cv2.putText(frame, str(HOLD_TIME)+"s", (w//2+50, h//2+50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 3)
            cv2.putText(frame, "[Z/X]", (w//2+120, h//2+50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

            draw_btn(frame, h//2+100, "[Enter]  Start", (0, 255, 0))  # ปุ่มเริ่ม
            txt(frame, "'r'=recommended(3x10x5s)  'm'=back", h-30, 0.45, (100,100,100), 1)

            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)      # แสดงจอ
            key = cv2.waitKey(1) & 0xFF           # รอกดปุ่ม
            if key == ord("q"): break             # Q = ออก
            if key == ord("m"): state = "HAND_SELECT"  # M = กลับ
            if key == ord("w"): TOTAL_SETS = min(10, TOTAL_SETS + 1)   # W = เพิ่ม Sets (สูงสุด 10)
            if key == ord("s"): TOTAL_SETS = max(1, TOTAL_SETS - 1)    # S = ลด Sets (ต่ำสุด 1)
            if key == ord("d"): REPS_PER_SET = min(20, REPS_PER_SET + 1)  # D = เพิ่ม Reps
            if key == ord("a"): REPS_PER_SET = max(1, REPS_PER_SET - 1)   # A = ลด Reps
            if key == ord("z"): HOLD_TIME = max(1, HOLD_TIME - 1)      # Z = ลด Hold
            if key == ord("x"): HOLD_TIME = min(15, HOLD_TIME + 1)     # X = เพิ่ม Hold
            if key == ord("r"):                   # R = ค่าแนะนำ
                TOTAL_SETS = 3                    # 3 เซต
                REPS_PER_SET = 10                 # 10 ครั้ง
                HOLD_TIME = 5                     # ค้าง 5 วิ
            if key == 13:                         # Enter = เริ่มฝึก!
                if use_glove:                     # ถ้าใช้ถุงมือ → ต้อง Calibrate ก่อน
                    state = "CAL_OPEN"            # ไป Calibrate แบมือ
                    cal_start_time = None
                    cal_open_values = []
                    cal_fist_values = []
                else:                             # ถ้ามือเปล่า → เริ่มเลย
                    start_training()              # ← เรียก start_training()
            continue

        # === Calibrate ขั้นที่ 1: แบมือ 3 วินาที ===
        if state == "CAL_OPEN":
            read_fsr()                           # ← อ่านค่า FSR จาก ESP32
            if cal_start_time is None:           # เฟรมแรก?
                cal_start_time = time.time()      # เริ่มจับเวลา
                cal_open_values = []              # ล้างค่าเก่า
                send_pump("DEFLATE," + str(IDLE_DEFLATE))  # ดูดลมออกเบาๆ
            elapsed = time.time() - cal_start_time  # เวลาที่ผ่านไป
            cal_open_values.append(list(fsr_all))   # เก็บค่า FSR 5 นิ้ว (ทุกเฟรม)
            if elapsed >= CAL_DURATION:           # ครบ 3 วินาที?
                state = "CAL_FIST"               # ไปขั้นที่ 2 (กำมือ)
                cal_start_time = None             # รีเซ็ตเวลา
            else:                                # ยังไม่ครบ → แสดง UI
                darken(frame, 0.6)               # พื้นหลังมืด
                arc(frame, w//2, h//2-20, 70, elapsed/CAL_DURATION, (0,255,255))  # วงกลมนับถอยหลัง
                txt(frame, "AUTO CALIBRATE", 50, 1.2, (255,200,50), 3)  # หัวข้อ
                txt(frame, "Step 1/2 - OPEN hand", h//2+80, 0.8, (0,255,255), 2)  # คำสั่ง
                txt(frame, str(int(CAL_DURATION-elapsed)+1), h//2+5, 2.0, (0,255,255), 4)  # ตัวเลขนับถอยหลัง
                footer(frame, "FSR: " + str(fsr_pinky))  # แสดงค่า FSR
            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)      # แสดงจอ
            if cv2.waitKey(1) & 0xFF == ord("q"): break
            continue

        # === Calibrate ขั้นที่ 2: กำมือ 3 วินาที ===
        if state == "CAL_FIST":
            read_fsr()                           # ← อ่านค่า FSR
            if cal_start_time is None:           # เฟรมแรก?
                cal_start_time = time.time()      # เริ่มจับเวลา
                cal_fist_values = []              # ล้างค่าเก่า
                send_pump("DEFLATE," + str(IDLE_DEFLATE))  # ดูดลมออก
            elapsed = time.time() - cal_start_time  # เวลาที่ผ่านไป
            cal_fist_values.append(list(fsr_all))   # เก็บค่า FSR (ทุกเฟรม)
            if elapsed >= CAL_DURATION:           # ครบ 3 วินาที? → คำนวณ threshold
                # --- คำนวณค่าเฉลี่ยตอนแบมือ (5 นิ้ว) ---
                avg_open = []
                for i in range(5):               # วน 5 นิ้ว
                    total = 0
                    for v in cal_open_values:     # รวมค่าทุกเฟรม
                        total = total + v[i]
                    avg_open.append(total / len(cal_open_values))  # เฉลี่ย

                # --- คำนวณค่าเฉลี่ยตอนกำมือ (5 นิ้ว) ---
                avg_fist = []
                for i in range(5):               # วน 5 นิ้ว
                    total = 0
                    for v in cal_fist_values:     # รวมค่าทุกเฟรม
                        total = total + v[i]
                    avg_fist.append(total / len(cal_fist_values))  # เฉลี่ย

                # --- หาค่าต่างสูงสุดระหว่าง 5 นิ้ว ---
                max_diff = 0
                for i in range(5):               # วน 5 นิ้ว
                    diff = abs(avg_fist[i] - avg_open[i])  # ค่าต่าง = |กำ - แบ|
                    if diff > max_diff:           # ถ้ามากกว่าที่เก็บ
                        max_diff = diff           # เก็บค่าใหม่

                # --- ตั้ง threshold = ครึ่งหนึ่งของค่าต่างสูงสุด ---
                if int(max_diff // 2) > 5:        # ถ้า > 5
                    FIST_THRESHOLD = int(max_diff // 2)  # ใช้ค่าครึ่งหนึ่ง
                else:
                    FIST_THRESHOLD = 5             # ขั้นต่ำ = 5

                # --- ตั้ง baseline (ค่าฐาน) แต่ละนิ้ว ---
                for i in range(5):               # วน 5 นิ้ว
                    fsr_baselines[i] = int(avg_open[i])  # baseline = ค่าเฉลี่ยตอนแบ
                fsr_baseline = fsr_baselines[4]   # baseline นิ้วก้อย
                print("Calibrated: threshold=" + str(FIST_THRESHOLD) + " baselines=" + str(fsr_baselines))
                cal_start_time = None
                if game_mode == "TRAINING": start_training()  # Training → เริ่มฝึก
                if game_mode == "GAME": start_game(w, h)      # Game → เริ่มเกม
            else:                                # ยังไม่ครบ → แสดง UI
                darken(frame, 0.6)
                arc(frame, w//2, h//2-20, 70, elapsed/CAL_DURATION, (0,165,255))  # วงกลมสีส้ม
                txt(frame, "AUTO CALIBRATE", 50, 1.2, (255,200,50), 3)
                txt(frame, "Step 2/2 - CLOSE fist", h//2+80, 0.8, (0,165,255), 2)
                txt(frame, str(int(CAL_DURATION-elapsed)+1), h//2+5, 2.0, (0,165,255), 4)
                footer(frame, "FSR: " + str(fsr_pinky))
            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"): break
            continue

        # === GAME: เล่น ===
        if state == "GAME_PLAYING":
            remaining_game = GAME_DURATION - (time.time() - game_start_time)  # เวลาที่เหลือ
            if remaining_game <= 0:              # หมดเวลา!
                state = "GAME_OVER"              # ไปหน้าสรุปเกม
                send_pump("DEFLATE," + str(IDLE_DEFLATE))  # ดูดลมออก
                continue

            # อ่าน FSR (ถ้าใช้ถุงมือ)
            if use_glove:
                fsr_value = read_fsr()           # ← เรียก read_fsr()
            else:
                fsr_value = 0                    # ไม่ใช้ถุงมือ → ไม่มี FSR

            # คำนวณแรงกดสูงสุดจาก 5 นิ้ว (fsr_force)
            fsr_force = 0                        # เริ่มที่ 0
            if use_glove:
                for i in range(5):               # วน 5 นิ้ว
                    diff = abs(fsr_all[i] - fsr_baselines[i])  # ค่าต่าง = |ปัจจุบัน - ฐาน|
                    if diff > fsr_force:          # ถ้ามากกว่าที่เก็บ
                        fsr_force = diff          # เก็บค่าใหม่

            # ตรวจว่ากำมือ
            if use_glove:
                is_gripping = fsr_force > FIST_THRESHOLD  # FSR > threshold = กำมือ
            else:
                is_gripping = False              # มือเปล่า → ยังไม่รู้ (รอ MediaPipe)

            # Adaptive baseline: ค่อยๆ ปรับ baseline (ตอนไม่กำ ค่า FSR อาจเปลี่ยนเพราะลมรั่ว)
            if use_glove and not is_gripping:     # ถ้าไม่ได้กำมือ
                for i in range(5):               # วน 5 นิ้ว
                    fsr_baselines[i] = int(fsr_baselines[i] * 0.95 + fsr_all[i] * 0.05)  # เฉลี่ยถ่วงน้ำหนัก

            # --- ตรวจมือด้วย MediaPipe ---
            hand_detected = False                # ยังไม่เจอมือ
            hand_is_open = True                  # สมมติมือแบ
            if results.multi_hand_landmarks:     # ถ้า AI เจอมือ
                hand = results.multi_hand_landmarks[0]  # เอามือแรก
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)  # วาดจุดมือ
                hand_detected = True             # เจอมือแล้ว!
                hand_is_open = check_hand_open(hand)  # ← เรียก check_hand_open() ตรวจแบ/กำ
                hand_px = int(hand.landmark[9].x * w)  # ตำแหน่ง X มือ (จุด 9 = กลางฝ่ามือ)
                hand_py = int(hand.landmark[9].y * h)  # ตำแหน่ง Y มือ

            # ถ้ามือหายไป แต่เคยเจอมาก่อน → ใช้ตำแหน่งเดิม
            can_check = hand_detected or (use_glove and hand_px > 0)

            if not use_glove:                    # มือเปล่า → ใช้ MediaPipe ตัดสิน
                is_gripping = hand_detected and not hand_is_open  # กำมือ = เจอมือ + มือไม่แบ

            # --- Header (แถบด้านบน) ---
            ov = frame.copy()                    # สำเนาภาพ
            cv2.rectangle(ov, (0,0), (w,65), (20,20,30), -1)  # แถบมืดด้านบน
            cv2.addWeighted(ov, 0.85, frame, 0.15, 0, frame)  # ผสมให้โปร่ง
            cv2.putText(frame, "Score: "+str(game_score), (15,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50,255,50), 2)  # คะแนน
            if game_combo > 1:                   # ถ้ามีคอมโบ
                cc = (0,165,255) if game_combo >= 5 else (0,255,255)  # สี: ส้ม(≥5) / เหลือง(<5)
                cv2.putText(frame, "x"+str(game_combo)+" COMBO!", (15,55), cv2.FONT_HERSHEY_SIMPLEX, 0.6, cc, 2)
            cv2.putText(frame, fmt_time(remaining_game), (w-100,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200,200,200), 2)  # เวลาเหลือ
            bc = (0,0,255) if remaining_game < 10 else (50,255,50)  # แดง(<10วิ) / เขียว
            cv2.rectangle(frame, (15,50), (15+int((w-30)*remaining_game/GAME_DURATION),57), bc, -1)  # แถบเวลา

            # --- ตัวตุ๋น ---
            excited = time.time() - catch_effect_time < 0.5  # เพิ่งถูกจับ < 0.5 วิ?
            draw_character(frame, char_x, char_y, 40, excited)  # ← วาดตัวตุ๋น
            cv2.circle(frame, (char_x, char_y), CATCH_RADIUS, (50,50,50), 1)  # วงรัศมีจับ

            # --- ตรวจการจับ ---
            if can_check:                        # ถ้ามีตำแหน่งมือ
                dist = math.sqrt((hand_px-char_x)**2 + (hand_py-char_y)**2)  # ระยะห่าง มือ↔ตุ๋น
                cursor_c = (0,0,255) if is_gripping else (0,255,0)  # สีเคอร์เซอร์: แดง(กำ) / เขียว(แบ)
                cursor_s = 20 if is_gripping else 15  # ขนาดเคอร์เซอร์
                cv2.circle(frame, (hand_px, hand_py), cursor_s, cursor_c, 3)  # วาดเคอร์เซอร์มือ

                if dist < CATCH_RADIUS:          # มืออยู่ในระยะจับ
                    cv2.line(frame, (hand_px,hand_py), (char_x,char_y), (0,255,0), 1)  # เส้นเขียว
                    cv2.putText(frame, "GRIP!", (hand_px+20,hand_py-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)
                elif dist < CATCH_RADIUS * 2:    # ใกล้แต่ยังไม่ถึง
                    cv2.line(frame, (hand_px,hand_py), (char_x,char_y), (100,100,100), 1)  # เส้นเทา

                # ★ จับได้! = อยู่ในระยะ + กำมือ + เฟรมก่อนไม่ได้กำ (ป้องกันนับซ้ำ)
                if dist < CATCH_RADIUS and is_gripping and not was_gripping:
                    now = time.time()            # เวลาปัจจุบัน
                    game_combo = game_combo + 1 if now - last_catch_time < COMBO_TIMEOUT else 1  # คอมโบ
                    if game_combo > game_max_combo: game_max_combo = game_combo  # อัปเดตคอมโบสูงสุด
                    game_score = game_score + game_combo  # +คะแนน (คอมโบ × 1)
                    total_catches = total_catches + 1  # +จำนวนจับ
                    last_catch_time = now         # จำเวลาจับ
                    catch_effect_time = now       # เริ่ม effect
                    print("CATCH! Score:" + str(game_score) + " x" + str(game_combo))
                    char_x = random.randint(100, w-100)  # สุ่มตำแหน่งใหม่
                    char_y = random.randint(150, h-100)
                    send_pump("INFLATE,180")      # เติมลมตอนจับได้
                    metrics_game_catch_times.append(time.time() - game_start_time)  # เก็บเวลา
                    metrics_game_forces.append(fsr_force)  # เก็บแรงกด
                    metrics_game_scores.append((time.time() - game_start_time, game_score))  # เก็บคะแนน

            was_gripping = is_gripping           # จำสถานะกำมือไว้ (ใช้เฟรมถัดไป)

            # --- ปั๊มช่วยเหลือ ---
            if time.time() - catch_effect_time < 0.5:  # เพิ่งจับได้? → แสดง effect
                fade = 1.0 - (time.time() - catch_effect_time) / 0.8  # ค่อยๆ จาง
                txt(frame, "+"+str(game_combo), h//2-50, 1.2, (0,int(255*fade),int(255*fade)), 3)  # +คะแนน
                if pump_assist: send_pump("INFLATE,200")  # เติมลมแรง (ช่วยคลาย)
            elif use_glove and pump_assist:       # ถุงมือ + เปิดช่วยเหลือ
                if is_gripping:                  # กำมืออยู่ → ดูดลมเบาๆ
                    send_pump("DEFLATE,150")
                else:                            # มือแบ → เติมลมกลับ
                    send_pump("INFLATE," + str(IDLE_INFLATE))
            elif use_glove and not pump_assist:   # ถุงมือ + ปิดช่วยเหลือ
                send_pump("STOP,0")              # หยุดปั๊ม

            # แสดงสถานะช่วยเหลือ
            assist_txt = "Assist:ON" if pump_assist else "Assist:OFF"
            cv2.putText(frame, assist_txt+" [h]", (w-170,85), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0) if pump_assist else (0,0,255), 1)

            # แสดง footer (ด้านล่าง)
            if use_glove:
                footer(frame, "Force: "+str(fsr_force)+" | Catches: "+str(total_catches))
            else:
                footer(frame, "Hand: "+("FIST" if is_gripping else "OPEN")+" | Catches: "+str(total_catches))

            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)      # แสดงจอ
            key = cv2.waitKey(1) & 0xFF           # รอกดปุ่ม
            if key == ord("q"): break             # Q = ออก
            if key == ord("h"): pump_assist = not pump_assist  # H = เปิด/ปิดช่วยเหลือ
            continue

        # === GAME: จบ → แสดงรายงาน ===
        if state == "GAME_OVER":
            darken(frame, 0.85)                  # พื้นหลังมืด 85%
            # --- กรอบพาเนล ---
            panel = frame.copy()                 # สำเนาภาพ
            px1, py1, px2, py2 = w//2-220, 20, w//2+220, h-20  # ตำแหน่งกรอบ
            cv2.rectangle(panel, (px1, py1), (px2, py2), (30,40,35), -1)  # พื้นสีเข้ม
            cv2.addWeighted(panel, 0.9, frame, 0.1, 0, frame)  # ผสมให้โปร่ง
            cv2.rectangle(frame, (px1, py1), (px2, py2), (0,180,150), 2)  # ขอบสีฟ้าเขียว
            # --- Header ---
            cv2.putText(frame, "GAME REPORT", (w//2-105, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (80,220,255), 2)
            cv2.line(frame, (px1+15, 65), (px2-15, 65), (0,180,150), 1)  # เส้นขั้น
            # --- ฟังก์ชันวาดส่วนรายงาน ---
            y = 90                               # ตำแหน่ง Y เริ่มต้น
            def draw_section(title, data, y):    # วาดหัวข้อ + ข้อมูลทีละบรรทัด
                cv2.putText(frame, title, (px1+20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0,200,180), 1)
                y += 5
                for label, val in data:          # วนแต่ละรายการ
                    y += 22
                    cv2.putText(frame, label, (px1+30, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200,200,200), 1)  # ชื่อ
                    cv2.putText(frame, val, (px2-170, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80,255,120), 1)    # ค่า
                return y + 10
            # --- ส่วน Performance ---
            sec1 = [("Score", str(game_score)), ("Catches", str(total_catches)), ("Max Combo", "x"+str(game_max_combo))]
            y = draw_section("Performance", sec1, y)
            # --- ส่วน Timing ---
            sec2 = []
            if total_catches > 0:                # ถ้าจับได้อย่างน้อย 1 ตัว
                sec2.append(("Avg Catch Time", str(round(GAME_DURATION/total_catches,1))+"s"))  # เวลาเฉลี่ย
                sec2.append(("Catches/Min", str(round(total_catches/(GAME_DURATION/60),1))))     # จับได้/นาที
            if sec2: y = draw_section("Timing", sec2, y)
            # --- ส่วน Grip Analysis ---
            sec3 = []
            if metrics_game_forces:              # ถ้ามีข้อมูลแรงกด
                sec3.append(("Max Grip Force", str(adc_to_g(max(metrics_game_forces)))+"g"))  # แรงสูงสุด (กรัม)
                sec3.append(("Avg Grip Force", str(adc_to_g(int(sum(metrics_game_forces)/len(metrics_game_forces))))+"g"))
            if len(metrics_game_scores) >= 2:    # ถ้ามีข้อมูลคะแนน ≥ 2 จุด
                t1,s1 = metrics_game_scores[len(metrics_game_scores)//2]  # จุดกลาง
                t2,s2 = metrics_game_scores[-1]  # จุดสุดท้าย
                rate = round((s2-s1)/max(0.1,t2-t1)*60, 1)  # อัตราคะแนน/นาที
                sec3.append(("Score Rate", str(rate)+"/min"))
            if sec3: y = draw_section("Grip Analysis", sec3, y)
            cv2.line(frame, (px1+15, y), (px2-15, y), (0,180,150), 1)  # เส้นปิดท้าย
            cv2.putText(frame, "'r'=again  'm'=menu  'q'=quit", (w//2-120, h-30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100,100,100), 1)
            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)      # แสดงจอ
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break            # Q = ออก
            if key == ord("r"): state = "HAND_SELECT"  # R = เล่นใหม่
            if key == ord("m"): state = "MODE_SELECT"  # M = กลับเมนู
            continue

        # === TRAINING: จบ → แสดงรายงาน ===
        if state == "COMPLETE":
            send_pump("DEFLATE," + str(IDLE_DEFLATE))  # ดูดลมออก
            if session_end_time == 0:            # ถ้ายังไม่บันทึกเวลาจบ
                session_end_time = time.time()    # บันทึกเวลาจบ
            session_time = session_end_time - session_start_time  # เวลาทั้งหมด (วินาที)
            darken(frame, 0.85)                  # พื้นหลังมืด
            # --- กรอบพาเนล ---
            panel = frame.copy()
            px1, py1, px2, py2 = w//2-220, 15, w//2+220, h-15  # ตำแหน่งกรอบ
            cv2.rectangle(panel, (px1, py1), (px2, py2), (30,40,35), -1)  # พื้นกรอบ
            cv2.addWeighted(panel, 0.9, frame, 0.1, 0, frame)
            cv2.rectangle(frame, (px1, py1), (px2, py2), (0,180,150), 2)  # ขอบกรอบ
            # --- Header ---
            cv2.putText(frame, "REHABILITATION REPORT", (w//2-155, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (80,220,255), 2)
            cv2.line(frame, (px1+15, 58), (px2-15, 58), (0,180,150), 1)
            # --- ฟังก์ชันวาดส่วนรายงาน ---
            y = 78
            def draw_sec(title, data, y):        # วาดหัวข้อ + ข้อมูล
                cv2.putText(frame, title, (px1+20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,200,180), 1)
                y += 3
                for label, val in data:          # วนแต่ละรายการ
                    y += 20
                    cv2.putText(frame, label, (px1+30, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200,200,200), 1)  # ชื่อ
                    cv2.putText(frame, val, (px2-160, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (80,255,120), 1)    # ค่า
                return y + 8
            # --- ส่วน Session Overview ---
            sec1 = [("Sets", str(TOTAL_SETS)+"/"+str(TOTAL_SETS)), ("Total Reps", str(total_reps_done)), ("Session Time", fmt_time(session_time)), ("Completion", str(round(total_reps_done/max(1,REPS_PER_SET*TOTAL_SETS)*100))+"%")]
            y = draw_sec("Session Overview", sec1, y)
            # --- ส่วน Timing Analysis ---
            sec2 = []
            if metrics_reaction_times:           # ถ้ามีข้อมูลเวลาตอบสนอง
                sec2.append(("Avg Reaction", str(round(sum(metrics_reaction_times)/len(metrics_reaction_times),2))+"s"))
            if metrics_hold_durations:           # ถ้ามีข้อมูลเวลาค้าง
                sec2.append(("Avg Hold", str(round(sum(metrics_hold_durations)/len(metrics_hold_durations),1))+"s"))
            if metrics_phase_times:              # ถ้ามีข้อมูลเวลาเปลี่ยนท่า
                sec2.append(("Open/Close Speed", str(round(sum(metrics_phase_times)/len(metrics_phase_times),2))+"s"))
            if sec2: y = draw_sec("Timing Analysis", sec2, y)
            # --- ส่วน Grip Force Analysis ---
            sec3 = []
            if metrics_max_forces:               # ถ้ามีข้อมูลแรงกด
                sec3.append(("Max Grip Force", str(adc_to_g(max(metrics_max_forces)))+"g"))  # สูงสุด (กรัม)
                sec3.append(("Avg Grip Force", str(adc_to_g(int(sum(metrics_max_forces)/len(metrics_max_forces))))+"g"))
                first_h = metrics_max_forces[:len(metrics_max_forces)//2]   # ครึ่งแรก
                second_h = metrics_max_forces[len(metrics_max_forces)//2:]  # ครึ่งหลัง
                if first_h and second_h:         # คำนวณ Fatigue Index
                    fatigue = round((1-(sum(second_h)/len(second_h))/max(1,sum(first_h)/len(first_h)))*100, 1)
                    sec3.append(("Fatigue Index", str(fatigue)+"%"))  # ค่า + = เหนื่อยมาก
            if metrics_finger_forces[0]:         # ถ้ามีข้อมูลแรงกดแต่ละนิ้ว
                # หาแรงกดสูงสุดแต่ละนิ้ว แปลงเป็นกรัม
                fmax = []
                for f in metrics_finger_forces:  # วน 5 นิ้ว
                    if len(f) > 0:
                        fmax.append(adc_to_g(max(f)))  # แปลงค่าสูงสุดเป็นกรัม
                    else:
                        fmax.append(0)
                # รวมค่าทุกนิ้วเป็นข้อความ เช่น "490 980 735 588 392"
                finger_text = ""
                for i in range(5):
                    finger_text = finger_text + str(fmax[i])
                    if i < 4:
                        finger_text = finger_text + " "
                sec3.append(("Per-Finger (g)", finger_text))
            if sec3: y = draw_sec("Grip Force Analysis", sec3, y)
            # --- ส่วน Range of Motion ---
            sec4 = []
            if metrics_rom_open and metrics_rom_close:  # ถ้ามีข้อมูลมุมนิ้ว
                rom_o = round(sum(metrics_rom_open)/len(metrics_rom_open),1)    # เฉลี่ยตอนแบ
                rom_c = round(sum(metrics_rom_close)/len(metrics_rom_close),1)  # เฉลี่ยตอนกำ
                sec4.append(("ROM Open", str(rom_o)+chr(176)))    # chr(176) = เครื่องหมาย °
                sec4.append(("ROM Close", str(rom_c)+chr(176)))
                sec4.append(("ROM Range", str(round(abs(rom_o-rom_c),1))+chr(176)))  # พิสัย = |แบ-กำ|
            if sec4: y = draw_sec("Range of Motion", sec4, y)
            cv2.line(frame, (px1+15, y), (px2-15, y), (0,180,150), 1)  # เส้นปิดท้าย
            cv2.putText(frame, "'r'=again  'm'=menu  'q'=quit", (w//2-120, h-25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100,100,100), 1)
            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break            # Q = ออก
            if key == ord("r"): state = "HAND_SELECT"  # R = ฝึกใหม่
            if key == ord("m"): state = "MODE_SELECT"  # M = กลับเมนู
            continue

        # === TRAINING: พักระหว่างเซต ===
        if state == "RESTING":
            send_pump("DEFLATE," + str(IDLE_DEFLATE))  # ดูดลมเบาๆ
            elapsed = time.time() - step_start_time    # เวลาที่พักไปแล้ว
            remaining = REST_BETWEEN_SETS - elapsed    # เวลาพักที่เหลือ
            if remaining <= 0:                   # หมดเวลาพัก
                current_set = current_set + 1    # ขึ้นเซตใหม่
                current_rep = 0                  # รีเซ็ตจำนวนครั้ง
                current_phase = "OPEN"           # เริ่มท่าแบมือ
                state = "WAITING"                # ไปรอทำท่า
                step_start_time = None
            else:                                # ยังพักอยู่ → แสดง UI
                darken(frame, 0.5)               # มืดเบาๆ
                txt(frame, "REST", h//2-100, 1.5, (100,220,255), 3)  # ข้อความ REST
                txt(frame, "Set "+str(current_set)+" done!", h//2-60, 0.7, (180,180,180), 2)  # เซตที่เสร็จ
                arc(frame, w//2, h//2+10, 60, elapsed/REST_BETWEEN_SETS, (100,220,255))  # วงกลมนับ
                txt(frame, str(int(remaining)+1), h//2+25, 1.8, (255,255,255), 4)  # ตัวเลขนับถอยหลัง
                txt(frame, "Next: Set "+str(current_set+1), h//2+100, 0.7, (140,140,140), 2)  # เซตถัดไป
                footer(frame, "Relax your hand...")  # ข้อความพัก
            save_dashboard_data(frame)            # ส่งข้อมูลไป Dashboard
            cv2.imshow("Hand Rehab", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"): break
            continue

        # ============================================================
        # TRAINING: ออกกำลัง (WAITING / HOLDING / RELEASING)
        # ============================================================

        # กำหนดสีตามท่า
        if current_phase == "OPEN":              # ท่าแบมือ
            phase_color = (0, 255, 0)            # สีเขียว
        else:                                    # ท่ากำมือ
            phase_color = (0, 165, 255)          # สีส้ม

        # --- Header (แถบด้านบน) ---
        ov = frame.copy()
        cv2.rectangle(ov, (0,0), (w,90), (20,20,30), -1)  # แถบมืดด้านบน
        cv2.addWeighted(ov, 0.85, frame, 0.15, 0, frame)
        cv2.putText(frame, "Set "+str(current_set)+"/"+str(TOTAL_SETS), (20,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (100,220,255), 2)  # เซต
        cv2.putText(frame, "Rep "+str(current_rep)+"/"+str(REPS_PER_SET), (20,60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180,180,180), 2)  # ครั้ง
        # แสดงชื่อท่า (OPEN หรือ CLOSE)
        if current_phase == "OPEN":
            phase_name = "OPEN hand"             # แบมือ
        else:
            phase_name = "CLOSE fist"            # กำมือ
        txt(frame, phase_name, 50, 1.0, phase_color, 3)  # ข้อความกลางบน

        # แสดงป้ายวิธีใช้งาน
        if use_glove:
            label = "Glove"                      # ถุงมือ
        else:
            label = "Bare Hand"                  # มือเปล่า
        cv2.putText(frame, label, (w-130,85), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (140,140,140), 1)

        # Rep arc (วงกลมนับจำนวนครั้ง)
        arc(frame, w-50, 45, 30, current_rep/REPS_PER_SET, phase_color)
        cv2.putText(frame, str(current_rep), (w-58,53), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)

        # --- อ่านเซ็นเซอร์ + ตรวจมือ ---
        hand_detected = False                    # ยังไม่เจอมือ
        hand_is_open = True                      # สมมติมือแบ
        # อ่าน FSR (ถ้าใช้ถุงมือ)
        if use_glove:
            fsr_value = read_fsr()               # ← เรียก read_fsr()
        else:
            fsr_value = 0

        # ตอน CLOSE + ถุงมือ → ใช้ FSR อย่างเดียว ไม่ต้อง track มือ
        # (ป้องกันมือคนอื่นมาโดนกล้อง จะหมุนเซอร์โวไปหา)
        if use_glove and current_phase == "CLOSE":
            use_camera = False                   # ปิดกล้อง MediaPipe
        else:
            use_camera = True                    # เปิดกล้อง

        # --- ตรวจมือ + หมุนเซอร์โว (เฉพาะเปิดกล้อง) ---
        if use_camera and results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]   # เอามือแรก
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)  # วาดจุดมือ
            hand_detected = True                 # เจอมือ!
            hand_is_open = check_hand_open(hand) # ← ตรวจแบ/กำ
            # เก็บมุมนิ้ว ROM
            angle = finger_curl_angle(hand)      # ← คำนวณมุมนิ้ว
            if current_phase == "OPEN":          # ท่าแบ → เก็บค่า ROM Open
                metrics_rom_open.append(angle)
            else:                                # ท่ากำ → เก็บค่า ROM Close
                metrics_rom_close.append(angle)
            cx = hand.landmark[9].x              # ตำแหน่ง X มือ (0.0-1.0)
            cy = hand.landmark[9].y              # ตำแหน่ง Y มือ (0.0-1.0)
            # --- เซอร์โว 360°: 90=หยุด, ห่างจาก90=หมุนเร็วขึ้น ---
            dx = cx - 0.5                        # ระยะห่างจากกลางจอ (แกน X)
            dy = cy - 0.5                        # ระยะห่างจากกลางจอ (แกน Y)
            SPEED = 25                           # ตัวคูณความเร็วเซอร์โว
            DEAD_ZONE = 0.15                     # ถ้าห่าง < 15% → ไม่หมุน (dead zone)
            # คำนวณมุม Pan (ซ้าย-ขวา)
            if abs(dx) < DEAD_ZONE:              # มืออยู่กลาง → หยุด
                pan_angle = 90
            else:                                # มือเอียง → หมุนตาม
                pan_angle = 90 + int(dx * 2 * SPEED)
                if pan_angle < 0:                # จำกัดค่า 0-180
                    pan_angle = 0
                if pan_angle > 180:
                    pan_angle = 180

            # คำนวณมุม Tilt (ขึ้น-ลง)
            if abs(dy) < DEAD_ZONE:              # มืออยู่กลาง → หยุด
                tilt_angle = 90
            else:                                # มือเอียง → หมุนตาม
                tilt_angle = 90 - int(dy * 2 * SPEED)
                if tilt_angle < 0:
                    tilt_angle = 0
                if tilt_angle > 180:
                    tilt_angle = 180
            send_servo("PAN," + str(pan_angle))  # ← ส่งคำสั่ง Pan ไป ESP32
            send_servo("TILT," + str(tilt_angle))  # ← ส่งคำสั่ง Tilt ไป ESP32
            cv2.circle(frame, (int(cx*w), int(cy*h)), 12, (0,255,255), -1)  # วาดจุดตำแหน่งมือ
        elif not use_camera:                     # ปิดกล้อง (CLOSE + ถุงมือ)
            # หยุดเซอร์โว (มุม 90 = ไม่หมุน)
            send_servo("PAN,90")
            send_servo("TILT,90")

        # --- คำนวณแรงกดสูงสุด (เฉพาะตอนกำมือ + ถุงมือ) ---
        fsr_force = 0                            # เริ่มที่ 0
        if current_phase == "CLOSE" and use_glove:  # กำมือ + ถุงมือ
            for i in range(5):                   # วน 5 นิ้ว
                diff = abs(fsr_all[i] - fsr_baselines[i])  # ค่าต่าง = |ปัจจุบัน - ฐาน|
                if diff > fsr_force:             # ถ้ามากกว่า
                    fsr_force = diff              # เก็บค่าใหม่
        if fsr_force > metrics_current_max_force:  # อัปเดตแรงสูงสุดในรอบนี้
            metrics_current_max_force = fsr_force
        # เก็บแรงกดแต่ละนิ้ว (สำหรับรายงาน Per-Finger)
        if current_phase == "CLOSE" and use_glove:
            for i in range(5):                   # วน 5 นิ้ว
                metrics_finger_forces[i].append(abs(fsr_all[i] - fsr_baselines[i]))

        # --- ตรวจท่า: ทำถูกหรือยัง? ---
        if current_phase == "OPEN":              # ท่าแบมือ
            correct = hand_detected and hand_is_open  # ถูก = เจอมือ + มือแบ
        else:                                    # ท่ากำมือ
            if use_glove:                        # ถุงมือ → ดูจาก FSR
                correct = fsr_force > FIST_THRESHOLD  # ถูก = แรงกด > threshold
            else:                                # มือเปล่า → ดูจาก MediaPipe
                correct = hand_detected and not hand_is_open  # ถูก = เจอ + มือกำ

        # --- Grace Period: ให้เวลา 1 วิ ตอนกำมือหลุด ---
        if correct:                              # ถ้ายังทำถูก
            last_correct_time = time.time()       # จำเวลาล่าสุด
        if not correct and state == "HOLDING" and current_phase == "CLOSE":
            if time.time() - last_correct_time < 1.0:  # หลุดไม่เกิน 1 วิ?
                correct = True                   # ยังนับว่าถูก (ให้โอกาส)

        # ============================================================
        # Training State Machine (เปลี่ยนสถานะตามเงื่อนไข)
        # ============================================================

        # --- WAITING: รอผู้ใช้ทำท่า ---
        if state == "WAITING":
            if correct:                          # ★ ทำท่าถูกแล้ว!
                state = "HOLDING"                # → ไปค้างท่า
                step_start_time = time.time()     # เริ่มจับเวลาค้าง
                metrics_rep_start_time = time.time()  # เริ่มจับเวลารอบ
                metrics_current_max_force = 0    # รีเซ็ตแรงสูงสุด
                if current_phase == "OPEN":      # ท่าแบ → เติมลม (ช่วยเหยียด)
                    send_pump("INFLATE,200")
                else:                            # ท่ากำ → กำถึงแล้ว ปล่อยลมเบาๆ ประคอง
                    send_pump("DEFLATE,80")
            else:                                # ยังทำไม่ถูก → ปั๊มช่วยเหลือ
                if current_phase == "OPEN" and use_glove:  # แบมือ + ถุงมือ
                    speed = min(255, IDLE_INFLATE + abs(fsr_value - fsr_baseline))  # เติมลมช่วยเหยียด
                    send_pump("INFLATE," + str(speed))
                elif current_phase == "CLOSE" and use_glove:  # กำมือ + ถุงมือ
                    # ยังกำไม่ถึง → ดูดลมช่วยกำ (ยิ่งห่าง threshold ยิ่งดูดแรง)
                    ratio = max(0, 1.0 - fsr_force / max(1, FIST_THRESHOLD))
                    speed = int(100 + ratio * 155)  # 100-255
                    send_pump("DEFLATE," + str(speed))
                else:                            # มือเปล่า → ดูดลมเบาๆ
                    send_pump("DEFLATE," + str(IDLE_DEFLATE))

        # --- HOLDING: กำลังค้างท่า ---
        if state == "HOLDING":
            elapsed = time.time() - step_start_time  # เวลาที่ค้างไป
            if not correct:                      # ★ ทำท่าผิด! → กลับไปรอ
                state = "WAITING"
                step_start_time = None
                if current_phase == "OPEN":      # เติมลมกลับ
                    send_pump("INFLATE," + str(IDLE_INFLATE))
                else:
                    send_pump("DEFLATE," + str(IDLE_DEFLATE))
            if correct and elapsed >= HOLD_TIME:  # ★ ค้างครบเวลา!
                if current_phase == "OPEN":      # เพิ่งค้างท่าแบเสร็จ → เปลี่ยนเป็นกำ
                    current_phase = "CLOSE"
                    metrics_phase_times.append(round(time.time() - metrics_phase_start, 2))  # เก็บเวลา phase
                    metrics_phase_start = time.time()
                    if use_glove:                 # ถุงมือ → ต้องปล่อยลมก่อน
                        state = "RELEASING"
                        step_start_time = time.time()
                        send_pump("DEFLATE,255")  # ดูดลมเร็ว!
                    else:                         # มือเปล่า → ไปรอกำมือเลย
                        state = "WAITING"
                        step_start_time = None
                else:                            # เพิ่งค้างท่ากำเสร็จ → นับ rep
                    current_rep = current_rep + 1  # +1 ครั้ง
                    total_reps_done = total_reps_done + 1  # +1 ครั้ง (รวมทุกเซต)
                    metrics_reaction_times.append(round(step_start_time - metrics_rep_start_time, 2) if metrics_rep_start_time else 0)
                    metrics_max_forces.append(metrics_current_max_force)  # เก็บแรงสูงสุด
                    metrics_hold_durations.append(round(time.time() - step_start_time, 1))  # เก็บเวลาค้าง
                    print("Rep "+str(current_rep)+"/"+str(REPS_PER_SET)+" Set "+str(current_set))
                    if current_rep >= REPS_PER_SET:  # ครบเซต?
                        if current_set >= TOTAL_SETS:  # ครบทุกเซต?
                            state = "COMPLETE"   # → จบ!
                        else:
                            state = "RESTING"    # → พักระหว่างเซต
                            step_start_time = time.time()
                    else:                         # ยังไม่ครบ → เริ่มรอบใหม่
                        current_phase = "OPEN"   # กลับไปท่าแบมือ
                        metrics_phase_times.append(round(time.time() - metrics_phase_start, 2))
                        metrics_phase_start = time.time()
                        state = "WAITING"
                        step_start_time = None
                        send_pump("INFLATE," + str(IDLE_INFLATE))  # เติมลมเตรียม

        # --- RELEASING: ปล่อยลมออก (2 วินาที) ---
        if state == "RELEASING":
            elapsed = time.time() - step_start_time  # เวลาที่ปล่อยไป
            if elapsed < 2.0:                    # ยังไม่ครบ 2 วิ → ดูดลม
                speed = min(255, 80 + abs(fsr_value - fsr_baseline) * 2)  # ยิ่งกดแรง ยิ่งดูดเร็ว
                send_pump("DEFLATE," + str(speed))
            else:                                # ครบ 2 วิ → Recalibrate FSR
                send_pump("DEFLATE," + str(IDLE_DEFLATE))  # ดูดเบาๆ
                # อ่านค่า FSR 10 ครั้ง เพื่อคำนวณค่าฐานใหม่
                all_samples = [[], [], [], [], []]  # 5 ลิสต์ (5 นิ้ว)
                for i in range(10):              # ทำ 10 ครั้ง
                    time.sleep(0.05)              # รอ 50ms
                    read_fsr()                   # ← อ่านค่า FSR
                    for j in range(5):           # เก็บค่าแต่ละนิ้ว
                        all_samples[j].append(fsr_all[j])
                for j in range(5):               # คำนวณเฉลี่ย → baseline ใหม่
                    total = 0
                    for val in all_samples[j]:
                        total = total + val
                    fsr_baselines[j] = total // len(all_samples[j])  # เฉลี่ย
                fsr_baseline = fsr_baselines[4]   # baseline นิ้วก้อย
                print("Recalibrated baseline=" + str(fsr_baseline))
                state = "WAITING"                # → กลับไปรอทำท่า
                step_start_time = None

        # ============================================================
        # Training UI (ข้อความบนจอตามสถานะ)
        # ============================================================
        if state == "WAITING":
            if correct:                          # ทำถูก → กำลังจะเข้า HOLDING
                txt(frame, "Good! Hold it...", h//2, 0.9, (0,255,0), 2)
            else:                                # ยังทำไม่ถูก → บอกให้ทำ
                msg = "Please OPEN your hand" if current_phase == "OPEN" else "Please CLOSE your fist"
                txt(frame, msg, h//2, 0.9, (0,0,255), 2)

        if state == "HOLDING":                   # แสดงตัวนับถอยหลัง
            elapsed = time.time() - step_start_time
            remaining = max(0, HOLD_TIME - elapsed)  # เวลาที่เหลือ
            txt(frame, str(int(remaining)+1), h//2-10, 3.0, phase_color, 5)  # ตัวเลขใหญ่
            txt(frame, "Hold steady!", h//2+50, 0.8, (200,200,200), 2)  # ข้อความ
            bar(frame, elapsed/HOLD_TIME, h//2+70, phase_color)  # แถบ progress

        if state == "RELEASING":                 # แสดงปล่อยลม
            elapsed = time.time() - step_start_time
            remaining = max(0, 2.0 - elapsed)    # เวลาที่เหลือ
            txt(frame, "Releasing air...", h//2-10, 1.2, (0,200,255), 3)
            txt(frame, str(round(remaining,1))+"s", h//2+50, 1.0, (200,200,200), 2)
            bar(frame, elapsed/2.0, h//2+70, (0,200,255))

        # --- Footer (แถบด้านล่าง) ---
        if use_glove:
            # แสดงค่า FSR ดิบทั้ง 5 นิ้ว + แรงกด + threshold
            fsr_txt = ""
            for i in range(5):                   # วน 5 นิ้ว
                fsr_txt = fsr_txt + str(fsr_all[i])
                if i < 4:                        # เว้นวรรคระหว่างนิ้ว
                    fsr_txt = fsr_txt + " "
            footer(frame, "FSR:["+fsr_txt+"] Force:"+str(fsr_force)+" Th:"+str(FIST_THRESHOLD))
        else:
            # แสดงสถานะมือ (Bare Hand mode)
            if hand_detected and not hand_is_open:
                grip = "FIST"                    # กำมือ
            else:
                grip = "OPEN"                    # แบมือ
            footer(frame, "Hand: "+grip+" | Bare Hand")

        save_dashboard_data(frame)               # ← ส่งข้อมูล+ภาพไป Dashboard
        cv2.imshow("Hand Rehab", frame)          # แสดงจอ
        if cv2.waitKey(1) & 0xFF == ord("q"): break  # กด Q = ออก

# ============================================================
# ปิดโปรแกรม (ทำความสะอาด)
# ============================================================
send_pump("STOP,0")                              # หยุดปั๊มลม
send_servo("PAN,90")                              # เซอร์โว Pan กลับกลาง
send_servo("TILT,90")                             # เซอร์โว Tilt กลับกลาง
if ser: ser.close()                               # ปิดการเชื่อมต่อ Serial
cap.release()                                     # ปิดกล้อง
cv2.destroyAllWindows()                           # ปิดหน้าต่างทั้งหมด
print("Done")                                     # แสดงข้อความ "จบ"
