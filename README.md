# Earth Unpaused

**Real Earth. One change. Press play.**

A YouTube channel of simulations on the real map, ready to launch, and the studio that makes its videos.

## Start here

1. Open [`channel/LAUNCH_CHECKLIST.md`](channel/LAUNCH_CHECKLIST.md) and do it top to bottom. Verification comes first because it can take a day.
2. Paste the names, texts and settings from [`channel/CHANNEL_KIT.md`](channel/CHANNEL_KIT.md).
3. Publish video 1 with [`episodes/001-zombie-outbreak/UPLOAD.md`](episodes/001-zombie-outbreak/UPLOAD.md).
4. Follow [`channel/14_DAY_PLAN.md`](channel/14_DAY_PLAN.md) and write your numbers in [`channel/tracker.csv`](channel/tracker.csv).

The finished videos are not in here. They were sent to you in the chat. Keep this repository **private**: it holds your plan and your unreleased scripts.

## What is where

| Folder | What it holds |
|---|---|
| `channel/` | Name, artwork, texts, launch checklist, 14-day plan, tracker |
| `episodes/SLATE.md` | What to make next, with the evidence for and against each idea |
| `episodes/001-zombie-outbreak/` | Video 1: script, scenes, thumbnails, four Shorts, upload sheet, every number re-checked in `FACTS.md` |
| `reports/` | The research report on getting monetised quickly |
| `research_notes/` | The notes behind the report |
| `data/` | The numbers behind the notes: 2,553 new channels, 1,275 simulation videos, 292 videos from a topic check |
| `studio/` | The code: maps, simulations, voice, music, rendering |

## Make the next video

The easy way: open this repository in Claude Code and say **"Make episode 2 from the slate."** `CLAUDE.md` tells it how.

By hand, on Ubuntu:

```bash
bash studio/setup.sh
```

```bash
bash episodes/001-zombie-outbreak/build_data.sh
```

```bash
for step in voice audio render script; do .venv/bin/python studio/episode.py episodes/001-zombie-outbreak $step; done
```

The second one takes about two hours, because it runs the outbreak 1,000 times. The last one makes the video, about an hour of work for a 12-minute video on four processor cores. The result is `.cache/build/001-zombie-outbreak/final.mp4`.

## Use your own voice

This is the best upgrade you can make, for viewers and for YouTube's review.

1. Open the episode's `SCRIPT.md`. It lists every line, grouped by scene.
2. Record one file per scene on your phone, reading the lines in order with a short pause between them.
3. Put the files in the episode's `voice/` folder, named after the scene (`open.m4a`, `rules.m4a`, and so on).
4. Run the `voice`, `audio` and `render` steps again. The studio cuts each recording into lines and re-times the pictures to match.

Then delete "Narrated by a synthetic voice" from the description.

## Credits

| Used for | Source | Licence |
|---|---|---|
| Where people live | Kontur Population 2023, scaled to US Census Bureau 2024 state totals | CC BY 4.0 |
| Satellite images, land cover | ESA WorldCover 2021, contains modified Copernicus Sentinel data | CC BY 4.0 |
| Terrain | Terrain Tiles on AWS (USGS, SRTM and other public sources) | Public sources |
| Roads, rivers, borders, cities | Natural Earth | Public domain |
| Temperatures | NOAA US Climate Normals 1991-2020 | Public domain |
| Narrator | Kokoro | Apache 2.0 |
| Fonts | Inter, Anton, Barlow Condensed | SIL Open Font License |
| Music and sound effects | Made by `studio/score.py` with the FluidR3 GM sound bank | MIT |
