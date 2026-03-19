// อ่านค่า FSR 5 ตัว (แรงกด 5 นิ้ว) แล้วส่งผ่าน Serial
// รูปแบบ: "โป้ง,ชี้,กลาง,นาง,ก้อย\n"

// ขาที่ต่อ FSR (Analog)
const int fsrPins[5] = {A0, A1, A2, A3, A4};

// ชื่อนิ้ว (สำหรับ debug)
const char* names[5] = {"Thumb", "Index", "Middle", "Ring", "Pinky"};

void setup() {
  Serial.begin(9600);
}

void loop() {
  // อ่านค่าจาก FSR ทั้ง 5 ตัว
  int values[5];
  for (int i = 0; i < 5; i++) {
    values[i] = analogRead(fsrPins[i]);  // 0 - 1023
  }

  // ส่งค่าผ่าน Serial เป็น "v0,v1,v2,v3,v4"
  for (int i = 0; i < 5; i++) {
    Serial.print(values[i]);
    if (i < 4) Serial.print(",");
  }
  Serial.println();

  delay(50);  // ส่งทุก 50ms (~20 ครั้ง/วินาที)
}
