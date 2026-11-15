#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <Servo.h>

// Fiziksel devre ve Proteus PCF8574 (A0, A1, A2 = +5V) icin 0x27 adresi
LiquidCrystal_I2C lcd(0x27, 16, 2);
Servo panelServo;

const int LDR_SOL_PIN = A0;
const int LDR_SAG_PIN = A1;
const int SERVO_PIN = 9;

int mevcutAci = 90;
const int TOLERANS = 35;       // Titresimi onleyen isik farki esigi
const int FIRTINA_ESIGI = 350; // Iki sensor de bu degerin altina inerse firtina modu

void setup() {
  Serial.begin(9600);
  panelServo.attach(SERVO_PIN);
  panelServo.write(mevcutAci);

  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("NASA SPACE APPS");
  lcd.setCursor(0, 1);
  lcd.print("MARS SOLAR TRACK");
  delay(2000);
  lcd.clear();
}

void loop() {
  int solDeger = analogRead(LDR_SOL_PIN);
  int sagDeger = analogRead(LDR_SAG_PIN);
  int fark = solDeger - sagDeger;

  // 1. Mars Toz Firtinasi Guvenlik Modu (Iki sensor de karanlikta kalirsa)
  if (solDeger < FIRTINA_ESIGI && sagDeger < FIRTINA_ESIGI) {
    if (mevcutAci > 0) {
      mevcutAci -= 3;
      if (mevcutAci < 0) mevcutAci = 0;
      panelServo.write(mevcutAci);
    }
    lcd.setCursor(0, 0);
    lcd.print("MARS DUST STORM!");
    lcd.setCursor(0, 1);
    lcd.print("STOW MODE: 0 DEG");
  } 
  // 2. Normal Gunes Takip Modu
  else {
    if (abs(fark) > TOLERANS) {
      if (fark > 0 && mevcutAci < 180) {
        mevcutAci += 2;
      } else if (fark < 0 && mevcutAci > 0) {
        mevcutAci -= 2;
      }
      panelServo.write(mevcutAci);
    }

    int verimYuzde = map(constrain(max(solDeger, sagDeger), 120, 950), 120, 950, 20, 100);

    lcd.setCursor(0, 0);
    lcd.print("ACI:");
    lcd.print(mevcutAci);
    lcd.print((char)223);
    lcd.print(" VER:%");
    lcd.print(verimYuzde);
    lcd.print("   ");

    lcd.setCursor(0, 1);
    lcd.print("L:");
    lcd.print(solDeger);
    lcd.print(" R:");
    lcd.print(sagDeger);
    lcd.print("     ");
  }

  // Python 3B Mars Haritasi icin Seri Port Telemetri Ciktisi
  Serial.print("LDR_Sol:");
  Serial.print(solDeger);
  Serial.print(",LDR_Sag:");
  Serial.print(sagDeger);
  Serial.print(",Servo_Aci:");
  Serial.println(mevcutAci);

  delay(60);
}
