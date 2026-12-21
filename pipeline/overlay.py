"""Render an 'overlay' episode: a real video clip + animated brand overlay + ElevenLabs voice + music.

episode.json: kind=overlay, cues=[{id, vo, min_start?}], gap, start, tail, voice, music, music_volume,
source_volume, fill (text replacements for overlay.tpl.html). Files: base.mp4, overlay.tpl.html.
The clip plays once; if the voiceover runs longer, the last frame holds with a slow zoom.
"""
import asyncio, json, os, shutil, tempfile
from pathlib import Path
from playwright.async_api import async_playwright
import render as R

FPS = 30

def timeline(ep, clips):
    t = ep.get("start", 0.35); starts = {}
    for c, clip in zip(ep["cues"], clips):
        t = max(t, c.get("min_start", 0))
        starts[c["id"]] = round(t, 3)
        t += (R.duration(clip) if clip else max(1.2, len(c["vo"].split()) / 2.6)) + ep.get("gap", 0.25)
    total = round(t + ep.get("tail", 1.8), 2)
    starts["total"] = total
    return starts, total

async def overlay_frames(html, out_dir, total):
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1080, "height": 1920})
        await pg.goto(html.as_uri()); await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(800)
        n = int(round(total * FPS))
        for i in range(n):
            await pg.evaluate(f"render({i / FPS})")
            await pg.screenshot(path=str(out_dir / f"o_{i:05d}.png"), omit_background=True)
        await b.close()

def render_overlay(ep_dir, ep):
    if not (ep_dir / "base.mp4").exists() and ep.get("clip") and not os.environ.get("GEMINI_API_KEY"):
        (ep_dir / "clip-error.txt").write_text("GEMINI_API_KEY is not set (add it as a GitHub Actions secret)\n")
        raise SystemExit("clip generation skipped: GEMINI_API_KEY is not set")
    tmp = Path(tempfile.mkdtemp())
    clips = [R.tts(c["vo"], tmp / f"vo_{i}.mp3", ep.get("voice")) for i, c in enumerate(ep["cues"])]
    starts, total = timeline(ep, clips)
    print("timeline", starts)
    page = (ep_dir / "overlay.tpl.html").read_text().replace("__CUES__", json.dumps(starts))
    for k, v in (ep.get("fill") or {}).items():
        page = page.replace(k, v)
    html = tmp / "overlay.html"; html.write_text(page)
    (tmp / "ov").mkdir()
    asyncio.run(overlay_frames(html, tmp / "ov", total))

    base = ep_dir / "base.mp4"
    if not base.exists() and ep.get("clip"):
        import genclip
        c = ep["clip"]; err = ep_dir / "clip-error.txt"
        try:
            genclip.generate(c["prompt"], base, c.get("seconds", 12), c.get("aspect", "9:16"), c.get("resolution", "720p"), c.get("model"))
            err.unlink(missing_ok=True)
            print("clip generated:", R.duration(base), "s")
        except genclip.ClipError as e:
            err.write_text(str(e) + "\n")
            raise SystemExit(f"clip generation failed: {e}")
    blen = float(ep.get("clip_end") or R.duration(base))
    hold = max(0.0, total - blen)
    music = ep_dir / "music.mp3"
    if not music.exists():
        R.gen_music(ep.get("music") or R.DEFAULT_MUSIC, total, music)
    z = 0.07 / max(hold, 1)
    zt = f"{z}*max(0,t-{blen:.2f})"
    if ep.get("loop"):  # ping-pong a short stretch (e.g. a wave) while the voiceover runs on
        a0, a1 = ep["loop"]; n = int(round((a1 - a0) * FPS)) * 2
        head = (f"[0:v]fps={FPS},split[s0][s1];[s0]trim=0:{blen},setpts=PTS-STARTPTS[h];"
                f"[s1]trim={a0}:{a1},setpts=PTS-STARTPTS,split[f][r0];[r0]reverse[r];[f][r]concat=n=2:v=1:a=0,"
                f"loop=loop={int(hold / (2 * (a1 - a0))) + 2}:size={n}:start=0[pp];[h][pp]concat=n=2:v=1:a=0,trim=0:{total + 0.5},")
    elif ep.get("freeze_at") is not None:  # end on a chosen still from the clip (short crossfade into it)
        ft = float(ep["freeze_at"]); xf = 0.35
        head = (f"[0:v]fps={FPS},split[s0][s1];[s0]trim=0:{blen},setpts=PTS-STARTPTS[h];"
                f"[s1]trim={ft}:{ft + 0.5},setpts=PTS-STARTPTS,select='eq(n,0)',"
                f"tpad=stop_mode=clone:stop_duration={hold + 1.5:.2f},fps={FPS}[fz];"
                f"[h][fz]xfade=transition=fade:duration={xf}:offset={blen - xf:.2f},")
    else:
        head = f"[0:v]fps={FPS},tpad=stop_mode=clone:stop_duration={hold + 0.5:.2f},"
    vf = (head + f"scale=w='trunc(2160*(1+{zt})/2)*2':h='trunc(3840*(1+{zt})/2)*2':eval=frame:flags=lanczos,"
          f"crop=2160:3840:'(iw-2160)/2':'(ih-3840)/2',scale=1080:1920:flags=lanczos,setsar=1[bg];"
          f"[1:v]format=rgba[ov];[bg][ov]overlay=0:0:format=auto,format=yuv420p[v]")
    inputs = ["-i", str(base), "-framerate", str(FPS), "-i", str(tmp / "ov" / "o_%05d.png")]
    a = [f"[0:a]volume={ep.get('source_volume', 0.5)},atrim=0:{blen},afade=t=out:st={blen - 0.6}:d=0.6,apad=whole_dur={total}[src]"]; mix = ["[src]"]
    for i, (c, clip) in enumerate(zip(ep["cues"], clips)):
        if clip:
            inputs += ["-i", str(clip)]; n = inputs.count("-i") - 1
            ms = int(starts[c["id"]] * 1000)
            a.append(f"[{n}:a]adelay={ms}|{ms},apad=whole_dur={total}[v{i}]"); mix.append(f"[v{i}]")
    if music.exists():
        inputs += ["-stream_loop", "-1", "-i", str(music)]; n = inputs.count("-i") - 1
        a.append(f"[{n}:a]volume={ep.get('music_volume', 0.10)},atrim=0:{total},afade=t=in:st=0:d=1,"
                 f"afade=t=out:st={total - 2.5}:d=2.5[bed]"); mix.append("[bed]")
    a.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0,alimiter=limit=0.95[aout]")
    out = R.ROOT / "docs" / "media" / f"{ep['slug']}.mp4"; out.parent.mkdir(parents=True, exist_ok=True)
    R.sh("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", vf + ";" + ";".join(a),
         "-map", "[v]", "-map", "[aout]", "-t", f"{total:.2f}", "-c:v", "libx264", "-crf", "19", "-preset", "medium",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out))
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{out.relative_to(R.ROOT)}  {total:.1f}s  voice={'yes' if any(clips) else 'no'}")
