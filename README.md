# Muon detector pipeline

Software for a pair of [CosmicWatch](https://github.com/spenceraxani/CosmicWatch-Desktop-Muon-Detector-v3X) v3X desktop muon detectors. **The detectors are still being built.** Until they work, the software runs on a sample file from another detector.

- `pipeline/stage1_parser.py` reads one line of detector output into an event.
- `pipeline/stage2_serial.py` shows the live muon rate and pulse sizes, from a USB serial port or a replayed file.
- `pipeline/stage3_database.py` stores events in SQLite.
- `pipeline/stage4_waveforms.py` turns oscilloscope captures into labeled pulses.
- `pipeline/stage5_cnn.py` trains a 1D CNN on pulse shape.
- `pipeline/fake_pulses.py` makes simulated pulses for testing stages 4 and 5.

## Run on a sample file

Put a CosmicWatch output file named `cosmic_data.txt` in this folder, then:

```bash
pip install -r requirements.txt
python pipeline/stage2_serial.py
```

## Pulse shapes

The scope records detector A on CH1 and detector B on CH2. A pulse is labeled 1 if both detectors fired within a microsecond, and the CNN only sees detector A.

```bash
python pipeline/stage4_waveforms.py waveforms/ data/pulses.npz
python pipeline/stage5_cnn.py data/pulses.npz
```

**This has only been run on simulated pulses so far.** To try it that way:

```bash
python pipeline/fake_pulses.py fake_waveforms/ 600
python pipeline/stage4_waveforms.py fake_waveforms/ data/fake.npz
python pipeline/stage5_cnn.py data/fake.npz
```

## Goal

Measure the muon lifetime (about 2.2 microseconds) and compare the uncertainty with the Cramer-Rao bound, the best any unbiased estimate can do.
