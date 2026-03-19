# ==============================================
# โปรแกรม Python: ควบคุมการออกกำลังมือ
# ==============================================
# ใช้กล้อง + MediaPipe ตรวจจับท่ามือ (แบ/กำ)
# ใช้ FSR เซ็นเซอร์วัดแรงกด 5 นิ้ว
# ส่งคำสั่งไป ESP32 ควบคุมปั๊มลม + เซอร์โว
# ==============================================

# ===== นำเข้าไลบรารี =====
import cv2                            # ไลบรารีกล้อง + วาดภาพ
import mediapipe as mp                 # ไลบรารีตรวจจับมือ (AI)
import serial                         # ไลบรารีสื่อสาร Serial กับ ESP32
import time                           # ไลบรารีจับเวลา
import csv                            # ไลบรารีเขียนไฟล์ CSV (บันทึกข้อมูล)
from datetime import datetime          # ไลบรารีวันเวลา (ตั้งชื่อไฟล์)

# ===== ตั้งค่าทั่วไป =====
SERIAL_PORT = "/dev/cu.usbserial-0001"  # ชื่อพอร์ต ESP32 (เปลี่ยนตามเครื่อง)
BAUD_RATE = 115200                      # ความเร็ว Serial (ต้องตรงกับ ESP32)
HOLD_TIME = 5                           # เวลาค้างท่า (วินาที)
TOTAL_ROUNDS = 5                        # จำนวนรอบทั้งหมด

# ===== เชื่อมต่อ ESP32 =====
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)  # เปิด Serial
    time.sleep(2)                      # รอ ESP32 พร้อม 2 วินาที
    print("Serial OK: " + SERIAL_PORT) # แสดงว่าเชื่อมต่อสำเร็จ
except:
    ser = None                         # ถ้าเชื่อมต่อไม่ได้
    print("Serial not connected (Demo Mode)")  # ใช้โหมดทดสอบ

# ===== ตั้งค่า MediaPipe =====
mp_hands = mp.solutions.hands          # โมดูลตรวจจับมือ
mp_draw = mp.solutions.drawing_utils   # โมดูลวาดเส้นมือ

# ===== ตัวแปรเก็บค่า FSR =====
fsr_pinky = 0                          # ค่า FSR นิ้วก้อย (ตัวหลักที่ใช้)
fsr_all = [0, 0, 0, 0, 0]             # ค่า FSR ทั้ง 5 นิ้ว
fsr_baseline = 0                       # ค่า FSR ตอนไม่ออกแรง (ฐาน)
fsr_force = 0                          # แรงกด = |ค่าปัจจุบัน - ค่าฐาน|
last_command = ""                      # คำสั่งล่าสุดที่ส่งไป ESP32

# ===== สร้างไฟล์ Log =====
log_name = "fsr_log_" + datetime.now().strftime('%Y%m%d_%H%M%S') + ".csv"
log_file = open(log_name, 'w', newline='')    # เปิดไฟล์เขียน
log_writer = csv.writer(log_file)              # สร้างตัวเขียน CSV
# เขียนหัวตาราง
log_writer.writerow([
    'time',                            # เวลา
    'fsr0', 'fsr1', 'fsr2', 'fsr3', 'fsr4',  # ค่า FSR 5 นิ้ว
    'pinky', 'baseline', 'force',      # ค่านิ้วก้อย, ฐาน, แรง
    'state', 'action',                 # สถานะ, ท่า
    'hand_detected', 'hand_open',      # เห็นมือไหม, มือแบไหม
    'correct', 'command'               # ทำถูกไหม, คำสั่ง
])
print("Logging to: " + log_name)       # แสดงชื่อไฟล์ Log

# ==============================================
# ฟังก์ชัน: อ่านค่า FSR จาก ESP32
# ==============================================
def read_fsr():
    global fsr_pinky, fsr_all          # ใช้ตัวแปรที่ประกาศข้างนอก

    count = 0                          # นับจำนวนครั้งที่อ่าน
    while ser and ser.in_waiting > 0 and count < 10:  # มีข้อมูลรอ + ไม่เกิน 10 ครั้ง
        try:
            line = ser.readline().decode().strip()     # อ่าน 1 บรรทัด
            parts = line.split(",")                    # แยกด้วยเครื่องหมาย ,
            if len(parts) == 5:                        # ถ้าได้ 5 ค่า
                fsr_all = [int(x) for x in parts]      # แปลงเป็นตัวเลข
                fsr_pinky = fsr_all[4]                 # เก็บค่านิ้วก้อย
        except:
            pass                       # ถ้าอ่านผิดพลาด ข้ามไป
        count = count + 1              # นับเพิ่ม

    return fsr_pinky                   # ส่งค่านิ้วก้อยกลับ

# ==============================================
# ฟังก์ชัน: ส่งคำสั่งไป ESP32
# ==============================================
def send_command(cmd):
    global last_command                # ใช้ตัวแปรที่ประกาศข้างนอก
    last_command = cmd                 # เก็บคำสั่งล่าสุด
    if ser:                            # ถ้าเชื่อมต่ออยู่
        ser.write((cmd + "\n").encode())  # ส่งคำสั่ง + ขึ้นบรรทัดใหม่

# ==============================================
# ฟังก์ชัน: ตรวจว่ามือแบหรือกำ
# ==============================================
def check_hand_open(hand):
    fingers_up = 0                     # นับนิ้วที่ชูขึ้น

    # ตรวจนิ้วโป้ง (เปรียบเทียบ x เพราะนิ้วโป้งอยู่ด้านข้าง)
    if hand.landmark[4].x < hand.landmark[3].x:
        fingers_up = fingers_up + 1    # โป้งชูอยู่

    # ตรวจนิ้วชี้ กลาง นาง ก้อย (เปรียบเทียบ y ปลายนิ้ว vs ข้อนิ้ว)
    finger_tips = [8, 12, 16, 20]      # ปลายนิ้ว: ชี้, กลาง, นาง, ก้อย
    finger_pips = [6, 10, 14, 18]      # ข้อนิ้ว: ชี้, กลาง, นาง, ก้อย
    for i in range(4):                 # วนตรวจ 4 นิ้ว
        tip_y = hand.landmark[finger_tips[i]].y   # ตำแหน่ง y ปลายนิ้ว
        pip_y = hand.landmark[finger_pips[i]].y   # ตำแหน่ง y ข้อนิ้ว
        if tip_y < pip_y:              # ถ้าปลายนิ้วอยู่สูงกว่าข้อ = ชูอยู่
            fingers_up = fingers_up + 1

    # ถ้านิ้วชูตั้งแต่ 3 นิ้วขึ้นไป = มือแบ
    if fingers_up >= 3:
        return True                    # มือแบ
    else:
        return False                   # มือกำ

# ==============================================
# ฟังก์ชัน: วาดข้อความตรงกลางจอ
# ==============================================
def draw_text(frame, text, y, size, color, thickness):
    h, w, _ = frame.shape              # ขนาดภาพ
    text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, size, thickness)[0]
    x = (w - text_size[0]) // 2        # คำนวณตำแหน่ง x ให้อยู่กลาง
    cv2.putText(frame, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, thickness)

# ==============================================
# ฟังก์ชัน: วาดแถบความคืบหน้า (Progress Bar)
# ==============================================
def draw_progress_bar(frame, progress, y, color):
    h, w, _ = frame.shape              # ขนาดภาพ
    bar_width = int(w * 0.6)           # ความกว้างแถบ = 60% ของจอ
    bar_x = (w - bar_width) // 2       # ตำแหน่ง x ให้อยู่กลาง
    filled = int(bar_width * progress) # ส่วนที่เติมแล้ว

    # วาดพื้นหลังสีเทาเข้ม
    cv2.rectangle(frame, (bar_x, y), (bar_x + bar_width, y + 30), (60, 60, 60), -1)
    # วาดส่วนที่เติมแล้ว (สีตามที่กำหนด)
    cv2.rectangle(frame, (bar_x, y), (bar_x + filled, y + 30), color, -1)
    # วาดกรอบ
    cv2.rectangle(frame, (bar_x, y), (bar_x + bar_width, y + 30), (150, 150, 150), 2)

# ==============================================
# สร้างลำดับท่าออกกำลัง
# ==============================================
# แต่ละรอบ = แบมือ 5 วิ → กำมือ 5 วิ
exercises = []                         # รายการท่าทั้งหมด
for i in range(TOTAL_ROUNDS):          # วน 5 รอบ
    exercises.append({"action": "OPEN",  "text": "OPEN your hand",  "hold": HOLD_TIME})
    exercises.append({"action": "CLOSE", "text": "CLOSE your fist", "hold": HOLD_TIME})

# ===== ตัวแปรควบคุมสถานะ =====
current_step = 0                       # ท่าปัจจุบัน (0 = ท่าแรก)
step_start_time = None                 # เวลาเริ่มค้างท่า
state = "WAITING"                      # สถานะ: WAITING, HOLDING, RELEASING
last_correct_time = 0                  # เวลาล่าสุดที่ทำถูก (สำหรับ grace period)

# ==============================================
# เปิดกล้อง + เริ่ม Loop หลัก
# ==============================================
cap = cv2.VideoCapture(0)              # เปิดกล้อง (กล้องตัวที่ 0)

with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5) as hands:
    while cap.isOpened():              # วนซ้ำตราบใดที่กล้องเปิดอยู่

        # ----- อ่านภาพจากกล้อง -----
        ok, frame = cap.read()         # อ่านภาพ 1 เฟรม
        if not ok:                     # ถ้าอ่านไม่ได้
            continue                   # ข้ามไปเฟรมถัดไป

        frame = cv2.flip(frame, 1)     # กลับภาพซ้าย-ขวา (เหมือนกระจก)
        h, w, _ = frame.shape          # ขนาดภาพ (สูง, กว้าง)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)  # แปลงสี BGR → RGB

        # ----- ตรวจจับมือ -----
        results = hands.process(rgb)   # ส่งภาพให้ AI ตรวจจับมือ

        # ----- วาดพื้นหลังเข้ม (แถบบน + แถบล่าง) -----
        overlay = frame.copy()         # สำเนาภาพ
        cv2.rectangle(overlay, (0, 0), (w, 120), (0, 0, 0), -1)      # แถบบน
        cv2.rectangle(overlay, (0, h - 80), (w, h), (0, 0, 0), -1)   # แถบล่าง
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)          # ผสมให้โปร่ง

        # ----- ถ้าออกกำลังครบแล้ว -----
        if current_step >= len(exercises):
            draw_text(frame, "EXERCISE COMPLETE!", h // 2 - 20, 1.5, (0, 255, 0), 3)
            draw_text(frame, "Press 'r' to restart or 'q' to quit", h // 2 + 40, 0.7, (200, 200, 200), 2)
            send_command("STOP,0")     # หยุดปั๊ม
            cv2.imshow("Hand Exercise", frame)  # แสดงภาพ
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):        # กด q = ออก
                break
            elif key == ord("r"):      # กด r = เริ่มใหม่
                current_step = 0
                state = "WAITING"
            continue                   # ข้ามไปเฟรมถัดไป

        # ----- ข้อมูลท่าปัจจุบัน -----
        ex = exercises[current_step]   # ท่าปัจจุบัน
        round_num = (current_step // 2) + 1  # รอบที่เท่าไหร่

        # ----- อ่านค่าเซ็นเซอร์ -----
        hand_detected = False          # ยังไม่เห็นมือ
        hand_is_open = False           # ยังไม่รู้ว่าแบหรือกำ
        fsr_value = read_fsr()         # อ่านค่า FSR จาก ESP32

        # ----- ถ้า AI เห็นมือ -----
        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]  # มือที่ตรวจเจอ
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)  # วาดเส้นมือ
            hand_detected = True       # เจอมือแล้ว
            hand_is_open = check_hand_open(hand)  # ตรวจว่าแบหรือกำ

            # ส่งตำแหน่งมือไปควบคุมเซอร์โว
            cx = hand.landmark[9].x    # ตำแหน่ง x ของกลางมือ (0.0 - 1.0)
            cy = hand.landmark[9].y    # ตำแหน่ง y ของกลางมือ (0.0 - 1.0)
            pan = int(cx * 180)        # แปลงเป็นองศา 0-180
            tilt = int(cy * 180)       # แปลงเป็นองศา 0-180
            send_command("PAN," + str(pan))    # ส่งคำสั่งหมุนซ้าย-ขวา
            send_command("TILT," + str(tilt))  # ส่งคำสั่งหมุนขึ้น-ลง

            # วาดจุดกลางมือสีเหลือง
            px = int(cx * w)           # แปลง 0.0-1.0 เป็น pixel
            py = int(cy * h)
            cv2.circle(frame, (px, py), 12, (0, 255, 255), -1)  # วงกลมสีเหลือง

        # ----- คำนวณแรงกด -----
        if ex["action"] == "CLOSE":    # ถ้ากำลังทำท่ากำมือ
            fsr_force = abs(fsr_value - fsr_baseline)  # แรง = |ค่าปัจจุบัน - ค่าฐาน|
        else:                          # ถ้าทำท่าแบมือ
            fsr_force = 0              # ไม่ต้องคำนวณแรง

        # ----- ตรวจว่าทำท่าถูกหรือยัง -----
        if ex["action"] == "OPEN":     # ท่าแบมือ
            correct = hand_detected and hand_is_open  # ต้องเห็นมือ + มือแบ
        else:                          # ท่ากำมือ
            correct = fsr_force > 15   # FSR ต้องเปลี่ยนมากกว่า 15

        # ----- Grace Period: ให้แรงตกชั่วคราวได้ 1 วินาที -----
        if correct:                    # ถ้าทำถูกอยู่
            last_correct_time = time.time()  # บันทึกเวลาล่าสุดที่ถูก
        elif state == "HOLDING" and ex["action"] == "CLOSE":  # ถ้ากำลังค้างท่ากำ
            time_since_correct = time.time() - last_correct_time  # นานแค่ไหนแล้ว
            if time_since_correct < 1.0:  # ถ้ายังไม่ถึง 1 วินาที
                correct = True         # ยังนับว่าถูกอยู่ (ไม่ reset)

        # ----- แสดง Debug + บันทึก Log -----
        print(ex["action"] + " | fsr:" + str(fsr_all)
              + " pinky:" + str(fsr_value)
              + " base:" + str(fsr_baseline)
              + " force:" + str(fsr_force)
              + " correct:" + str(correct)
              + " hand:" + str(hand_detected)
              + " open:" + str(hand_is_open)
              + " state:" + state)

        # เขียนลง CSV
        log_writer.writerow([
            round(time.time(), 3),     # เวลา
            fsr_all[0], fsr_all[1], fsr_all[2], fsr_all[3], fsr_all[4],  # FSR 5 นิ้ว
            fsr_value, fsr_baseline, fsr_force,  # ค่าก้อย, ฐาน, แรง
            state, ex["action"],       # สถานะ, ท่า
            hand_detected, hand_is_open, correct, last_command  # ข้อมูลอื่น
        ])
        log_file.flush()               # บันทึกทันที (ไม่รอ buffer)

        # ==============================================
        # State Machine: ควบคุมลำดับการทำงาน
        # ==============================================
        #
        # สถานะ 3 แบบ:
        #   WAITING   = รอผู้ใช้ทำท่าให้ถูก
        #   HOLDING   = ผู้ใช้ทำถูกแล้ว กำลังนับเวลาค้าง
        #   RELEASING = กำลังปล่อยลมออก (ก่อนท่ากำมือ)
        #
        # Flow: WAITING → HOLDING → (จบท่า) → RELEASING → WAITING → ...
        #

        if state == "WAITING":
            # ----- รอผู้ใช้ทำท่าให้ถูก -----
            if correct:                # ทำท่าถูกแล้ว!
                state = "HOLDING"      # เปลี่ยนเป็นค้างท่า
                step_start_time = time.time()  # เริ่มจับเวลา

                if ex["action"] == "OPEN":     # ถ้าเป็นท่าแบมือ
                    send_command("INFLATE,200") # เปิดปั๊มเติมลม
                else:                          # ถ้าเป็นท่ากำมือ
                    speed = fsr_force * 2       # ยิ่งกำแรง ยิ่งดูดเร็ว
                    if speed < 100:             # ขั้นต่ำ 100
                        speed = 100
                    if speed > 255:             # ขั้นสูง 255
                        speed = 255
                    send_command("DEFLATE," + str(speed))  # เปิดปั๊มดูดลม

        elif state == "HOLDING":
            # ----- กำลังค้างท่า (นับเวลาถอยหลัง) -----
            elapsed = time.time() - step_start_time  # เวลาที่ผ่านไป

            if not correct:            # ทำท่าผิดระหว่างค้าง!
                state = "WAITING"      # กลับไปรอใหม่
                step_start_time = None
                send_command("STOP,0") # หยุดปั๊ม

            elif elapsed >= ex["hold"]:  # ค้างท่าครบเวลาแล้ว!
                current_step = current_step + 1  # ไปท่าถัดไป
                state = "WAITING"      # กลับไปรอ
                step_start_time = None

                # ถ้าท่าถัดไปคือกำมือ → ต้องปล่อยลมก่อน!
                if current_step < len(exercises):
                    next_action = exercises[current_step]["action"]
                    if next_action == "CLOSE":
                        send_command("DEFLATE,255")  # ปล่อยลมเต็มแรง
                        state = "RELEASING"          # เข้าสถานะปล่อยลม
                        step_start_time = time.time()
                    else:
                        send_command("STOP,0")       # หยุดปั๊ม
                else:
                    send_command("STOP,0")           # จบการออกกำลัง

        elif state == "RELEASING":
            # ----- กำลังปล่อยลม (2 วินาที) -----
            elapsed = time.time() - step_start_time  # เวลาที่ผ่านไป

            if elapsed >= 2.0:         # ปล่อยลมครบ 2 วินาทีแล้ว
                send_command("STOP,0") # หยุดปั๊ม

                # Recalibrate: อ่านค่า FSR ตอนนี้เป็นค่าฐานใหม่
                time.sleep(0.1)        # รอ 100ms ให้ Serial อัปเดต
                read_fsr()             # อ่านค่า FSR
                fsr_baseline = fsr_pinky  # ค่าปัจจุบัน = ค่าฐาน
                print(">>> Recalibrated baseline = " + str(fsr_baseline))

                state = "WAITING"      # กลับไปรอทำท่า
                step_start_time = None

        # ==============================================
        # วาด UI บนหน้าจอ
        # ==============================================

        # แสดงรอบปัจจุบัน
        draw_text(frame, "Round " + str(round_num) + " / " + str(TOTAL_ROUNDS),
                  35, 0.8, (200, 200, 200), 2)

        # กำหนดสีตามท่า
        if ex["action"] == "OPEN":
            action_color = (0, 255, 0)    # สีเขียว = แบมือ
            icon = ">>  ( )  <<"
        else:
            action_color = (0, 165, 255)  # สีส้ม = กำมือ
            icon = ">>  (*)  <<"

        # แสดงชื่อท่า
        draw_text(frame, ex["text"], 80, 1.2, action_color, 3)

        # แสดงสถานะตามแต่ละ state
        if state == "WAITING":
            if correct:
                draw_text(frame, "Good! Hold it...", h // 2, 0.9, (0, 255, 0), 2)
            else:
                if ex["action"] == "OPEN":
                    draw_text(frame, "Please OPEN your hand", h // 2, 0.9, (0, 0, 255), 2)
                else:
                    draw_text(frame, "Please CLOSE your fist", h // 2, 0.9, (0, 0, 255), 2)
            draw_text(frame, icon, h // 2 + 50, 1.0, action_color, 2)

        elif state == "HOLDING":
            elapsed = time.time() - step_start_time
            remaining = ex["hold"] - elapsed   # เวลาเหลือ
            if remaining < 0:
                remaining = 0
            progress = elapsed / ex["hold"]    # ความคืบหน้า 0.0-1.0

            # แสดงตัวเลขนับถอยหลัง
            draw_text(frame, str(int(remaining) + 1), h // 2 - 10, 3.0, action_color, 5)
            draw_text(frame, "Hold steady!", h // 2 + 50, 0.8, (200, 200, 200), 2)
            draw_progress_bar(frame, progress, h // 2 + 70, action_color)

        elif state == "RELEASING":
            elapsed = time.time() - step_start_time
            remaining = 2.0 - elapsed          # เวลาเหลือ
            if remaining < 0:
                remaining = 0
            progress = elapsed / 2.0

            draw_text(frame, "Releasing air...", h // 2 - 10, 1.2, (0, 200, 255), 3)
            draw_text(frame, str(round(remaining, 1)) + "s", h // 2 + 50, 1.0, (200, 200, 200), 2)
            draw_progress_bar(frame, progress, h // 2 + 70, (0, 200, 255))

        # แสดงค่า FSR ด้านล่าง
        if ex["action"] == "CLOSE":
            info = "Force: " + str(fsr_force) + " (base:" + str(fsr_baseline) + " raw:" + str(fsr_value) + ")"
        else:
            info = "FSR: " + str(fsr_value)
        draw_text(frame, info, h - 25, 0.5, (150, 150, 150), 1)

        # แสดงคำแนะนำ
        if ex["action"] == "OPEN":
            next_text = "Next: CLOSE fist"
        else:
            next_text = "Next: OPEN hand"
        draw_text(frame, next_text + "  |  'q' = quit", h - 50, 0.5, (120, 120, 120), 1)

        # ----- แสดงผลบนหน้าจอ -----
        cv2.imshow("Hand Exercise", frame)  # แสดงภาพ
        key = cv2.waitKey(1) & 0xFF         # รอกดปุ่ม 1ms
        if key == ord("q"):                 # ถ้ากด q
            break                           # ออกจาก loop

# ==============================================
# ปิดโปรแกรม
# ==============================================
send_command("STOP,0")                 # หยุดปั๊ม
if ser:                                # ถ้าเชื่อมต่ออยู่
    ser.close()                        # ปิด Serial
cap.release()                          # ปิดกล้อง
cv2.destroyAllWindows()                # ปิดหน้าต่างทั้งหมด
log_file.close()                       # ปิดไฟล์ Log
print("Done")                         # แสดงว่าจบแล้ว
