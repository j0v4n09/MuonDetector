"""
Simulated pulses, only for checking that stages 4 and 5 run.
The rise times, decay times and rates below are guesses, NOT measurements,
so an accuracy score on this data says nothing about the real detector.

Run:  python pipeline/fake_pulses.py fake_waveforms/ 400
"""
import sys
from pathlib import Path

import numpy as np

T = np.arange(-2e-6, 6e-6, 10e-9)


def shape(start, rise, fall):
    x = np.clip(T - start, 0, None)
    y = np.exp(-x / fall) - np.exp(-x / rise)
    return y / y.max()


def fake_capture(rng, muon):
    height = rng.lognormal(np.log(0.060), 0.5) if muon else rng.lognormal(np.log(0.040), 0.5)
    fall = rng.normal(0.80e-6, 0.12e-6) if muon else rng.normal(0.60e-6, 0.12e-6)
    a = height * shape(0, 0.08e-6, max(fall, 0.2e-6))
    b = np.zeros_like(T)
    if muon:
        b = rng.lognormal(np.log(0.060), 0.4) * shape(rng.normal(0, 30e-9), 0.08e-6, 0.8e-6)
    noise = lambda: rng.normal(0, 0.0015, len(T))
    return a + noise(), b + noise()


if __name__ == "__main__":
    folder, count = Path(sys.argv[1]), int(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(0)
    for i in range(count):
        a, b = fake_capture(rng, muon=rng.random() < 0.5)
        np.savetxt(folder / f"fake_{i:05d}.csv", np.c_[T, a, b], delimiter=",",
                   header="SIMULATED time_s,CH1_V,CH2_V", comments="", fmt="%.6g")
    print(f"{count} SIMULATED captures written to {folder}")
