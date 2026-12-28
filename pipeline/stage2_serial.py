import serial
import time
import threading
import collections
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from datetime import datetime
from stage1_parser import parse_event

import time as t_module


BAUD_RATE = 115200
PORT = None  # Adjust as needed

import time

class FileSerial:
    def __init__(self, filename="cosmic_data.txt"):
        self.file = open(filename, "r")

    def readline(self):
        # Read a line from the file
        line = self.file.readline()
        #print(f"[file mode] Read line: {line.strip()}")  # Debug print
        
        # If we reach the end of the file, loop back to the beginning
        if not line:
            self.file.seek(0)
            line = self.file.readline()
            
        # Simulate a real-time delay between readings 
        time.sleep(0.5) 
        
        return line.encode('utf-8')

    def close(self):
        self.file.close()


def open_serial(port=PORT):
    print(f"[opening] Serial port: {port} at {BAUD_RATE} baud")

    if port is None:
        print("[file mode] No port set — streaming from cosmic_data.txt\n")
        return FileSerial("cosmic_data.txt") 
    
    ser = serial.Serial(port, BAUD_RATE, timeout=2)
    time.sleep(2)   
    print(f"[connected] {port} at {BAUD_RATE} baud\n")
    return ser

# def read_serial_data():
#     with serial.Serial(PORT, BAUD_RATE, timeout=1) as ser:
#         while True:
#             line = ser.readline().decode('utf-8').strip()

def terminal_monitor(ser, event_queue, stop_event):
    print(f"{'Time(s)':>10}  {'ADC':>5}  {'Flag':>5}  {'Press(Pa)':>10}  {'Accel_Z':>8}")
    print("-" * 52)
    while not stop_event.is_set():
        try:
            raw = ser.readline().decode("utf-8").strip()
        except Exception:
            continue
        if not raw or raw.startswith("#") or raw.startswith("Event"):
            continue
        event = parse_event(raw)
        #print(f"[terminal] Raw: {raw}  | Parsed: {event}")  # Debug print

        if event:
            # Live terminal output
            flag_str = "MUON" if event["flag"] == 1 else "----"
            print(f"{event['time']:>10.3f}  "
                  f"{event['ADC']:>5}  "
                  f"{flag_str:>5}  "
                  f"{event['pressure']:>10.0f}  "
                  f"{event['accel_z']:>8.3f}")
            event_queue.append(event) 



def run_live_plot(event_queue, stop_event):
    """
    Live updating 2-panel plot:
      Left:  rolling muon rate (events per 60s window)
      Right: ADC amplitude histogram of all events
    Updates every 1 second via FuncAnimation.
    """
    WINDOW = 60   # seconds for rolling rate window
    rate_times = collections.deque(maxlen=10000) # Increased maxlen just in case
    all_adc = collections.deque(maxlen=5000) 
    
    # Use a list so it's mutable inside the nested update() function
    total_muons = [0] 

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
    fig.suptitle("CosmicWatch v3X — Live Monitor", fontweight="bold")

    def update(_frame):
        while event_queue:
            e = event_queue.popleft()
            all_adc.append(e["ADC"])

            print(f"[plot update] Event: {e['event']}, Time: {e['time']:.3f}, ADC: {e['ADC']}, Flag: {e['flag']}")
   
            if e["flag"] == 1:
                rate_times.append(t_module.time()) # Track exactly when we processed it
                total_muons[0] += 1

        now = t_module.time() # Use real-world epoch time
        cutoff = now - WINDOW


        while rate_times and rate_times[0] < cutoff:
            rate_times.popleft()

        ax1.cla()
        
        rate_per_min = len(rate_times)
        
        ax1.bar(["Muon rate"], [rate_per_min], color="#3FB950", width=0.4)
        ax1.set_ylim(0, max(5, rate_per_min * 1.5))
        ax1.set_ylabel("Events / min (60s window)")
        ax1.set_title(f"Live Rate: {rate_per_min} /min  |  Total muons: {total_muons[0]}")
        ax1.grid(axis="y", alpha=0.3)

        ax2.cla()
        if all_adc:
            ax2.hist(list(all_adc), bins=60, range=(0, 4095),
                     color="#58A6FF", alpha=0.8)
        ax2.set_xlabel("ADC Amplitude")
        ax2.set_xlim(0, 4095)
        ax2.set_xlabel("ADC Value (12-bit)")
        ax2.set_ylabel("Count")
        ax2.set_title(f"Pulse Amplitudes  |  Total events: {len(all_adc)}")
        ax2.grid(alpha=0.2)

        if stop_event.is_set():
            plt.close(fig)
        fig.canvas.draw_idle()

    ani = animation.FuncAnimation(fig, update, interval=1000, cache_frame_data=False)
    plt.tight_layout()
    plt.show()

    return ani




if __name__ == "__main__":
    print("[starting] CosmicWatch v3X Live Monitor")
    ser = open_serial(PORT)
    event_queue = collections.deque()
    stop_event = threading.Event()

    print("[running] Press Ctrl+C to stop...")

    reader_thread = threading.Thread(
        target=terminal_monitor, args=(ser, event_queue, stop_event), daemon=True
    )
    reader_thread.start()

    try: 
        global_ani = run_live_plot(event_queue, stop_event)
    except KeyboardInterrupt:
        print("\n[stopping] KeyboardInterrupt received. Exiting...")
    finally:
        stop_event.set()
        reader_thread.join()
        ser.close()
            





