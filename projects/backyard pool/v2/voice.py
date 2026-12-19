"""Render local scratch narration with Windows SAPI and pywin32."""
import re
import wave
from pathlib import Path
from win32com.client import Dispatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/v2/voice"


def main():
    script = (ROOT / "docs/concrete-boat-v2.md").read_text(encoding="utf-8")
    rows = re.findall(r"^\| (\d+):(\d+).(\d+):(\d+) \| ([^|]+) \|", script, re.M)
    if len(rows) != 25:
        raise ValueError("Expected 25 narration cues")
    OUT.mkdir(parents=True, exist_ok=True)
    speaker = Dispatch("SAPI.SpVoice")
    speaker.Voice = speaker.GetVoices("Name=Microsoft Zira Desktop").Item(0)
    total = 0
    for i, (m, s, mm, ss, line) in enumerate(rows, 1):
        slot = 60 * (int(mm) - int(m)) + int(ss) - int(s)
        path = OUT / f"{i:02}.wav"
        rate = 0
        stream = Dispatch("SAPI.SpFileStream")
        stream.Format.Type = 22  # 22.05 kHz mono PCM16
        stream.Open(str(path), 3)
        try:
            speaker.AudioOutputStream = stream
            speaker.Rate = rate
            speaker.Speak(line, 16)
        finally:
            stream.Close()
        with wave.open(str(path)) as audio:
            duration = audio.getnframes() / audio.getframerate()
        total += duration
        print(f"{i:02} {duration:.2f}/{slot}s rate {rate}")
    print(f"Total {total:.2f}s")


if __name__ == "__main__":
    main()
