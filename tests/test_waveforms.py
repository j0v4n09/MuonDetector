"""Run:  python tests/test_waveforms.py"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
from fake_pulses import T, shape
from stage4_waveforms import process_capture
from stage5_cnn import auc, split_by_time

A = 0.05 * shape(0, 0.08e-6, 0.8e-6)
quiet = np.zeros_like(T)

pulse, height, label = process_capture(T, A + 0.3, A + 0.3)      # 0.3 V offset gets removed
assert label == 1 and abs(height - 0.05) < 0.002
assert process_capture(T, A, quiet)[2] == 0                      # only A fired
late = 0.05 * shape(2e-6, 0.08e-6, 0.8e-6)
assert process_capture(T, A, late)[2] == 0                       # B fired, but too late
assert process_capture(T, quiet, A) is None                      # A never fired
assert auc(np.array([.1, .2, .8, .9]), np.array([0, 0, 1, 1])) == 1.0
assert auc(np.array([.5, .5]), np.array([0, 1])) == 0.5
tr, va, te = split_by_time(100)
assert (tr.stop, va.stop, te.stop) == (60, 80, 100)
print("all waveform tests passed")
