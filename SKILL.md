---
name: sonorama
description: Turn a song into a timed cinematic story — a lyric-synced music video where every scene is cut to the exact timing of the line it illustrates. Use when someone gives you a song and wants a lyric video, music video, animated song, song cartoon, visualised lyrics, or cinematic scenes generated per lyric line, whether for the whole song or a chosen section, with consistent characters and places across every frame and clip. Covers fetching line timing (LRCLIB), scripting one scene per line, character and place locks, director-style camera prompts, generation with whatever image/video generator the agent has, exact-timing assembly, on-screen lyrics per line or per word, and mandatory visual QC.
---

# Sonorama

Turn a song into a timed cinematic story.

Someone names a song and the part they want. You fetch the lyrics and the
timing of each line, write a script with one scene per line, generate a
moving cinematic clip for each scene with the same characters and places
throughout, and cut everything to the original timing — so when the song is
laid back over the video, every image lands on the line it was made for.

This skill is agent-agnostic. Use whatever image and video generator you
have (Flow/Veo, Omni, Kling, Runway, Pika, a local model, anything). Those
are adapters, not requirements — see `references/generation-adapters.md`.

## Non-negotiables

These bind every run. Breaking one makes the output wrong even if it looks
good.

1. **Timing is the product.** Scene boundaries land on the real line timings
   of the chosen section. A beautiful video whose cuts drift off the lyrics
   has failed.
2. **Never call an estimate exact.** LRCLIB and plain LRC give line *starts*
   only. A long gap after a line is that line plus instrumental, not singing
   duration. Word timing is exact only from a word-timed source (enhanced
   LRC) or forced alignment on audio the user supplied or licensed —
   otherwise ask, or label it an estimate in writing.
3. **No drift.** Characters, costumes, and places are identical in every
   frame and clip. A clip where the hero's face, costume, or the palace
   changes is a rejected clip, not a usable one.
4. **Moving scenes, not a slideshow.** The subject actually moves and the
   camera is directed. No static frames, no Ken Burns, no default slow
   push-in on a still.
5. **Lyrics are an editing layer.** On-screen text is typeset in editing,
   never generated inside the scene. AI-generated text in a clip is a
   rejection criterion.
6. **Estimate cost before generating, and get approval before spending.**
   Video generation costs credits or money. Present the plan and the price
   first; generate only on a clear yes.
7. **Visual QC is mandatory.** Look at contact sheets of every clip and of
   the assembled cut before delivery. Duration, codec, and frame-count
   checks are necessary and not sufficient.
8. **No downloaded music embedded by default, no publishing without an
   explicit order.** Deliver muted so the platform's own song library can be
   attached later, unless the user supplies licensed audio and asks for it
   in the file. Never upload or post anything unless the user names the
   action and the destination.
9. **No copyrighted lyric text in anything you commit, publish, or share as
   an artefact of the skill.** Lyrics fetched for a project stay in that
   project's local working files.

## When to read what

Read this file fully, then pull references as each stage arrives. Do not
improvise a stage a reference covers.

| Stage | Read |
|---|---|
| Fetching lyrics, line starts, gaps, word timing, frame rounding | `references/timing-and-lyrics.md` |
| Turning lines into a story, scene count, choruses, instrumentals | `references/script-and-story.md` |
| Character/place locks, reference sheets, rejection criteria | `references/character-consistency.md` |
| Camera moves, transitions, prompt structure for motion | `references/camera-direction.md` |
| Mapping the plan onto your generator: durations, grouping, cost, refusals | `references/generation-adapters.md` |
| On-screen lyrics: per line, per word, dynamic typography | `references/typography.md` |
| Assembly, retiming, contact sheets, QC gates | `references/editing-and-qc.md` |
| Music rights, muted delivery, platform library, publishing | `references/rights-and-publishing.md` |

Templates: `templates/intake.md`, `templates/character-lock.md`,
`templates/scene-script.md`, `templates/video-prompt.md`,
`templates/project-manifest.example.json`.

## Workflow

### 1. Intake — one concise interaction

Ask only what is missing, and propose a default for each choice so the user
can answer with a single yes. Use `templates/intake.md`. You need:

- **Song**: title and artist (and which recording, if several exist).
- **The exact part wanted**: from which line to which line, or timestamps,
  or the whole song. This is the user's call, not yours. If they give
  timestamps, snap the boundaries to the nearest line starts and say so.
- **On-screen lyrics**: per line, per word, dynamic typography (text that
  moves with the mood of the line), or none. Default: per line. If they pick
  per word, check now whether exact word timing exists (see
  `references/timing-and-lyrics.md`); if it does not, say so before building
  anything and offer the options — enhanced LRC, forced alignment on audio
  they supply, a labelled estimate, or per line.
- **Look**: realistic cinematic (default), animated, or another named
  style; aspect ratio (default 9:16 for short-form, 16:9 if they say
  YouTube/long-form); the world and cast if they have one in mind, otherwise
  you propose one from the lyrics.
- **Delivery**: muted (default, song attached later from the platform
  library) or with user-supplied licensed audio.

**Say the honest thing at intake.** Story lyrics with drawable actions —
someone goes somewhere, wants something, loses something — make the best
Sonorama videos. Abstract, repetitive, or list-like lyrics work poorly:
there is nothing to film, so scenes repeat or invent. If the chosen song is
like that, say so plainly, suggest the most narrative section, and let the
user decide. Also flag very long sections: cost scales with generated
seconds, and a whole song is a big spend.

Do not interrogate. One message with the missing choices and your proposed
defaults, then move.

### 2. Fetch lyrics and timing

```bash
python3 scripts/fetch_lrclib.py --help     # title/artist lookup, exact flags
python3 scripts/build_timeline.py --help
```

Read `references/timing-and-lyrics.md` first. Rules that matter here:

- Match the right recording: title, artist, album, and duration. A remaster
  or live version has different timings. If several records fit, show the
  candidates with durations and ask, or pick the one whose duration matches
  the version the user named.
- LRCLIB synced lyrics give a start time per line, nothing more. Line *i*
  runs from its start to the next line's start. A gap far longer than a sung
  line means line + instrumental — plan it as such (stage 3), never as one
  endless singing shot.
- The chosen section defines the clock. If the section starts at 0:50.00 of
  the song, output time 0.000 is song time 0:50.00, and every boundary is
  offset by exactly that. Keep both clocks in the manifest.
- **Frame rounding is real.** At 24 fps a boundary lands on the nearest
  1/24 s. An 81.21 s section assembles to 81.208 s. That is correct
  behaviour, not an error — report the true assembled duration, never round
  it up in prose to the number the user asked for.
- If no synced lyrics exist: try another timing source, ask the user for a
  timed lyric file, or offer forced alignment on audio they supply. Do not
  invent timings and present them as fetched.

Write the timeline (line index, song start, output start, duration, gap
classification) into the project manifest before scripting.

### 3. Script — one scene per line, judgement on the edges

Read `references/script-and-story.md`; write with `templates/scene-script.md`.

- Base rule: **one scene per sentence/line**, illustrating that line, not
  the song's general mood. The scene shows what the line says, in the world
  you and the user chose.
- You decide the frame/scene count from the song, and you justify it:
  - **Long lines and instrumentals** split into two or more shots with their
    own internal boundaries (a 14 s gap is a line shot plus an instrumental
    shot or two, not one held shot).
  - **Very short lines** keep their exact scene boundaries in the final cut
    even when two or three are generated in one take (stage 6). Grouping is
    a generation economy, never a timing change.
- **Repeated choruses escalate.** Same words, raised stakes: closer, larger,
  faster, a consequence added. Never reuse the same action or the same clip.
- Continuity is written, not hoped for: each scene states where the
  character is, what changed since the previous scene, and what carries over
  (props, weather, time of day). Time of day moves in one direction unless
  the lyrics say otherwise.
- Every scene gets: line reference (index and timing, not lyric text in
  anything shared), duration, location, cast, action that starts
  immediately, camera move, transition in and out, and the starting-frame
  description.
- Instrumental shots carry story, not filler: travel, waiting, preparation,
  consequence.

Show the user the script summary (scene count, section duration, story in a
few lines) with the cost estimate in stage 5. Small projects can combine
these approvals; never skip both.

### 4. Lock the cast and the places

Read `references/character-consistency.md`; fill
`templates/character-lock.md`. This file is the single source of truth for
every prompt in the project.

- **Character lock**, per character, as a verbatim repeatable description:
  age, face, hair (style, length, colour), one distinguishing mark (scar,
  mole, gap in brow — something a generator can hold), exact costume layers
  and colours top to bottom, footwear, props, and what never changes. Paste
  it word for word into every prompt that shows the character. Paraphrasing
  the lock is how drift starts.
- **Place lock**, per recurring location: architecture, materials, colours,
  the arrangement of the landmarks (what is left, right, behind), lighting
  by time of day. Same verbatim rule.
- **Fixed style suffix**: one style string (medium, lens feel, palette,
  grain, aspect) appended unchanged to every image and video prompt.
- **Reference sheet**: generate and approve a character sheet and place
  stills before any scene work; crop single-character references from it if
  your generator takes reference images. Fewer, cleaner references beat many
  conflicting ones.
- Original characters only. If the user asks for a real person's likeness or
  a copyrighted character, that is a different conversation — generators
  refuse much of it anyway, and refusals burn time even when refunded.

### 5. Plan generation and price it — approval gate

Read `references/generation-adapters.md`.

```bash
python3 scripts/plan_scenes.py --help
```

- Map scenes onto your generator's real constraints: allowed clip lengths,
  resolution, cost per clip or per second, reference-image support,
  start-frame (image-to-video) support.
- Generators rarely offer 2.84 s. Generate a longer take and trim to the
  exact line length in editing. Plan the take length per scene now.
- **Grouping**: two or three short, adjacent lines can be one longer take
  with directed transitions inside it. It saves real cost, and drift risk
  rises sharply after each in-take transition — places get redesigned,
  costumes shift, equipment can appear in frame. Group only short lines,
  keep the group in one location or one clear move between locations, and
  budget for the possibility that only part of a grouped take is usable.
- Present the estimate before generating anything: scenes, takes, generated
  seconds, cost in the generator's own units, retry allowance, and what a
  cheaper or better version would change (resolution, model tier, grouping).
  **Get a clear yes.** A yes to one section is not a yes to the next.
- If the user has several accounts or a shared budget, the estimate names
  which budget it draws on. Never quietly move spending to another account.

### 6. Generate — stills first, then motion

Read `references/camera-direction.md`; prompt with
`templates/video-prompt.md`.

1. **Starting frames.** Generate the starting frame of each scene (or each
   group) as a still, with the locks and style suffix verbatim. Check the
   stills yourself against the locks; show the user the key ones when the
   project is large or the cast is new. **Approve the still before spending
   video credits.** A wrong still animated is a wrong clip at ten times the
   price.
2. **Animate only approved frames.** The video prompt is built on the
   starting frame: what moves, how the camera moves, what stays identical,
   and the transition if the take contains one.
3. **Direct the camera.** Tracking shots, arcs, cranes, rack focus,
   foreground parallax, reveals. Action starts in the first frames — no
   dead settle-in. A slow push-in is a choice for a specific beat, never the
   default. The subject moves through space; the camera has a reason.
4. **Transitions inside grouped takes** work best as foreground wipes: the
   camera passes through mist, steam, hanging laundry, a gate, an arch, a
   sail, torch flare — the frame fills, and the next scene is on the other
   side. Direct the wipe at a stated second, and know the generator will
   land it approximately (stage 7 fixes the exact cut).
5. **Tail rule**: after the last timed shot in a take, the same shot
   continues — no new action, no new location — so editing always has clean
   material to trim to the exact boundary.
6. **One take, then judge.** Do not fire parallel retries hoping one is
   good. Generate, inspect, and retry only a rejected clip, with the prompt
   changed for a stated reason. Cap retries (default: two per clip) and
   report when you hit the cap instead of spending through it.
7. **Refusals**: content filters refuse some prompts, often for reasons the
   message does not make clear, and usually refund the cost. Confirm the
   refund before assuming it. Simplify the prompt (fewer named properties,
   plainer language, wider framing) and retry once; if it refuses again,
   restage the scene and tell the user what changed.

Keep every take, prompt, cost, and verdict in the project manifest. Future
you, mid-assembly, needs to know which take was approved and why.

### 7. QC each clip, then assemble to the clock

Read `references/editing-and-qc.md`.

```bash
python3 scripts/qc_contact_sheet.py --help
python3 scripts/assemble.py --help
```

- **Look at every clip.** Contact sheet per clip — first frame, each
  transition, last frame, and enough in between to catch mid-clip drift —
  and actually view it. Compare against the locks and the approved still.
- **Reject on**: identity drift, costume drift, place redesigned, broken
  hands or faces, generated text, modern objects in a period world, camera
  or boom equipment visible, subject too small to read, dead composition
  (more than ~40% of the frame empty with nothing happening), frozen or
  slideshow motion.
- **Cut before the drift.** A take that is perfect for 5 s and wrong after
  is a 5 s clip. If the clean part covers the line, use it; regenerate only
  when it does not.
- **Grouped takes**: find the real transition frame. If it landed early or
  late, split at the actual transition and retime each piece to its line
  (small speed changes are invisible; large ones are not — beyond roughly
  ±15%, regenerate or restage). Scene boundaries in the final cut are the
  lyric timings, full stop.
- Assemble muted by default, exact boundaries, one consistent frame rate and
  resolution. Upscaling a low-resolution generation does not add detail —
  if clips are mixed resolution, say what the output really is.
- On-screen lyrics go on now, as an editing layer, per the intake choice —
  see `references/typography.md`. Western digits 0-9 by default for any
  on-screen numbers. Dynamic typography moves with the line's mood but never
  covers the subject's face and never arrives before its line.

### 8. Final QC and delivery

- Contact-sheet the assembled video at every scene boundary (last frame of
  each scene, first frame of the next) and view it. Check: right scene on
  the right line, no drift slipped through, text legible and correctly
  timed, no black or frozen frames.
- Verify technically too: duration against the section (allowing frame
  rounding, and reporting the true number), resolution, fps, audio stream
  present or absent as ordered.
- Deliver the file with a short report: section covered (lines and song
  timestamps), true duration, scene and take count, what was spent, any
  estimates used (word timing above all), and anything you know is imperfect.
- **Stop there.** Publishing, uploading, or attaching the song on a platform
  happens only on an explicit order naming the action and destination. See
  `references/rights-and-publishing.md` for the muted-delivery and
  platform-library route.

## Failure recovery

| Failure | Move |
|---|---|
| No synced lyrics for the recording | Other timing source → user-supplied timed file → forced alignment on user audio. Never fabricate timings. |
| Several recordings match | Show durations/albums, ask once, record the choice in the manifest. |
| Prompt refused | Confirm refund, simplify, one retry, then restage the scene and report the change. |
| Clip drifts mid-take | Cut before the drift if the line is covered; otherwise regenerate with the lock tightened, not the same prompt again. |
| Grouped take falls apart after a transition | Salvage the clean scenes, regenerate the rest singly. Note it: this generator groups poorly. |
| Transition lands off the beat | Split at the real transition, retime each piece within ~±15%, else regenerate. |
| Budget runs out mid-project | Stop generating. Report exactly what exists, what is missing, and what finishing costs. Never switch accounts or budgets silently. |
| Word timing unavailable | Offer enhanced LRC, forced alignment, labelled estimate, or per-line. The user picks; the label stays on the delivery report. |
| User wants the song embedded | Default is muted + platform library. Embed only audio they supply and have the rights to use; say why once, clearly. |

## Scripts

Python 3, standard library only; `assemble.py` and `qc_contact_sheet.py`
shell out to `ffmpeg`. Every script takes `--help`.

- `scripts/fetch_lrclib.py` — find a recording on LRCLIB, save synced lyrics and metadata.
- `scripts/build_timeline.py` — LRC + chosen section → timeline with both clocks, gaps classified.
- `scripts/plan_scenes.py` — timeline → scene/take plan with grouping, generation seconds, and frame boundaries.
- `scripts/assemble.py` — clip manifest (templates/project-manifest.example.json) → frame-exact muted cut via ffmpeg, verified with ffprobe.
- `scripts/qc_contact_sheet.py` — contact sheets for clips and for the assembled cut.

## Project layout

Keep each song in its own folder, outside the skill repo:

```
project/
  manifest.json      # song, section, clocks, choices, takes, costs, verdicts
  lyrics.lrc         # local only — never committed or shared
  timeline.json
  locks.md
  script.md
  stills/  clips/  qc/
  output/
```

Start the manifest from `templates/project-manifest.example.json` and keep
it current at every stage; it is what makes a paused project resumable and a
finished one auditable.
