# Timing and lyrics

Timing is the contract of a Sonorama project. Every scene boundary, lyric cue, and edit decision traces back to a documented timing source. Never invent precision the source does not have.

## What synced lyrics actually give you

- **LRCLIB and plain LRC give line starts only.** A timestamp marks when a line begins. It does *not* mark when singing ends. The end of a line's window is inferred as the next line's start (or the song's end for the last line).
- **A long gap is a line plus instrumental.** If a line's window is 18 seconds, the voice probably stops well before that. Treat the window as "line + musical tail" and script continuous action through it (see `script-and-story.md`), not one held image. Do not claim you know where the voice stops unless you measured it.
- **Enhanced LRC** may carry per-word timestamps inside a line (angle-bracket tags). When present and plausible, these are real word timings — use them for per-word typography. Verify they increase monotonically and fall inside the line window; discard malformed ones.
- **Estimated word timing is an estimate.** Splitting a line window evenly, by syllable count, or by character count produces a guess. Label it `estimated` in every document and cue file. Never present it as exact, and warn the user that per-word highlights built on estimates will drift from the voice, especially on held notes and melisma.

## Getting real word timing: forced alignment

Real per-word timing requires aligning text to audio with a forced-alignment tool (the WhisperX / aeneas class of tools). Rules:

- Only run alignment on **audio the user supplied or is licensed to use**. Do not download the commercial recording to align it.
- Record the tool, version, and audio source in the project notes.
- Spot-check the output: alignment fails on long held vowels, backing vocals, reverb tails, and dense mixes. A timestamp that lands in an obvious instrumental gap is wrong, however confident the tool looks.
- If no licensed audio is available, offer per-line typography (exact) or per-word estimated (labelled). Do not silently upgrade an estimate.

## Choosing the right record

The same song often has several LRCLIB records: album cut, single, radio edit, sped-up or slowed versions, live takes, and user uploads with errors.

1. Fetch candidates with `scripts/fetch_lrclib.py` (song name + artist).
2. Match on **duration first**: the record whose duration matches the version the user means (and the version in the platform song library, if they will attach audio there) wins. A few seconds of difference usually means a different intro — every boundary shifts.
3. Check line count and first-line timestamp for sanity. A record whose first line starts at 0:02 for a song with a long intro is probably mis-synced or a different edit.
4. Prefer records with synced lyrics over plain text; plain text alone cannot time a film.
5. Record the chosen record's ID, duration, and version notes in the intake. If two records remain plausible, ask the user which version they mean rather than guessing.

## Defining the part

The user specifies the exact part: a line range, timestamps, or the whole song. Convert whatever they gave into one canonical window and confirm it:

- `part_start`, `part_end` in song time (seconds, two decimals).
- The lines inside it, with their starts.
- Any lead-in before the first line and tail after the last.

Details that matter:

- **Lead-in:** starting exactly on a line start feels abrupt when the audio will be attached later. A short lead-in (for example, starting the part a second or so before the first line, over intro music) is a legitimate choice — but it must be an explicit, documented one, because it changes the offset the user needs when attaching the song in the platform app. Always report: "this video starts at song time X."
- **Intro/outro instrumentals** inside the window are scenes, not dead time. Script them as action (establishing movement, arrival, departure).
- **Mid-line cuts:** if the user's timestamps cut a line in half, say so and propose snapping to the nearest line boundary. Only cut mid-line if the user insists after hearing the consequence.
- **Whole song:** expect long instrumental breaks and repeated choruses; the scene plan must budget for them instead of discovering them during generation.

## Building the timeline

`scripts/build_timeline.py` turns the chosen record plus the part window into the canonical timeline: one row per line (and per instrumental span), with song-time start, window end, duration, and part-relative start (song time minus `part_start`). Everything downstream — scene script, prompts, manifest, typography cues — reads from this file, never from re-typed numbers.

Keep two time bases straight and label them everywhere:

- **Song time** — position in the original recording. Used for the offset when attaching audio.
- **Part time** — position in the delivered video, starting at 0. Used for editing.

Mixing them is the most common source of "everything is 50 seconds off."

## FPS rounding honesty

Video is whole frames; song time is not. At 24 fps one frame is 1/24 s ≈ 0.0417 s, so a boundary can land up to half a frame (≈ 0.021 s) from its ideal position. That is inaudible and invisible, but it means claims like "exactly 81.21 seconds" are false at frame level:

- 81.21 s at 24 fps = 1949.04 frames → 1949 frames = 81.208 s.

Rules:

- Round each boundary to the nearest frame **once**, in the timeline/manifest stage, and derive segment durations from rounded boundaries so errors never accumulate across segments.
- Report durations as frames plus seconds ("1949 frames, 81.208 s at 24 fps; song window 81.21 s").
- Pick the fps before generation and keep it through assembly. Mixing 24 fps clips into a 30 fps timeline resamples motion and breaks boundary math.

## Sanity checks before scripting

- [ ] Record duration matches the intended version.
- [ ] Line starts strictly increase; no duplicates or zero-length windows.
- [ ] Every long window (> ~8 s) identified as line + instrumental and planned as multiple beats.
- [ ] Very short windows (< ~1.5 s) identified; they keep exact boundaries even if generated in a grouped take.
- [ ] Part window, lead-in, and song-time offset written down and confirmed with the user.
- [ ] Word timings, if any, labelled `exact` (enhanced LRC / alignment) or `estimated`.
