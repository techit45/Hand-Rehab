import cv2
import mediapipe as mp
import serial
import time

# Servo 360° ควบคุมด้วยความเร็ว ไม่ใช่ตำแหน่ง
# 90 = หยุด, <90 = หมุนทวนเข็ม, >90 = หมุนตามเข็ม
# ยิ่งห่างจาก 90 ยิ่งหมุนเร็ว

# ========== 1. ตั้งค่า Serial ==========

SERIAL_PORT = "/dev/cu.usbmodem14101"  # แก้ให้ตรง
BAUD_RATE = 9600

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"Serial OK: {SERIAL_PORT}")
except:
    ser = None
    print("Serial ไม่ได้เชื่อมต่อ")

# ========== 2. ตั้งค่า MediaPipe ==========

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# ========== 3. เปิดกล้อง + วนลูป ==========

cap = cv2.VideoCapture(0)

with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.5) as hands:
    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            continue

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        # ========== 4. ส่งตำแหน่งมือไป Arduino ==========

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

            # จุดกลางมือ (landmark 9)
            cx = hand.landmark[9].x  # 0.0 - 1.0
            cy = hand.landmark[9].y  # 0.0 - 1.0

            # แปลงเป็นค่าความเร็ว servo 360°
            SPEED = 40       # ความเร็วสูงสุด (ปรับได้ 1-90)
            DEAD_ZONE = 0.15 # โซนหยุด (ขยายให้ใหญ่ขึ้น)

            # คำนวณระยะห่างจากจุดกลาง
            dx = cx - 0.5
            dy = cy - 0.5

            # ถ้าอยู่ใน dead zone = หยุด
            if abs(dx) < DEAD_ZONE:
                pan = 90
            else:
                pan = 90 + int(dx * 2 * SPEED)

            if abs(dy) < DEAD_ZONE:
                tilt = 90
            else:
                tilt = 90 + int(dy * 2 * SPEED)

            # จำกัดค่า
            pan = max(0, min(180, pan))
            tilt = max(0, min(180, tilt))

            # ส่งไป Arduino
            if ser:
                ser.write(f"{pan},{tilt}\n".encode())

            # วาดจุดกลางมือ
            px, py = int(cx * w), int(cy * h)
            cv2.circle(frame, (px, py), 15, (0, 0, 255), -1)

            cv2.putText(frame, f"Pan: {pan}  Tilt: {tilt}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        else:
            # ไม่เจอมือ → ส่งค่าหยุด
            if ser:
                ser.write(b"90,90\n")
            cv2.putText(frame, "No hand (STOP)", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)

        serial_status = "Connected" if ser else "Not connected"
        cv2.putText(frame, f"Serial: {serial_status}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

        cv2.imshow("Pan-Tilt Tracker", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
if ser:
    ser.close()
print("Done")
