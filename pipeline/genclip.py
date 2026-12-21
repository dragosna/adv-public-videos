"""Generate a video clip with Google's video model (Gemini API, Interactions API) and save it as MP4.

Veo 3.1 Preview was removed from the Gemini API on 2026-10-22; the Gemini-API-key route for Google video
is now Gemini Omni Flash. Needs env GEMINI_API_KEY. Costs money per second of video: never retried automatically.
"""
import base64, json, os, sys, time, urllib.error, urllib.request
from pathlib import Path

BASE = "https://generativelanguage.googleapis.com/v1beta"
MODEL = os.environ.get("GOOGLE_VIDEO_MODEL") or "gemini-omni-1.2-flash"

class ClipError(Exception):
    pass

def _req(url, body=None, timeout=900):
    key = os.environ["GEMINI_API_KEY"]
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                               headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise ClipError(f"HTTP {e.code}: {e.read()[:1500].decode('utf-8', 'replace')}")

def _find_video(o):
    if isinstance(o, dict):
        if o.get("type") == "video" and (o.get("data") or o.get("uri")):
            return o
        for v in o.values():
            f = _find_video(v)
            if f:
                return f
    elif isinstance(o, list):
        for v in o:
            f = _find_video(v)
            if f:
                return f
    return None

def generate(prompt, out, seconds=12, aspect="9:16", resolution="720p", model=None):
    if not os.environ.get("GEMINI_API_KEY"):
        raise ClipError("GEMINI_API_KEY is not set (add it as a GitHub Actions secret)")
    body = {"model": model or MODEL, "input": prompt,
            "response_format": {"type": "video", "aspect_ratio": aspect, "duration": f"{int(seconds)}s", "resolution": resolution}}
    res = json.loads(_req(f"{BASE}/interactions", body))
    vid = _find_video(res)
    t0 = time.time()
    while not vid and res.get("id") and str(res.get("status", "")).lower() not in ("failed", "cancelled", "canceled") and time.time() - t0 < 900:
        time.sleep(10)
        res = json.loads(_req(f"{BASE}/interactions/{res['id']}", timeout=120))
        vid = _find_video(res)
    if not vid:
        slim = json.dumps(res)[:1500]
        raise ClipError(f"no video in response: {slim}")
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    if vid.get("data"):
        out.write_bytes(base64.b64decode(vid["data"]))
    else:
        out.write_bytes(_req(vid["uri"], timeout=600))
    return out

if __name__ == "__main__":
    spec = json.loads(Path(sys.argv[1]).read_text())
    print(generate(spec["prompt"], sys.argv[2], spec.get("seconds", 12)))
