"""Validate render.py receipts and encode a frame-accurate MP4 review copy."""

import argparse
import json
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path

from render import digest


def verify(folder, first, last):
    if first < 1 or last < first:
        raise ValueError("Invalid inclusive range")
    meta = json.loads((folder / "render.json").read_text(encoding="utf8"))
    for i in range(first, last + 1):
        img = folder / f"{i:06d}.png"
        data = json.loads(img.with_suffix(".json").read_text(encoding="utf8"))
        if data["frame"] != i or digest(img) != data["sha256"]:
            raise ValueError(f"Frame {i} changed. Render it again.")
    return Fraction(str(meta["fps"])).limit_denominator(100000)


def probe(path, count, fps, audio):
    info = subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(path)]
    )
    streams = {s["codec_type"]: s for s in json.loads(info)["streams"]}
    v = streams["video"]
    if int(v["nb_read_frames"]) != count or Fraction(v["avg_frame_rate"]) != fps:
        raise ValueError("Encoded frame count or FPS mismatch")
    if audio and abs(float(streams["audio"]["duration"]) - count / float(fps)) > max(
        0.03, 1 / float(fps)
    ):
        raise ValueError("Audio duration mismatch")
    print(f"{count} frames at {fps} fps, {v['width']}x{v['height']}, {count / float(fps):.3f}s")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("frames", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--first", type=int, default=1)
    p.add_argument("--last", type=int, required=True)
    p.add_argument("--audio", type=Path, help="Timeline mix beginning at scene frame 1")
    args = p.parse_args()
    if args.output.exists() or args.output.suffix.lower() != ".mp4":
        p.error("Choose an unused .mp4 path")
    fps = verify(args.frames, args.first, args.last)
    count = args.last - args.first + 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as td:
        tmp = Path(td).resolve() / "preview.mp4"
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-framerate",
            str(fps),
            "-start_number",
            str(args.first),
            "-i",
            str(args.frames.resolve() / "%06d.png"),
        ]
        if args.audio:
            cmd += [
                "-ss",
                str((args.first - 1) / float(fps)),
                "-i",
                str(args.audio.resolve()),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-af",
                "apad",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]
        cmd += [
            "-t",
            str(count / float(fps)),
            "-vf",
            "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "16",
            "-movflags",
            "+faststart",
            str(tmp),
        ]
        subprocess.run(cmd, check=True)
        probe(tmp, count, fps, args.audio)
        tmp.replace(args.output)


if __name__ == "__main__":
    main()
