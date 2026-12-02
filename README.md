# Adventour autopost

Fully automated "Adventure Explained" Reels: Claude writes the episode, GitHub renders it with an
ElevenLabs voiceover and hosts it publicly, you approve, Claude posts it through Windsor.ai.

## Flow
1. **Claude writes** `episodes/<slug>/index.html` (animation) + `episode.json` (voiceover lines, one per scene, and caption) and pushes.
2. **GitHub Actions** (`.github/workflows/render.yml`) calls ElevenLabs for each scene's line, stretches each scene to fit
   its line, records the animation, mixes voice (+ optional `music/bed.mp3`) and commits `docs/media/<slug>.mp4`.
3. **GitHub Pages** makes it public at `https://<user>.github.io/<repo>/media/<slug>.mp4`.
4. **Claude sends you the preview + caption.** You reply *approve* (or what to change).
5. **Claude posts** to Instagram via Windsor at the scheduled time (AI label on), then reads insights after 24 h and 7 days.

## One-time setup
- Repo must be **public** (free Pages + Actions).
- Settings → Pages → Deploy from branch → `main` / `docs`.
- Settings → Secrets and variables → Actions → **Secret** `ELEVENLABS_API_KEY`.
- Optional **variable** `ELEVENLABS_VOICE_ID` (default: George, `JBFqnCBsd6RMkjVDRZzb`).
- Optional: put a royalty-free track at `music/bed.mp3` (mixed quietly under the voice).

## Local render
```
pip install playwright pillow && python -m playwright install chromium
ELEVENLABS_API_KEY=... python pipeline/render.py episodes/10-avalanches
```
