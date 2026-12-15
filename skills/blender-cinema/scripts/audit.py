"""Read a trusted .blend and report external files, pacing and camera cuts."""

import argparse
import json
import sys
from pathlib import Path


def audit(bpy):
    scene = bpy.context.scene
    r = scene.render
    paths = sorted({p for p in bpy.utils.blend_paths(absolute=True, packed=True) if p})
    unchecked = [p for p in paths if any(token in p for token in ("<UDIM>", "<UVTILE>", "#"))]
    missing = [p for p in paths if p not in unchecked and not Path(p).exists()]
    cuts = [
        {"frame": mark.frame, "camera": mark.camera.name}
        for mark in scene.timeline_markers
        if mark.camera
    ]
    return {
        "blender": bpy.app.version_string,
        "scene": scene.name,
        "first": scene.frame_start,
        "last": scene.frame_end,
        "fps": r.fps / r.fps_base,
        "camera": scene.camera.name if scene.camera else None,
        "cuts": sorted(cuts, key=lambda row: row["frame"]),
        "resolution": [r.resolution_x, r.resolution_y],
        "percentage": r.resolution_percentage,
        "engine": r.engine,
        "view": scene.view_settings.view_transform,
        "external_count": len(paths),
        "missing": missing,
        "check_manually": unchecked,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("blend", type=Path)
    p.add_argument("report", type=Path)
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    args = p.parse_args(argv)
    import bpy

    bpy.ops.wm.open_mainfile(
        filepath=str(args.blend.resolve(strict=True)), load_ui=False, use_scripts=False
    )
    report = audit(bpy)
    with args.report.open("x", encoding="utf8") as fp:
        json.dump(report, fp, indent=2, ensure_ascii=False)
    print(f"Missing: {len(report['missing'])}. Check manually: {len(report['check_manually'])}.")
    if report["missing"] or not (report["camera"] or report["cuts"]):
        raise ValueError(f"Review dependencies and camera in {args.report}")


if __name__ == "__main__":
    main()
