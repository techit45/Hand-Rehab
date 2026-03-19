// รับค่า 1 หรือ 0 จาก Python แล้วเปิด/ปิด LED

int ledPin = 13;

void setup() {
  Serial.begin(9600);
  pinMode(ledPin, OUTPUT);
}

void loop() {
  if (Serial.available() > 0) {
    int value = Serial.parseInt();

    digitalWrite(ledPin, value);

    Serial.print("OK: ");
    Serial.println(value);
  }
}
