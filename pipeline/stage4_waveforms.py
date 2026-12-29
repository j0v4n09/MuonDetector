"""
Stage 4: turn Hantek captures into a labeled dataset.

Scope setup
  CH1 = detector A pulse at TP1   (this is what the CNN sees)
  CH2 = detector B pulse at TP1   (only used to make the label)
  Trigger on CH1, rising edge. Save each capture as a CSV in waveforms/

Label
  1 = both detectors fired within COINCIDENCE_S of each other (a muon went through both)
  0 = only detector A fired (noise, or a particle that missed B)

Label 0 is not pure noise: a real muon can hit A and miss B.

Run:  python pipeline/stage4_waveforms.py waveforms/ data/pulses.npz
"""
import csv
import sys
from pathlib import Path

import numpy as np

N_SAMPLES = 256          # every pulse is resampled to this many points
BEFORE_S = 0.5e-6        # how much time to keep before the trigger
AFTER_S = 3.5e-6         # and after it
THRESHOLD_V = 0.010      # a pulse has to rise this far above the baseline (tune this)
COINCIDENCE_S = 1.0e-6   # how close together two hits must be to count as one muon


def read_capture(path):
    """Read a scope CSV: time, CH1, CH2. Skips header lines."""
    rows = []
    with open(path, newline="", encoding="utf-8", errors="ignore") as f:
        for row in csv.reader(f):
            try:
                rows.append([float(x) for x in row[:3]])
            except ValueError:
                continue  # header text
    rows = [r for r in rows if len(r) == 3]
    if len(rows) < 20:
        raise ValueError(f"{path}: need 3 columns (time, CH1, CH2)")
    t, a, b = np.array(rows).T
    if np.any(np.diff(t) <= 0):
        raise ValueError(f"{path}: time column does not go up")
    return t, a, b


def remove_baseline(v):
    """The first 10% of the capture is before the pulse, so its median is zero volts."""
    return v - np.median(v[: max(5, len(v) // 10)])


def first_crossing(t, v, threshold=THRESHOLD_V):
    """Time the signal first goes over the threshold, or None."""
    hits = np.flatnonzero(v > threshold)
    return t[hits[0]] if len(hits) else None


def process_capture(t, a, b):
    """One capture -> (pulse, height, label), or None if detector A never fired."""
    a, b = remove_baseline(a), remove_baseline(b)
    t_a = first_crossing(t, a)
    if t_a is None:
        return None
    grid = np.linspace(t_a - BEFORE_S, t_a + AFTER_S, N_SAMPLES)
    if grid[0] < t[0] or grid[-1] > t[-1]:
        return None  # pulse too close to the edge of the screen
    pulse = np.interp(grid, t, a)
    t_b = first_crossing(t, b)
    label = int(t_b is not None and abs(t_b - t_a) <= COINCIDENCE_S)
    return pulse, pulse.max(), label


def build_dataset(folder):
    pulses, heights, labels, skipped = [], [], [], 0
    for path in sorted(Path(folder).glob("*.csv")):  # sorted = in the order they were taken
        try:
            result = process_capture(*read_capture(path))
        except ValueError as err:
            print(f"[skip] {err}")
            result = None
        if result is None:
            skipped += 1
            continue
        pulse, height, label = result
        pulses.append(pulse)
        heights.append(height)
        labels.append(label)
    return np.array(pulses), np.array(heights), np.array(labels), skipped


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python pipeline/stage4_waveforms.py <csv folder> <output.npz>")
    pulses, heights, labels, skipped = build_dataset(sys.argv[1])
    if len(pulses) == 0:
        sys.exit("No usable captures found. Check THRESHOLD_V and the CSV columns.")
    Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
    np.savez(sys.argv[2], pulses=pulses, heights=heights, labels=labels)
    print(f"{len(labels)} pulses saved: {labels.sum()} coincident, "
          f"{(labels == 0).sum()} single, {skipped} skipped")
