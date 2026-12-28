# Muon detector pipeline

Software for a pair of [CosmicWatch](https://github.com/spenceraxani/CosmicWatch-Desktop-Muon-Detector-v3X) v3X desktop muon detectors. **The detectors are still being built.** Until they work, the software runs on a sample file from another detector.

- `pipeline/stage1_parser.py` reads one line of detector output into an event.
- `pipeline/stage2_serial.py` shows the live muon rate and pulse sizes, from a USB serial port or a replayed file.
- `pipeline/stage3_database.py` stores events in SQLite.

## Run on a sample file

Put a CosmicWatch output file named `cosmic_data.txt` in this folder, then:

```bash
pip install -r requirements.txt
python pipeline/stage2_serial.py
```

## Goal

Measure the muon lifetime (about 2.2 microseconds) and compare the uncertainty with the Cramer-Rao bound, the best any unbiased estimate can do.
