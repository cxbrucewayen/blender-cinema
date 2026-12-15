"""Exercise timing, recovery, device isolation and media integrity."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

SKILL = Path(__file__).resolve().parents[1] / "skills" / "blender-cinema"
sys.path.insert(0, str(SKILL / "scripts"))
import assemble
import cues
import render


class Timing(unittest.TestCase):
    def test_fractional_grid(self):
        fps = Fraction(24000, 1001)
        events = list(cues.grid(900, Fraction(127), Fraction(1, 4), 3))
        for i, (t, kind, _) in enumerate(events):
            self.assertEqual(t, Fraction(1, 4) + Fraction(i * 60, 127))
            self.assertLessEqual(abs(cues.frame_at(t, fps) - 1 - t * fps), Fraction(1, 2))
            self.assertEqual(kind == "bar", i % 3 == 0)

    def test_frames(self):
        self.assertEqual(render.parse_frames("7,2-4,4", 2, 7), [2, 3, 4, 7])
        for invalid in ["0", "10", "7-3", "1,,3"]:
            with self.assertRaises(ValueError):
                render.parse_frames(invalid, 1, 9)

    def test_attack_separation(self):
        events = list(cues.transients([-62] * 10 + [-12, -10, -15] + [-61] * 10 + [-9]))
        self.assertEqual([float(e[0]) for e in events], [0.2, 0.46])

    def test_one_device(self):
        ns = SimpleNamespace
        devices = [
            ns(id=i, name=str(i), type=kind, use=True)
            for i, kind in enumerate(["CPU", "CUDA", "OPTIX", "OPTIX"])
        ]
        prefs = ns(devices=devices, refresh_devices=lambda: None)
        bpy = ns(context=ns(preferences=ns(addons={"cycles": ns(preferences=prefs)})))
        scene = ns(render=ns(), cycles=ns())
        self.assertEqual(render.set_device(bpy, scene, "OPTIX", 1), "3")
        self.assertEqual([d.use for d in devices], [False, False, False, True])
        with self.assertRaises(RuntimeError):
            render.set_device(bpy, scene, "OPTIX", 2)


class Receipts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.config = {"fps": 24, "revision": "A"}
        render.prepare(self.out, self.config)

    def add_receipt(self, n):
        img = self.out / f"{n:06d}.png"
        record = {"frame": n, "sha256": render.digest(img)}
        img.with_suffix(".json").write_text(json.dumps(record), encoding="utf8")

    def test_client_only(self):
        policy = self.out / "execution.json"
        render.check_execution(policy)
        policy.write_text('{"mode":"remote-only"}', encoding="utf8")
        with self.assertRaises(RuntimeError):
            render.check_execution(policy)
        policy.write_text('{"mode":"local"}', encoding="utf8")
        render.check_execution(policy)

    def test_reject_stale(self):
        render.prepare(self.out, self.config)
        with self.assertRaises(ValueError):
            render.prepare(self.out, dict(self.config, revision="B"))

    def test_corruption_and_gaps(self):
        f = self.out / "000001.png"
        f.write_bytes(b"one")
        self.add_receipt(1)
        self.assertEqual(assemble.verify(self.out, 1, 1), 24)
        with self.assertRaises(FileNotFoundError):
            assemble.verify(self.out, 1, 2)
        f.write_bytes(b"altered")
        with self.assertRaises(ValueError):
            assemble.verify(self.out, 1, 1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Requires FFmpeg")
    def test_assemble_with_sound(self):
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                "color=size=32x32:rate=24",
                "-frames:v",
                "12",
                str(self.out / "%06d.png"),
            ],
            check=True,
        )
        for i in range(1, 13):
            self.add_receipt(i)
        track = self.out / "mix.wav"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1", str(track)],
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                str(SKILL / "scripts" / "assemble.py"),
                str(self.out),
                str(self.out / "review.mp4"),
                "--first",
                "3",
                "--last",
                "11",
                "--audio",
                str(track),
            ],
            check=True,
        )
        self.assertTrue((self.out / "review.mp4").stat().st_size > 0)


if __name__ == "__main__":
    unittest.main()
