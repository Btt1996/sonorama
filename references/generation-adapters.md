# Generation adapters

Sonorama is agent-agnostic and generator-agnostic. Claude, Muse, Codex, or any AI with its own image and video tools can run it; Google Flow (Veo / Omni models), Kling, Runway, Pika, Luma, and their peers are **adapter examples only**. Capabilities, durations, and pricing change constantly and differ by plan and region.

**Never hardcode prices or capabilities as fact.** Detect them live, in the user's actual account and tool, at the start of the project, and write down what you saw and when.

## Capability detection checklist

Before planning generation, establish for the tool actually available:

- [ ] **Duration options:** fixed lengths (e.g. 4/6/8 s) or free duration? Minimum and maximum?
- [ ] **Image-to-video:** can a still be the first frame? Can a last frame be specified too?
- [ ] **Reference images / characters:** character references, style references, ingredients — how many, and do they combine with image-to-video?
- [ ] **Seeds:** can a seed be set or reused?
- [ ] **Aspect ratios:** 9:16 and 16:9 natively, or crop-only?
- [ ] **Resolution tiers:** what exists (for example 360p / 720p / 1080p), and what each costs.
- [ ] **Audio:** generated audio on/off? Does disabling it change cost? (Often it doesn't — and muting a clip locally in the edit certainly saves nothing. Cost is set at generation.)
- [ ] **Cost model:** flat per clip, or per second? Per resolution? Credits, tokens, or money? What does a failed or refused generation cost — refunded or not?
- [ ] **Watermark:** visible watermark, invisible provenance marks, on which tiers?
- [ ] **Commercial terms:** does the user's plan allow the intended use (posting, monetisation)? Read the current terms; don't assume.
- [ ] **Queue and limits:** concurrent generations, daily caps, credit renewal timing.

How to check: open the tool's own generation panel and read the duration/resolution/cost readout for the exact settings you plan to use; check the account or credits page for balance and renewal; read the provider's current pricing and terms pages. A blog post or memory of last month's pricing is not detection.

## Cost estimate and approval

Before spending anything:

1. Count planned takes (including a retry allowance — one retry per few clips is realistic).
2. Price them with the **live-detected** cost model. Note the shape of the model: a flat price per clip rewards longer grouped takes; a per-second price makes grouping roughly neutral and resolution the big lever. Lower resolution (e.g. 360p vs 720p) can cost a fraction per second — a legitimate choice for a draft or a budget cut, if the user accepts the quality at delivery size.
3. Present the estimate, the balance if known, and what happens if retries run over. **Get approval before spending.** Credits are the user's money.
4. Track actual spend per clip as you go. If reality diverges from the estimate, stop and re-approve rather than finishing on momentum.

## One line per take vs grouping

**One take per line:**

- Maximum control; each clip starts from its own approved still; drift has less time to develop.
- Expensive under flat per-clip pricing: a 2 s line may cost the same as an 8 s clip, and you generate seconds you will trim away.

**Grouping 2–3 short lines in one take:**

- Cheaper under flat pricing; motion can flow across boundaries; motivated foreground transitions (see `camera-direction.md`) can look genuinely cinematic.
- **Drift risk after transitions is the known failure:** places redesigned on the far side of a transition, costumes changing late in the take, occasional production artefacts in frame. The longer the take, the further it wanders from the approved still.
- The generator will not hit your line boundaries exactly. Plan to split at the **real** transition frame and retime in the edit (see `editing-and-qc.md`). Boundaries in the final film are exact regardless of grouping.

A practical default: group only short, spatially continuous lines (same place, continuous travel); give scene changes, close-ups, and story peaks their own takes from their own stills.

## Take length and the tail

- Generate **longer than the window** when the tool's fixed durations force it, then trim to the exact line length. The window is the contract; the take is raw material.
- Script the tail as a **continuation of the same shot** — he keeps walking, the camera keeps rising — never a new event. If the useful action ends early and the tail invents something, you lose the end of your window to drift.
- Note each clip's last clean frame during QC; assembly cuts before drift, not after.

## Retries and refusals

- **One take, then judge.** Don't batch-generate the whole film unviewed. Generate, inspect, learn what this tool does to your locks, then continue.
- **Retry with a changed variable.** Same prompt, same settings, new hope is a slot machine. Change framing, simplify action, shorten the prompt, or fix the still.
- **Refusals happen**, including to innocent prompts: very detailed continuity descriptions, close framings, and anything resembling protected characters are common triggers. The reliable fix is a **simpler, slightly wider** prompt — fewer stacked instructions, more original and generic description. Check whether the refused generation was refunded before retrying, and record it.
- Set a retry ceiling per scene in advance (two is sane). A scene that fails three times needs rewriting, not a fourth pull.

## Adapter examples

Generic shapes only — verify everything live; this table will age.

| Adapter class | Typical shape | Watch for |
|---|---|---|
| Flow-style studios (e.g. Google Flow with Veo / Omni models) | Scene builder, ingredients/references, fixed or per-second durations by model | Different models in one tool can have opposite cost models (flat per clip vs per second); refusals on detailed prompts |
| Kling / Runway / Luma / Pika class | Image-to-video, camera controls, character or style references on some tiers | Feature gating by plan; watermark on free tiers; duration caps |
| Agent-native generation | Whatever image/video tool the agent itself has | May lack references or seeds; lean harder on written locks and approved stills |
| Local / open models | Full control, seeds, no credits | Hardware limits; identity tools vary; your time is the cost |

Whatever the adapter, the pipeline is the same: locks → approved stills → takes → QC → exact assembly. An adapter that cannot do image-to-video from an approved still is a weak adapter for this skill; say so.
