#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <Servo.h>

// I2C LCD ekran adresi (Çalışmazsa 0x3F yapın)
LiquidCrystal_I2C lcd(0x27, 16, 2);
Servo solarServo;

// Pin Tanımlamaları
const int ldrLeftPin = A0;      // Sol LDR
const int ldrRightPin = A1;     // Sağ LDR
const int servoPin = 9;         // SG90 Servo Motor
const int buzzerPin = 8;        // Buzzer
const int buttonPin = 7;        // Acil Durum / Fırtına Butonu

// Değişkenler
int currentAngle = 90;          // Başlangıç açısı
const int tolerance = 25;       // Işık farkı hassasiyeti
const int stormThreshold = 250; // Toz fırtınası ışık eşiği
int efficiency = 0;             // Güneş takip verimliliği (%)

void setup() {
  Serial.begin(9600);
  
  solarServo.attach(servoPin);
  solarServo.write(currentAngle);
  
  pinMode(buzzerPin, OUTPUT);
  pinMode(buttonPin, INPUT_PULLUP);
  
  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("TEAM KHEPRI");
  lcd.setCursor(0, 1);
  lcd.print("MARS SOLAR SYS");
  delay(2000);
  lcd.clear();
}

void loop() {
  int leftVal = analogRead(ldrLeftPin);
  int rightVal = analogRead(ldrRightPin);
  int avgLight = (leftVal + rightVal) / 2;
  int diff = leftVal - rightVal;
  bool buttonPressed = (digitalRead(buttonPin) == LOW);

  // Toz Fırtınası Kontrolü
  bool isDustStorm = (avgLight < stormThreshold) || buttonPressed;

  if (isDustStorm) {
    // ACİL DURUM: Paneli 0 dereceye (yatay/güvenli konum) çek
    currentAngle = 0;
    efficiency = 0;
    solarServo.write(currentAngle);
    tone(buzzerPin, 1000);

    // LCD Ekran (Fırtına Modu)
    lcd.setCursor(0, 0);
    lcd.print("! DUST STORM !  ");
    lcd.setCursor(0, 1);
    lcd.print("EFF:0% STOWED:0d");
    
  } else {
    // NORMAL DURUM: Güneş Takibi
    noTone(buzzerPin);

    if (abs(diff) > tolerance) {
      if (diff > 0 && currentAngle < 180) {
        currentAngle += 2;
      } else if (diff < 0 && currentAngle > 0) {
        currentAngle -= 2;
      }
      solarServo.write(currentAngle);
    }

    // Verimlilik Hesaplama (%): Işık şiddeti ve iki sensörün dengesine göre
    int lightScore = map(constrain(avgLight, stormThreshold, 1023), stormThreshold, 1023, 50, 100);
    int balancePenalty = constrain(abs(diff) / 10, 0, 40);
    efficiency = constrain(lightScore - balancePenalty, 0, 100);

    // LCD Ekran (Normal Mod - Açı ve Verimlilik)
    lcd.setCursor(0, 0);
    lcd.print("L:");
    lcd.print(leftVal);
    lcd.print(" R:");
    lcd.print(rightVal);
    lcd.print("     ");

    lcd.setCursor(0, 1);
    lcd.print("ANG:");
    lcd.print(currentAngle);
    lcd.print((char)223);
    lcd.print(" EFF:%");
    lcd.print(efficiency);
    lcd.print("   ");
  }

  // Python Mission Control Arayüzüne Veri Gönderimi
  Serial.print("L:");
  Serial.print(leftVal);
  Serial.print(",R:");
  Serial.print(rightVal);
  Serial.print(",ANG:");
  Serial.print(currentAngle);
  Serial.print(",EFF:");
  Serial.print(efficiency);
  Serial.print(",STATUS:");
  Serial.println(isDustStorm ? "STORM" : "NOMINAL");

  delay(150);
}
