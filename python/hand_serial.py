import serial
import time

# ========== ตั้งค่า ==========

# แก้ port ให้ตรงกับ Arduino ของคุณ
SERIAL_PORT = "/dev/cu.usbmodem14101"
BAUD_RATE = 9600

ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
time.sleep(2)  # รอ Arduino รีเซ็ต
print(f"เชื่อมต่อแล้ว: {SERIAL_PORT}")

# ========== ส่ง 1, 0 สลับไปเรื่อยๆ ==========

value = 0

while True:
    # สลับค่า 0 -> 1 -> 0 -> 1 ...
    value = 1 - value

    # ส่งไป Arduino
    ser.write(f"{value}\n".encode())
    print(f"ส่ง: {value}")

    # อ่านคำตอบจาก Arduino
    response = ser.readline().decode().strip()
    if response:
        print(f"รับ: {response}")

    time.sleep(1)  # รอ 1 วินาที
