import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from plan import build


class TimingTests(unittest.TestCase):
    def test_reference(self):
        edit = build()
        self.assertEqual((edit["width"], edit["height"]), (1080, 1440))
        self.assertEqual((edit["fps"], edit["frames"]), (60, 1172))
        self.assertEqual(len(edit["shots"]), 22)
        self.assertEqual(len(edit["media"]), 8)
        starts = {s["id"]: s["start"] for s in edit["shots"]}
        self.assertEqual(starts["portal"], 144)
        self.assertEqual(starts["hero"], 492)
        self.assertEqual(starts["sign"], 1052)

    def test_retiming(self):
        for fps in (24, 25, 30, 50, 60, 120):
            for seconds in (10, 12, 19.5, 30):
                edit = build(seconds, fps, seconds * 0.4, hits=[5.47, 6.03, 7.85])
                cursor = 0
                for s in edit["shots"]:
                    self.assertEqual(s["start"], cursor)
                    self.assertGreaterEqual(s["end"] - cursor, 2)
                    if s["id"] == "hero":
                        self.assertEqual(cursor, round(seconds * 0.4 * fps))
                    cursor = s["end"]
                self.assertEqual(cursor, round(seconds * fps))

    def test_snap_and_continuity(self):
        edit = build(12, 30, 4.8, hits=[5.46])
        shots = {s["id"]: s for s in edit["shots"]}
        self.assertEqual(shots["charge"]["start"], 164)
        for first, second in [("portal", "bridge"), ("hero", "charge"), ("last-charge", "resolve")]:
            left, right = shots[first], shots[second]
            self.assertEqual(left["media"], right["media"])
            self.assertEqual(right["offset"], (left["end"] - left["start"]) / 30)

    def test_invalid_inputs(self):
        for args in [dict(fps=0), dict(seconds=2), dict(width=721), dict(drop=0), dict(hits=[45])]:
            with self.assertRaises(ValueError):
                build(**args)

    def test_cli_preserves_existing_project(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "edit"
            cmd = [sys.executable, str(ROOT / "scripts/plan.py"), str(target)]
            subprocess.run(cmd, check=True, capture_output=True)
            with (target / "shots.csv").open(encoding="utf8", newline="") as source:
                rows = list(csv.DictReader(source))
            self.assertEqual(len(rows), 22)
            self.assertEqual(rows[-1]["out_exclusive"], "1172")
            manifest = target / "edit.json"
            manifest.write_text("preserve", encoding="utf8")
            result = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(manifest.read_text(encoding="utf8"), "preserve")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class RenderTests(unittest.TestCase):
    def test_render(self):
        from render import render
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def synth(source, path):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source,
                                "-threads", "2", str(root / path)], check=True)

            synth("testsrc2=size=216x384:rate=30:duration=3", "take.mp4")
            synth("color=black:s=216x384:r=30:d=3,drawbox=x=50:y=40:w=100:h=300:color=white:t=fill",
                  "matte.mp4")
            synth("anullsrc=r=48000:cl=stereo:d=2", "silence.wav")
            edit = build(8, 30, 3.4, 1080, 1920)
            for media in edit["media"].values():
                media["path"] = "take.mp4"
            edit.update(audio="silence.wav", title="DAY 04|GRINDER", credit="MILL")
            edit["media"]["front"]["mask"] = "matte.mp4"
            dest = root / "result.mp4"
            render(edit, root, dest, 180)
            probe = subprocess.check_output([
                "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", str(dest)
            ])
            video, audio = json.loads(probe)["streams"]
            self.assertEqual((video["codec_name"], audio["codec_name"]), ("h264", "aac"))
            self.assertEqual((video["width"], video["height"]), (180, 320))
            self.assertEqual(int(video["nb_read_frames"]), edit["frames"])
            self.assertAlmostEqual(float(audio["duration"]), 8, delta=0.04)
            with self.assertRaises(ValueError):
                render(edit, root, dest, 180)
            edit["shots"][1]["start"] += 1
            with self.assertRaises(ValueError):
                render(edit, root, root / "invalid.mp4", 180)


if __name__ == "__main__":
    unittest.main()
