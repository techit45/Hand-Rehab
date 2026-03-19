# โปรแกรมบริหารมือ (Hand Rehab)
# [1] Training Mode  [2] Game Mode
# [A] Glove (pump)   [B] Bare Hand (camera only)

import cv2, mediapipe as mp, serial, time, random, math

# --- ตั้งค่า ---
SERIAL_PORT = "/dev/cu.usbserial-0001"
BAUD_RATE = 115200

HOLD_TIME = 5              # ค้างท่า (วินาที)
REPS_PER_SET = 10          # ครั้งต่อเซต
TOTAL_SETS = 3             # จำนวนเซต
REST_BETWEEN_SETS = 15     # พักระหว่างเซต (วินาที)

GAME_DURATION = 60         # เวลาเกม (วินาที)
CATCH_RADIUS = 80          # ระยะจับตัวตุ๋น (px)
COMBO_TIMEOUT = 3.0        # combo timeout (วินาที)

IDLE_DEFLATE = 50
IDLE_INFLATE = 80
FIST_THRESHOLD = 120       # Auto Calibrate จะคำนวณใหม่
CAL_DURATION = 3
FSR_TO_GRAM = 4.9          # ค่าแปลง ADC → gram (FSR 402 + 10kΩ)

# --- เชื่อมต่อ ---
ser = None
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print("Serial OK")
except:
    print("No Serial (Demo Mode)")

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# --- ตัวแปร ---
fsr_pinky = 0
fsr_all = [0, 0, 0, 0, 0]
fsr_baseline = 0
fsr_baselines = [0, 0, 0, 0, 0]

state = "MODE_SELECT"
game_mode = ""
use_glove = True

cal_start_time = None
cal_open_values = []
cal_fist_values = []

current_set = 1
current_rep = 0
current_phase = "OPEN"
total_reps_done = 0
session_start_time = None
step_start_time = None
last_correct_time = 0

char_x = 0
char_y = 0
hand_px = 0
hand_py = 0
game_score = 0
game_combo = 0
game_max_combo = 0
game_start_time = None
last_catch_time = 0
catch_effect_time = 0
total_catches = 0
was_gripping = False
pump_assist = True

# --- Metrics (ตัวชี้วัดเชิงปริมาณ) ---
metrics_reaction_times = []
metrics_max_forces = []
metrics_hold_durations = []
metrics_rep_start_time = 0
metrics_current_max_force = 0
metrics_game_forces = []
metrics_game_catch_times = []
metrics_finger_forces = [[], [], [], [], []]
metrics_rom_open = []
metrics_rom_close = []
metrics_phase_times = []
metrics_phase_start = 0
metrics_game_scores = []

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

# --- UI ฟังก์ชัน ---

def txt(frame, text, y, size, color, thick=2):
    h, w, _ = frame.shape
    tw = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, size, thick)[0][0]
    cv2.putText(frame, text, ((w - tw) // 2, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, thick)

def bar(frame, progress, y, color):
    h, w, _ = frame.shape
    bw = int(w * 0.6)
    bx = (w - bw) // 2
    cv2.rectangle(frame, (bx, y), (bx + bw, y + 30), (60, 60, 60), -1)
    cv2.rectangle(frame, (bx, y), (bx + int(bw * progress), y + 30), color, -1)
    cv2.rectangle(frame, (bx, y), (bx + bw, y + 30), (150, 150, 150), 2)

def arc(frame, cx, cy, r, progress, color):
    cv2.ellipse(frame, (cx, cy), (r, r), -90, 0, 360, (60, 60, 60), 4)
    a = int(360 * progress)
    if a > 0:
        cv2.ellipse(frame, (cx, cy), (r, r), -90, 0, a, color, 4)

def darken(frame, amt):
    ov = frame.copy()
    cv2.rectangle(ov, (0, 0), (frame.shape[1], frame.shape[0]), (20, 20, 30), -1)
    cv2.addWeighted(ov, amt, frame, 1 - amt, 0, frame)

def footer(frame, text):
    h, w, _ = frame.shape
    ov = frame.copy()
    cv2.rectangle(ov, (0, h - 45), (w, h), (20, 20, 30), -1)
    cv2.addWeighted(ov, 0.85, frame, 0.15, 0, frame)
    txt(frame, text, h - 15, 0.45, (140, 140, 140), 1)

def draw_character(frame, x, y, s=40, happy=False):
    color = (0, 255, 200) if happy else (0, 230, 255)
    cv2.circle(frame, (x, y), s, color, -1)
    cv2.circle(frame, (x, y), s, (0, 180, 220), 3)
    cv2.circle(frame, (x - s//2, y + s//6), s//5, (140, 160, 255), -1)  # แก้มซ้าย
    cv2.circle(frame, (x + s//2, y + s//6), s//5, (140, 160, 255), -1)  # แก้มขวา
    ey = y - s//5
    cv2.circle(frame, (x - s//3, ey), s//4, (50,50,50), -1)  # ตาซ้าย
    cv2.circle(frame, (x + s//3, ey), s//4, (50,50,50), -1)  # ตาขวา
    cv2.circle(frame, (x - s//3+3, ey-3), s//8, (255,255,255), -1)  # ไฮไลท์
    cv2.circle(frame, (x + s//3+3, ey-3), s//8, (255,255,255), -1)
    if happy:
        cv2.ellipse(frame, (x, y+s//3), (s//4, s//5), 0, 0, 180, (50,50,50), -1)
    else:
        cv2.ellipse(frame, (x, y+s//4), (s//3, s//6), 0, 10, 170, (50,50,50), 2)

def fmt_time(sec):
    return str(int(sec)//60) + ":" + str(int(sec)%60).zfill(2)

def draw_btn(frame, y, text, color):
    w = frame.shape[1]
    cv2.rectangle(frame, (w//2-200, y), (w//2+200, y+60), (40, 40, 50), -1)
    cv2.rectangle(frame, (w//2-200, y), (w//2+200, y+60), color, 2)
    txt(frame, text, y + 40, 0.65, color, 2)

# --- เปิดกล้อง ---

cap = cv2.VideoCapture(0)

with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5) as hands:
    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            continue
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

        # === หน้าเลือกโหมด ===
        if state == "MODE_SELECT":
            darken(frame, 0.7)
            txt(frame, "HAND REHAB", h//2-120, 1.5, (100,220,255), 3)
            txt(frame, "Smart Rehabilitation", h//2-80, 0.6, (140,140,140), 2)
            draw_btn(frame, h//2-40, "[1]  Training Mode", (0, 255, 0))
            draw_btn(frame, h//2+40, "[2]  Game Mode", (0, 200, 255))
            txt(frame, "'q' = quit", h-30, 0.5, (100,100,100), 1)

            cv2.imshow("Hand Rehab", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break
            if key == ord("1"): game_mode = "TRAINING"; state = "HAND_SELECT"
            if key == ord("2"): game_mode = "GAME"; state = "HAND_SELECT"
            continue

        # === หน้าเลือกถุงมือ/มือเปล่า ===
        if state == "HAND_SELECT":
            darken(frame, 0.7)
            mode_name = "Training Mode" if game_mode == "TRAINING" else "Game Mode"
            mode_color = (0,255,0) if game_mode == "TRAINING" else (0,200,255)
            txt(frame, mode_name, h//2-120, 1.2, mode_color, 3)
            txt(frame, "Select input method", h//2-80, 0.6, (140,140,140), 2)
            draw_btn(frame, h//2-40, "[A]  Glove (pump + FSR)", (255, 200, 50))
            draw_btn(frame, h//2+40, "[B]  Bare Hand (camera)", (200, 150, 255))
            txt(frame, "'m' = back", h-30, 0.5, (100,100,100), 1)

            cv2.imshow("Hand Rehab", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break
            if key == ord("m"): state = "MODE_SELECT"
            if key == ord("a"):
                use_glove = True
                if game_mode == "TRAINING":
                    state = "TRAINING_SETTINGS"
                else:
                    state = "CAL_OPEN"
                    cal_start_time = None
                    cal_open_values = []
                    cal_fist_values = []
            if key == ord("b"):
                use_glove = False
                if game_mode == "TRAINING":
                    state = "TRAINING_SETTINGS"
                else:
                    start_game(w, h)
            continue

        # === หน้าตั้งค่า Set/Rep ===
        if state == "TRAINING_SETTINGS":
            darken(frame, 0.7)
            txt(frame, "Training Settings", 60, 1.2, (0,255,0), 3)

            # แสดงค่า
            cv2.putText(frame, "Sets:", (w//2-180, h//2-50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (140,140,140), 2)
            cv2.putText(frame, str(TOTAL_SETS), (w//2+50, h//2-50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 3)
            cv2.putText(frame, "[W/S]", (w//2+120, h//2-50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100,100,100), 1)

            cv2.putText(frame, "Reps:", (w//2-180, h//2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (140,140,140), 2)
            cv2.putText(frame, str(REPS_PER_SET), (w//2+50, h//2), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 3)
            cv2.putText(frame, "[A/D]", (w//2+120, h//2), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100,100,100), 1)

            cv2.putText(frame, "Hold:", (w//2-180, h//2+50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (140,140,140), 2)
            cv2.putText(frame, str(HOLD_TIME)+"s", (w//2+50, h//2+50), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0,255,255), 3)
            cv2.putText(frame, "[Z/X]", (w//2+120, h//2+50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100,100,100), 1)

            draw_btn(frame, h//2+100, "[Enter]  Start", (0, 255, 0))
            txt(frame, "'r'=recommended(3x10x5s)  'm'=back", h-30, 0.45, (100,100,100), 1)

            cv2.imshow("Hand Rehab", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break
            if key == ord("m"): state = "HAND_SELECT"
            if key == ord("w"): TOTAL_SETS = min(10, TOTAL_SETS + 1)
            if key == ord("s"): TOTAL_SETS = max(1, TOTAL_SETS - 1)
            if key == ord("d"): REPS_PER_SET = min(20, REPS_PER_SET + 1)
            if key == ord("a"): REPS_PER_SET = max(1, REPS_PER_SET - 1)
            if key == ord("z"): HOLD_TIME = max(1, HOLD_TIME - 1)
            if key == ord("x"): HOLD_TIME = min(15, HOLD_TIME + 1)
            if key == ord("r"): TOTAL_SETS = 3; REPS_PER_SET = 10; HOLD_TIME = 5
            if key == 13:  # Enter
                if use_glove:
                    state = "CAL_OPEN"
                    cal_start_time = None
                    cal_open_values = []
                    cal_fist_values = []
                else:
                    start_training()
            continue

        # === Calibrate แบมือ ===
        if state == "CAL_OPEN":
            read_fsr()
            if cal_start_time is None:
                cal_start_time = time.time()
                cal_open_values = []
                send_pump("DEFLATE," + str(IDLE_DEFLATE))
            elapsed = time.time() - cal_start_time
            cal_open_values.append(list(fsr_all))
            if elapsed >= CAL_DURATION:
                state = "CAL_FIST"
                cal_start_time = None
            else:
                darken(frame, 0.6)
                arc(frame, w//2, h//2-20, 70, elapsed/CAL_DURATION, (0,255,255))
                txt(frame, "AUTO CALIBRATE", 50, 1.2, (255,200,50), 3)
                txt(frame, "Step 1/2 - OPEN hand", h//2+80, 0.8, (0,255,255), 2)
                txt(frame, str(int(CAL_DURATION-elapsed)+1), h//2+5, 2.0, (0,255,255), 4)
                footer(frame, "FSR: " + str(fsr_pinky))
            cv2.imshow("Hand Rehab", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"): break
            continue

        # === Calibrate กำมือ ===
        if state == "CAL_FIST":
            read_fsr()
            if cal_start_time is None:
                cal_start_time = time.time()
                cal_fist_values = []
                send_pump("DEFLATE," + str(IDLE_DEFLATE))
            elapsed = time.time() - cal_start_time
            cal_fist_values.append(list(fsr_all))
            if elapsed >= CAL_DURATION:
                # คำนวณค่าเฉลี่ยตอนแบมือ (5 นิ้ว)
                avg_open = []
                for i in range(5):
                    total = 0
                    for v in cal_open_values:
                        total = total + v[i]
                    avg_open.append(total / len(cal_open_values))

                # คำนวณค่าเฉลี่ยตอนกำมือ (5 นิ้ว)
                avg_fist = []
                for i in range(5):
                    total = 0
                    for v in cal_fist_values:
                        total = total + v[i]
                    avg_fist.append(total / len(cal_fist_values))

                # หาค่าต่างสูงสุดระหว่าง 5 นิ้ว
                max_diff = 0
                for i in range(5):
                    diff = abs(avg_fist[i] - avg_open[i])
                    if diff > max_diff:
                        max_diff = diff

                # ตั้งค่า threshold = ครึ่งหนึ่งของค่าต่างสูงสุด
                if int(max_diff // 2) > 5:
                    FIST_THRESHOLD = int(max_diff // 2)
                else:
                    FIST_THRESHOLD = 5

                # ตั้ง baseline แต่ละนิ้ว
                for i in range(5):
                    fsr_baselines[i] = int(avg_open[i])
                fsr_baseline = fsr_baselines[4]
                print("Calibrated: threshold=" + str(FIST_THRESHOLD) + " baselines=" + str(fsr_baselines))
                cal_start_time = None
                if game_mode == "TRAINING": start_training()
                if game_mode == "GAME": start_game(w, h)
            else:
                darken(frame, 0.6)
                arc(frame, w//2, h//2-20, 70, elapsed/CAL_DURATION, (0,165,255))
                txt(frame, "AUTO CALIBRATE", 50, 1.2, (255,200,50), 3)
                txt(frame, "Step 2/2 - CLOSE fist", h//2+80, 0.8, (0,165,255), 2)
                txt(frame, str(int(CAL_DURATION-elapsed)+1), h//2+5, 2.0, (0,165,255), 4)
                footer(frame, "FSR: " + str(fsr_pinky))
            cv2.imshow("Hand Rehab", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"): break
            continue

        # === GAME: เล่น ===
        if state == "GAME_PLAYING":
            remaining_game = GAME_DURATION - (time.time() - game_start_time)
            if remaining_game <= 0:
                state = "GAME_OVER"
                send_pump("DEFLATE," + str(IDLE_DEFLATE))
                continue

            # อ่าน FSR (ถ้าใช้ถุงมือ)
            if use_glove:
                fsr_value = read_fsr()
            else:
                fsr_value = 0

            # คำนวณแรงกดสูงสุดจาก 5 นิ้ว
            fsr_force = 0
            if use_glove:
                for i in range(5):
                    diff = abs(fsr_all[i] - fsr_baselines[i])
                    if diff > fsr_force:
                        fsr_force = diff

            if use_glove:
                is_gripping = fsr_force > FIST_THRESHOLD
            else:
                is_gripping = False

            # Adaptive baseline: ปรับ baseline ตาม pump (ตอนไม่กำ)
            if use_glove and not is_gripping:
                for i in range(5):
                    fsr_baselines[i] = int(fsr_baselines[i] * 0.95 + fsr_all[i] * 0.05)

            hand_detected = False
            hand_is_open = True
            if results.multi_hand_landmarks:
                hand = results.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
                hand_detected = True
                hand_is_open = check_hand_open(hand)
                hand_px = int(hand.landmark[9].x * w)
                hand_py = int(hand.landmark[9].y * h)

            # ใช้ตำแหน่งล่าสุด (hand_px, hand_py) แม้ MediaPipe หามือไม่เจอ
            can_check = hand_detected or (use_glove and hand_px > 0)

            if not use_glove:
                is_gripping = hand_detected and not hand_is_open

            # Header
            ov = frame.copy()
            cv2.rectangle(ov, (0,0), (w,65), (20,20,30), -1)
            cv2.addWeighted(ov, 0.85, frame, 0.15, 0, frame)
            cv2.putText(frame, "Score: "+str(game_score), (15,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (50,255,50), 2)
            if game_combo > 1:
                cc = (0,165,255) if game_combo >= 5 else (0,255,255)
                cv2.putText(frame, "x"+str(game_combo)+" COMBO!", (15,55), cv2.FONT_HERSHEY_SIMPLEX, 0.6, cc, 2)
            cv2.putText(frame, fmt_time(remaining_game), (w-100,30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200,200,200), 2)
            bc = (0,0,255) if remaining_game < 10 else (50,255,50)
            cv2.rectangle(frame, (15,50), (15+int((w-30)*remaining_game/GAME_DURATION),57), bc, -1)

            # ตัวตุ๋น
            excited = time.time() - catch_effect_time < 0.5
            draw_character(frame, char_x, char_y, 40, excited)
            cv2.circle(frame, (char_x, char_y), CATCH_RADIUS, (50,50,50), 1)

            if can_check:
                dist = math.sqrt((hand_px-char_x)**2 + (hand_py-char_y)**2)
                cursor_c = (0,0,255) if is_gripping else (0,255,0)
                cursor_s = 20 if is_gripping else 15
                cv2.circle(frame, (hand_px, hand_py), cursor_s, cursor_c, 3)

                if dist < CATCH_RADIUS:
                    cv2.line(frame, (hand_px,hand_py), (char_x,char_y), (0,255,0), 1)
                    cv2.putText(frame, "GRIP!", (hand_px+20,hand_py-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)
                elif dist < CATCH_RADIUS * 2:
                    cv2.line(frame, (hand_px,hand_py), (char_x,char_y), (100,100,100), 1)

                if dist < CATCH_RADIUS and is_gripping and not was_gripping:
                    now = time.time()
                    game_combo = game_combo + 1 if now - last_catch_time < COMBO_TIMEOUT else 1
                    if game_combo > game_max_combo: game_max_combo = game_combo
                    game_score = game_score + game_combo
                    total_catches = total_catches + 1
                    last_catch_time = now
                    catch_effect_time = now
                    print("CATCH! Score:" + str(game_score) + " x" + str(game_combo))
                    char_x = random.randint(100, w-100)
                    char_y = random.randint(150, h-100)
                    send_pump("INFLATE,180")
                    metrics_game_catch_times.append(time.time() - game_start_time)
                    metrics_game_forces.append(fsr_force)
                    metrics_game_scores.append((time.time() - game_start_time, game_score))

            was_gripping = is_gripping

            # ปั๊มช่วยเหลือ
            if time.time() - catch_effect_time < 0.5:
                fade = 1.0 - (time.time() - catch_effect_time) / 0.8
                txt(frame, "+"+str(game_combo), h//2-50, 1.2, (0,int(255*fade),int(255*fade)), 3)
                if pump_assist: send_pump("INFLATE,200")
            elif use_glove and pump_assist:
                if is_gripping:
                    send_pump("DEFLATE,150")
                else:
                    send_pump("INFLATE," + str(IDLE_INFLATE))
            elif use_glove and not pump_assist:
                send_pump("STOP,0")

            # แสดงสถานะช่วยเหลือ
            assist_txt = "Assist:ON" if pump_assist else "Assist:OFF"
            cv2.putText(frame, assist_txt+" [h]", (w-170,85), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0) if pump_assist else (0,0,255), 1)

            if use_glove:
                footer(frame, "Force: "+str(fsr_force)+" | Catches: "+str(total_catches))
            else:
                footer(frame, "Hand: "+("FIST" if is_gripping else "OPEN")+" | Catches: "+str(total_catches))

            cv2.imshow("Hand Rehab", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break
            if key == ord("h"): pump_assist = not pump_assist
            continue

        # === GAME: จบ ===
        if state == "GAME_OVER":
            darken(frame, 0.85)
            # กรอบพาเนล
            panel = frame.copy()
            px1, py1, px2, py2 = w//2-220, 20, w//2+220, h-20
            cv2.rectangle(panel, (px1, py1), (px2, py2), (30,40,35), -1)
            cv2.addWeighted(panel, 0.9, frame, 0.1, 0, frame)
            cv2.rectangle(frame, (px1, py1), (px2, py2), (0,180,150), 2)
            # Header
            cv2.putText(frame, "GAME REPORT", (w//2-105, 55), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (80,220,255), 2)
            cv2.line(frame, (px1+15, 65), (px2-15, 65), (0,180,150), 1)
            # Sections
            y = 90
            def draw_section(title, data, y):
                cv2.putText(frame, title, (px1+20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0,200,180), 1)
                y += 5
                for label, val in data:
                    y += 22
                    cv2.putText(frame, label, (px1+30, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200,200,200), 1)
                    cv2.putText(frame, val, (px2-170, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80,255,120), 1)
                return y + 10
            sec1 = [("Score", str(game_score)), ("Catches", str(total_catches)), ("Max Combo", "x"+str(game_max_combo))]
            y = draw_section("Performance", sec1, y)
            sec2 = []
            if total_catches > 0:
                sec2.append(("Avg Catch Time", str(round(GAME_DURATION/total_catches,1))+"s"))
                sec2.append(("Catches/Min", str(round(total_catches/(GAME_DURATION/60),1))))
            if sec2: y = draw_section("Timing", sec2, y)
            sec3 = []
            if metrics_game_forces:
                sec3.append(("Max Grip Force", str(adc_to_g(max(metrics_game_forces)))+"g"))
                sec3.append(("Avg Grip Force", str(adc_to_g(int(sum(metrics_game_forces)/len(metrics_game_forces))))+"g"))
            if len(metrics_game_scores) >= 2:
                t1,s1 = metrics_game_scores[len(metrics_game_scores)//2]
                t2,s2 = metrics_game_scores[-1]
                rate = round((s2-s1)/max(0.1,t2-t1)*60, 1)
                sec3.append(("Score Rate", str(rate)+"/min"))
            if sec3: y = draw_section("Grip Analysis", sec3, y)
            cv2.line(frame, (px1+15, y), (px2-15, y), (0,180,150), 1)
            cv2.putText(frame, "'r'=again  'm'=menu  'q'=quit", (w//2-120, h-30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100,100,100), 1)
            cv2.imshow("Hand Rehab", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break
            if key == ord("r"): state = "HAND_SELECT"
            if key == ord("m"): state = "MODE_SELECT"
            continue

        # === TRAINING: จบ ===
        if state == "COMPLETE":
            send_pump("DEFLATE," + str(IDLE_DEFLATE))
            if session_end_time == 0:
                session_end_time = time.time()
            session_time = session_end_time - session_start_time
            darken(frame, 0.85)
            # กรอบพาเนล
            panel = frame.copy()
            px1, py1, px2, py2 = w//2-220, 15, w//2+220, h-15
            cv2.rectangle(panel, (px1, py1), (px2, py2), (30,40,35), -1)
            cv2.addWeighted(panel, 0.9, frame, 0.1, 0, frame)
            cv2.rectangle(frame, (px1, py1), (px2, py2), (0,180,150), 2)
            # Header
            cv2.putText(frame, "REHABILITATION REPORT", (w//2-155, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (80,220,255), 2)
            cv2.line(frame, (px1+15, 58), (px2-15, 58), (0,180,150), 1)
            # Draw sections
            y = 78
            def draw_sec(title, data, y):
                cv2.putText(frame, title, (px1+20, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,200,180), 1)
                y += 3
                for label, val in data:
                    y += 20
                    cv2.putText(frame, label, (px1+30, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200,200,200), 1)
                    cv2.putText(frame, val, (px2-160, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (80,255,120), 1)
                return y + 8
            # Session
            sec1 = [("Sets", str(TOTAL_SETS)+"/"+str(TOTAL_SETS)), ("Total Reps", str(total_reps_done)), ("Session Time", fmt_time(session_time)), ("Completion", str(round(total_reps_done/max(1,REPS_PER_SET*TOTAL_SETS)*100))+"%")]
            y = draw_sec("Session Overview", sec1, y)
            # Time
            sec2 = []
            if metrics_reaction_times:
                sec2.append(("Avg Reaction", str(round(sum(metrics_reaction_times)/len(metrics_reaction_times),2))+"s"))
            if metrics_hold_durations:
                sec2.append(("Avg Hold", str(round(sum(metrics_hold_durations)/len(metrics_hold_durations),1))+"s"))
            if metrics_phase_times:
                sec2.append(("Open/Close Speed", str(round(sum(metrics_phase_times)/len(metrics_phase_times),2))+"s"))
            if sec2: y = draw_sec("Timing Analysis", sec2, y)
            # Force
            sec3 = []
            if metrics_max_forces:
                sec3.append(("Max Grip Force", str(adc_to_g(max(metrics_max_forces)))+"g"))
                sec3.append(("Avg Grip Force", str(adc_to_g(int(sum(metrics_max_forces)/len(metrics_max_forces))))+"g"))
                first_h = metrics_max_forces[:len(metrics_max_forces)//2]
                second_h = metrics_max_forces[len(metrics_max_forces)//2:]
                if first_h and second_h:
                    fatigue = round((1-(sum(second_h)/len(second_h))/max(1,sum(first_h)/len(first_h)))*100, 1)
                    sec3.append(("Fatigue Index", str(fatigue)+"%"))
            if metrics_finger_forces[0]:
                fmax = [adc_to_g(max(f)) if f else 0 for f in metrics_finger_forces]
                sec3.append(("Per-Finger (g)", " ".join([str(v) for v in fmax])))
            if sec3: y = draw_sec("Grip Force Analysis", sec3, y)
            # ROM
            sec4 = []
            if metrics_rom_open and metrics_rom_close:
                rom_o = round(sum(metrics_rom_open)/len(metrics_rom_open),1)
                rom_c = round(sum(metrics_rom_close)/len(metrics_rom_close),1)
                sec4.append(("ROM Open", str(rom_o)+chr(176)))
                sec4.append(("ROM Close", str(rom_c)+chr(176)))
                sec4.append(("ROM Range", str(round(abs(rom_o-rom_c),1))+chr(176)))
            if sec4: y = draw_sec("Range of Motion", sec4, y)
            cv2.line(frame, (px1+15, y), (px2-15, y), (0,180,150), 1)
            cv2.putText(frame, "'r'=again  'm'=menu  'q'=quit", (w//2-120, h-25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (100,100,100), 1)
            cv2.imshow("Hand Rehab", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"): break
            if key == ord("r"): state = "HAND_SELECT"
            if key == ord("m"): state = "MODE_SELECT"
            continue

        # === TRAINING: พักเซต ===
        if state == "RESTING":
            send_pump("DEFLATE," + str(IDLE_DEFLATE))
            elapsed = time.time() - step_start_time
            remaining = REST_BETWEEN_SETS - elapsed
            if remaining <= 0:
                current_set = current_set + 1
                current_rep = 0
                current_phase = "OPEN"
                state = "WAITING"
                step_start_time = None
            else:
                darken(frame, 0.5)
                txt(frame, "REST", h//2-100, 1.5, (100,220,255), 3)
                txt(frame, "Set "+str(current_set)+" done!", h//2-60, 0.7, (180,180,180), 2)
                arc(frame, w//2, h//2+10, 60, elapsed/REST_BETWEEN_SETS, (100,220,255))
                txt(frame, str(int(remaining)+1), h//2+25, 1.8, (255,255,255), 4)
                txt(frame, "Next: Set "+str(current_set+1), h//2+100, 0.7, (140,140,140), 2)
                footer(frame, "Relax your hand...")
            cv2.imshow("Hand Rehab", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"): break
            continue

        # === TRAINING: ออกกำลัง ===

        if current_phase == "OPEN":
            phase_color = (0, 255, 0)
        else:
            phase_color = (0, 165, 255)

        # Header
        ov = frame.copy()
        cv2.rectangle(ov, (0,0), (w,90), (20,20,30), -1)
        cv2.addWeighted(ov, 0.85, frame, 0.15, 0, frame)
        cv2.putText(frame, "Set "+str(current_set)+"/"+str(TOTAL_SETS), (20,30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (100,220,255), 2)
        cv2.putText(frame, "Rep "+str(current_rep)+"/"+str(REPS_PER_SET), (20,60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180,180,180), 2)
        phase_name = "OPEN hand" if current_phase == "OPEN" else "CLOSE fist"
        txt(frame, phase_name, 50, 1.0, phase_color, 3)
        label = "Glove" if use_glove else "Bare Hand"
        cv2.putText(frame, label, (w-130,85), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (140,140,140), 1)

        # Rep arc
        arc(frame, w-50, 45, 30, current_rep/REPS_PER_SET, phase_color)
        cv2.putText(frame, str(current_rep), (w-58,53), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)

        # อ่าน sensor + ตรวจมือ
        hand_detected = False
        hand_is_open = True
        fsr_value = read_fsr() if use_glove else 0

        # ตอน CLOSE + ถุงมือ → ใช้ FSR อย่างเดียว ไม่ต้อง track มือ (ป้องกันมือคนอื่นมาโดน)
        use_camera = not (use_glove and current_phase == "CLOSE")

        if use_camera and results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)
            hand_detected = True
            hand_is_open = check_hand_open(hand)
            # เก็บมุมนิ้ว ROM
            angle = finger_curl_angle(hand)
            if current_phase == "OPEN":
                metrics_rom_open.append(angle)
            else:
                metrics_rom_close.append(angle)
            cx = hand.landmark[9].x
            cy = hand.landmark[9].y
            # Servo 360°: 90=หยุด, ห่างจาก90=หมุนเร็วขึ้น
            dx = cx - 0.5
            dy = cy - 0.5
            SPEED = 25
            DEAD_ZONE = 0.15
            pan_angle = 90 if abs(dx) < DEAD_ZONE else max(0, min(180, 90 + int(dx * 2 * SPEED)))
            tilt_angle = 90 if abs(dy) < DEAD_ZONE else max(0, min(180, 90 - int(dy * 2 * SPEED)))
            send_servo("PAN," + str(pan_angle))
            send_servo("TILT," + str(tilt_angle))
            cv2.circle(frame, (int(cx*w), int(cy*h)), 12, (0,255,255), -1)
        elif not use_camera:
            # หยุดเซอร์โวตอน CLOSE + ถุงมือ
            send_servo("PAN,90")
            send_servo("TILT,90")

        # คำนวณแรงกดสูงสุด (เฉพาะตอนกำมือ + ถุงมือ)
        fsr_force = 0
        if current_phase == "CLOSE" and use_glove:
            for i in range(5):
                diff = abs(fsr_all[i] - fsr_baselines[i])
                if diff > fsr_force:
                    fsr_force = diff
        if fsr_force > metrics_current_max_force:
            metrics_current_max_force = fsr_force
        # เก็บแรงกดแต่ละนิ้ว
        if current_phase == "CLOSE" and use_glove:
            for i in range(5):
                metrics_finger_forces[i].append(abs(fsr_all[i] - fsr_baselines[i]))

        # ตรวจท่า
        if current_phase == "OPEN":
            correct = hand_detected and hand_is_open
        else:
            if use_glove:
                correct = fsr_force > FIST_THRESHOLD
            else:
                correct = hand_detected and not hand_is_open

        # Grace Period
        if correct:
            last_correct_time = time.time()
        if not correct and state == "HOLDING" and current_phase == "CLOSE":
            if time.time() - last_correct_time < 1.0:
                correct = True

        # State Machine
        if state == "WAITING":
            if correct:
                state = "HOLDING"
                step_start_time = time.time()
                metrics_rep_start_time = time.time()
                metrics_current_max_force = 0
                if current_phase == "OPEN":
                    send_pump("INFLATE,200")
                else:
                    # กำถึงแล้ว → ปล่อยลมเบาๆ ประคอง
                    send_pump("DEFLATE,80")
            else:
                if current_phase == "OPEN" and use_glove:
                    speed = min(255, IDLE_INFLATE + abs(fsr_value - fsr_baseline))
                    send_pump("INFLATE," + str(speed))
                elif current_phase == "CLOSE" and use_glove:
                    # ยังกำไม่ถึง → ปล่อยลมช่วยเยอะ (ยิ่งห่างยิ่งแรง)
                    ratio = max(0, 1.0 - fsr_force / max(1, FIST_THRESHOLD))
                    speed = int(100 + ratio * 155)  # 100-255
                    send_pump("DEFLATE," + str(speed))
                else:
                    send_pump("DEFLATE," + str(IDLE_DEFLATE))

        if state == "HOLDING":
            elapsed = time.time() - step_start_time
            if not correct:
                state = "WAITING"
                step_start_time = None
                if current_phase == "OPEN":
                    send_pump("INFLATE," + str(IDLE_INFLATE))
                else:
                    send_pump("DEFLATE," + str(IDLE_DEFLATE))
            if correct and elapsed >= HOLD_TIME:
                if current_phase == "OPEN":
                    current_phase = "CLOSE"
                    metrics_phase_times.append(round(time.time() - metrics_phase_start, 2))
                    metrics_phase_start = time.time()
                    if use_glove:
                        state = "RELEASING"
                        step_start_time = time.time()
                        send_pump("DEFLATE,255")
                    else:
                        state = "WAITING"
                        step_start_time = None
                else:
                    current_rep = current_rep + 1
                    total_reps_done = total_reps_done + 1
                    metrics_reaction_times.append(round(step_start_time - metrics_rep_start_time, 2) if metrics_rep_start_time else 0)
                    metrics_max_forces.append(metrics_current_max_force)
                    metrics_hold_durations.append(round(time.time() - step_start_time, 1))
                    print("Rep "+str(current_rep)+"/"+str(REPS_PER_SET)+" Set "+str(current_set))
                    if current_rep >= REPS_PER_SET:
                        if current_set >= TOTAL_SETS:
                            state = "COMPLETE"
                        else:
                            state = "RESTING"
                            step_start_time = time.time()
                    else:
                        current_phase = "OPEN"
                        metrics_phase_times.append(round(time.time() - metrics_phase_start, 2))
                        metrics_phase_start = time.time()
                        state = "WAITING"
                        step_start_time = None
                        send_pump("INFLATE," + str(IDLE_INFLATE))

        if state == "RELEASING":
            elapsed = time.time() - step_start_time
            if elapsed < 2.0:
                speed = min(255, 80 + abs(fsr_value - fsr_baseline) * 2)
                send_pump("DEFLATE," + str(speed))
            else:
                send_pump("DEFLATE," + str(IDLE_DEFLATE))
                all_samples = [[], [], [], [], []]
                for i in range(10):
                    time.sleep(0.05)
                    read_fsr()
                    for j in range(5):
                        all_samples[j].append(fsr_all[j])
                for j in range(5):
                    total = 0
                    for val in all_samples[j]:
                        total = total + val
                    fsr_baselines[j] = total // len(all_samples[j])
                fsr_baseline = fsr_baselines[4]
                print("Recalibrated baseline=" + str(fsr_baseline))
                state = "WAITING"
                step_start_time = None

        # Training UI
        if state == "WAITING":
            if correct:
                txt(frame, "Good! Hold it...", h//2, 0.9, (0,255,0), 2)
            else:
                msg = "Please OPEN your hand" if current_phase == "OPEN" else "Please CLOSE your fist"
                txt(frame, msg, h//2, 0.9, (0,0,255), 2)

        if state == "HOLDING":
            elapsed = time.time() - step_start_time
            remaining = max(0, HOLD_TIME - elapsed)
            txt(frame, str(int(remaining)+1), h//2-10, 3.0, phase_color, 5)
            txt(frame, "Hold steady!", h//2+50, 0.8, (200,200,200), 2)
            bar(frame, elapsed/HOLD_TIME, h//2+70, phase_color)

        if state == "RELEASING":
            elapsed = time.time() - step_start_time
            remaining = max(0, 2.0 - elapsed)
            txt(frame, "Releasing air...", h//2-10, 1.2, (0,200,255), 3)
            txt(frame, str(round(remaining,1))+"s", h//2+50, 1.0, (200,200,200), 2)
            bar(frame, elapsed/2.0, h//2+70, (0,200,255))

        if use_glove:
            forces = [abs(fsr_all[i] - fsr_baselines[i]) for i in range(5)]
            fsr_txt = " ".join([str(v) for v in fsr_all])
            footer(frame, "FSR:["+fsr_txt+"] Force:"+str(fsr_force)+" Th:"+str(FIST_THRESHOLD))
        else:
            grip = "FIST" if (hand_detected and not hand_is_open) else "OPEN"
            footer(frame, "Hand: "+grip+" | Bare Hand")

        cv2.imshow("Hand Rehab", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"): break

# --- ปิด ---
send_pump("STOP,0")
send_servo("PAN,90")
send_servo("TILT,90")
if ser: ser.close()
cap.release()
cv2.destroyAllWindows()
print("Done")
