# Editing and QC

Generation makes raw material. The film is made here: exact boundaries, drift excluded, and a human-grade look at every frame that matters.

## Exact frame boundaries

- Boundaries come from the timeline, rounded to frames **once** (see `timing-and-lyrics.md`). Segment durations derive from rounded boundaries, so the film's total is the window's total, not a sum of rounding errors.
- Be honest about fps arithmetic in every report: 81.21 s at 24 fps = 1949.04 frames → **1949 frames = 81.208 s**. "Exactly 81.21 s" is not a thing a 24 fps file can be.
- `scripts/assemble.py` builds the film from a manifest of segments (`label`, `clip`, `source_start`, `duration`) at a fixed fps, width, and height. The manifest is the edit, in text: reviewable, diffable, re-runnable. See `templates/project-manifest.example.json`.

## Cutting grouped takes

A grouped take contains 2–3 lines and at least one transition the generator placed where it liked:

1. Find the **real transition frame** — where the occlusion, whip, or scene change actually happens — by inspecting frames, not by trusting the prompt's intentions.
2. **Split there and retime:** each piece is trimmed (or, within reason, speed-adjusted a few percent) so its line lands on the exact boundary. Large speed changes look wrong; if a piece is far too short or long, the take is wrong, not the timeline.
3. **Cut before drift.** Every clip has a last clean frame from QC. If drift starts inside the needed window, options in order: use an earlier portion of the take, cut to a detail or reaction beat, regenerate that scene alone. Shipping the drift because the timing was convenient is not an option.

Trim heads too: generators often spend the first frames settling. The window should open on action already moving.

## Audio

- **Muted by default.** The standard delivery is a silent film the user pairs with the song in the platform's own library (see `rights-and-publishing.md`). Generated clip audio — ambience, mumbled pseudo-speech — is discarded unless the user explicitly wants a sound-designed version.
- If the user supplies licensed audio and asks for a muxed cut, offset it by the documented song-time start, and verify sync on the first and last line, not just the first.
- Verify the delivered file's streams: a "muted" file should have no audio stream, or a deliberately silent one if a platform requires it. Say which.

## Contact sheets and visual inspection

Technical QC is necessary and insufficient. A file can be the right duration, resolution, and frame count while the palace changes colour at second 30.

- `scripts/qc_contact_sheet.py` extracts frames — first, middle, last of every segment, plus transition neighbourhoods — into sheets you can actually look at.
- **Look at them.** Every segment, at delivery aspect. Check identity against the locks, place against the place lock, edges for artefacts (a camera boom in frame is a real, observed failure), hands, baked-in text, style.
- Inspect transitions frame by frame where takes were split; one morphing frame at a boundary is visible to every viewer who pauses.
- Watch the assembled film through at least once at phone size. Contact sheets catch identity; playback catches rhythm, dead air, and motion that goes nowhere.

## Design gate

Before delivery, the film must pass, honestly:

- [ ] **Frame 1 reads.** The opening frame alone tells a viewer what kind of film this is.
- [ ] **No dead frames:** no shot with more than ~40% empty, purposeless frame; no window where nothing moves.
- [ ] **Recognisable muted:** with no audio, the story and the character are followable start to finish.
- [ ] **One style:** rendering, palette, and grain consistent across every clip.
- [ ] **Composition varies:** scale and angle change across the film; not fourteen identical medium shots.
- [ ] **No clipped text:** typography fully inside safe zones, longest line checked, RTL shaping verified if applicable.
- [ ] Identity holds: same faces, costumes, places in the last clip as the first.
- [ ] Every boundary on its line; short lines exact, not approximated.

A failed gate item is fixed or explicitly reported to the user as a known flaw with options. It is never silently shipped.

## Technical verification

Probe the final file and record:

- Duration and frame count vs. the timeline's expectation.
- Resolution, fps, codec; aspect as ordered.
- Audio streams: none / silent / muxed, as intended.
- File size and location.

## Delivery report

Every delivery ships with a short report:

- Song, version/record used, part window in song time, and the **offset** ("video starts at song time 0:50.00") the user needs when attaching audio.
- Timing class: line starts exact; word timing exact/estimated/none.
- Scene count, grouping decisions, retries, and any scene that was cut short or replaced.
- Known flaws, plainly: minor drift accepted where, resolution tier chosen and why.
- Technical probe results.
- What was **not** done: not published, no audio embedded — whatever applies.

The report is part of the deliverable. A film without its offset and its honest flaw list is half delivered.
