"""Synthesize four seconds of original stereo music and surf, no samples."""

import random
import struct
import sys
import wave
from math import exp, pi, sin, tanh

RATE = 48000
TAU = 2 * pi


def compose():
    rng = random.Random(110)
    swell = 0.0
    air = 0.0
    data = bytearray()
    tones = [
        (0, 220),
        (0.5, 329.63),
        (1, 440),
        (1.5, 493.88),
        (2, 659.26),
        (2.5, 554.37),
        (3, 440),
        (3.5, 329.63),
    ]
    for i in range(4 * RATE):
        t = i / RATE
        swell = 0.994 * swell + 0.006 * rng.uniform(-1, 1)
        air = 0.86 * air + 0.14 * rng.uniform(-1, 1)
        sea = swell * 0.65 + air * (0.04 + 0.16 * exp(-(((t - 1.94) / 0.29) ** 2)))
        chord = sum(sin(TAU * freq * t) for freq in (110, 164.81, 221.3))
        pulse = t % 1
        kick = sin(TAU * (51 * pulse + 1.2 * (1 - exp(-45 * pulse)))) * exp(-9 * pulse)
        base = 0.09 * chord + (0.44 if t < 2 else 0.65) * kick + sea
        left, right = base, base
        for j, (start, freq) in enumerate(tones):
            dt = t - start
            if dt < 0:
                break
            phase = TAU * freq * dt
            bell = (sin(phase) + 0.37 * sin(2.01 * phase)) * exp(-3 * dt) * min(1, 190 * dt)
            left += bell * (0.19 + 0.07 * (j % 2))
            right += bell * (0.26 - 0.07 * (j % 2))
        env = min(1, t * 300, (4 - t) * 3.8) * 29000
        data.extend(struct.pack("<hh", int(env * tanh(left)), int(env * tanh(right))))
    return data


if __name__ == "__main__":
    with open(sys.argv[1], "xb") as dest, wave.open(dest, "wb") as track:
        track.setparams((2, 2, RATE, 0, "NONE", "NONE"))
        track.writeframes(compose())
