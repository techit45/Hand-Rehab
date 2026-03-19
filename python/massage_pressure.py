import serial
import time
import cv2
import numpy as np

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

# ชื่อนิ้ว
FINGERS = ["Thumb", "Index", "Middle", "Ring", "Pinky"]

# สีแต่ละนิ้ว (BGR)
COLORS = [
    (0, 0, 255),    # แดง - โป้ง
    (0, 165, 255),  # ส้ม - ชี้
    (0, 255, 255),  # เหลือง - กลาง
    (0, 255, 0),    # เขียว - นาง
    (255, 0, 0),    # น้ำเงิน - ก้อย
]

# ========== 2. วนลูปอ่านค่า + แสดงกราฟ ==========

while True:
    # อ่านค่าจาก Arduino
    if ser:
        line = ser.readline().decode().strip()
        if not line:
            continue
        try:
            values = [int(x) for x in line.split(",")]
            if len(values) != 5:
                continue
        except:
            continue
    else:
        # ค่าจำลอง (ทดสอบโดยไม่ต้องต่อ Arduino)
        values = [np.random.randint(0, 1023) for _ in range(5)]
        time.sleep(0.05)

    # ========== 3. วาดกราฟแท่ง ==========

    canvas = np.zeros((400, 600, 3), dtype=np.uint8)
    canvas[:] = (30, 30, 30)  # พื้นหลังเทาเข้ม

    bar_width = 80
    gap = 20
    max_height = 300
    start_x = 50

    for i in range(5):
        # คำนวณความสูงแท่ง
        height = int(values[i] / 1023 * max_height)
        x = start_x + i * (bar_width + gap)
        y_top = 350 - height
        y_bottom = 350

        # วาดแท่ง
        cv2.rectangle(canvas, (x, y_top), (x + bar_width, y_bottom), COLORS[i], -1)

        # เส้นขอบ
        cv2.rectangle(canvas, (x, 50), (x + bar_width, 350), (100, 100, 100), 1)

        # ชื่อนิ้ว
        cv2.putText(canvas, FINGERS[i], (x + 5, 380),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

        # ค่าตัวเลข
        cv2.putText(canvas, str(values[i]), (x + 15, y_top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS[i], 2)

    # หัวเรื่อง
    cv2.putText(canvas, "Finger Pressure", (200, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    cv2.imshow("Pressure Graph", canvas)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

if ser:
    ser.close()
cv2.destroyAllWindows()
print("Done")
