// Servo 360° Pan-Tilt ควบคุมด้วยความเร็ว
// รับค่า pan,tilt จาก Python
// 90 = หยุด, <90 = หมุนทวนเข็ม, >90 = หมุนตามเข็ม

#include <Servo.h>

Servo panServo;
Servo tiltServo;

void setup() {
  Serial.begin(9600);
  panServo.attach(9);
  tiltServo.attach(10);
  panServo.write(90);   // เริ่มที่หยุดนิ่ง
  tiltServo.write(90);
}

void loop() {
  if (Serial.available() > 0) {
    int pan = Serial.parseInt();
    int tilt = Serial.parseInt();

    pan = constrain(pan, 0, 180);
    tilt = constrain(tilt, 0, 180);

    panServo.write(pan);
    tiltServo.write(tilt);
  }
}
