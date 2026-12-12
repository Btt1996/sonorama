# Synthetic example — "Paper Boat at Dawn"

**Fully original and synthetic.** The song, lyrics, and timings were invented for this example; no real song is quoted anywhere. It shows the shape of a small Sonorama project end to end, minus the actual generated clips.

Files: `song.lrc` (synced lyrics) · `character-lock.md` · `scene-script.md` · `video-prompts.md` · `manifest.example.json`

## Intake summary

- Part: song time 0:03.00–0:24.00 = 21.00 s (1.00 s lead-in before the first line; offset to report: "video starts at song time 0:03.00").
- Vertical 9:16, 720×1280, 25 fps. Hand-painted 2D animation.
- Typography: per-line (line starts are exact; no word timing exists, so none is claimed).
- Audio: muted delivery.
- Timings here were chosen to land on whole frames at 25 fps for a clean example. Real songs don't cooperate — see fps rounding honesty in `../../references/timing-and-lyrics.md`.

## Timeline

Line starts come from the LRC; each window ends at the next start. The last window (7.00 s) is a line plus outro instrumental, so it is scripted as two beats, not one held shot.

| Segment | Song time | Part time | Duration | Frames @25fps |
|---|---|---|---|---|
| intro (lead-in) | 0:03.00–0:04.00 | 0.00–1.00 | 1.00 s | 25 |
| line 1 | 0:04.00–0:07.20 | 1.00–4.20 | 3.20 s | 80 |
| line 2 | 0:07.20–0:10.00 | 4.20–7.00 | 2.80 s | 70 |
| line 3 | 0:10.00–0:13.60 | 7.00–10.60 | 3.60 s | 90 |
| line 4 | 0:13.60–0:17.00 | 10.60–14.00 | 3.40 s | 85 |
| line 5a (line) | 0:17.00–0:20.40 | 14.00–17.40 | 3.40 s | 85 |
| line 5b (outro) | 0:20.40–0:24.00 | 17.40–21.00 | 3.60 s | 90 |
| **Total** | | | **21.00 s** | **525** |

## Generation plan

Three grouped takes of 7 s each, spatially continuous within each take, split at the real transition frames in the edit so every boundary stays exact:

- **Take A** — intro + lines 1–2: the folding, at the riverbank.
- **Take B** — lines 3–4: the boat travels; transition motivated by passing under the mill bridge.
- **Take C** — line 5a/5b: arrival at the far bank, dawn fully up.

Grouping rationale, drift checks, and retry rules: `../../references/generation-adapters.md`. Assembly reads `manifest.example.json` via `scripts/assemble.py`; QC sheets via `scripts/qc_contact_sheet.py`.
