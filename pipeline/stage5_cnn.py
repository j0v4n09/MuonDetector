"""
Stage 5: a 1D CNN that looks at the shape of a pulse and guesses
whether both detectors fired.

Two inputs:
  the pulse divided by its height  -> 1D convolutions (rise, fall, bumps)
  the FFT of the same pulse        -> a small dense layer (how fast it wiggles)

Dividing by the height matters. Muons tend to make bigger pulses, so without it the
network could just learn "big = muon", which needs no network. The height-only score is
printed next to the CNN's: if the CNN doesn't beat it, shape isn't adding anything.

Run:  python pipeline/stage5_cnn.py data/pulses.npz
"""
import sys

import numpy as np

MIN_TEST_PER_CLASS = 10


def make_inputs(pulses):
    shape = pulses / pulses.max(axis=1, keepdims=True)
    fft = np.log1p(np.abs(np.fft.rfft(shape, axis=1)))[:, :64]
    return shape[..., None].astype("float32"), fft.astype("float32")


def split_by_time(n, train=0.6, val=0.2):
    """Oldest pulses train, newest test, so slow drift can't leak into the score."""
    a, b = int(n * train), int(n * (train + val))
    return slice(0, a), slice(a, b), slice(b, n)


def auc(scores, labels):
    """Chance that a random coincident pulse scores higher than a random single one. 0.5 = guessing."""
    pos, neg = scores[labels == 1], scores[labels == 0]
    diff = pos[:, None] - neg[None, :]
    return float((diff > 0).mean() + 0.5 * (diff == 0).mean())


def build_model(n_samples, fft_mean, fft_var):
    from tensorflow import keras
    from tensorflow.keras import layers

    wave_in = keras.Input((n_samples, 1), name="shape")
    x = wave_in
    for filters, width in [(16, 9), (32, 7), (32, 5)]:
        x = layers.Conv1D(filters, width, padding="same", activation="relu")(x)
        x = layers.MaxPooling1D(4)(x)
    x = layers.Flatten()(x)

    fft_in = keras.Input((64,), name="fft")
    f = layers.Normalization(mean=fft_mean, variance=fft_var)(fft_in)
    f = layers.Dense(16, activation="relu")(f)

    x = layers.Concatenate()([x, f])
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(32, activation="relu")(x)
    out = layers.Dense(1, activation="sigmoid")(x)

    model = keras.Model([wave_in, fft_in], out)
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="binary_crossentropy")
    return model


def main(path):
    from tensorflow import keras

    data = np.load(path)
    pulses, heights, labels = data["pulses"], data["heights"], data["labels"]
    shape, fft = make_inputs(pulses)
    tr, va, te = split_by_time(len(labels))
    for name, part in [("train", tr), ("validation", va), ("test", te)]:
        ones = int(labels[part].sum())
        zeros = len(labels[part]) - ones
        print(f"{name:>10}: {ones} coincident, {zeros} single")
        if min(ones, zeros) < MIN_TEST_PER_CLASS:
            sys.exit(f"Need at least {MIN_TEST_PER_CLASS} of each kind in every part. Capture more pulses.")

    keras.utils.set_random_seed(0)
    model = build_model(shape.shape[1], fft[tr].mean(axis=0), fft[tr].var(axis=0) + 1e-6)
    ones = labels[tr].mean()
    model.fit(
        [shape[tr], fft[tr]], labels[tr],
        validation_data=([shape[va], fft[va]], labels[va]),
        epochs=100, batch_size=32, verbose=0,
        class_weight={0: 0.5 / (1 - ones), 1: 0.5 / ones},
        callbacks=[keras.callbacks.EarlyStopping(patience=12, restore_best_weights=True)],
    )
    scores = model.predict([shape[te], fft[te]], verbose=0)[:, 0]
    print(f"\nTest AUC (0.5 = guessing, 1.0 = perfect)")
    print(f"  height only : {auc(heights[te], labels[te]):.3f}")
    print(f"  CNN, shape  : {auc(scores, labels[te]):.3f}")
    model.save("data/pulse_cnn.keras")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python pipeline/stage5_cnn.py data/pulses.npz")
    main(sys.argv[1])
