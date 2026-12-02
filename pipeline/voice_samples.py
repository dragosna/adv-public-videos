"""Render the same line with several calm ElevenLabs voices into docs/samples/ for picking."""
import json, os, urllib.request
from pathlib import Path
VOICES = {
    "eric": "cjVigY5qzO86Huf0OWal", "will": "bIHbv24MWmeRgasZH58o", "chris": "iP95p4xoKVk53GoZ742B",
    "liam": "TX3LPaxmHKxFdv7VOQHJ", "brian": "nPczCjzI2devNBz1zQrb", "charlie": "IKne3meq5aSn9XLyUdCD",
    "sarah": "EXAVITQu4vr4xnSDxMaL", "jessica": "cgSgspJ2msm6clMCkdW9",
}
LINE = "One slope. One trigger. Here's what starts an avalanche, and what to do if it takes you."
out = Path(__file__).resolve().parent.parent / "docs" / "samples"; out.mkdir(parents=True, exist_ok=True)
key = os.environ["ELEVENLABS_API_KEY"]
for name, vid in VOICES.items():
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128",
        data=json.dumps({"text": LINE, "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.6, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True}}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            (out / f"{name}.mp3").write_bytes(r.read()); print("ok", name)
    except Exception as e:
        print("failed", name, e)
