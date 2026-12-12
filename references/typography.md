# Dynamic lyric typography

Lyrics on screen are an **editing layer**, rendered by your editing tools from the cue file. They are never AI-generated into the video: generated text misspells, drifts, and cannot be retimed. Every prompt carries "no text, no subtitles" so the layer stays yours.

At intake, ask which mode the user wants:

- **Per-line:** the whole line appears on its exact boundary. Always honest — line starts are real data.
- **Per-word:** words appear or highlight in time. Exact only with enhanced LRC or forced alignment; otherwise estimated and labelled as such (see `timing-and-lyrics.md`).
- **None:** pure film. Legitimate, especially when the platform will show its own lyrics or the user wants the images to carry it.

## Movement relative to tone

Dynamic typography moves like the song feels, not like a caption track:

- A rising, hopeful line drifts **up**; a falling or resigned line sinks **down**.
- Travel and urgency move text **across** the frame, with or against the camera's motion.
- A whispered line fades in small and still; a shouted chorus line lands large, fast, centred.
- Scale and weight follow intensity; colour stays in the film's palette.

Keep a system: two or three movement behaviours mapped to moods, reused consistently. A different animation per line is noise. Text must be fully readable for most of its window — motion is entrance and drift, not a chase. Very short lines get instant-on, minimal movement; nobody reads a line that is still arriving when it leaves.

## Safe zones and composition

- Platform UI owns the edges: in 9:16, keep text clear of the top bar, the bottom caption/action area, and the side button column. Check the current safe zones for the target platform; they change.
- Use the negative space composed into each scene (see `character-consistency.md`). If text would cover a face, the scene or the text position is wrong — fix one, don't shrink text into illegibility.
- One text zone per scene, decided in the script. Text jumping zones every line exhausts the eye; move zones at section changes, not line changes.

## Legibility

- Strong contrast against the actual frames, not an assumed background. A subtle outline, shadow, or soft dark gradient behind the text band beats hoping the sky stays dark.
- Test on the brightest and busiest frame of each scene, at phone size.
- Font choice carries tone — a classical serif or calligraphic face for an old-city ballad, a clean grotesque for a modern track — but legibility outranks decoration. Confirm the font's licence allows the intended use.
- No clipped text, ever: check the longest line at the chosen size before rendering everything.

## RTL and Arabic care

Arabic (and Hebrew, Persian, Urdu) lyrics need a real text stack, not hope:

- Use a renderer with proper **shaping** (letters join correctly) and **bidi** handling. If letters render disconnected or in reverse order, the stack is broken — fix the stack.
- **Never reverse text manually** to compensate. Manual reversal breaks shaping, punctuation, and mixed-direction lines, and fails differently on every renderer.
- Use a font with genuine Arabic support, and check the specific script needs (diacritics, regional letterforms) against the lyric text.
- **Test-render** several lines — including one with punctuation, one with a number, one long line — and inspect them visually before the full render. Ideally have a reader of the language check the test.
- Per-word highlighting in Arabic must highlight shaped words in context; naive word-splitting can break joins at boundaries. If the tool can't do it cleanly, per-line mode is the honest choice.
- Digits: use Western digits 0-9 by default in overlays and counters unless the user asks otherwise.

The same discipline applies to any script: correct font, correct shaping, visual test, native-reader check when possible.

## Word highlight modes

- **Karaoke fill:** words change colour as sung. Needs trustworthy word timing; estimated timing looks broken here first.
- **Pop-in:** words appear one by one. Forgiving of small timing errors; energetic.
- **Emphasis only:** full line shown, key word scales or colours on its beat. Elegant, and the safest with estimated timing.

Whichever mode: cue times come from the timeline file, the estimate label stays in the project notes, and the delivery report states which timing class the typography used.

## None mode

No text is a design choice, not a missing step. Compose without reserving a text band, let faces use the frame, and note in the delivery report that lyrics were intentionally omitted — the user may add platform captions later, which is their call.
