// ==============================================
// โปรแกรม ESP32: ควบคุมปั๊มลม + เซอร์โว + อ่าน FSR
// ==============================================
// รับคำสั่งจาก Python ทาง Serial:
//   "INFLATE,speed"  → เปิดปั๊มเติมลม (speed 0-255)
//   "DEFLATE,speed"  → เปิดปั๊มดูดลม (speed 0-255)
//   "STOP,0"         → หยุดทุกอย่าง
//   "PAN,angle"      → หมุนเซอร์โวซ้าย-ขวา (0-180)
//   "TILT,angle"     → หมุนเซอร์โวขึ้น-ลง (0-180)
//
// ส่งค่า FSR 5 ตัวกลับ Python ทุก 50ms:
//   "ค่า1,ค่า2,ค่า3,ค่า4,ค่า5\n"
// ==============================================

#include <ESP32Servo.h>  // ไลบรารี Servo สำหรับ ESP32

// ---------- กำหนดขา (Pin) ----------

// ปั๊ม 1 (เติมลม) - ต่อผ่าน L298N
int PIN_PUMP1_SPEED = 25;  // ขา ENA = ควบคุมความเร็ว (PWM)
int PIN_PUMP1_DIR1 = 26;   // ขา IN1 = ทิศทางหมุน
int PIN_PUMP1_DIR2 = 27;   // ขา IN2 = ทิศทางหมุน

// ปั๊ม 2 (ดูดลม) - ต่อผ่าน L298N
int PIN_PUMP2_SPEED = 18;  // ขา ENB = ควบคุมความเร็ว (PWM)
int PIN_PUMP2_DIR1 = 19;   // ขา IN3 = ทิศทางหมุน
int PIN_PUMP2_DIR2 = 21;   // ขา IN4 = ทิศทางหมุน

// วาล์ว (Relay) - เปิด/ปิดทางลม
int PIN_VALVE = 22;  // ขา Relay

// เซอร์โว (Pan-Tilt)
int PIN_SERVO_PAN = 16;   // เซอร์โวซ้าย-ขวา
int PIN_SERVO_TILT = 17;  // เซอร์โวขึ้น-ลง

// เซ็นเซอร์แรงกด (FSR) 5 ตัว - ต่อขา ADC1 เท่านั้น (ใช้ได้แม้เปิด WiFi)
int PIN_FSR[5] = { 32, 33, 34, 35, 36 };
// FSR[0] = นิ้วโป้ง (GPIO 32)
// FSR[1] = นิ้วชี้   (GPIO 33)
// FSR[2] = นิ้วกลาง (GPIO 34)
// FSR[3] = นิ้วนาง  (GPIO 35)
// FSR[4] = นิ้วก้อย  (GPIO 36)

// ---------- ตัวแปรเซอร์โว ----------
Servo servoPan;   // เซอร์โวซ้าย-ขวา
Servo servoTilt;  // เซอร์โวขึ้น-ลง

// ==============================================
// SETUP - ทำงานครั้งเดียวตอนเปิดเครื่อง
// ==============================================
void setup() {

  // เปิด Serial สื่อสารกับ Python
  Serial.begin(115200);   // ความเร็ว 115200 baud
  Serial.setTimeout(10);  // timeout 10ms (ป้องกันค้าง)

  // ตั้งขาปั๊ม 1 เป็น OUTPUT
  pinMode(PIN_PUMP1_SPEED, OUTPUT);  // ขาความเร็วปั๊ม 1
  pinMode(PIN_PUMP1_DIR1, OUTPUT);   // ขาทิศทางปั๊ม 1
  pinMode(PIN_PUMP1_DIR2, OUTPUT);   // ขาทิศทางปั๊ม 1

  // ตั้งขาปั๊ม 2 เป็น OUTPUT
  pinMode(PIN_PUMP2_SPEED, OUTPUT);  // ขาความเร็วปั๊ม 2
  pinMode(PIN_PUMP2_DIR1, OUTPUT);   // ขาทิศทางปั๊ม 2
  pinMode(PIN_PUMP2_DIR2, OUTPUT);   // ขาทิศทางปั๊ม 2

  // ตั้งขาวาล์วเป็น OUTPUT
  pinMode(PIN_VALVE, OUTPUT);  // ขา Relay วาล์ว

  // ตั้งขาเซอร์โวเป็น LOW ก่อน (ป้องกันหมุนตอนบูต)
  pinMode(PIN_SERVO_PAN, OUTPUT);
  pinMode(PIN_SERVO_TILT, OUTPUT);
  digitalWrite(PIN_SERVO_PAN, LOW);
  digitalWrite(PIN_SERVO_TILT, LOW);
  delay(200);  // รอให้เซอร์โวนิ่งก่อน

  // ต่อเซอร์โวเข้ากับขาที่กำหนด
  servoPan.attach(PIN_SERVO_PAN);    // ต่อเซอร์โว Pan
  servoTilt.attach(PIN_SERVO_TILT);  // ต่อเซอร์โว Tilt
  servoPan.write(90);                // ตั้งค่าเริ่มต้นกลาง (90 องศา)
  servoTilt.write(90);               // ตั้งค่าเริ่มต้นกลาง (90 องศา)
  delay(100);                        // รอให้เซอร์โวไปถึงตำแหน่ง

  // ตั้ง ADC เป็น 12 บิต (อ่านค่า 0-4095)
  analogReadResolution(12);

  // หยุดมอเตอร์ทั้งหมดตอนเริ่ม
  stopAll();

  // รอ 500ms แล้วส่งข้อความบอก Python ว่าพร้อมแล้ว
  delay(500);
  Serial.println("Ready");
}

// ==============================================
// LOOP - ทำงานวนซ้ำตลอด
// ==============================================
void loop() {

  // ----- ส่วนที่ 1: อ่านค่า FSR แล้วส่งไป Python -----
  for (int i = 0; i < 5; i++) {        // วนอ่าน FSR ทีละตัว (0-4)
    int raw = analogRead(PIN_FSR[i]);  // อ่านค่าดิบ (0-4095)
    int value = raw / 4;               // แปลงเป็น 0-1023 (เหมือน Arduino)
    Serial.print(value);               // ส่งค่าออก Serial
    if (i < 4) {                       // ถ้ายังไม่ใช่ตัวสุดท้าย
      Serial.print(",");               // ใส่เครื่องหมายจุลภาค คั่น
    }
  }
  Serial.println();  // ขึ้นบรรทัดใหม่ (จบข้อมูล 1 ชุด)

  // ----- ส่วนที่ 2: รับคำสั่งจาก Python -----
  while (Serial.available() > 0) {  // ถ้ามีข้อมูลเข้ามา
    // อ่านข้อความจนถึง \n
    String data = Serial.readStringUntil('\n');
    data.trim();                       // ลบช่องว่างหัว-ท้าย
    if (data.length() == 0) continue;  // ถ้าว่างเปล่า ข้ามไป

    // แยกคำสั่งกับค่า เช่น "INFLATE,200" → คำสั่ง="INFLATE", ค่า=200
    int commaPos = data.indexOf(',');                  // หาตำแหน่งเครื่องหมาย ,
    String command = data.substring(0, commaPos);      // ส่วนก่อน ,
    int value = data.substring(commaPos + 1).toInt();  // ส่วนหลัง , แปลงเป็นตัวเลข

    // ทำตามคำสั่ง
    if (command == "INFLATE") {  // คำสั่งเติมลม
      inflate(value);
    } else if (command == "DEFLATE") {  // คำสั่งดูดลม
      deflate(value);
    } else if (command == "STOP") {  // คำสั่งหยุด
      stopAll();
    } else if (command == "PAN") {       // คำสั่งหมุนซ้าย-ขวา
      value = constrain(value, 0, 180);  // จำกัดค่า 0-180
      servoPan.write(value);             // หมุนเซอร์โว
    } else if (command == "TILT") {      // คำสั่งหมุนขึ้น-ลง
      value = constrain(value, 0, 180);  // จำกัดค่า 0-180
      servoTilt.write(value);            // หมุนเซอร์โว
    }
  }

  // รอ 50ms ก่อนวนรอบใหม่
  delay(50);
}

// ==============================================
// ฟังก์ชัน: เติมลม (เปิดปั๊ม 1 + เปิดวาล์ว)
// ==============================================
void inflate(int speed) {


  digitalWrite(PIN_VALVE, LOW);        // เปิดวาล์ว (ให้ลมเข้า)
  digitalWrite(PIN_PUMP1_DIR1, HIGH);  // ตั้งทิศทางปั๊ม 1 = หมุนไปข้างหน้า
  digitalWrite(PIN_PUMP1_DIR2, LOW);
  analogWrite(PIN_PUMP1_SPEED, speed);  // เปิดปั๊ม 1 ด้วยความเร็วที่กำหนด
  analogWrite(PIN_PUMP2_SPEED, 0);      // ปิดปั๊ม 2
}

// ==============================================
// ฟังก์ชัน: ดูดลมออก (เปิดปั๊ม 2 + ปิดวาล์ว)
// ==============================================
void deflate(int speed) {
  digitalWrite(PIN_VALVE, HIGH);      // ปิดวาล์ว (ล็อคลมไม่ให้เข้า)
  digitalWrite(PIN_PUMP2_DIR1, LOW);  // ตั้งทิศทางปั๊ม 2 = ดูดลมออก
  digitalWrite(PIN_PUMP2_DIR2, HIGH);
  analogWrite(PIN_PUMP2_SPEED, speed);  // เปิดปั๊ม 2 ด้วยความเร็วที่กำหนด
  analogWrite(PIN_PUMP1_SPEED, 0);      // ปิดปั๊ม 1
}

// ==============================================
// ฟังก์ชัน: หยุดทุกอย่าง
// ==============================================
void stopAll() {
  digitalWrite(PIN_VALVE, LOW);       // ปิดวาล์ว
  analogWrite(PIN_PUMP1_SPEED, 0);    // ปิดปั๊ม 1
  analogWrite(PIN_PUMP2_SPEED, 0);    // ปิดปั๊ม 2
  digitalWrite(PIN_PUMP1_DIR1, LOW);  // ปิดทิศทางปั๊ม 1
  digitalWrite(PIN_PUMP1_DIR2, LOW);
  digitalWrite(PIN_PUMP2_DIR1, LOW);  // ปิดทิศทางปั๊ม 2
  digitalWrite(PIN_PUMP2_DIR2, LOW);
}
