import csv


SAMPLE_LINES = [
    "1,	0.193713,	0,	173,	0.2,	0.000052,	24.7,	101383,	0.178:0.034:1.095,	63.6:57.5:5.2",
    "2,	0.758569,	0,	116,	0.1,	0.000520,	24.7,	101383,	0.183:0.036:1.100,	63.5:57.4:5.3",
    "3,	0.922139,	0,	88,	0.1,	0.000923,	24.7,	101383,	0.181:0.037:1.103,	63.4:57.5:5.0"
]



def parse_event(line: str) -> dict|None:
    if line.startswith("#") or line.startswith("Event") or not line.strip():
        return None
    try:
        #print(f"[parse_event] Parsing line: {line.strip()}")  # Debug print
        parts = [p.strip() for p in line.split("\t")]
        #print(f"[parse_event] Parts: {parts}")  # Debug print
        #print(f"[parse_event] Accel: {parts[8]}")  # Debug print
        ax, ay, az = parts[8].split(":")
        gx, gy, gz = parts[9].split(":")
        return {
            "event": int(parts[0]),
            "time": float(parts[1]),
            "flag": int(parts[2]),
            "ADC": int(parts[3]),
            "SiPM": float(parts[4]),
            "deadtime": float(parts[5]),
            "temperature": float(parts[6]),
            "pressure": float(parts[7]),
            "accel_x":     float(ax),
            "accel_y":     float(ay),
            "accel_z":     float(az),
            "gyro_x":      float(gx),
            "gyro_y":      float(gy),
            "gyro_z":      float(gz),
        }
    except (ValueError, IndexError):
        #print(f"[parse_event] Failed to parse line: {line.strip()}")  # Debug print
        return None
    
# events = [e for line in SAMPLE_LINES if (e := parse_event(line)) is not None]

# with open("data/events.csv", "w", newline="") as f:
#     writer = csv.DictWriter(f, fieldnames=events[0].keys())
#     writer.writeheader()
#     writer.writerows(events)


    
# print(f"Parsed {len(events)} events and saved to events.csv")