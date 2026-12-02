---
name: adventure-explained
description: Make, render and post a new "Adventure Explained" Reel for @get.adventour (animated 9:16 explainer with ElevenLabs voice and music). Use when asked for a new episode, a new part of a series, a re-render, or to post an approved episode to Instagram or TikTok.
---

# Adventure Explained: episode workflow

Goal of every episode: grow followers (saves and shares), bring customers to getadventour.com, and attract guides.
The winning format (Nov 2026 data): animated safety explainers in numbered multi-part series, posted on consecutive days.
The ice axe series reached 6k, 14k and 3k vs about 200 to 700 for other posts.

## 1. Pick the number and topic
- Episodes are numbered in order. Look at `episodes/` for the highest number and use the next one.
  A series keeps one number with parts: `11-1-offpiste`, `11-2-mountaineering`.
- Folder name: `<number>[-<part>]-<slug>`, lowercase, e.g. `12-crevasse-rescue` or `13-1-via-ferrata`.
- Prefer winter topics Dec to Mar (ski touring, ice climbing, avalanches, snowshoeing, winter hiking),
  canyoning, via ferrata and caving Apr to Oct. Practical safety and "how it works" beats history and lists.

## 2. Write the page: `episodes/<slug>/index.html`
- Copy the closest existing episode's `index.html` and change only the scenes. Keep the shared chrome:
  logo top left, `ADVENTURE EXPLAINED <b>NN</b>` top right, `@GET.ADVENTOUR` bottom left, snow, mountain line,
  the `#gate` play button (the renderer clicks it) and the end card with the logo and getadventour.com.
- 7 to 9 scenes, each a `<section class="scene" data-dur="N">`. First scene is the hook (a number, a contrast,
  or a scary truth, readable in 1.5 s). Last scene is the end card ("Learn it with a certified guide").
- Each scene: a chip label (`.chip`, short, caps), a two-line `h2` with ONE key phrase in `.hl` (yellow),
  optional `.sub` line, and an animated SVG drawing or `.rows` list. Colors: dark green background,
  mint `#7dcfbd`, yellow `#f9b91c`, white lines. Font: Inter.
- English only, second person ("you"), no agency clichés. Facts must be accurate and widely accepted;
  if unsure, leave it out.
- Check it renders: screenshot each scene at 540x960 with Playwright and look for overlaps.

## 3. Write `episodes/<slug>/episode.json`
```json
{
  "number": "12",
  "slug": "12-crevasse-rescue",
  "title": "Crevasse rescue, explained",
  "voiceover": ["one line per scene, same order, same count as the sections"],
  "music": "Instrumental prompt for ElevenLabs Music, different style every episode, no vocals",
  "caption": "Hook line with emoji\n\nQuestion for comments 👇\n📌 Save line\n\n👉 CTA to getadventour.com (link in bio)\n\nAdventure Explained 12\n\n#getadventour #adventour + 10 to 13 topic tags"
}
```
- Voiceover: short spoken sentences, about 2.5 words per second, write numbers as words,
  say the site as "get adventour dot com". Scene length stretches automatically to fit the line.
- Caption: 4 to 8 emoji, 12 to 15 hashtags, a comment question, a save prompt. For series say "Part X of Y".
  Every few episodes add a guide CTA: "Are you a guide? List your tours free on getadventour.com".

## 4. Render (automatic)
Push to `main`. `.github/workflows/render.yml` runs `pipeline/render.py`:
ElevenLabs voice (Liam, `TX3LPaxmHKxFdv7VOQHJ`, stability 0.6, style 0) per scene, ElevenLabs Music track
saved to `episodes/<slug>/music.mp3` and mixed at 10%, animation recorded, MP4 committed to `docs/media/<slug>.mp4`.
To change the music, delete `music.mp3` and push. To change the voice for all, set the repo variable
`ELEVENLABS_VOICE_ID`. Wait for the run to finish, pull, and send the MP4 to the user.

## 5. Approval, then post
- Never post a Reel without the user's explicit approval of that video and caption.
- Instagram (Windsor connector `instagram`, account `17841475628557482`): action `create_video_post` with
  `video_url` = `https://dragosna.github.io/adv-public-videos/media/<slug>.mp4`, the caption,
  `is_ai_generated: true`, `share_to_feed: true`. Posts go live immediately, so run it at the posting time (19:00 Bucharest).
- TikTok (`tiktok_organic`): needs the video-publishing scope and Windsor's verified domains; until approved,
  posts are private or refused, so the user uploads the MP4 manually with a trending sound.
- After posting, add the row to the project log `claude/content-log.md`, then read insights after 24 h and 7 days
  (Windsor `get_data`, fields `media_reach`, `media_saved`, `media_shares`, `media_views`, `media_like_count`).

## The Book of Strangers videos
Same pipeline, different look. Source of truth is `bos/episodes/<slug>.json` (scenes with `type` hook, question,
lines, statement or end, each with its `vo` line). Run `python bos/build.py` to generate
`episodes/<slug>/index.html` + `episode.json` from `bos/template.html`, then push to render.
Voice: Brian (`nPczCjzI2devNBz1zQrb`), stability 0.45, style 0.35, speed 0.88. Music: deep ambient, 12%.
Never present invented answers as real submissions: example lines use "Maybe yours is…" framing until real,
consented answers from the site can be quoted.
