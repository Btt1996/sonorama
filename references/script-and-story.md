# Script and story

A Sonorama script is not an illustration of the lyrics. It is a short film whose cuts happen to land on line boundaries. Each line gets drawable action, the lines add up to an arc, and the same characters live through all of it.

## One drawable action per line

For every line, answer: *what physically happens on screen, start to finish, that a camera can photograph?*

- Prefer a verb with a visible result: crosses, climbs, drops, opens, runs, hands over, turns away. Avoid states: "feels sad", "remembers", "is lonely" are not shots.
- The action must fit the window. A 2.4 s line holds one beat (a glance up, a gate slamming). A 6 s line holds a small sequence (crosses the courtyard, ducks under laundry, stops at the well).
- Action starts on frame 1. No scene may spend its first second "establishing" while nothing moves — at line scale, that is half the scene.

## Abstract lines → concrete metaphor action

Many lines are feelings, addresses to an absent person, or metaphors. Translate, don't caption:

- Longing for someone far away → the character climbs to the highest roof and looks across a real distance the camera shows.
- A heart described as locked or guarded → an actual gate, actual guards, an actual key that does or doesn't turn.
- Time passing → light changing on the same wall, a candle shortening, market stalls closing one by one.
- A promise → an object carried, protected, and finally delivered or lost.

Pick **one metaphor system per song** (the palace and its gates, the boat and the river, the letter and the road) and develop it. A new unrelated metaphor every line reads as a slideshow of stock footage.

## The arc across lines

Before writing scenes, write three sentences: where the character starts, what changes, where they end. Then check each line's scene moves along that line or deliberately resists it.

- **Repeated chorus = escalation, not reuse.** The same words returning should show the same place or action transformed: closer, higher, emptier, at night instead of dawn, with the gate open this time. Reusing the earlier clip tells the viewer the film ran out of ideas, and usually breaks continuity anyway.
- **Verses accumulate.** Objects picked up stay picked up. Damage, weather, and time of day progress in one direction unless the story explicitly resets.
- **The last line lands.** Reserve the strongest image — arrival, refusal, departure, the light going out — for the final window, and let the outro instrumental carry its consequence.

## Instrumentals and long windows

A long gap after a line is line + instrumental (see `timing-and-lyrics.md`). Script it as **continuous action**, split into beats:

- Split long windows into 2–5 s beats, each with its own camera move, connected by motion (the character keeps travelling; the camera keeps finding new angles).
- Never one stable scene with a slow push-in stretched over 15 seconds. That is the slideshow failure this skill exists to avoid.
- Instrumental breaks are where travel, weather changes, and time skips belong — the story can move furthest when no words constrain it.

## Very short lines

Lines under ~1.5 s are cuts, not scenes:

- Give them a fast action beat: a whip pan landing on a face, a door slamming, a hand snatching the letter, a match striking.
- They keep their **exact boundaries** in the edit even when generated inside a grouped take with neighbouring lines. Grouping is a generation economy, never a timing change.
- Don't waste a short line on a wide establishing shot nobody can read in one second. Close, bold, moving.

## Deciding scene and frame count

The agent decides, from the timeline:

| Window | Default treatment |
|---|---|
| < 1.5 s | One action beat; candidate for grouping |
| 1.5–4 s | One scene, one camera move |
| 4–8 s | One scene with internal development, or two beats |
| > 8 s | Split into beats; assume instrumental tail |

`scripts/plan_scenes.py` proposes this split from the timeline; the agent overrides it where the story needs something else, and records why. More scenes cost more generation; fewer, longer takes drift more. There is no free direction — say which trade-off you chose.

## Lyric text in working documents

- The scene script may reference lines by number and timing, with a **short paraphrase of meaning in your own words** ("he admits the distance is real"). Working docs do not need the full lyric text to be useful, and paraphrases keep the project shareable.
- Where the actual lyric text is needed (typography cues), keep it in the cue file the timing script produced, sourced from the lyrics provider, and treat it as third-party text: don't republish it in READMEs, examples, or posts. See `rights-and-publishing.md`.
- Prompts sent to generators should describe the visual action, not quote lyrics. Quoted lyrics in prompts invite refusals and text baked into the image.

## Songs that work, songs that don't

Work well:

- Narrative or strongly imagistic lyrics; a clear speaker and a clear object of desire.
- Line windows mostly 2–6 s; choruses that escalate.
- A world you can build once and revisit (a city, a road, a coast).

Hard or poor fits — say so before spending anything:

- Dense rap or patter: line windows under a second, meaning in wordplay rather than images.
- Purely abstract or repetitive dance tracks with 30 s instrumental drops and four unique lines.
- Songs whose identity is the performer's face; an original-character film will feel like a different song. (Original characters are the rule — see `character-consistency.md`.)
- Very long songs taken whole, when a part would carry the story at a quarter of the cost.

Recommending a part instead of the whole song, or a different song, is part of the job.
