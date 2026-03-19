import cv2
import numpy as np
import math
from pyorbbecsdk import Pipeline, Config, OBSensorType

def analyze_hand_rom(mask, display_frame):
    contours, _ = cv2.findContours(mask, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
    if len(contours) == 0:
        return display_frame, 0 
        
    max_contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(max_contour) < 5000:
        return display_frame, 0
        
    # วาด Convex Hull
    hull_points = cv2.convexHull(max_contour)
    cv2.drawContours(display_frame, [hull_points], -1, (0, 255, 255), 2)
    
    hull_indices = cv2.convexHull(max_contour, returnPoints=False)
    try:
        defects = cv2.convexityDefects(max_contour, hull_indices)
    except:
        defects = None
        
    fingertips = []
    avg_distance = 0
    
    # หาจุดศูนย์กลาง (Moments)
    M = cv2.moments(max_contour)
    if M["m00"] != 0:
        cX = int(M["m10"] / M["m00"])
        cY = int(M["m01"] / M["m00"])
        
        cv2.circle(display_frame, (cX, cY), 7, (255, 0, 0), -1) # จุดสีน้ำเงิน
        
        if defects is not None:
            for i in range(defects.shape[0]):
                s, e, f, d = defects[i, 0]
                start = tuple(max_contour[s][0]) # จุดปลาย (สีเขียว)
                end = tuple(max_contour[e][0])   # จุดปลายอีกฝั่ง
                far = tuple(max_contour[f][0])   # จุดง่ามนิ้ว (สีแดง)
                
                # 1. หาระยะของสามเหลี่ยม (a, b, c) เพื่อนำไปหามุม
                a = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
                b = math.sqrt((far[0] - start[0])**2 + (far[1] - start[1])**2)
                c = math.sqrt((end[0] - far[0])**2 + (end[1] - far[1])**2)
                
                # กฎของโคไซน์ (Cosine Rule) เพื่อหามุมของง่ามนิ้ว
                if 2 * b * c == 0: continue
                angle = math.acos((b**2 + c**2 - a**2) / (2 * b * c)) * 57.29 # แปลงเรเดียนเป็นองศา
                
                # กรอง 1: ง่ามนิ้วต้องแคบกว่าหรือเท่ากับ 90 องศา และต้องลึกพอ (d > 10000)
                if angle <= 90 and d > 10000:
                    # กรอง 2: ปลายนิ้ว (แกน Y) ต้องอยู่ "สูงกว่า" หรือพอๆ กับจุดกึ่งกลางมือ (cY)
                    # (พิกัด Y บนจอคอม ยิ่งอยู่บนสุด ค่า Y ยิ่งเข้าใกล้ 0)
                    if start[1] < cY + 50: 
                        fingertips.append(start)
                        cv2.circle(display_frame, far, 5, (0, 0, 255), -1) # แดง
                        cv2.circle(display_frame, start, 5, (0, 255, 0), -1) # เขียว
                        cv2.line(display_frame, (cX, cY), start, (255, 255, 255), 1) # ขาว

        # กรอง 3: ลบจุดปลายนิ้วที่ซ้อนทับกัน (Debounce)
        unique_fingertips = []
        for pt in fingertips:
            if not any(math.sqrt((pt[0]-u[0])**2 + (pt[1]-u[1])**2) < 20 for u in unique_fingertips):
                unique_fingertips.append(pt)

        # คำนวณระยะ (ROM) 
        if len(unique_fingertips) > 0:
            total_dist = sum([math.sqrt((pt[0]-cX)**2 + (pt[1]-cY)**2) for pt in unique_fingertips])
            avg_distance = total_dist / len(unique_fingertips)
            
            # โชว์ผลลัพธ์บนจอ
            cv2.putText(display_frame, f"ROM Dist: {int(avg_distance)}", (30, 50), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.putText(display_frame, f"Fingers: {len(unique_fingertips)}", (30, 90), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

    return display_frame, avg_distance
def main():
    # --- ตั้งค่ากล้อง Orbbec ---
    pipeline = Pipeline()
    config = Config()
    
    try:
        profile_list = pipeline.get_stream_profile_list(OBSensorType.DEPTH_SENSOR)
        depth_profile = profile_list.get_default_video_stream_profile()
        config.enable_stream(depth_profile)
        pipeline.start(config)
        print("เริ่มดึงภาพ Depth สำเร็จ! (กด 'q' ที่หน้าต่างเพื่อออก)")
    except Exception as e:
        print("เกิดข้อผิดพลาดในการเปิดกล้อง:", e)
        return

    # ระยะทำการ (มิลลิเมตร) - ปรับได้ตามความเหมาะสมของโต๊ะคุณ
    MAX_DEPTH_MM = 600 
    MIN_DEPTH_MM = 100 

    while True:
        try:
            # ดึงเฟรมภาพ (ตั้งเวลารอ 1000ms หรือ 1 วินาที)
            frames = pipeline.wait_for_frames(1000)
            
            if frames is None:
                print("⏳ รอข้อมูล Frameset จากกล้อง...")
                continue
                
            depth_frame = frames.get_depth_frame()
            if depth_frame is None:
                print("⚠️ ได้รับ Frameset แต่ไม่มีข้อมูล Depth Frame (อาจเป็นที่ Resolution)...")
                continue
            
            # ถ้าหลุดมาถึงตรงนี้ได้ แปลว่าภาพมาแล้วชัวร์ๆ!
            print("✅ ดึงภาพ Depth สำเร็จ! กำลังประมวลผลแสดงหน้าต่าง...")
            
            # --- แปลงข้อมูลดิบเป็น Numpy Array ---
            width = depth_frame.get_width()
            height = depth_frame.get_height()
            depth_data = np.frombuffer(depth_frame.get_data(), dtype=np.uint16)
            depth_data = depth_data.reshape((height, width))
            
            # --- สร้าง Mask ขาวดำ ---
            mask = cv2.inRange(depth_data, MIN_DEPTH_MM, MAX_DEPTH_MM)
            kernel = np.ones((5,5), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            
            # --- สร้างภาพสีเทียม ---
            depth_display = np.clip(depth_data, 0, MAX_DEPTH_MM)
            depth_display = cv2.normalize(depth_display, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
            depth_display = cv2.applyColorMap(depth_display, cv2.COLORMAP_JET)
            
            # --- วิเคราะห์ ROM ---
            result_frame, rom_val = analyze_hand_rom(mask, depth_display)
            
            # --- แสดงหน้าต่าง ---
            cv2.imshow("1. Depth Mask", mask)
            cv2.imshow("2. ROM Analysis", result_frame)
            
            # กด 'q' เพื่อออก (Mac บางเครื่องต้องคลิกที่หน้าต่างก่อนกด q)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
        except Exception as e:
            print(f"เกิดข้อผิดพลาดในลูป: {e}")
            break # ถ้า Error ร้ายแรงให้ออกจากลูปเลยจะได้เห็นข้อความชัดๆ

    pipeline.stop()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()