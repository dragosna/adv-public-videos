---
name: tour-story
description: Pick and post the daily Instagram Story promoting one Adventour tour. Use for the daily story run or when asked to promote a tour in Stories.
---

# Daily tour Story

One Story per day, promoting one tour from getadventour.com.

## Pick the tour
1. Read all tours from getadventour.com: name, activity, location, dates, price, guide, photo, URL.
2. Exclude tours posted in a Story in the last 3 days (see `stories/log.json`).
3. Prefer, in order: new tours not yet promoted; tours with dates in the next 2 to 6 weeks; in-season activities
   (winter: ski touring, ice climbing, snowshoeing, winter hiking, caving; summer: canyoning, via ferrata, rafting);
   lower price or good value; tours near holidays and long weekends.
4. If nothing is new, promote an older tour that fits the season.

## Make the card
- 1080x1920 JPEG under 8 MB in `docs/stories/<date>-<tour-slug>.jpg`: tour photo filling the frame with a dark
  gradient at the bottom, Adventour logo top left, tour name, location, next date, "from <price>",
  and "Book: link in bio · getadventour.com". Same colors and font as the Reels.
- Push, then post with Windsor `instagram` action `create_story` and `image_url` =
  `https://dragosna.github.io/adv-public-videos/stories/<file>.jpg`.
- The API cannot add link stickers; mention "link in bio" on the card.

## Log
Append `{date, tour, url, reason}` to `stories/log.json`, push, and add a row to `claude/content-log.md`.
