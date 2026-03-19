import cv2
import mediapipe as mp
import serial
import numpy as np
import time

# ========== 1. ตั้งค่า Serial ==========

SERIAL_PORT = "/dev/cu.usbmodem14101"  # แก้ให้ตรง
BAUD_RATE = 9600

try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)
    print(f"Serial OK: {SERIAL_PORT}")
except:
    ser = None
    print("Serial ไม่ได้เชื่อมต่อ (ใช้ค่าจำลอง)")

# ========== 2. ตั้งค่า MediaPipe ==========

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# ชื่อนิ้ว + จุด Landmark ปลายนิ้ว
FINGERS = [
    {"name": "Thumb",  "tip": 4,  "color": (0, 0, 255)},
    {"name": "Index",  "tip": 8,  "color": (0, 165, 255)},
    {"name": "Middle", "tip": 12, "color": (0, 255, 255)},
    {"name": "Ring",   "tip": 16, "color": (0, 255, 0)},
    {"name": "Pinky",  "tip": 20, "color": (255, 0, 0)},
]

# เก็บค่าแรงกดล่าสุด
pressure = [0, 0, 0, 0, 0]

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

        # ========== 4. อ่านค่าแรงกดจาก Arduino ==========

        if ser and ser.in_waiting > 0:
            try:
                line = ser.readline().decode().strip()
                parts = [int(x) for x in line.split(",")]
                if len(parts) == 5:
                    pressure = parts
            except:
                pass
        elif not ser:
            # ค่าจำลอง
            pressure = [np.random.randint(0, 600) for _ in range(5)]

        # ========== 5. วาด MediaPipe + แรงกด ==========

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

            for i, finger in enumerate(FINGERS):
                # ตำแหน่งปลายนิ้ว
                tip = hand.landmark[finger["tip"]]
                tx, ty = int(tip.x * w), int(tip.y * h)

                # ขนาดวงกลม = แรงกด (ยิ่งกดแรง วงยิ่งใหญ่)
                radius = int(pressure[i] / 1023 * 40) + 5
                alpha = min(pressure[i] / 500, 1.0)  # ความเข้มสี

                # วาดวงกลมแรงกดที่ปลายนิ้ว
                overlay = frame.copy()
                cv2.circle(overlay, (tx, ty), radius, finger["color"], -1)
                cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

                # แสดงค่าแรงกด
                cv2.putText(frame, f"{pressure[i]}", (tx + 15, ty - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, finger["color"], 2)

        # ========== 6. แถบกราฟด้านล่าง ==========

        bar_y = h - 60
        bar_w = w // 7

        for i, finger in enumerate(FINGERS):
            x = 20 + i * (bar_w + 10)
            bar_h = int(pressure[i] / 1023 * 50)

            # แถบแรงกด
            cv2.rectangle(frame, (x, bar_y), (x + bar_w, bar_y + 50), (50, 50, 50), -1)
            cv2.rectangle(frame, (x, bar_y + 50 - bar_h), (x + bar_w, bar_y + 50), finger["color"], -1)

            # ชื่อนิ้ว
            cv2.putText(frame, finger["name"][:2], (x + 5, bar_y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)

        # สถานะ Serial
        status = "Serial: OK" if ser else "Serial: Demo"
        cv2.putText(frame, status, (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

        cv2.imshow("Thai Massage Trainer", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

# ========== 7. ปิดโปรแกรม ==========

cap.release()
cv2.destroyAllWindows()
if ser:
    ser.close()
print("Done")
