# Earth Unpaused

A YouTube channel ("Real Earth. One change. Press play.") and the studio that makes its videos. The owner is a beginner on YouTube: write to them in plain words and give them files they can upload.

**Goal:** 1,000 subscribers and 4,000 watch hours, with the application in before 31 January 2027. From 1 February the hours double. Never promise it: about 1 in 100 steady uploaders gets 1,000 subscribers in 14 days, and no approval within 14 days was ever found. Facts and sources are in `reports/`.

**Status, 22 December 2026: the niche is being chosen. Do not build or render any video until the owner has picked one.** Read `reports/Best niche for 14 days.md` first. It found that long underdog survival stories (25 to 45 minutes, about one a day, no Shorts) beat every other niche on the owner's goal: 10 of 17 channels that did it fully reached 80% of the numbers in about three weeks, and that simulations, map videos, 12-minute videos and Shorts do poorly on it. If the owner picks it, `channel/POLICY_CHECK.md` is binding: YouTube does not pay for the same plot repeated, so every story needs its own plot, ending, pictures and music, with adult heroes only. The zombie video is a little over half rendered in `.cache/` and is paused, and so is the blackout simulation.

## Commands

```bash
bash studio/setup.sh                                                # once per machine: packages, .venv, voice model
bash episodes/001-zombie-outbreak/build_data.sh                     # map layers and simulations into .cache (about 2 hours)
.venv/bin/python studio/episode.py <episode> voice                  # narration and timeline ("voice draft" allows unfinished lines)
.venv/bin/python studio/episode.py <episode> still 95 out.jpg       # one frame at 95 s
.venv/bin/python studio/episode.py <episode> audio                  # voice + music + effects at -14 LUFS
.venv/bin/python studio/episode.py <episode> work scene1,scene2     # render some scenes; start one per core
.venv/bin/python studio/episode.py <episode> render                 # everything, then .cache/build/<episode>/final.mp4 and captions.srt
.venv/bin/python studio/episode.py <episode> script                 # SCRIPT.md and the chapter times in UPLOAD.md
.venv/bin/python episodes/001-zombie-outbreak/check_facts.py        # recompute every spoken number; exits 1 on a mismatch
```

`<episode>` is an episode folder, or a single script for a Short. Rendering is about 5 frames a second on 4 cores: roughly an hour for 12 minutes of video.

## How the studio fits together

- `geo.py`, `census.py`, `usa.py`: download and cache real data on a 5 km grid (people, elevation, land cover, roads, monthly temperature).
- `basemap.py`, `overlays.py`: turn it into map textures. `stage.py`: the 3D map camera (OpenGL). `s.frame(cam, day=..., gold=, red=, winter=, line=, ...)`.
- `ui.py`: text, counters, charts on top (Skia). `shots.py`: camera moves, city labels, flights, traffic, crowds, Shorts captions.
- `sims/`: one simulation per episode. `voice.py`, `align.py`: narrator and word timing. `score.py`: music and effects, composed in code.
- `episode.py`: an episode is `META`, `SCENES` (lines plus a draw function) and `MUSIC`. Draw functions time everything to speech: `S.on(i)` line i starts, `S.e(i)` it ends, `S.at(i, "word")` that word is said.

## Making an episode

1. **Pick from `episodes/SLATE.md`.** Re-check demand first: topics here rise and die within weeks. Take the topic, never the title.
2. **Build the simulation before the script.** Look for the surprise in the results and check what on the map causes it. If there is no surprise, change the idea.
3. **Write the script from the results.** Every number comes from the simulation or a source you opened. Extend `check_facts.py` so each one is recomputed.
4. **Different structure each time.** YouTube refuses "interchangeable" channels. New question, new shape, new music, new thumbnail layout. Video 1 is a year-long story plus a ranking, so video 2 must not be.
5. **Look at frames before rendering.** Make a contact sheet of every scene, read every label, and look for text on text. Then render, and check the finished file: length, loudness, black or frozen frames, captions.
6. **Hand over** the mp4, captions, thumbnails and an `UPLOAD.md` like episode 1's. Say plainly what nobody has checked, such as listening to it.

## House style

- First ten seconds: show the end state, then ask the question. No greeting, no logo.
- Short sentences, present tense, one idea each. The narrator is curious, never alarmed. No "insane", no "you won't believe".
- Say what is real and what is made up, in the video and in the description.
- Map colours: gold is people alive, red is the threat, ice blue is cold. Numbers top right, day top left.
- Thumbnails: one map, one bright line or shape, at most four words, readable at 160 pixels wide.
- End on a question about the viewer's own state, then one line about the next video.

## Hard rules

- **This repository may be public.** Never commit videos, voice recordings, keys or anything personal. `out/`, `.cache/`, `*.mp4`, `*.wav` and `episodes/*/voice/` are ignored; keep it that way. Send finished videos to the owner directly.
- No real person's face, name or voice in a video or thumbnail, and no invented emergency scenes that could pass for real footage. Rivals do this. It breaks YouTube's thumbnail rule.
- Never claim "no AI" or "human-made". The description says the narrator is synthetic until the owner records their own voice.
- No bought views, no sub-for-sub, no ads to reach the threshold.
- Only data and music with a licence that allows commercial use, credited in `README.md` and in the description.

## Things that went wrong before

- When the owner says something can wait, ask or stop. "We can look into this later" meant the video, not the question.
- Small samples flipped the answer three times in one day (countries, weather, what-if cartoons). Compare niches on the same test, count the failures, and check a finding on channels it did not come from.
- A placeholder line starting with `@` keeps a scene out of the render until it is filled in.
- After changing a scene's code or lines, delete its old `seg_<scene>_*.mp4` files. After changing `stage.py` or `basemap.py`, delete all of them.
- Do not leave `studio/episode.py` broken for even a moment while a render runs: each worker imports it. Write a new file, compile it, then move it into place.
- If the ranking changes, run `order_problems()` in `ranking.py`: it lists every line that no longer matches the results.
- The model has no boats. Islands survive because of that. Say so.
