import cv2
import mediapipe as mp

# ========== 1. ตั้งค่า MediaPipe ==========

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# ========== 2. เปิดกล้อง + วนลูป ==========

cap = cv2.VideoCapture(0)

with mp_hands.Hands(max_num_hands=2, min_detection_confidence=0.5) as hands:
    while cap.isOpened():
        ok, frame = cap.read()
        if not ok:
            continue

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # ========== 3. ตรวจจับมือ ==========

        results = hands.process(rgb)

        # ========== 4. วาดผลลัพธ์ ==========

        if results.multi_hand_landmarks:
            for i, hand in enumerate(results.multi_hand_landmarks):
                # วาดจุดและเส้น
                mp_draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

                # แสดงมือซ้าย/ขวา
                label = results.multi_handedness[i].classification[0].label
                score = results.multi_handedness[i].classification[0].score
                h, w, _ = frame.shape
                cx = int(hand.landmark[0].x * w)
                cy = int(hand.landmark[0].y * h)
                cv2.putText(frame, f"{label} {score:.0%}",
                            (cx - 30, cy + 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

        n = len(results.multi_hand_landmarks) if results.multi_hand_landmarks else 0
        cv2.putText(frame, f"Hands: {n}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

        cv2.imshow("Hand Detection", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
print("Done")
