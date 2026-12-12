# Camera direction

Direct like a film, not a slideshow. The test for every scene: **the subject moves, the camera moves, and the environment reacts** — dust, cloth, water, crowds, light. If only the camera moves over a still subject, that is Ken Burns with extra steps. Reject it at script stage, where it's free.

## Vocabulary that generators understand

Name one primary move per beat. Stacked moves ("crane up while orbiting and zooming") usually collapse into mush.

- **Tracking / dolly alongside:** camera travels with a walking or running subject; background parallax sells speed.
- **Arc / orbit:** camera swings around the subject, revealing what they face. Short arcs (30–60°) hold identity better than full circles.
- **Crane / rise:** camera lifts from street level to rooftops, or descends from a tower to a face. The classic "distance between him and the palace" shot.
- **Push-in / pull-back:** use sparingly. A slow push-in is not a default; it is punctuation for a realisation. If every scene pushes in, none of them mean anything.
- **Rack focus:** foreground object sharp, subject soft, then swap. Good for gates, bars, windows, held objects.
- **Foreground parallax / wipe:** camera passes behind laundry, columns, market awnings, rigging; layers slide at different speeds.
- **Low angle / high angle:** low makes guards and gates monumental; high makes the character small in the city. Angle is story.
- **Whip pan:** fast swing between two subjects; ideal for very short lines and comic or violent beats.
- **Handheld follow:** slight instability behind a running subject; energy, at some risk to identity.
- **Static with action through frame:** allowed when the action itself is strong — a crowd surging past a still character. Static camera, never static scene.

Specify direction and speed in plain words ("camera tracks left to right at his walking pace, slightly low"). Generators follow concrete spatial language better than film-school jargon alone.

## Rules of motion

1. **Action starts immediately.** Frame 1 is already moving — mid-stride, mid-gesture, door already swinging. Line windows are too short for wind-ups.
2. **One idea per beat.** A beat is one action plus one camera move. Two actions need two beats.
3. **Movement has a destination.** "He walks" drifts; "he crosses the courtyard to the well and stops, hand on the rope" lands somewhere the next scene can start from.
4. **End frames matter.** Know what the last frame of each clip looks like; it is either the next scene's starting frame or a deliberate cut. Accidental endings make accidental edits.
5. **Vary scale deliberately.** Wide → medium → close across a verse; don't deliver fourteen medium shots. Check the contact sheet for repetition (see `editing-and-qc.md`).

## Transitions motivated by foreground

When grouping lines in one take, or planning cuts that feel continuous, let the world do the transition. The camera passes through or behind something, and the scene changes in the occlusion:

- mist, steam, smoke, dust storm
- a torch or lantern flaring across the lens
- laundry lines, sails, curtains, market awnings
- gates, arches, doorways, tunnels, closing doors
- water surface, rain on the lens, a crowd crossing frame

Motivated transitions hide the seam and give the generator a physical reason to change the scene. Unmotivated "then the scene changes to…" invites morphing and redesign — the known failure where a place comes back different after the transition. Even with a good transition, verify identity on both sides and be ready to split the take at the real transition frame in the edit.

## Aspect ratio composition

Decide aspect at intake; it changes every composition.

**Vertical 9:16** (Shorts/Reels/TikTok):

- Stack the story vertically: character low, destination high (rooftop below, tower above) — vertical frames are built for longing and climbing.
- Keep faces and action in the middle band; platform UI covers top and bottom. Leave the lyric zone clear of both UI and faces.
- Lateral tracking still works, but subjects exit frame fast; prefer tracking toward/away, arcs, and cranes.
- Wide shots must be bold: one silhouette, one landmark, strong colour separation.

**Horizontal 16:9:**

- Distance reads laterally: character at one edge, palace at the other, city between.
- Group scenes, landscapes, and travel get room to breathe.
- Lyric text usually sits lower-third; compose horizons accordingly.

**Phone-size readability, either way:** most viewers see this small. One clear subject, strong silhouette, costume colour separated from background, no story-critical detail smaller than a face. If a frame doesn't read as a thumbnail, it doesn't read.

## Prompting the move

A workable video prompt order:

1. Character lock + place lock (verbatim).
2. Starting situation (matches the approved still).
3. Action, with destination, starting immediately.
4. Camera move, one, with direction and speed.
5. Environment reaction (dust, cloth, light, crowd).
6. Negative locks, brief.
7. Fixed style suffix.

See `templates/video-prompt.md`. If a detailed prompt is refused, a simpler and slightly wider version of the same shot often succeeds — widen the framing, shorten the lock to essentials, drop stacked instructions.
