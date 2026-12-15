"""Headless Cycles stills and frame sequences, for Blender 4.5 LTS or its bpy wheel."""

import argparse
import hashlib
import json
import os
import sys
import time
from fractions import Fraction
from pathlib import Path


def check_execution(config):
    if config.exists():
        policy = json.loads(config.read_text(encoding="utf-8-sig"))
        if policy.get("mode") == "remote-only":
            raise RuntimeError(
                "This host is for orchestration only. Run render.py on the selected worker."
            )
        if policy.get("mode") != "local":
            raise ValueError("Unknown execution mode. Check execution.json.")


def parse_frames(spec, first, last):
    result = set()
    for part in spec.split(","):
        a, sep, b = part.partition("-")
        start = int(a)
        end = int(b) if sep else start
        if not max(1, first) <= start <= end <= min(999999, last):
            raise ValueError(f"{part} outside supported scene range {first}..{last}")
        result.update(range(start, end + 1))
    return sorted(result)


def set_device(bpy, scene, backend, index):
    scene.render.engine = "CYCLES"
    if backend == "CPU":
        scene.cycles.device = "CPU"
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = backend
    prefs.refresh_devices()
    candidates = [d for d in prefs.devices if d.type == backend]
    if not 0 <= index < len(candidates):
        raise RuntimeError(f"No {backend} device #{index}. Found {[d.name for d in candidates]}")
    target = candidates[index]
    for item in prefs.devices:
        item.use = item.type == backend and item.id == target.id
    scene.cycles.device = "GPU"
    return target.name


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def prepare(out, settings):
    out.mkdir(exist_ok=True, parents=True)
    manifest = out / "render.json"
    if manifest.exists():
        if json.loads(manifest.read_text(encoding="utf8")) != settings:
            raise ValueError("Render settings or scene changed. Use a fresh directory.")
    else:
        if any(out.iterdir()):
            raise ValueError("Use an empty output directory for a new render.")
        with manifest.open("x", encoding="utf8") as fp:
            json.dump(settings, fp, indent=2)


def render_one(bpy, scene, out, frame, device):
    target = out / f"{frame:06d}.png"
    record = target.with_suffix(".json")
    if target.is_file() and record.is_file():
        try:
            saved = json.loads(record.read_text(encoding="utf8"))
        except (ValueError, OSError):
            saved = {}
        if (
            isinstance(saved, dict)
            and saved.get("frame") == frame
            and saved.get("sha256") == digest(target)
        ):
            print("Resume: verified", target.name)
            return
    scene.frame_set(frame)
    if not scene.camera:
        raise ValueError(f"Missing active camera at frame {frame}")
    temp = out / f".{frame:06d}.{os.getpid()}.png"
    scene.render.filepath = str(temp)
    start = time.monotonic()
    status = bpy.ops.render.render(write_still=True)
    elapsed = round(time.monotonic() - start, 3)
    if "FINISHED" not in status or not temp.is_file() or temp.stat().st_size < 32:
        raise RuntimeError(f"Frame {frame} failed")
    info = {"frame": frame, "device": device, "seconds": elapsed, "sha256": digest(temp)}
    temp.replace(target)
    receipt = temp.with_suffix(".json")
    receipt.write_text(json.dumps(info), encoding="utf8")
    receipt.replace(record)
    print(json.dumps(info), flush=True)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--frames", required=True, help="1,12,48 or 1-48")
    parser.add_argument(
        "--device", choices=["CPU", "CUDA", "OPTIX", "HIP", "METAL", "ONEAPI"], default="CPU"
    )
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--scale", type=int, default=50, help="percent of scene resolution")
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--revision", default="1", help="Change when external dependencies change")
    args = parser.parse_args(argv)
    if not 1 <= args.scale <= 100 or not 1 <= args.samples <= 1048576:
        parser.error("Use scale 1..100 and positive sample count up to 1048576.")
    check_execution(Path.home() / ".config" / "blender-cinema" / "execution.json")
    import bpy

    path = args.blend.resolve(strict=True)
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    if scene.render.use_multiview:
        parser.error("Use a single-view scene for PNG review.")
    frames = parse_frames(args.frames, scene.frame_start, scene.frame_end)
    device = set_device(bpy, scene, args.device.upper(), args.index)
    print("Cycles device:", device, flush=True)
    r = scene.render
    r.resolution_percentage = args.scale
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.use_file_extension = True
    scene.cycles.samples = args.samples
    settings = {
        "blend_sha256": digest(path),
        "scene": scene.name,
        "blender": bpy.app.version_string,
        "revision": args.revision,
        "backend": args.device,
        "samples": args.samples,
        "scale": args.scale,
        "fps": float(Fraction(r.fps, 1) / Fraction(r.fps_base).limit_denominator(10000)),
        "width": r.resolution_x * args.scale // 100,
        "height": r.resolution_y * args.scale // 100,
    }
    out = args.out.resolve()
    prepare(out, settings)
    for frame in frames:
        render_one(bpy, scene, out, frame, device)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
