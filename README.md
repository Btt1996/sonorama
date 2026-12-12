# Sonorama

**Turn a song into a timed cinematic story.**

Sonorama is a skill for AI agents. You give your agent a song and the part
you want; it fetches the lyrics and the timing of every line, writes a
script with one cinematic scene per line, generates the clips with whatever
image/video generator it has — same characters, same costumes, same places
in every frame — and cuts everything to the original timing. When the song
is laid back over the video, every image lands on the line it was made for.

It is not a slideshow with music. The subject moves, the camera is directed,
choruses escalate, and scene boundaries are the lyric timings, to the frame.

Agent-agnostic by design: Claude, Muse, Codex, or any AI that can read a
skill and drive a video generator. Flow/Veo, Omni, Kling, Runway and the
rest appear only as adapter examples — each agent uses its own generator.

## What it looks like in practice

> **You:** Make a Sonorama video of "The Lighthouse Keeper's Daughter" by
> Example Artist, from the second verse to the end of the chorus.
>
> **Agent:** Found it — synced lyrics on LRCLIB, your section is 1:12.40 to
> 2:03.85 of the song, 14 lines, one 9-second instrumental gap I'll stage as
> the climb up the tower. The lyrics tell a real story, so this will film
> well. My defaults: realistic cinematic, 9:16, on-screen lyrics per line,
> delivered muted so you can attach the song from the platform library.
> One choice is yours: lyrics per line, per word, moving dynamic
> typography, or none? (Per word needs a word-timed source — this recording
> only has line timing, so exact word sync would need audio you supply.)
>
> **You:** Per line. Go.
>
> **Agent:** Script: 16 scenes, 51.45 s. Cast and lighthouse locked,
> reference sheet attached. Generation plan: 11 takes (three groups of
> short lines), estimated cost below, one retry allowance per clip.
> Approve the spend and I'll generate the starting frames first.

Then: stills approved before any video credits are spent, clips generated
and inspected frame by frame, drift rejected or cut around, assembly to the
exact line timings, a final contact-sheet QC the agent actually looks at,
and a muted video with an honest delivery report.

## Workflow

```mermaid
flowchart TD
    A[Song + exact section] --> B[Fetch lyrics and line timing<br/>LRCLIB]
    B --> C[Script: one scene per line<br/>long gaps split, choruses escalate]
    C --> D[Character and place locks<br/>reference sheet]
    D --> E[Generation plan + cost estimate]
    E --> F{User approves spend?}
    F -- no --> E
    F -- yes --> G[Starting frames, approved as stills]
    G --> H[Animate: directed camera,<br/>grouped takes for short lines]
    H --> I[Visual QC per clip<br/>reject drift, cut before it]
    I --> J[Assemble to the lyric clock<br/>lyrics as an editing layer]
    J --> K[Final contact-sheet QC]
    K --> L[Muted delivery + report<br/>song attached from platform library]
```

In text: intake (song, exact part, lyric display, look) → timing → script →
locks → priced plan and approval → stills → motion → per-clip visual QC →
exact-timing assembly → final QC → delivery. Publishing is never part of the
default flow; it happens only on an explicit order naming the action and
the destination.

## Features

- **Exact line timing.** Synced lyrics from LRCLIB; scene boundaries are the
  real line starts of the chosen section. Very short lines keep their exact
  boundaries even when generated inside a grouped take.
- **Honest clocks.** LRCLIB gives line *starts* only, so a long gap is
  treated as line + instrumental, never as one endless sung line. Frame
  rounding is reported, not hidden: an 81.21 s section at 24 fps assembles
  to 81.208 s, and the delivery report says 81.208.
- **Word timing without the lie.** Per-word lyrics are exact only from a
  word-timed source (enhanced LRC) or forced alignment on audio you supply.
  Anything else is labelled an estimate, in writing, before you commit.
- **No character drift.** Verbatim character locks (face, hair, one
  distinguishing mark, exact costume layers), place locks, a fixed style
  suffix, reference sheets, and rejection criteria with teeth: identity or
  costume drift, redesigned places, broken hands, generated text, modern
  objects, visible camera equipment, dead compositions.
- **Director camera.** Tracking shots, arcs, cranes, rack focus, foreground
  parallax, action from the first frame. No Ken Burns, no default slow
  push-in. Foreground-wipe transitions — mist, steam, laundry, gates, sails
  — carry grouped takes between scenes.
- **Cost discipline.** A priced plan and your approval before anything is
  generated; stills approved before video credits; one take then judgement,
  capped retries; refusals and refunds handled explicitly; grouped
  generations where they save money without wrecking continuity.
- **Mandatory visual QC.** Contact sheets of every clip and of the final cut,
  actually looked at. Duration and codec checks alone never pass a video.
- **Rights-aware delivery.** Muted by default so the platform's own song
  library can be attached; downloaded music is never embedded by default;
  no lyric text in this repo, ever.
- **Scripts included.** Python 3 standard library (plus `ffmpeg` for
  assembly and QC): fetch timing, build the timeline, plan scenes and cost,
  assemble to the clock, make contact sheets. Unit tests included.

## Install

### Claude Code (recommended): plugin marketplace

This repo is its own Claude Code plugin marketplace
(`.claude-plugin/marketplace.json`), and the plugin is a single skill:
`SKILL.md` at the plugin root, with its references, scripts and templates
beside it. No clone needed. From your shell:

```bash
claude plugin marketplace add Btt1996/sonorama
claude plugin install sonorama@sonorama-marketplace
```

Or from inside a Claude Code session:

```
/plugin marketplace add Btt1996/sonorama
/plugin install sonorama@sonorama-marketplace
```

Verify with `claude plugin list` in your shell, or `/plugin` in a session.
Then either just ask Claude to turn a song into a lyric video (the skill
loads when the request matches), or invoke it directly. Plugin skills are
namespaced, so the command is:

```
/sonorama:sonorama
```

Updates: `claude plugin update sonorama@sonorama-marketplace`. The plugin
deliberately sets no fixed `version` in `plugin.json`, so a git-hosted
install tracks the repository commits instead of staying pinned to an old
release number.

### Claude.ai and Claude Desktop: upload a skill ZIP

Claude.ai does not install skills from a git clone. You upload a ZIP whose
root is the skill folder itself, with `SKILL.md` inside it, not files loose
at the ZIP root.

```bash
git clone --depth 1 https://github.com/Btt1996/sonorama.git
zip -r sonorama.zip sonorama/SKILL.md sonorama/LICENSE sonorama/references sonorama/scripts sonorama/templates -x '*/__pycache__/*'
```

That produces `sonorama.zip` containing one `sonorama/` folder with the
skill, references, scripts and templates. The repo tests, examples, plugin
manifests and Muse descriptor are left out on purpose; the skill does not
need them.

Then, in Claude:

1. Make sure code execution and file creation are on for your account or
   organisation. Skills need it.
2. Go to **Customize > Skills**, click **+**, then **Create skill**, then
   **Upload a skill**. Menu labels can move; the destination is the Skills
   page under Customize.
3. Upload `sonorama.zip` and toggle Sonorama on.
4. Ask Claude to turn a named song into a lyric video and confirm the skill
   loads.

Honest limit: uploading the skill gives Claude the workflow and scripts. It
does not give Claude.ai a video generator, `ffmpeg`, or your local files.
Full production needs an agent environment that has those, such as Claude
Code on your machine.

### Claude Code manual alternative: standalone skill folder

If you do not want the marketplace, a standalone personal or project skill
also works. Personal, for all your projects:

```bash
git clone https://github.com/Btt1996/sonorama.git ~/.claude/skills/sonorama
rm -rf ~/.claude/skills/sonorama/.claude-plugin
```

Project only, from the repository root:

```bash
git clone https://github.com/Btt1996/sonorama.git .claude/skills/sonorama
rm -rf .claude/skills/sonorama/.claude-plugin
```

Removing `.claude-plugin/` in the copy matters: with the plugin manifest
present, Claude Code can treat a folder under a skills directory as a
plugin. Without it, this is a plain standalone skill and the command is
`/sonorama`. You update this copy yourself with `git pull`; that is why the
marketplace route above is the recommended one.

### Muse

Clone into your custom skills folder:

```bash
git clone https://github.com/Btt1996/sonorama.git ~/workspace/custom-skills/sonorama
```

The included `skill.yaml` is the Muse descriptor.

### Codex or any other agent

Clone anywhere and tell the agent to read `SKILL.md` and follow it, or place
the folder wherever that agent discovers Agent Skills. Everything the skill
needs is in the repo: references, templates, scripts. The only external
requirements are Python 3, `ffmpeg`, internet access for LRCLIB, and
whatever image/video generator your agent already uses.

## Scripts quickstart

Every script takes `--help`; that is the authoritative flag list.

```bash
python3 scripts/fetch_lrclib.py --help      # find a recording, save synced lyrics + metadata
python3 scripts/build_timeline.py --help    # LRC + chosen section -> timeline, gaps classified
python3 scripts/plan_scenes.py --help       # timeline -> scene/take plan + generation seconds
python3 scripts/assemble.py --help          # clip manifest -> frame-exact muted cut, verified (ffmpeg)
python3 scripts/qc_contact_sheet.py --help  # contact sheets for clips and the final cut (ffmpeg)
```

A concrete run, lines 1 to 14 of a fetched song, grouped for a generator
that makes 4 to 10 second clips:

```bash
python3 scripts/fetch_lrclib.py --track "Song Title" --artist "Artist" --list
python3 scripts/fetch_lrclib.py --track "Song Title" --artist "Artist" --index 0 --out-dir project/
python3 scripts/build_timeline.py project/song.lrc --from-line 1 --to-line 14 --lead-in 1.3 --out project/timeline.json
python3 scripts/plan_scenes.py project/timeline.json --fps 24 --max-clip 10 --min-clip 4 --group-short-lines --out project/plan.json
# generate and QC the clips, fill in project/manifest.json, then:
python3 scripts/qc_contact_sheet.py project/clips/*.mp4 --out project/qc/clips.jpg
python3 scripts/assemble.py project/manifest.json
```

Try it offline first on the synthetic example in
`examples/synthetic-paper-boat/`.

Unit tests (standard library only): `python3 -m unittest discover -s tests`

Fetched lyrics stay in your local project folder. They are git-ignored here
on purpose — keep them out of your repos too.

## Repository structure

```
sonorama/
  .claude-plugin/
    plugin.json                   # Claude Code plugin manifest (single root skill)
    marketplace.json              # this repo as its own plugin marketplace
  SKILL.md                        # the skill: binding workflow, gates, recovery
  skill.yaml                      # Muse descriptor
  references/
    timing-and-lyrics.md          # LRCLIB, line starts, gaps, word timing, rounding
    script-and-story.md           # one scene per line, choruses, instrumentals
    character-consistency.md      # locks, reference sheets, rejection criteria
    camera-direction.md           # moves, transitions, motion prompts
    generation-adapters.md        # mapping the plan onto your generator, cost, refusals
    typography.md                 # per line, per word, dynamic typography
    editing-and-qc.md             # assembly, retiming, contact sheets, QC gates
    rights-and-publishing.md      # muted delivery, platform library, publishing rules
  scripts/
    fetch_lrclib.py  build_timeline.py  plan_scenes.py
    assemble.py      qc_contact_sheet.py
    sonorama_common.py              # shared LRC parsing and frame math
  templates/
    intake.md  character-lock.md  scene-script.md
    video-prompt.md  project-manifest.example.json
  examples/                       # synthetic mini-song + origin case study (no lyric text)
  tests/
```

## Limitations, stated plainly

- **Generators drift.** Locks, stills-first, and QC reduce it a lot; nothing
  eliminates it. Budget retries, and expect grouped takes to be the first
  place continuity breaks — drift risk rises after every in-take transition.
- **Not every song films well.** Story lyrics with drawable actions work
  best. Abstract, repetitive, or list-like lyrics give the camera nothing to
  do, and the skill will tell you so at intake rather than after the spend.
- **Timing is only as good as the source.** Community synced lyrics can be
  off by a few tenths of a second, and some recordings have none. Line
  starts are all LRCLIB promises; word timing needs more (see above).
- **Cost scales with seconds.** A whole song is many generated clips. The
  skill prices it first and stops at the budget you approved — it will not
  quietly switch accounts or spend through a cap.
- **Resolution is what your generator gives.** Assembly does not invent
  detail; mixed-resolution projects are reported as what they really are.
- **Content filters refuse things.** Sometimes unclearly, usually with a
  refund. The skill simplifies, retries once, then restages — and tells you.

## Rights

Songs and lyrics belong to their writers and rights holders. Sonorama
contains no lyric text and no audio, fetches timing for your local project,
and delivers muted video by default so the song can be attached through a
platform's licensed library. What you may publish, and where, depends on
the song, the platform, and your rights — `references/rights-and-publishing.md`
covers the routes, but it is not legal advice. The skill never publishes
anything without an explicit order naming the action and the destination.

## Origin

Sonorama was extracted from a real production: a two-part cinematic video of
an Arabic story song, built line by line against LRCLIB timings — a poor
young man, a distant palace, one scene per line, grouped takes, drift caught
on contact sheets and cut around, muted delivery. The lessons that cost
credits to learn (locks, stills before motion, cut before the drift, never
call an estimate exact) are the rules in this repo. The case study in
`examples/` covers the timings and structure only, with no lyric text.

## License

MIT — see [LICENSE](LICENSE). Copyright © 2026 Ahmed Taboubi.
