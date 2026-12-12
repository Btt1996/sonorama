# Origin case study — "Qasr Baeed" by Tamer Ashour

Sonorama was extracted from a real project: a timed cinematic film of **"Qasr Baeed" (قصر بعيد) by Tamer Ashour**. This case study records structure, timings, and lessons only. **No lyric text appears here** — scene meanings are brief structural paraphrases. The world was original: a poor young man in an old Arabian city, watching a distant guarded palace — an archetype and a setting, explicitly not any studio's characters or designs.

## Timing source

- An LRCLIB record for the song gave **28 synced lines**, duration **208 s**, first line at **0:51.30**.
- Line starts only, as always: long windows were treated as line + instrumental, never as singing that lasts the whole window.
- The long intro before 0:51.30 is why the film was made in parts rather than whole — the story lives where the lines are.

## Part 1 — song 0:50.00–1:40.00

- **Exactly 50.00 s**: a 1.30 s lead-in before the first line, then **14 lines**, scene boundaries on the line starts.
- Structure in brief: the young man on the rooftops at dusk; the palace distant across the city; streets and market between him and it; guards and gates as the obstacle made physical; the distance restated, closer and harder, as the part ends.
- Generation used **grouped takes** (short lines combined in longer generations, then split at the real transitions and retimed so boundaries stayed exact), because the tool in use priced clips flat rather than per second — a cost shape detected live, not assumed.
- Visual QC found the failures this skill now warns about by name: a palace redesigned after an in-take transition, costume drift late in a take, and a camera boom visible in frame. **Drift segments were excluded**; takes were cut before the drift, and the edit used the clean prefixes.
- Detailed continuity prompts were sometimes refused; simpler, slightly wider versions of the same shots succeeded.
- Delivered as a **muted visual cut, 720×1280, 24 fps**, 50.000 s, boundaries on the line starts, with the song-time offset documented (video starts at song time 0:50.00) so the song could be attached from a platform library. Dynamic lyric typography was planned as a separate editing layer, never generated into the clips.

## Part 2 — song 2:07.00–3:28.21

- **81.21 s** of song — and the fps honesty lesson in one line: at 24 fps that is 1949.04 frames, so the film is **1949 frames = 81.208 s**. Reports said so.
- Planned as **9 grouped clips**, with resolution chosen deliberately against a per-second cost model (lower resolution costing a fraction per second — the 360p vs 720p trade-off in `../references/generation-adapters.md` is real, and the choice belongs to the user).
- The final window is a long line plus outro instrumental. It was **split into continuous action** — travel, arrival at the gates, and a closing movement — not one stable scene stretched over the gap.
- Repeated material escalated rather than repeating clips: same palace, nearer; same gates, at a different hour.

## What the project taught the skill

1. **Timing is the contract.** Line starts from a named record, one canonical timeline, boundaries rounded to frames once, offsets reported.
2. **Identity is engineered.** Verbatim character and place locks, approved stills before video spend, animate the still — and still expect drift late in long takes.
3. **Grouping is an economy, not a timing change.** Split at real transitions, retime, cut before drift.
4. **Detect the adapter live.** Cost models (flat vs per second), resolution tiers, refusals and refunds decided the plan; none of it was knowable from memory. Muting clips locally saved nothing — cost is set at generation.
5. **Look at the frames.** Every serious flaw — redesigned palace, drifting costume, boom in frame — was found by visual inspection, not by technical probes. Contact sheets are mandatory because of this project.
6. **Muted by default, published never** — without an explicit order naming action and destination. The film was delivered; what happens to it is the user's call.
