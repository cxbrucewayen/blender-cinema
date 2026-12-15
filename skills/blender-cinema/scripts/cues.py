"""Create a cue sheet from a supplied tempo, transient candidates or both."""

import argparse
import array
import csv
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


def frame_at(seconds, fps):
    return 1 + math.floor(seconds * fps + Fraction(1, 2))


def grid(seconds, bpm, offset, meter):
    step = Fraction(60) / bpm
    k = 0
    while offset + k * step < seconds:
        yield (
            offset + k * step,
            "bar" if k % meter == 0 else "beat",
            f"{1 + k // meter}.{1 + k % meter}",
        )
        k += 1


def energy(audio):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-i",
        str(audio.resolve()),
        "-map",
        "0:a:0",
        "-ar",
        "12000",
        "-ac",
        "1",
        "-f",
        "s16le",
        "-",
    ]
    levels = []
    samples = 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while True:
            raw = proc.stdout.read(480)
            if not raw:
                break
            block = array.array("h", raw)
            if sys.byteorder != "little":
                block.byteswap()
            samples += len(block)
            rms = math.sqrt(sum(v * v for v in block) / len(block))
            levels.append(20 * math.log10(max(1, rms) / 32768))
        if proc.wait() or not samples:
            raise ValueError("No decodable audio")
    return levels, Fraction(samples, 12000)


def transients(levels):
    # 20 ms blocks. Report attacks relative to the preceding 100 ms.
    last = -10
    for i, peak in enumerate(levels):
        window = levels[max(i - 5, 0) : i]
        base = sum(window) / len(window) if window else -90
        if peak > -50 and peak - base > 5 and i - last >= 6:
            yield Fraction(i, 50), "attack?", f"{peak:.1f} dBFS RMS"
            last = i


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fps", type=Fraction, default=Fraction(24))
    parser.add_argument("--bpm", type=Fraction)
    parser.add_argument("--offset", type=Fraction, default=Fraction(0))
    parser.add_argument("--meter", type=int, default=4)
    parser.add_argument("--audio", type=Path)
    parser.add_argument("--duration", type=Fraction, help="seconds, default full audio length")
    args = parser.parse_args()
    if (
        args.fps <= 0
        or args.offset < 0
        or args.meter < 1
        or (args.bpm is not None and args.bpm <= 0)
    ):
        parser.error("Check tempo, fps, meter and nonnegative downbeat offset.")
    if not args.audio and not (args.duration and args.bpm):
        parser.error("Supply --audio or both --duration and --bpm.")
    rows = []
    duration = args.duration
    if args.audio:
        levels, length = energy(args.audio)
        duration = min(length, duration) if duration is not None else length
        rows.extend(transients(levels))
    if duration <= 0:
        parser.error("Duration must be positive.")
    if args.bpm:
        rows.extend(grid(duration, args.bpm, args.offset, args.meter))
    with args.output.open("x", newline="", encoding="utf8") as fp:
        writer = csv.writer(fp)
        writer.writerow(["seconds", "frame", "kind", "detail", "intent"])
        for t, kind, detail in sorted(rows):
            frame = frame_at(t, args.fps)
            if t < duration and frame <= math.ceil(duration * args.fps):
                writer.writerow([f"{float(t):.6f}", frame, kind, detail, ""])
    print(f"Analysed {float(duration):.3f}s. Confirm downbeats by ear before editing.")


if __name__ == "__main__":
    main()
