# Changelog

All notable changes to Sonorama are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Proper Claude installation. `.claude-plugin/plugin.json` and
  `.claude-plugin/marketplace.json` make this repo its own Claude Code
  plugin marketplace: `claude plugin marketplace add Btt1996/sonorama`,
  then `claude plugin install sonorama@sonorama-marketplace`, invoked as
  `/sonorama:sonorama`. The plugin is the single root `SKILL.md`, with no
  `skills/` directory and no `skills` manifest key, per Anthropic's plugin
  docs. No fixed plugin version, so git-hosted installs track commits.

### Fixed

- README install section. Clone-first framing replaced with the routes that
  actually exist: Claude Code marketplace (recommended), Claude.ai and
  Desktop skill ZIP upload with the skill folder as the ZIP root, standalone
  personal/project skill as a labelled manual alternative, Muse, and
  Codex or generic agents.

## [0.1.0] - 2026-12-12

First release. Extracted and generalised from a real line-by-line cinematic
song production; agent-agnostic, with video generators treated as adapters.

### Added

- `SKILL.md` — the binding workflow: concise intake (song, exact section,
  lyric display per line / per word / dynamic / none, look, delivery),
  timing, script, character and place locks, priced generation plan with an
  approval gate, stills before motion, per-clip visual QC, exact-timing
  assembly, final QC, muted delivery, and failure recovery.
- References: `timing-and-lyrics.md`, `script-and-story.md`,
  `character-consistency.md`, `camera-direction.md`,
  `generation-adapters.md`, `typography.md`, `editing-and-qc.md`,
  `rights-and-publishing.md`.
- Scripts (Python 3 standard library; assembly and QC use `ffmpeg`):
  `fetch_lrclib.py`, `build_timeline.py`, `plan_scenes.py`, `assemble.py`,
  `qc_contact_sheet.py`, with unit tests.
- Templates: intake, character lock, scene script, video prompt, and an
  example project manifest.
- Examples: a synthetic original mini-song end to end, and the origin
  production as a case study covering timings and structure only — no lyric
  text anywhere in the repo.
- Muse descriptor (`skill.yaml`) alongside the standard `SKILL.md`
  frontmatter, so the same repo installs as a Claude skill, a Muse custom
  skill, or a plain folder any agent can be pointed at.

### Rules baked in from the origin production

- LRCLIB gives line starts only; long gaps are line + instrumental, and
  frame rounding is reported honestly.
- Word timing is exact only from a word-timed source or forced alignment on
  user-supplied audio; estimates are labelled estimates.
- Verbatim character/place locks and style suffix; approve the still before
  spending video credits; cut before the drift.
- Grouped takes for short lines, with foreground-wipe transitions, a
  continuing tail shot, and split-and-retime when a transition lands off the
  beat.
- Cost estimate and approval before generating; capped retries; refusals and
  refunds handled explicitly.
- Visual QC on contact sheets is mandatory; technical QC alone never passes.
- Muted delivery by default, no downloaded music embedded, no publishing
  without an explicit order naming the action and destination.
