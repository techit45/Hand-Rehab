# ============================================================
# Blynk Sender สำหรับ Hand Rehabilitation
# อ่านข้อมูลจาก dashboard_data.json แล้วส่งไป Blynk Cloud
# ============================================================
# วิธีใช้:
#   1. สมัคร Blynk ที่ https://blynk.cloud (ฟรี)
#   2. สร้าง Template + Device → ได้ BLYNK_AUTH_TOKEN
#   3. ใส่ Token ในบรรทัดที่ 16
#   4. รัน:
#      Terminal 1: python air_pump_nolog.py
#      Terminal 2: python blynk_sender.py
#   5. เปิดแอป Blynk IoT บนมือถือ → เห็นข้อมูล real-time!
# ============================================================

# ★★★ ใส่ Token ของคุณตรงนี้ ★★★
BLYNK_AUTH_TOKEN = "YOUR_BLYNK_TOKEN_HERE"

# ============================================================
# ตั้งค่า Datastream (ต้องสร้างใน Blynk ให้ตรงกัน)
# ============================================================
# Virtual Pin | ชื่อ           | ประเภท  | ค่าต่ำสุด | ค่าสูงสุด
# -----------------------------------------------------------
# V0         | FSR Thumb       | Integer | 0         | 1023
# V1         | FSR Index       | Integer | 0         | 1023
# V2         | FSR Middle      | Integer | 0         | 1023
# V3         | FSR Ring        | Integer | 0         | 1023
# V4         | FSR Pinky       | Integer | 0         | 1023
# V5         | State           | String  | -         | -
# V6         | Current Set     | Integer | 0         | 10
# V7         | Current Rep     | Integer | 0         | 20
# V8         | Game Score      | Integer | 0         | 9999
# V9         | Game Combo      | Integer | 0         | 99
# ============================================================

import json
import os
import time
import urllib.request
import urllib.error

# ที่อยู่ไฟล์ JSON (อ่านจากโปรแกรมฝึกมือ)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Hand/
DASHBOARD_FILE = os.path.join(PROJECT_ROOT, "dashboard_data.json")

# Blynk Cloud API URL
BLYNK_URL = "https://blynk.cloud/external/api"

# =============================================
# ฟังก์ชันส่งข้อมูลไป Blynk
# =============================================
def send_to_blynk(pin, value):
    """ส่งค่า 1 ค่าไป Blynk (Virtual Pin)"""
    try:
        url = f"{BLYNK_URL}/update?token={BLYNK_AUTH_TOKEN}&{pin}={value}"
        req = urllib.request.Request(url)
        urllib.request.urlopen(req, timeout=3)
    except urllib.error.URLError:
        pass  # ส่งไม่ได้ (ไม่มีเน็ต) → ข้ามไป
    except Exception:
        pass

def send_batch_to_blynk(data):
    """ส่งข้อมูลทั้งชุดไป Blynk"""
    fsr = data.get("fsr_all", [0, 0, 0, 0, 0])

    # FSR 5 นิ้ว → V0-V4
    for i in range(5):
        send_to_blynk(f"V{i}", fsr[i] if i < len(fsr) else 0)

    # สถานะ → V5
    send_to_blynk("V5", data.get("state", "UNKNOWN"))

    # Training → V6, V7
    send_to_blynk("V6", data.get("current_set", 0))
    send_to_blynk("V7", data.get("current_rep", 0))

    # Game → V8, V9
    send_to_blynk("V8", data.get("game_score", 0))
    send_to_blynk("V9", data.get("game_combo", 0))

# =============================================
# Main Loop — อ่าน JSON แล้วส่ง Blynk ทุก 1 วินาที
# =============================================
def main():
    print("=" * 50)
    print("  Blynk Sender for Hand Rehab")
    print("=" * 50)

    # ตรวจ Token
    if BLYNK_AUTH_TOKEN == "YOUR_BLYNK_TOKEN_HERE":
        print()
        print("  [!] ยังไม่ได้ใส่ Token!")
        print("  [!] เปิดไฟล์ blynk_sender.py")
        print("  [!] แก้ BLYNK_AUTH_TOKEN = 'YOUR_BLYNK_TOKEN_HERE'")
        print("  [!] เป็น Token ที่ได้จาก Blynk Cloud")
        print()
        print("  วิธีได้ Token:")
        print("  1. เข้า https://blynk.cloud")
        print("  2. สร้าง Template → ตั้ง Datastreams V0-V9")
        print("  3. สร้าง Device → Copy Token")
        print()
        return

    print(f"  Token: {BLYNK_AUTH_TOKEN[:8]}...")
    print(f"  อ่านจาก: {DASHBOARD_FILE}")
    print(f"  ส่งทุก: 1 วินาที")
    print("=" * 50)
    print()

    last_timestamp = 0

    while True:
        try:
            # อ่าน JSON
            with open(DASHBOARD_FILE, "r") as f:
                data = json.load(f)

            timestamp = data.get("timestamp", 0)

            # ส่งเฉพาะเมื่อข้อมูลใหม่ (timestamp เปลี่ยน)
            if timestamp != last_timestamp:
                send_batch_to_blynk(data)
                last_timestamp = timestamp

                # แสดงสถานะ
                state = data.get("state", "?")
                fsr = data.get("fsr_all", [0]*5)
                score = data.get("game_score", 0)
                print(f"  [OK] Sent → State:{state}  FSR:{fsr}  Score:{score}")
            else:
                print(f"  [--] Waiting... (no new data)")

        except FileNotFoundError:
            print(f"  [!!] ไม่พบไฟล์ {os.path.basename(DASHBOARD_FILE)}")
            print(f"       → ต้องรัน air_pump_nolog.py ก่อน!")

        except json.JSONDecodeError:
            print(f"  [!!] อ่าน JSON ไม่ได้ (ไฟล์กำลังเขียน)")

        except KeyboardInterrupt:
            print("\n  Stopped.")
            break

        except Exception as e:
            print(f"  [!!] Error: {e}")

        time.sleep(1)  # ส่งทุก 1 วินาที (ไม่ให้ถี่เกินไป)

if __name__ == "__main__":
    main()
