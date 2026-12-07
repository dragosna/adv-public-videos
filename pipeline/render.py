"""Render an episode: ElevenLabs voice per scene -> scene timing -> recorded animation -> mixed MP4.

Usage: python pipeline/render.py episodes/10-avalanches
Env: ELEVENLABS_API_KEY (optional: without it the video is rendered silent),
     ELEVENLABS_VOICE_ID (default: George), ELEVENLABS_MODEL (default: eleven_multilingual_v2)
Output: docs/media/<slug>.mp4
"""
import asyncio, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request
from pathlib import Path
from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
VOICE = os.environ.get("ELEVENLABS_VOICE_ID") or "TX3LPaxmHKxFdv7VOQHJ"  # Liam
MUSIC_VOLUME = float(os.environ.get("MUSIC_VOLUME") or 0.10)  # 10% under the voice
DEFAULT_MUSIC = "Warm, modern instrumental background for an outdoor adventure explainer: soft lo-fi beat, light acoustic guitar and airy synth pads, positive and curious, steady medium tempo, no vocals, no big drops."
MODEL = os.environ.get("ELEVENLABS_MODEL") or "eleven_multilingual_v2"
LEAD = 0.5   # seconds after a scene starts before its voice line begins
TAIL = 0.7   # breathing room after the voice line ends

def sh(*a):
    return subprocess.run(a, check=True, capture_output=True, text=True).stdout.strip()

def duration(path):
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)))

def tts(text, out, voice=None):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        return None
    v = voice or {}
    settings = {"stability": v.get("stability", 0.6), "similarity_boost": v.get("similarity_boost", 0.75),
                "style": v.get("style", 0.0), "use_speaker_boost": True, "speed": v.get("speed", 1.0)}
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{v.get('id', VOICE)}?output_format=mp3_44100_128",
        data=json.dumps({"text": text, "model_id": MODEL, "voice_settings": settings}).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=120) as r:
        out.write_bytes(r.read())
    return out

def gen_music(prompt, seconds, out):
    """Generate an instrumental bed with ElevenLabs Music. Returns path or None."""
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        return None
    body = {"prompt": prompt, "music_length_ms": int(seconds * 1000) + 2000, "force_instrumental": True}
    for attempt in (body, {k: v for k, v in body.items() if k != "force_instrumental"}):
        req = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128",
            data=json.dumps(attempt).encode(),
            headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                out.write_bytes(r.read())
            return out
        except urllib.error.HTTPError as e:
            print(f"music generation failed ({e.code}): {e.read()[:300]!r}")
            if e.code != 422:
                break
    return None

async def record(html, workdir, total):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 720, "height": 1280},
                                  record_video_dir=str(workdir), record_video_size={"width": 720, "height": 1280})
        pg = await ctx.new_page()
        await pg.goto(html.as_uri())
        await pg.wait_for_timeout(2500)  # fonts load
        await pg.click("#gate")
        await pg.wait_for_timeout(int(total * 1000) + 1200)
        await ctx.close(); await b.close()
    return next(Path(workdir).glob("*.webm"))

def play_start(webm, tmp):
    """Find the moment the yellow play button disappears (= animation start)."""
    fdir = tmp / "frames"; fdir.mkdir()
    sh("ffmpeg", "-v", "error", "-y", "-i", str(webm), "-t", "10", "-vf", "fps=50,crop=200:200:260:440", str(fdir / "f_%04d.png"))
    prev = None
    for i, f in enumerate(sorted(fdir.glob("*.png"))):
        im = Image.open(f).convert("RGB")
        y = sum(1 for r, g, b in im.getdata() if r > 200 and g > 150 and b < 80)
        if prev is not None and prev > 2000 and y < 2000:
            return i * 0.02 + 0.02
        prev = y
    raise RuntimeError("could not find play start in recording")

def main(ep_dir):
    ep_dir = Path(ep_dir).resolve()
    ep = json.loads((ep_dir / "episode.json").read_text())
    if ep.get("kind") == "overlay":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from overlay import render_overlay
        return render_overlay(ep_dir, ep)
    src = (ep_dir / "index.html").read_text()
    base = [int(x) for x in re.findall(r'data-dur="(\d+(?:\.\d+)?)"', src)]
    lines = ep["voiceover"]
    if len(lines) != len(base):
        sys.exit(f"{ep_dir.name}: {len(base)} scenes but {len(lines)} voiceover lines")
    tmp = Path(tempfile.mkdtemp())
    clips, durs = [], []
    for i, (text, d) in enumerate(zip(lines, base)):
        clip = tts(text, tmp / f"vo_{i}.mp3", ep.get("voice"))
        if clip:
            need = LEAD + duration(clip) + ep.get("tail", TAIL)
            d = max(d, round(need + 0.05, 2))
        clips.append(clip); durs.append(d)
    it = iter(durs)
    page = re.sub(r'data-dur="\d+(?:\.\d+)?"', lambda m: f'data-dur="{next(it)}"', src)
    page = re.sub(r"About \d+ seconds", f"About {round(sum(durs))} seconds", page)
    html = tmp / "page.html"; html.write_text(page)
    total = sum(durs)
    webm = asyncio.run(record(html, tmp / "rec", total))
    start = play_start(webm, tmp)
    out = ROOT / "docs" / "media" / f"{ep['slug']}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = "fps=30,scale=1080:1920:flags=lanczos,format=yuv420p"
    vargs = ["-ss", f"{start:.2f}", "-t", f"{total:.2f}", "-i", str(webm)]
    if any(clips):
        inputs, filt, t = [], [], 0.0
        for i, (c, d) in enumerate(zip(clips, durs)):
            if c:
                inputs += ["-i", str(c)]
                n = len(inputs) // 2
                ms = int((t + LEAD) * 1000)
                filt.append(f"[{n}:a]adelay={ms}|{ms},apad=whole_dur={total}[a{n}]")
            t += d
        labels = "".join(f"[a{k}]" for k in range(1, len(inputs) // 2 + 1))
        mix = f"{labels}amix=inputs={len(inputs)//2}:normalize=0[vo]"
        music = ep_dir / "music.mp3"
        if not music.exists() and (ROOT / "music" / "bed.mp3").exists():
            music = ROOT / "music" / "bed.mp3"
        if not music.exists():
            gen_music(ep.get("music") or DEFAULT_MUSIC, total, ep_dir / "music.mp3")
            music = ep_dir / "music.mp3"
        if music.exists():
            inputs += ["-stream_loop", "-1", "-i", str(music)]
            mi = sum(1 for x in inputs if x == "-i")  # index of music input
            filt.append(mix.replace("[vo]", "[vo0]"))
            filt.append(f"[{mi}:a]volume={ep.get('music_volume', MUSIC_VOLUME)},atrim=0:{total},afade=t=in:st=0:d=1.5,afade=t=out:st={total-2.5}:d=2.5[bed]")
            filt.append("[vo0][bed]amix=inputs=2:normalize=0[vo]")
        else:
            filt.append(mix)
        sh("ffmpeg", "-v", "error", "-y", *vargs, *inputs, "-filter_complex", ";".join(filt),
           "-map", "0:v", "-map", "[vo]", "-vf", vf, "-c:v", "libx264", "-crf", "20", "-preset", "medium",
           "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.2f}", "-movflags", "+faststart", str(out))
    else:
        sh("ffmpeg", "-v", "error", "-y", *vargs, "-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=44100:cl=stereo",
           "-map", "0:v", "-map", "1:a", "-vf", vf, "-c:v", "libx264", "-crf", "20", "-preset", "medium",
           "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(out))
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{out.relative_to(ROOT)}  {total:.1f}s  voice={'yes' if any(clips) else 'no'}")

if __name__ == "__main__":
    for d in sys.argv[1:]:
        main(d)
