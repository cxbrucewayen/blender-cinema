"""Compare matched frames across one or more render directories."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folders", type=Path, nargs="+", help="One row per version")
    p.add_argument("--frames", required=True, help="Comma-separated frame numbers")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--width", type=int, default=460)
    args = p.parse_args()
    frames = [int(n) for n in args.frames.split(",")]
    if args.output.exists() or args.width < 64:
        p.error("Use a new output path and width >= 64")
    w = args.width
    with Image.open(args.folders[0] / f"{frames[0]:06d}.png") as im:
        h = round(w * im.height / im.width)
    if (w + 12) * (h + 42) * len(frames) * len(args.folders) > 64000000:
        p.error("Split this large review sheet into batches.")
    result = Image.new(
        "RGB", ((w + 12) * len(frames) + 12, (h + 42) * len(args.folders) + 12), "#101721"
    )
    draw = ImageDraw.Draw(result)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for row, directory in enumerate(args.folders):
        for col, n in enumerate(frames):
            x, y = 12 + col * (w + 12), 12 + row * (h + 42)
            with Image.open(directory / f"{n:06d}.png") as im:
                img = ImageOps.contain(im.convert("RGB"), (w, h))
                result.paste(img, (x + (w - img.width) // 2, y + (h - img.height) // 2))
            draw.text((x, y + h + 6), f"V{row + 1:02d}  /  F{n:06d}", fill="#ffb27b", font=font)
    result.save(args.output, quality=94)


if __name__ == "__main__":
    main()
