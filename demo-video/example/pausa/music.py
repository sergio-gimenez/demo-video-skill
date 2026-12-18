"""Synthesize a stereo score and timed Foley for the Pausa promo."""

import numpy as np
from scipy import signal
from scipy.io.wavfile import write
from pathlib import Path

work = Path.cwd()
rng = np.random.default_rng(108)
sr = 48000
song = np.zeros((23 * sr, 2))


def time(length):
    return np.arange(round(length * sr)) / sr


def put(start, x, pan=0):
    i = round(start * sr)
    n = min(len(x), len(song) - i)
    song[i : i + n] += x[:n, None] * np.sqrt([0.5 - 0.46 * pan, 0.5 + 0.46 * pan])


def tone(start, midi, level, length, pan=0, kind="keys"):
    t = time(length)
    freq = 440 * 2 ** ((midi - 69) / 12)
    ph = 2 * np.pi * freq * t
    if kind == "keys":
        carrier = np.sin(ph + 0.58 * np.exp(-7 * t) * np.sin(2.003 * ph))
        carrier += 0.26 * np.sin(ph * 0.997) + 0.19 * np.sin(ph * 2.002) * np.exp(
            -2 * t
        )
        carrier += 0.10 * np.sin(4.005 * ph) * np.exp(-7 * t)
        attack = 0.007
    elif kind == "bell":
        carrier = (
            np.sin(ph)
            + 0.28 * np.sin(2.003 * ph) * np.exp(-4 * t)
            + 0.18 * np.sin(3.96 * ph) * np.exp(-6 * t)
        )
        attack = 0.002
    else:
        carrier = np.sin(ph) + 0.26 * np.sin(ph * 2) + 0.08 * np.sin(ph * 3)
        attack = 0.016
    env = (
        (1 - np.exp(-t / attack))
        * np.exp(-3.2 * t / length)
        * np.minimum(1, (length - t) / 0.10)
    )
    put(start, level * carrier * env, pan)


def noise(t, f1, f2):
    filtered = signal.sosfilt(
        signal.butter(2, [f1, f2], fs=sr, btype="band", output="sos"),
        rng.normal(size=len(t)),
    )
    return filtered / filtered.std()


def kick(start):
    t = time(0.34)
    x = np.sin(2 * np.pi * (56 * t + 2.25 * (1 - np.exp(-31 * t))))
    put(start, 0.23 * x * np.exp(-15 * t) * np.minimum(1, t / 0.003))


def key(start, pan=0, level=1):
    t = time(0.105)
    f = rng.uniform(490, 715)
    x = noise(t, 490, 5800) * np.exp(-165 * t) * 0.084
    x += np.sin(2 * np.pi * f * t) * np.exp(-88 * t) * 0.097
    x += noise(t, 2200, 7100) * np.exp(-98 * t) * 0.022
    put(start, level * x * np.minimum(1, t / 0.0008), pan)


def swell(start, length, amp):
    t = time(length)
    put(start, amp * noise(t, 270, 1200) * np.sin(np.pi * t / length) ** 3)


# Warm, swung electric piano. Let the groove fall away for the five-second wait.
bars = [
    (0, 38, [54, 57, 61, 64]),
    (2, 35, [54, 57, 62, 64]),
    (4, 31, [50, 54, 57, 59]),
    (6, 33, [52, 55, 59, 62]),
    (15.5, 31, [50, 54, 57, 59]),
    (17.5, 33, [52, 55, 59, 61]),
    (19.5, 38, [54, 57, 61, 64, 69]),
]
for i, (start, bass, notes) in enumerate(bars):
    final = i == 6
    tone(start, bass, 0.21, 2.95 if final else 1.65, 0, "bass")
    for j, n in enumerate(notes):
        tone(start + 0.015 * j, n, 0.092, 3.55 if final else 2.1, (-0.5 + 0.25 * j))
    if final:
        continue
    for j, n in enumerate(notes[1:]):
        tone(start + 1.26 + 0.018 * j, n, 0.044, 0.74, (-0.3 + 0.3 * j))
    tone(start + 1.50, bass + 12, 0.084, 0.5, 0, "bass")
    kick(start)
    if i != 3:
        kick(start + 1.25)
    for k in range(8):
        t = time(0.12)
        put(
            start + 0.25 * k + 0.023 * (k % 2),
            (0.012 if k % 2 else 0.007) * noise(t, 5400, 10800) * np.exp(-48 * t),
            0.28,
        )
    for beat in [0.51, 1.51]:
        t = time(0.19)
        put(
            start + beat,
            0.04 * noise(t, 980, 5200) * np.exp(-28 * t) * np.minimum(1, t / 0.003),
            -0.25,
        )
melody = [
    (0.03, 69),
    (0.78, 73),
    (1.02, 76),
    (1.76, 73),
    (2.03, 71),
    (2.68, 69),
    (3.53, 66),
    (4.03, 69),
    (4.77, 66),
    (5.27, 62),
    (6.02, 64),
    (7.02, 69),
    (7.53, 71),
    (15.52, 71),
    (16.28, 69),
    (16.53, 66),
    (17.51, 64),
    (18.27, 69),
    (18.77, 73),
    (19.52, 76),
    (20.28, 73),
    (20.55, 69),
    (21.03, 74),
]
for i, (a, n) in enumerate(melody):
    tone(a, n, 0.103, 1.22 if a < 19 else 2.22, 0.25 * (-1) ** i)
for j, n in enumerate([78, 76, 73, 71, 69, 74]):
    tone(
        8 + j,
        n,
        0.062 if j < 5 else 0.098,
        0.81 if j < 5 else 1.95,
        0.16 * (-1) ** j,
        "bell",
    )
    if j < 5:
        key(8 + j, level=0.34)
for a, n in [(8, 50), (8.03, 57), (8.08, 64), (13, 55), (13.04, 62), (13.09, 71)]:
    tone(a, n, 0.049, 4.52 if a < 13 else 2.27, -0.32)
for channel in range(2):
    impulse = time(1.43)
    ir = rng.normal(size=len(impulse)) * np.exp(-5 * impulse)
    ir[:1450] = 0
    ir /= np.linalg.norm(ir)
    song[:, channel] += 0.17 * signal.fftconvolve(song[:, channel], ir)[: len(song)]
for a in [2.67, 7.89, 15.44]:
    key(a, level=1.6)
    key(a + 0.064, level=0.74)
for a in [
    6,
    6.08,
    6.22,
    6.32,
    6.45,
    6.54,
    6.73,
    6.83,
    6.91,
    7.04,
    16.32,
    16.46,
    16.58,
    16.72,
    16.8,
    16.88,
    17.04,
    17.1,
    17.24,
    17.38,
]:
    key(a, rng.uniform(-0.27, 0.27), 0.73)
for a in [2.8, 7.57, 15.23, 18.65]:
    swell(a, 0.72, 0.027 if a != 7.57 else 0.016)
song *= np.clip((23 - time(23)) / 0.88, 0, 1)[:, None]
song = np.tanh(song * 1.72)
song *= 0.795 / np.abs(song).max()
write(work / "score.wav", sr, (song * 32767).astype(np.int16))
