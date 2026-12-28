import os
import sqlite3
from datetime import datetime
from stage1_parser import parse_event

DB_PATH = "data/muon_events.db"

class MuonLogger:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):

        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                logged_at    TEXT,
                event_num    INTEGER,
                timestamp_s  REAL,      
                flag         INTEGER,  
                adc          INTEGER,   
                sipm_mv      REAL,     
                deadtime_s   REAL,     
                temp_c       REAL,      
                press_pa     REAL,      
                accel_x      REAL,      
                accel_y      REAL,
                accel_z      REAL,
                gyro_x       REAL,      
                gyro_y       REAL,
                gyro_z       REAL
            )
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_time
            ON events (timestamp_s)
        """)
        self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_flag
            ON events (flag)
        """)
    def insert(self, event: dict):
        self.conn.execute("""
            INSERT INTO events
            (logged_at, event_num, timestamp_s, flag, adc, sipm_mv,
             deadtime_s, temp_c, press_pa,
             accel_x, accel_y, accel_z,
                 gyro_x,  gyro_y,  gyro_z)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                datetime.utcnow().isoformat(),
                event["event"],  event["time"],
                event["flag"],       event["ADC"],
                event["SiPM"],    event["deadtime"],
                event["temperature"],     event["pressure"],
                event["accel_x"],    event["accel_y"],  event["accel_z"],
                event["gyro_x"],     event["gyro_y"],   event["gyro_z"],
            ))
        self.conn.commit()  # without this, nothing is saved to the file
    def query(self, muon_only=False) -> list[dict]:
        clause = "WHERE flag = 1" if muon_only else ""
        rows = self.conn.execute(
            f"SELECT * FROM events {clause} ORDER BY timestamp_s"
        ).fetchall()
        return [dict(r) for r in rows]

    def close(self):
        self.conn.close()
    
if __name__ == "__main__":
    logger = MuonLogger(":memory:")
    FAKE = [
        "1\t1234.567\t1\t2048\t1500.0\t0.012\t23.4\t101325\t0.01:0.02:1.00\t0.1:0.2:0.3",
        "2\t1235.102\t0\t412\t320.5\t0.008\t23.4\t101320\t0.01:0.02:1.00\t0.1:0.2:0.3",
    ]
    for line in FAKE:
        e = parse_event(line)
        if e: logger.insert(e)

    muons = logger.query(muon_only=True)
    print(f"Muon candidates: {len(muons)}")
    for r in muons:
        print(f"  ADC={r['adc']}  P={r['press_pa']}Pa  az={r['accel_z']}g")
