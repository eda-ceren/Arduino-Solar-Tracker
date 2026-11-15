# 🚀 Interplanetary Survival Guide: Martian Map (Team Khepri)
**NASA Space Apps Challenge 2026 — Gebze Local Event**

An autonomous solar charging station and 3D Jezero Crater hazard mapping system designed to keep astronauts powered and safe on Mars.

---

### 🌍 The Problem
Astronauts exploring Mars face low solar irradiance, steep terrain hazards, and sudden dust storms. Running out of battery or losing a safe navigation path in rough crater terrain is life-threatening.

### 💡 Our Solution
**Team Khepri** combines a smart, dust-storm-protected solar charging station placed along the astronaut's route with a real-time Python Mission Control dashboard powered by NASA orbital maps.

---

### ⚙️ Key Features
* **Autonomous Solar Tracking:** Uses dual LDR sensors and an SG90 servo motor to track sunlight and achieve up to **94% energy efficiency**.
* **Dust Storm Emergency Protocol:** Automatically folds the solar panel flat (`0° stow mode`) and triggers an audible buzzer alarm when light drops below the storm threshold or when the emergency button is pressed.
* **3D Jezero Crater Navigation & Hazard Map:** Built using real **NASA MRO HiRISE** imagery and **MGS MOLA** elevation data to identify safe walking routes, steep cliff hazards, and emergency escape paths.
* **Live Telemetry & Proteus Simulation:** Verified in Proteus prior to hardware assembly and connected via serial telemetry (`COM3`) to a Python dashboard.

---

### 📂 Repository Contents
* `nasa_ardiuno_last_set-up.ino` — Main Arduino Uno firmware for solar tracking & storm protection
* `mars_proteus.ino` & `mars_solar.pdsprj` — Proteus circuit simulation files
* `mission_control.py` — Python Mission Control dashboard & 3D Jezero Crater mapping script
* `mars_telemetri_log.csv` & `telemetry_log.csv` — Recorded real-time sensor telemetry logs
* `jezero_map.png` & `jezero_mapp.png` — NASA HiRISE & MOLA terrain elevation visualizations
* `Video Project.mp4` — Hardware prototype & system demonstration video

---

### 🛠️ Tech Stack & Data
* **Hardware:** Arduino Uno R3, SG90 Servo Motor, Dual LDR Sensors, I2C 16x2 LCD, Buzzer, Emergency Push Button
* **Software:** Arduino IDE (C++), Python (Matplotlib, PySerial), Proteus 8 Professional
* **NASA Data:** MRO HiRISE & MGS MOLA DEM (Jezero Crater)

### 👥 Team Khepri
* **Eda Ceren Gezgin** & **Yelda Gezgin**
