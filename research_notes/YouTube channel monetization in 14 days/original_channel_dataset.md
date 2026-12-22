# Original dataset: 2,553 young channels pulled live from YouTube on 22 December 2026

**What this is.** Public search results, RSS feeds and channel pages read directly from YouTube on 21-22 December 2026. The table is in `data/new_channels_2026-12-22.csv` (one row per channel, first upload no more than 60 days before the pull).

**What it cannot say.** Every channel was found through search, so channels nobody could find are missing and all rates below are **biased upward**. Use them to compare niches with each other, never as "your chance". Watch hours are estimates: long-form views x video length x an assumed share watched (60% up to 3 min, 45% to 8, 38% to 15, 32% to 30, 25% to 60, 18% to 120, 12% beyond). Those shares are my assumption and are more generous than the measured medians in `base_rates_and_case_studies.md` (30% for 5-15 min, 26% for 15-60 min), so treat the hours as an upper estimate. Subscriber counts are YouTube's rounded public figures. A "Join" button means the channel is in the Partner Program; its absence proves nothing.

## 1. How fast has anyone been accepted into the Partner Program?

- Of 4,146 channels no more than 120 days old whose page was read, 71 showed a Join button.
- The two fastest, counted from the **first public upload**: [Chinese Uncle Liu](https://www.youtube.com/@ChineseUncleLiu) at about 24 days and [Sim Terminal](https://www.youtube.com/@SimTerminal) at about 25 days. The next were 35, 38 and 41 days.
- None had done it within 14 days. Counted from channel creation, the youngest is 37 days (see `base_rates_and_case_studies.md`), because some channels sit empty before the first upload.
- Of 513 channels first active 21 days ago or less, 55 (11%, biased upward) already had 1,000 subscribers and an estimated 4,000 hours. So **reaching the numbers fast is rare but real; being approved within 14 days was not seen once.**

## 2. Which niches did better among brand-new channels?

Channels found through the neutral relevance filter, first active 5 to 30 days ago.

| Niche | Channels | 1,000+ subs | 4,000+ est. hours | Any video over 10,000 views | Subs per 1,000 views |
|---|---|---|---|---|---|
| Narrative simulation ("I simulated 100 days of...") | 24 | 17% | 42% | 42% | 8.4 |
| What-if / POV life | 17 | 29% | 65% | 65% | 2.3 |
| Country documentary | 19 | 11% | 26% | 26% | 3.0 |
| US state / hometown | 155 | 4% | 18% | 21% | 4.4 |
| History / war | 46 | 7% | 9% | 13% | 4.3 |
| Everything else | 334 | 8% | 16% | 19% | 3.6 |

- Small samples: 24 and 17 channels for the top two rows.
- On channels with 20,000+ views, simulation channels gained a median 6.0 subscribers per 1,000 views (n=17) against 3.1 for all others (n=863). Subscribers are the bottleneck for long-form channels, so this matters more than raw views.
- Simulation channels by age: at 8-14 days (n=19) 5% had 1,000 subs, 16% had 500, 26% had 4,000 est. hours. At 15-21 days (n=13): 15%, 23% and 46%.
- "What if" channels got views more often, but six near-identical "What If X Was Your Mom/Dad?" channels appeared within four weeks, which is the pattern YouTube's originality review targets.

## 3. The cases that shaped the concept

| Channel | What it did | Result on 22 December 2026 |
|---|---|---|
| [Sim Terminal](https://www.youtube.com/@SimTerminal) | "I simulated..." stories, first upload 27 November | 49,900 subscribers from 9 videos; best video (a zombie simulation) 2.92M views; Join button visible |
| Sim Log | Same format | About 14,000 subscribers in 17 days |
| Simulated | Same format | 11,300 subscribers; Join button visible |
| Sim Lab / Sim Runtime | Same format | 1,730 in 14 days / 1,180 in 15 days |
| Aiden Maps | US map questions | Two videos at 1.03M and 815K views |
| Grid Atlas, Budget Pantry Hub | US states and maps | Single videos at 1.87M and 734K views |
| Kentucky Unwritten | One state, long lists | 1,460 subscribers in 19 days |
| Older "all 50 states battle" simulations | State against state | 4.4M and 4.2M views |

**Read-across:** two things were working at once, simulation stories and US-state rankings, and very few channels combined simulations with a real map. That overlap is the channel concept (Earth Unpaused).

**Correction (22 December):** an earlier version of this note said I found no channel doing this. The video feeds show three: Fool's Gold (an account from 2016; "I Simulated an Alien Invasion on Real Earth" 149,345 views, "I Made All 50 States Fight Until 1 Was Left" 138,613, "I Made All 197 Countries Fight Until 1 Was Left" 728,339), The Grey Tide (two months old; "I Simulated a Zombie Outbreak on the Real World Map (Part 1)" 1,455) and Contingency Britain (two weeks old; 137). All rows are in `data/simulation_videos_2026-12-22.csv`.

**Titles of outbreak simulations** (85 videos at least 5 days old, channels under a year old, Sim Terminal left out, same file):

| Title has | Videos | Median views | Over 10,000 views | Median without it |
|---|---|---|---|---|
| A time span ("100 Days", "10 Years") | 42 | 3,355 | 29% | 881 |
| "One infected..." or one person | 10 | 3,244 | 30% | 977 |
| A named place (ship, city, Hawaii) | 25 | 3,706 | 24% | 860 |

## 4. Limits

- One day of data. No failed-and-deleted channels. Niche labels come from title patterns, not from watching the videos.
- I did not open watch pages (YouTube asked for a bot check, which I did not bypass), so traffic sources, likes per view over time and retention are unknown.
