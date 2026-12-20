"""Voiceover only: voice/<name>.json -> docs/audio/<name>.mp3 (all lines, with pauses) + one MP3 per line.

voice/<name>.json: {"voice": {...same as episodes...}, "gap": 0.35, "lines": ["...", "..."]}
Usage: python pipeline/voice.py voice/promo-ice-climbing-gift.json
"""
import json, sys, tempfile
from pathlib import Path
import render as R

def main(src):
    src = Path(src).resolve(); spec = json.loads(src.read_text())
    out = R.ROOT / "docs" / "audio"; out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp()); gap = spec.get("gap", 0.35)
    parts = []
    for i, line in enumerate(spec["lines"]):
        clip = R.tts(line, out / f"{src.stem}-{i + 1}.mp3", spec.get("voice"))
        if not clip:
            sys.exit("ELEVENLABS_API_KEY is not set")
        parts.append(clip); print(f"line {i + 1}: {R.duration(clip):.2f}s")
    inputs, filt = [], []
    for i, p in enumerate(parts):
        inputs += ["-i", str(p)]
        filt.append(f"[{i}:a]aresample=44100,apad=pad_dur={gap if i < len(parts) - 1 else 0}[a{i}]")
    filt.append("".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1[o]")
    full = out / f"{src.stem}.mp3"
    R.sh("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[o]", "-b:a", "192k", str(full))
    print(f"{full.relative_to(R.ROOT)}  {R.duration(full):.2f}s")

if __name__ == "__main__":
    for s in sys.argv[1:]:
        main(s)
