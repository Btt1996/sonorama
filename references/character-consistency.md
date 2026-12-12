# Character consistency

The single hardest problem in AI song films is not beauty, it is identity: the same person, in the same clothes, in the same place, twenty clips in a row. Consistency is engineered before generation, not hoped for during it.

## The character lock

Write one **verbatim, repeatable description** per character and paste it unchanged into every prompt. Paraphrasing the lock between prompts is how drift starts. A complete lock covers:

- **Age and build:** "a lean young man of about 22, narrow shoulders, slightly too tall for his clothes".
- **Face:** shape, brows, nose, eyes — few traits, strongly chosen. Three memorable traits beat ten vague ones.
- **Hair:** colour, length, how it falls, head covering if any.
- **One distinguishing mark:** a scar, a missing button, a red thread on the wrist, a chipped tooth. Something a viewer can track at phone size.
- **Exact costume, layer by layer, with colours:** "sand-coloured linen shirt, sleeves rolled to the elbow; dark teal open vest; brown sash belt; loose off-white trousers gathered at the ankle; worn leather sandals." Colours are identity — never leave them to the model.
- **Props the character owns:** the satchel, the lantern, the letter. Say which hand or shoulder, and keep it there.

Keep the lock as short as completeness allows. Extremely long continuity prompts are sometimes refused outright by generators, and long prompts also dilute each other's details. If a detailed prompt is refused, simplify the scene description first and shorten the lock to its load-bearing traits — don't just resubmit.

## Place lock and style suffix

Places drift as badly as faces. A palace redesigned between clips — different domes, different gate, different colour — is a classic grouped-take failure. Lock each recurring place:

- **Architecture:** silhouette, number of towers/domes, gate shape, materials, one signature feature ("a single tall tower with a turquoise dome, left of centre").
- **Geography:** what is near what; where the character watches it from.
- **Palette and lighting:** time of day progression, dominant colours, light quality ("late-afternoon gold, long shadows, dust in the air").

End every prompt with the same **fixed style suffix**: medium and rendering ("cinematic live-action, photorealistic, 35mm film grain" or "hand-painted 2D animation, visible brushwork"), aspect, and quality terms. One style for the whole film; mixing styles mid-song reads as an accident unless the story demands it.

## Reference sheets and approved stills

1. Generate a **character reference sheet** first: front, three-quarter, profile, full body, plain background — plus the hero place as a clean establishing still.
2. Crop usable references from the sheet (face crop, full-body crop) if the generator accepts reference images.
3. **Approve stills before spending video credits.** Stills are cheap or free in most tools; video is not. Every scene starts from an approved starting frame.
4. **Animate the approved frame only.** Image-to-video from a locked still is far more consistent than text-to-video from scratch. If the still is wrong, fix the still — video generation will not fix it, it will animate the mistake.

Where the generator supports character/reference features, use them *in addition to* the written lock, not instead of it. Features change; the lock is portable.

## Negative locks

State what must never change, briefly, in every prompt or the tool's negative field:

- "Same face, same costume, same colours throughout. No new characters. No modern objects. No text, no subtitles, no watermark."
- Era locks matter: no phones, cars, power lines, or plastic in a pre-modern world; no medieval props in a modern one.
- Keep negatives short. A wall of prohibitions can trigger refusals or crowd out the action.

## Composition for consistency

- **Hands simple.** Hands are where generators fail most visibly. Prefer actions where hands grip one clear object, rest, or stay out of close-up. Avoid counting fingers, intricate gestures, eating, and writing in close-up.
- **Lyric negative space.** If typography is planned, compose with a calmer band (sky, wall, water, shadow) where text will sit. Decide the text zone per scene in the script, not in the edit.
- **Faces at readable distance.** Extreme close-ups maximise drift visibility; medium shots with strong costume colour carry identity more reliably. Spend close-ups where the story earns them.

## Original characters only

Characters are original inventions. A poor young man in an old Arabian city is a setting and an archetype; a specific studio's character — face, costume, name, sidekick — is someone else's property and a common refusal trigger besides. The same applies to real performers: do not clone the singer's face or voice. If a prompt is refused for third-party content, the fix is a more original, more generic description, not a euphemism for the same character.

## Rejection criteria

Reject (or cut before) any take where:

- [ ] Face, age, or build reads as a different person.
- [ ] Costume colours, layers, or the distinguishing mark changed.
- [ ] The place was redesigned (silhouette, gate, tower count, palette).
- [ ] Extra characters appeared, or a character duplicated.
- [ ] Production artefacts are visible — a camera boom, rig, or crew reflection in frame has happened in real takes; check edges and reflective surfaces.
- [ ] Hands or limbs are malformed at delivery size.
- [ ] Text, subtitles, logos, or watermarks are baked into the image.
- [ ] The style shifted (photoreal → illustration, grain gone, palette cold).
- [ ] The action doesn't happen, or happens after the line window ends.

Drift often begins **later in a take** — the first seconds honour the still, then the costume or palace quietly redesigns itself, especially after an in-take transition. A take is not pass/fail as a whole: the usable prefix may be exactly what the edit needs. Note the last clean frame for every clip (see `editing-and-qc.md`).
