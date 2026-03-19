# ============================================================
# Dashboard Server สำหรับ Hand Rehabilitation
# เปิดดูใน Browser: http://localhost:5000
# ============================================================
# วิธีใช้:
#   Terminal 1: python air_pump_nolog.py    (โปรแกรมฝึกมือ)
#   Terminal 2: python dashboard.py        (Dashboard)
#   เปิด Browser → http://localhost:5000
# ============================================================

from flask import Flask, jsonify, render_template, Response
import json, os, time

# สร้าง Flask app
app = Flask(__name__)

# ไฟล์ JSON ที่ air_pump_nolog.py เขียนข้อมูลลง
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Hand/
DASHBOARD_FILE = os.path.join(PROJECT_ROOT, "dashboard_data.json")
FRAME_FILE = os.path.join(PROJECT_ROOT, "dashboard_frame.jpg")

# เก็บประวัติ FSR (100 จุดล่าสุด) สำหรับกราฟเส้น
fsr_history = []
MAX_HISTORY = 100

# ============================================================
# หน้าแรก — แสดง Dashboard
# ============================================================
@app.route("/")
def index():
    return render_template("dashboard.html")

# ============================================================
# Video Feed — ส่งภาพกล้องแบบ MJPEG
# ============================================================
def gen_frames():
    last_frame = None                            # เก็บ frame ล่าสุดที่ใช้ได้
    while True:
        try:
            with open(FRAME_FILE, "rb") as f:    # อ่านไฟล์ JPEG
                frame_data = f.read()
            if len(frame_data) > 100 and frame_data[:2] == b'\xff\xd8':  # ตรวจว่าเป็น JPEG จริง
                last_frame = frame_data          # เก็บ frame ล่าสุด
        except:
            pass
        if last_frame:                           # ส่ง frame ล่าสุดที่ใช้ได้
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + last_frame + b'\r\n')
        time.sleep(0.05)                         # อัปเดท ~20 fps

@app.route("/video_feed")
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# ============================================================
# API: ส่งข้อมูลปัจจุบัน (Dashboard เรียกทุก 200ms)
# ============================================================
@app.route("/api/data")
def api_data():
    global fsr_history

    # อ่าน JSON จากไฟล์
    try:
        with open(DASHBOARD_FILE, "r") as f:
            data = json.load(f)

        # ตรวจว่าข้อมูลเก่าไหม (> 5 วินาที = offline)
        age = time.time() - data.get("timestamp", 0)
        data["online"] = age < 5

        # เก็บประวัติ FSR
        fsr_history.append({
            "time": round(time.time(), 1),
            "fsr": data.get("fsr_all", [0,0,0,0,0])
        })
        if len(fsr_history) > MAX_HISTORY:
            fsr_history = fsr_history[-MAX_HISTORY:]

        data["fsr_history"] = fsr_history

        return jsonify(data)

    except (FileNotFoundError, json.JSONDecodeError):
        # ถ้ายังไม่มีไฟล์ → ส่ง demo data
        return jsonify({
            "online": False,
            "state": "MODE_SELECT",
            "game_mode": "",
            "use_glove": True,
            "fsr_all": [0, 0, 0, 0, 0],
            "fsr_baselines": [0, 0, 0, 0, 0],
            "fsr_pinky": 0,
            "fsr_threshold": 120,
            "current_set": 1,
            "total_sets": 3,
            "current_rep": 0,
            "reps_per_set": 10,
            "current_phase": "OPEN",
            "total_reps_done": 0,
            "game_score": 0,
            "game_combo": 0,
            "game_max_combo": 0,
            "total_catches": 0,
            "hold_time": 5,
            "pump_assist": True,
            "fsr_history": [],
        })

# ============================================================
# รัน Server
# ============================================================
if __name__ == "__main__":
    print("=" * 50)
    print("  Hand Rehab Dashboard")
    print("  เปิด Browser → http://localhost:5555")
    print("=" * 50)
    app.run(host="0.0.0.0", port=5555, debug=True)
