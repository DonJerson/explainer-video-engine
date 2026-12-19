"""Run from any directory with Python, Pillow, FFmpeg and FFprobe."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import editorial


class EditorialTests(unittest.TestCase):
    def test_sequence(self):
        shot = dict(id="dig", label=["excavate"], frames=2, global_frames=[0, 2])
        sheet = dict(shots=[shot])
        shots, count = editorial.plan(sheet, Path("plates"))
        self.assertEqual(count, 2)
        self.assertEqual(shots[0][2][-1], Path("plates/excavate/0002.png"))
        with self.assertRaises(ValueError):
            editorial.plan(sheet, Path("plates"), {"dig": []})
        shot["global_frames"] = [1, 3]
        with self.assertRaises(ValueError):
            editorial.plan(sheet, Path("plates"))

    def test_exports(self):
        with tempfile.TemporaryDirectory(prefix="engine test ") as tmp:
            root = Path(tmp)
            plates, titles = root / "frames", root / "titles"
            plates.mkdir()
            titles.mkdir()
            cues = [dict(text="Dig here", starts=[0, .25], end=.5)]
            self.assertEqual(editorial.active_word(6, cues, 24), (0, 1))
            for i in range(12):
                name = f"{i:04d}.png"
                Image.new("RGB", (180, 320), "navy").save(plates / name)
                key = editorial.active_word(i, cues, 24)
                editorial.caption_layer(*key, False, 180, cues).save(titles / name)
            audio = root / "sound.wav"
            with wave.open(str(audio), "wb") as track:
                track.setparams((1, 2, 48000, 0, "NONE", "NONE"))
                track.writeframes(bytes(48000))
            frames = []
            for mode in ("clean", "captioned"):
                target = root / (mode + ".mp4")
                editorial.mux("ffmpeg", plates, audio, target, fps=24, title="Demo",
                              typeset=titles if mode == "captioned" else None)
                streams = json.loads(subprocess.check_output([
                    "ffprobe", "-v", "error", "-show_streams", "-of", "json", target]))["streams"]
                self.assertEqual([s["codec_type"] for s in streams], ["video", "audio"])
                self.assertEqual(int(streams[0]["nb_frames"]), 12)
                frames.append(subprocess.check_output([
                    "ffmpeg", "-v", "error", "-i", target, "-frames:v", "1",
                    "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]))
            self.assertNotEqual(*frames)


if __name__ == "__main__":
    unittest.main()
