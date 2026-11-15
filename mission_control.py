import csv
import glob
import os
import re
import time
import matplotlib

matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.widgets import Button, CheckButtons
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import numpy as np
from PIL import Image

try:
  import winsound

  SOUND_AVAILABLE = True
except ImportError:
  SOUND_AVAILABLE = False

try:
  import serial
  import serial.tools.list_ports

  SERIAL_AVAILABLE = True
except ImportError:
  SERIAL_AVAILABLE = False


# ---------------------------------------------------------
# 1. LOAD REAL NASA MARS TREK ELEVATION & MAP DATA
# ---------------------------------------------------------
def load_nasa_csv():
  csv_files = ["jezero_profile.csv"] + sorted(
      glob.glob("*.csv"), key=os.path.getmtime, reverse=True
  )
  target_csv = next(
      (
          f
          for f in csv_files
          if os.path.exists(f)
          and "telemetr" not in f.lower()
          and "log" not in f.lower()
      ),
      None,
  )

  distances, elevations = [], []
  if target_csv:
    with open(target_csv, "r", encoding="utf-8", errors="ignore") as f:
      reader = csv.reader(f)
      for row in reader:
        nums = []
        for cell in row:
          try:
            nums.append(float(cell.strip()))
          except ValueError:
            pass
        if len(nums) >= 4:
          distances.append(nums[-2])
          elevations.append(nums[-1])
        elif len(nums) >= 2:
          distances.append(nums[0])
          elevations.append(nums[1])

  if len(distances) > 5:
    dist_m = np.array(distances, dtype=float)
    elev_m = np.array(elevations, dtype=float)
    valid = np.concatenate(([True], np.diff(dist_m) > 0.1))
    dist_m = dist_m[valid]
    elev_m = elev_m[valid]
    dist_km = dist_m / 1000.0 if np.max(dist_m) > 100 else dist_m
    source_name = os.path.basename(target_csv)
  else:
    dist_km = np.linspace(0, 17.77, 120)
    elev_m = (
        -2570
        + 18.5 * dist_km
        + 22 * np.sin(dist_km * 0.6)
        + 95 * np.exp(-(((dist_km - 15.5) / 2.2) ** 2))
    )
    source_name = "Jezero Fallback Profile"

  grad = np.gradient(elev_m, dist_km * 1000.0)
  slope_deg = np.degrees(np.arctan(np.abs(grad)))
  slope_deg = np.nan_to_num(slope_deg, nan=0.0, posinf=0.0, neginf=0.0)
  return dist_km, elev_m, slope_deg, source_name


def load_nasa_map_image():
  img_files = ["jezero_map.png"] + sorted(
      glob.glob("*.png"), key=os.path.getmtime, reverse=True
  )
  target_img = next((f for f in img_files if os.path.exists(f)), None)
  if target_img:
    try:
      img = Image.open(target_img).convert("RGB")
      return np.array(img), os.path.basename(target_img)
    except Exception:
      pass
  return None, "Map Image Not Found"


# ---------------------------------------------------------
# 2. ARDUINO SERIAL PORT CONNECTION & SILENT CSV LOGGING
# ---------------------------------------------------------
ser = None
connected_port = "Simulation Mode (Awaiting USB)"

if SERIAL_AVAILABLE:
  ports = list(serial.tools.list_ports.comports())
  ports.sort(key=lambda p: (p.device == "COM1", p.device))
  if not ports:
    connected_port = "No USB Cable Detected!"
  else:
    for port in ports:
      try:
        ser = serial.Serial(port.device, 9600, timeout=0.05)
        connected_port = f"Live Link: {port.device}"
        break
      except Exception:
        connected_port = f"Port Busy: {port.device}"

log_file = None
csv_writer = None
try:
  log_file = open("telemetry_log.csv", "w", encoding="utf-8", newline="")
  csv_writer = csv.writer(log_file, delimiter=",")
  csv_writer.writerow([
      "Timestamp",
      "Left_LDR",
      "Right_LDR",
      "Servo_Angle_Deg",
      "Irradiance_Wm2",
      "Power_Output_W",
      "Battery_Pct",
      "System_Status",
  ])
except Exception as e:
  print(f"Failed to open log file: {e}")

dist_km, elev_m, slope_deg, csv_label = load_nasa_csv()
map_img, img_label = load_nasa_map_image()

# ---------------------------------------------------------
# 3. MISSION CONTROL DASHBOARD LAYOUT
# ---------------------------------------------------------
fig = plt.figure(figsize=(15.4, 8.3))
fig.patch.set_facecolor("#111418")

ax_map = fig.add_axes([0.20, 0.37, 0.35, 0.55])
ax_prof = fig.add_axes([0.20, 0.08, 0.35, 0.21])
ax_3d = fig.add_axes([0.565, 0.43, 0.22, 0.49], projection="3d")

ax_map.set_facecolor("#1a1f26")
ax_prof.set_facecolor("#1a1f26")
ax_3d.set_facecolor("#14181f")

if map_img is not None:
  layer_base = ax_map.imshow(
      map_img, extent=[0, 100, 0, 100], aspect="auto", alpha=0.95
  )
else:
  gx, gy = np.meshgrid(np.linspace(0, 100, 100), np.linspace(0, 100, 100))
  layer_base = ax_map.contourf(
      gx, gy, np.sin(gx / 12) + np.cos(gy / 12), cmap="copper"
  )

eva_pts = [
    (49, 64, "BASE: Solar Station (Shelter)"),
    (43, 68, "WP1: Delta Floor (Clay)"),
    (38, 73, "WP2: Paleolake Shore (Crew)"),
    (31, 79, "TARGET: Crater Rim"),
]
rx = [p[0] for p in eva_pts]
ry = [p[1] for p in eva_pts]
(layer_route,) = ax_map.plot(
    rx,
    ry,
    color="#00e5ff",
    linewidth=2.2,
    marker="o",
    markersize=6.5,
    markerfacecolor="#ffcc00",
    markeredgecolor="black",
)

route_texts = []
for px, py, name in eva_pts:
  t = ax_map.annotate(
      name,
      (px, py),
      xytext=(6, 4),
      textcoords="offset points",
      color="white",
      fontsize=7.0,
      fontweight="bold",
      bbox=dict(
          boxstyle="round,pad=0.2",
          fc="#14181f",
          ec="#00e5ff",
          lw=0.8,
          alpha=0.85,
      ),
  )
  route_texts.append(t)

hazard_circle = plt.Circle(
    (29, 81),
    9,
    facecolor="#ff3b30",
    edgecolor="#ff3b30",
    alpha=0.32,
    linestyle="--",
    linewidth=1.5,
)
ax_map.add_patch(hazard_circle)
hazard_text = ax_map.text(
    29,
    91.5,
    "STEEP SLOPE HAZARD (>12°)",
    color="#ff6b6b",
    fontsize=7.2,
    ha="center",
    fontweight="bold",
)

solar_zone = plt.Circle(
    (49, 64),
    14,
    facecolor="#00ff88",
    edgecolor="#00ff88",
    alpha=0.25,
    linewidth=2,
    fill=True,
)
ax_map.add_patch(solar_zone)

escape_x = [38, 45, 49]
escape_y = [73, 66, 64]
(escape_line,) = ax_map.plot(
    escape_x,
    escape_y,
    color="#ffcc00",
    linewidth=3.2,
    linestyle="--",
    marker="^",
    markersize=7,
    markerfacecolor="#ff3b30",
    visible=False,
    zorder=8,
)
escape_label = ax_map.text(
    44,
    57,
    "EMERGENCY ESCAPE ROUTE: 4.2 km (38 min)\nLow-Slope Safe Corridor (<5°)",
    color="#ffcc00",
    fontsize=7.2,
    fontweight="bold",
    ha="center",
    visible=False,
    zorder=9,
    bbox=dict(
        boxstyle="round,pad=0.25", fc="#3b0d0c", ec="#ffcc00", lw=1.1, alpha=0.92
    ),
)

ax_map.set_xlim(0, 100)
ax_map.set_ylim(0, 100)
ax_map.set_xticks([])
ax_map.set_yticks([])
ax_map.set_title(
    f"JEZERO CRATER LAYERED EVA MAP ({img_label})",
    color="white",
    fontsize=9.5,
    fontweight="bold",
    pad=7,
)

ax_prof.plot(
    dist_km, elev_m, color="#ff8c42", linewidth=2, label="MGS MOLA Elevation (m)"
)
ax_prof.fill_between(
    dist_km, elev_m, np.min(elev_m) - 20, color="#ff8c42", alpha=0.18
)

steep_idx = slope_deg >= 12.0
if np.any(steep_idx):
  ax_prof.scatter(
      dist_km[steep_idx],
      elev_m[steep_idx],
      color="#ff3b30",
      s=16,
      zorder=5,
      label="Steep Slope Alert (>=12°)",
  )

ax_prof.set_ylabel("Elevation (m)", color="white", fontsize=8)
ax_prof.set_xlabel(
    f"Traverse Distance (km) — {csv_label}", color="white", fontsize=8
)
ax_prof.tick_params(colors="white", labelsize=7.5)
ax_prof.grid(True, alpha=0.2, color="white")
ax_prof.legend(
    loc="upper left", fontsize=7.0, facecolor="#1a1f26", labelcolor="white"
)

n_grid = 32
x_3d = np.linspace(0, dist_km[-1], n_grid)
y_3d = np.linspace(-4.0, 4.0, n_grid)
X3, Y3 = np.meshgrid(x_3d, y_3d)
base_profile = np.interp(x_3d, dist_km, elev_m)
Z3 = (
    base_profile[None, :]
    + 18.0 * (Y3**2)
    - 14.0 * np.sin(X3 * 0.45) * np.cos(Y3 * 0.7)
)

ax_3d.plot_surface(
    X3, Y3, Z3, cmap="copper", alpha=0.88, linewidth=0.2, edgecolor="#2e241d"
)
route_3d_x = np.linspace(2.0, dist_km[-1] - 1.5, 25)
route_3d_y = np.sin(route_3d_x * 0.3) * 0.8
route_3d_z = np.interp(route_3d_x, dist_km, elev_m) + 12.0
ax_3d.plot(
    route_3d_x,
    route_3d_y,
    route_3d_z,
    color="#00e5ff",
    linewidth=2.5,
    label="EVA Traverse",
)

ax_3d.set_title(
    "3D JEZERO TOPOGRAPHY\n(Click & Drag to Rotate)",
    color="#00e5ff",
    fontsize=8.5,
    fontweight="bold",
    pad=4,
)
ax_3d.set_xlabel("Distance (km)", color="white", fontsize=7, labelpad=1)
ax_3d.set_ylabel("Cross-Track (km)", color="white", fontsize=7, labelpad=1)
ax_3d.set_zlabel("Altitude (m)", color="white", fontsize=7, labelpad=1)
ax_3d.tick_params(colors="white", labelsize=6.5)
ax_3d.xaxis.pane.fill = False
ax_3d.yaxis.pane.fill = False
ax_3d.zaxis.pane.fill = False
ax_3d.view_init(elev=32, azim=-125)

rax = fig.add_axes([0.015, 0.56, 0.165, 0.35], facecolor="#1a1f26")
rax.set_title("MAP LAYERS", color="#00e5ff", fontsize=8.5, fontweight="bold")
for sp in rax.spines.values():
  sp.set_edgecolor("#00e5ff")

layer_names = [
    "1. HiRISE Orbital Imagery",
    "2. EVA Route & Waypoints",
    "3. Steep Slope Hazard",
    "4. Solar Station Zone",
    "5. Emergency Escape Route",
]
layer_states = [True, True, True, True, False]
chk = CheckButtons(rax, layer_names, layer_states)
for i, lbl in enumerate(chk.labels):
  lbl.set_color("#ffcc00" if i == 4 else "white")
  lbl.set_fontsize(7.5)

state = {
    "L": 640,
    "R": 635,
    "angle": 90,
    "storm": False,
    "active_storm": False,
    "battery": 84.0,
    "last_log_time": 0.0,
}

energy_text = fig.text(
    0.568,
    0.08,
    "",
    color="white",
    fontsize=7.8,
    family="monospace",
    bbox=dict(boxstyle="round,pad=0.5", fc="#1a1f26", ec="#00e5ff", lw=1.3),
)

telemetry_text = fig.text(
    0.80,
    0.42,
    "",
    color="white",
    fontsize=8.0,
    family="monospace",
    bbox=dict(boxstyle="round,pad=0.55", fc="#1a1f26", ec="#00ff88", lw=1.5),
)


def update_dashboard():
  avg_light = (state["L"] + state["R"]) / 2.0
  is_storm = avg_light < 250 or state["storm"] or layer_states[4]
  state["active_storm"] = is_storm

  if is_storm and SOUND_AVAILABLE:
    try:
      winsound.Beep(1100, 150)
    except Exception:
      pass

  if is_storm:
    irradiance = max(12, int((avg_light / 250.0) * 45))
    power_w = 0.0
    state["battery"] = max(5.0, state["battery"] - 0.18)
    status_str = (
        "DUST STORM ALERT!\n"
        "Panel: 0° STOW MODE\n"
        "Action: RETURN TO SHELTER!\n"
        "Escape: 4.2 km / 38 min"
    )
    status_log = "DUST_STORM"
    box_color = "#ff3b30"
    energy_edge = "#ff3b30"
    solar_zone.set_facecolor("#ff3b30")
    solar_zone.set_edgecolor("#ff3b30")
    solar_zone.set_alpha(0.45)
    escape_line.set_visible(True)
    escape_label.set_visible(True)
  else:
    irradiance = min(590, int((avg_light / 850.0) * 590))
    angle_factor = max(0.65, np.cos(np.radians(abs(state["angle"] - 90) * 0.6)))
    power_w = round(irradiance * 1.45 * 0.28 * angle_factor, 1)
    if power_w > 85.0:
      state["battery"] = min(100.0, state["battery"] + 0.05)
    eff = min(98, int((avg_light / 850.0) * 100))
    status_str = (
        "NOMINAL SOLAR IRRADIANCE\n"
        f"Tracking Eff.: {eff}%\n"
        "Action: EVA ROUTE SAFE\n"
        "Escape Route: STANDBY"
    )
    status_log = "NOMINAL"
    box_color = "#00ff88"
    energy_edge = "#00e5ff"
    solar_zone.set_facecolor("#00ff88")
    solar_zone.set_edgecolor("#00ff88")
    solar_zone.set_alpha(0.25)
    escape_line.set_visible(False)
    escape_label.set_visible(False)

  now = time.time()
  if csv_writer and (now - state["last_log_time"] >= 1.0):
    try:
      timestamp_str = time.strftime("%H:%M:%S")
      csv_writer.writerow([
          timestamp_str,
          state["L"],
          state["R"],
          state["angle"],
          irradiance,
          power_w,
          round(state["battery"], 1),
          status_log,
      ])
      log_file.flush()
      state["last_log_time"] = now
    except Exception:
      pass

  backup_hours = (state["battery"] / 100.0) * 1500.0 / 85.0
  net_w = round(power_w - 85.0, 1)
  net_sign = "+" if net_w >= 0 else ""

  energy_text.set_text(
      "MARS POWER & BATTERY\n"
      "----------------------\n"
      f"Irradiance: {irradiance} W/m²\n"
      f"Generated : {power_w} W\n"
      f"Net Power : {net_sign}{net_w} W\n"
      f"Battery   : {state['battery']:.1f}%\n"
      f"Life Supp.: {backup_hours:.1f} hr"
  )
  energy_text.get_bbox_patch().set_edgecolor(energy_edge)

  telemetry_text.set_text(
      "SURFACE STATION TELEMETRY\n"
      "-------------------------\n"
      f"{connected_port}\n\n"
      f"Left LDR (A0) : {state['L']}\n"
      f"Right LDR (A1): {state['R']}\n"
      f"Servo Angle   : {state['angle']}°\n"
      "-------------------------\n"
      f"{status_str}"
  )
  telemetry_text.get_bbox_patch().set_edgecolor(box_color)
  fig.canvas.draw_idle()


def on_layer_toggle(label):
  idx = layer_names.index(label)
  layer_states[idx] = not layer_states[idx]
  vis = layer_states[idx]
  if idx == 0:
    layer_base.set_visible(vis)
  elif idx == 1:
    layer_route.set_visible(vis)
    for t in route_texts:
      t.set_visible(vis)
  elif idx == 2:
    hazard_circle.set_visible(vis)
    hazard_text.set_visible(vis)
  elif idx == 3:
    solar_zone.set_visible(vis)
  elif idx == 4:
    state["storm"] = vis
    if ser and ser.is_open:
      try:
        ser.write(b"M" if vis else b"N")
      except Exception:
        pass
  update_dashboard()


chk.on_clicked(on_layer_toggle)

mission_box = fig.text(
    0.015,
    0.08,
    "MULTI-MISSION NASA DATA:\n"
    "• MRO HiRISE: Surface Mosaic\n"
    "• MGS MOLA: Elevation/Slope\n"
    "• Mars 2020: Perseverance\n"
    f"• Total Traverse: {dist_km[-1]:.2f} km\n"
    f"• Max Slope: {np.nanmax(slope_deg):.1f}°\n"
    "• Mars Peak Irradiance:\n"
    "  590 W/m² (43% of Earth)",
    color="#d8dee9",
    fontsize=7.5,
    family="monospace",
    bbox=dict(boxstyle="round,pad=0.45", fc="#1a1f26", ec="#4c566a", lw=1),
)

ax_btn_norm = fig.add_axes([0.80, 0.27, 0.185, 0.055])
ax_btn_storm = fig.add_axes([0.80, 0.19, 0.185, 0.055])
ax_btn_bat = fig.add_axes([0.80, 0.11, 0.185, 0.055])

btn_norm = Button(
    ax_btn_norm, "Test: Nominal Sunlight", color="#1e3a2f", hovercolor="#2e5a47"
)
btn_storm = Button(
    ax_btn_storm, "Test: Dust Storm!", color="#4a1c1c", hovercolor="#6e2828"
)
btn_bat = Button(
    ax_btn_bat, "Recharge Battery (85%)", color="#1d2d44", hovercolor="#2c4466"
)

for b in (btn_norm, btn_storm, btn_bat):
  b.label.set_color("white")
  b.label.set_fontsize(8)


def set_normal(event):
  state.update({"L": 650, "R": 645, "angle": 90, "storm": False})
  if layer_states[4]:
    chk.set_active(4)
  if ser and ser.is_open:
    try:
      ser.write(b"N")
    except Exception:
      pass
  update_dashboard()


def set_storm(event):
  state.update({"L": 110, "R": 105, "angle": 0, "storm": True})
  if ser and ser.is_open:
    try:
      ser.write(b"M")
    except Exception:
      pass
  update_dashboard()


def reset_battery(event):
  state["battery"] = 85.0
  update_dashboard()


btn_norm.on_clicked(set_normal)
btn_storm.on_clicked(set_storm)
btn_bat.on_clicked(reset_battery)


def read_arduino(event=None):
  if ser and ser.in_waiting > 0:
    try:
      while ser.in_waiting > 0:
        line = ser.readline().decode("utf-8", errors="ignore").strip()
        nums = [int(n) for n in re.findall(r"\d+", line)]
        if len(nums) >= 2 and not state["storm"]:
          state["L"] = nums[0]
          state["R"] = nums[1]
          if len(nums) >= 3:
            state["angle"] = nums[2]
    except Exception:
      pass
  update_dashboard()


timer = fig.canvas.new_timer(interval=200)
timer.add_callback(read_arduino)
timer.start()

update_dashboard()
plt.show(block=True)

if log_file:
  log_file.close()
if ser and ser.is_open:
  ser.close()