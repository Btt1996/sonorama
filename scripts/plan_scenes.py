#!/usr/bin/env python3
"""Plan scenes and generator clips from a Sonorama timeline JSON.

Rules, kept deliberately mechanical so the story stays yours:

* one scene per lyric line, at the line's exact relative boundaries
* spans longer than ``--max-scene`` (default 6 s) split into equal
  continuation scenes (13 s -> 3 x 4.333 s, never a tiny remainder);
  instrumental gaps and lead-in become their own ``instrumental_gap``
  scenes, split the same way
* scenes under ``--very-short`` (default 1 s) are flagged, not merged away
* with ``--group-short-lines``, consecutive scenes shorter than
  ``--min-clip`` are packed into one generation clip of at most
  ``--max-clip`` seconds, with the exact internal boundaries recorded so
  the finished clip can be split/retimed back onto the lyric timings
* generation length is whole seconds, rounded up (and at least
  ``--min-clip``), with the surplus tail stated: generate long, trim the
  tail, never stretch a short take to fit unless you choose to
* frame math at ``--fps``: every boundary rounds to its nearest frame, and
  each scene/plan reports frames, actual duration and the honest delta
  (81.21 s at 24 fps is 1949 frames = 81.2083 s, not 81.21 s)

Output: plan JSON plus a Markdown skeleton -- a scene table with blank
action / camera / prompt columns.  This script invents no story, no
characters and no prompts.

Example:
    plan_scenes.py timeline.json --fps 24 --max-scene 6 --max-clip 8 \\
        --min-clip 4 --group-short-lines --out plan.json --markdown plan.md
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sonorama_common import (  # noqa: E402
    SonoramaError, boundary_frame, format_time, frame_math, read_json,
    round_floats, write_json,
)

EPS = 1e-9


def split_span(start, end, max_scene):
    """Split [start, end) into the fewest equal parts each <= max_scene."""
    span = end - start
    if span <= EPS:
        return []
    count = max(1, math.ceil(span / max_scene - EPS))
    step = span / count
    return [(start + i * step, end if i == count - 1 else start + (i + 1) * step)
            for i in range(count)]


def _scene(kind, start, end, fps, very_short, line=None, part=None, parts=None):
    frame_start, frame_end = boundary_frame(start, fps), boundary_frame(end, fps)
    frames = frame_end - frame_start
    flags = []
    if end - start < very_short:
        flags.append("very_short")
    if frames <= 0:
        flags.append("zero_frames_at_fps")
    if line and "long_gap_likely_instrumental" in line.get("flags", []):
        flags.append("line_likely_includes_instrumental")
    return {
        "kind": kind,
        "line_index": line["index"] if line else None,
        "text": line["text"] if line else "",
        "part": part, "parts": parts,
        "relative_start": start, "relative_end": end,
        "duration": end - start,
        "frame_start": frame_start, "frame_end": frame_end,
        "frames": frames,
        "actual_duration_at_fps": frames / fps,
        "delta_seconds": frames / fps - (end - start),
        "flags": flags,
    }


def plan_scenes(timeline, fps=24, max_scene=6.0, very_short=1.0,
                max_clip=8.0, min_clip=4.0, group_short_lines=False):
    """Build the plan dict from a timeline dict.  See module docstring."""
    if fps <= 0 or max_scene <= 0 or max_clip <= 0 or min_clip < 0 or very_short < 0:
        raise SonoramaError("fps, --max-scene and --max-clip must be positive; "
                            "--min-clip and --very-short non-negative")
    if min_clip > max_clip:
        raise SonoramaError("--min-clip cannot exceed --max-clip")
    lines = timeline.get("lines")
    if not isinstance(lines, list) or not lines:
        raise SonoramaError("timeline has no lines (is this a sonorama-timeline JSON?)")
    total = timeline.get("metadata", {}).get("total_duration")
    if total is None:
        total = max(line["relative_end"] for line in lines)

    scenes, cursor = [], 0.0
    for line in sorted(lines, key=lambda l: l["relative_start"]):
        start, end = float(line["relative_start"]), float(line["relative_end"])
        if start > cursor + EPS:  # lead-in / instrumental gap
            parts = split_span(cursor, start, max_scene)
            scenes += [_scene("instrumental_gap", a, b, fps, very_short,
                              part=i + 1, parts=len(parts))
                       for i, (a, b) in enumerate(parts)]
        parts = split_span(start, end, max_scene)
        for i, (a, b) in enumerate(parts):
            kind = "lyric" if i == 0 else "lyric_continuation"
            scenes.append(_scene(kind, a, b, fps, very_short, line=line,
                                 part=i + 1, parts=len(parts)))
        cursor = max(cursor, end)
    if total > cursor + EPS:  # trailing instrumental inside the window
        parts = split_span(cursor, float(total), max_scene)
        scenes += [_scene("instrumental_gap", a, b, fps, very_short,
                          part=i + 1, parts=len(parts))
                   for i, (a, b) in enumerate(parts)]
    for i, scene in enumerate(scenes, start=1):
        scene["scene"] = i

    groups, warnings = group_scenes(
        scenes, max_clip=max_clip, min_clip=min_clip,
        group_short_lines=group_short_lines)
    for group in groups:
        for number in group["scenes"]:
            scenes[number - 1]["generation_group"] = group["group"]
    if any("zero_frames_at_fps" in s["flags"] for s in scenes):
        warnings.append("a scene rounds to zero frames at this fps; "
                        "group it with a neighbour or raise --fps")

    return round_floats({
        "format": "sonorama-plan/1",
        "metadata": {
            "fps": fps, "max_scene_seconds": max_scene,
            "very_short_threshold_seconds": very_short,
            "max_clip_seconds": max_clip, "min_clip_seconds": min_clip,
            "group_short_lines": bool(group_short_lines),
            "total": frame_math(float(total), fps),
            "scene_count": len(scenes), "generation_group_count": len(groups),
            "source_timeline_metadata": timeline.get("metadata", {}),
            "notes": [
                "Boundaries round to the nearest frame; actual durations "
                "and deltas are stated per scene.",
                "Generation clips are whole seconds rounded up: trim the "
                "stated tail, keep internal boundaries exact.",
                "No story, action or prompt is invented here; the Markdown "
                "skeleton leaves those blank for the director.",
            ],
        },
        "warnings": warnings,
        "scenes": scenes,
        "generation_groups": groups,
    })


def group_scenes(scenes, max_clip=8.0, min_clip=4.0, group_short_lines=False):
    """Pack scenes into generation clips; returns ``(groups, warnings)``.

    Without grouping every scene is its own clip.  With it, consecutive
    scenes shorter than ``min_clip`` are packed greedily up to ``max_clip``;
    a scene already >= ``min_clip`` stands alone.  A scene longer than
    ``max_clip`` (possible when --max-scene > --max-clip) is kept whole and
    warned about, never silently cut.
    """
    buckets, warnings, i = [], [], 0
    while i < len(scenes):
        scene = scenes[i]
        if scene["duration"] > max_clip + EPS:
            warnings.append(
                f"scene {scene['scene']} is {scene['duration']:.3f}s, longer than "
                f"--max-clip {max_clip}s; lower --max-scene or raise --max-clip")
            buckets.append([scene]); i += 1; continue
        if not group_short_lines or scene["duration"] >= min_clip - EPS:
            buckets.append([scene]); i += 1; continue
        bucket, total = [scene], scene["duration"]; i += 1
        while i < len(scenes):
            nxt = scenes[i]
            if (nxt["duration"] >= min_clip - EPS
                    or total + nxt["duration"] > max_clip + EPS):
                break
            bucket.append(nxt); total += nxt["duration"]; i += 1
        buckets.append(bucket)

    groups = []
    for number, bucket in enumerate(buckets, start=1):
        start, end = bucket[0]["relative_start"], bucket[-1]["relative_end"]
        needed = end - start
        generate = max(math.ceil(needed - EPS), math.ceil(min_clip - EPS), 1)
        groups.append({
            "group": number,
            "scenes": [s["scene"] for s in bucket],
            "line_indexes": [s["line_index"] for s in bucket],
            "relative_start": start, "relative_end": end,
            "needed_seconds": needed,
            "internal_boundaries": [
                {"after_scene": s["scene"],
                 "offset_in_clip_seconds": s["relative_end"] - start,
                 "relative_time": s["relative_end"]}
                for s in bucket[:-1]
            ],
            "generation_seconds": generate,
            "tail_to_trim_seconds": generate - needed,
            "note": (f"generate {generate}s, use the first {needed:.3f}s, "
                     f"trim {generate - needed:.3f}s of tail"
                     + ("; split at the internal boundaries and retime each "
                        "piece onto its lyric span if the model drifted"
                        if len(bucket) > 1 else "")),
        })
    return groups, warnings


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_markdown(plan):
    """Director's skeleton: exact timings, blank creative columns."""
    meta, total = plan["metadata"], plan["metadata"]["total"]
    out = [
        "# Sonorama scene plan", "",
        f"- Total: {total['nominal_seconds']:.3f}s nominal = {total['frames']} "
        f"frames at {meta['fps']} fps = {total['actual_seconds']:.4f}s actual "
        f"(delta {total['delta_seconds']:+.4f}s)",
        f"- {meta['scene_count']} scenes, {meta['generation_group_count']} "
        f"generation clip(s); max scene {meta['max_scene_seconds']}s, "
        f"clip {meta['min_clip_seconds']}-{meta['max_clip_seconds']}s"
        + (", short lines grouped" if meta["group_short_lines"] else ""),
        "- Action, camera and prompt are intentionally blank: timing is "
        "mechanical, the story is the director's.", "",
    ]
    if plan["warnings"]:
        out += ["## Warnings", ""] + [f"- {w}" for w in plan["warnings"]] + [""]
    out += [
        "## Scenes", "",
        "| Scene | Clip | Time (rel.) | Dur. | Frames | Line | Lyric / gap | Action | Camera | Prompt |",
        "|---:|---:|---|---:|---|---|---|---|---|---|",
    ]
    for s in plan["scenes"]:
        label = s["text"] if s["kind"] != "instrumental_gap" else "(instrumental gap)"
        if s["parts"] and s["parts"] > 1:
            label += f" [{s['part']}/{s['parts']}]"
        if s["flags"]:
            label += " -- " + ", ".join(s["flags"])
        out.append(
            f"| {s['scene']} | {s.get('generation_group', '')} | "
            f"{format_time(s['relative_start'])}-{format_time(s['relative_end'])} | "
            f"{s['duration']:.2f}s | {s['frame_start']}-{s['frame_end']} "
            f"({s['frames']}) | {s['line_index'] or ''} | {_cell(label)} |  |  |  |")
    out += ["", "## Generation clips", "",
            "| Clip | Scenes | Needed | Generate | Trim tail | Internal boundaries (s into clip) |",
            "|---:|---|---:|---:|---:|---|"]
    for g in plan["generation_groups"]:
        bounds = ", ".join(f"{b['offset_in_clip_seconds']:.3f}"
                           for b in g["internal_boundaries"]) or "-"
        out.append(f"| {g['group']} | {', '.join(map(str, g['scenes']))} | "
                   f"{g['needed_seconds']:.3f}s | {g['generation_seconds']}s | "
                   f"{g['tail_to_trim_seconds']:.3f}s | {bounds} |")
    out += ["", "## Continuity notes (fill in before generating)", "",
            "- Characters (exact, repeated verbatim in every prompt): ",
            "- Locations / props that must not drift: ",
            "- Reference frames: ", ""]
    return "\n".join(out)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Plan exact scenes and generation clips from a timeline JSON; "
                    "writes plan JSON + a blank-story Markdown skeleton.")
    parser.add_argument("timeline", help="timeline JSON from build_timeline.py")
    parser.add_argument("--out", default="plan.json",
                        help="output plan JSON (default: plan.json)")
    parser.add_argument("--markdown", default=None,
                        help="Markdown skeleton path (default: --out with .md; "
                             "use --no-markdown to skip)")
    parser.add_argument("--no-markdown", action="store_true",
                        help="do not write the Markdown skeleton")
    parser.add_argument("--fps", type=float, default=24,
                        help="delivery frame rate for boundary math (default: 24)")
    parser.add_argument("--max-scene", type=float, default=6.0,
                        help="split longer spans into equal continuations (default: 6)")
    parser.add_argument("--very-short", type=float, default=1.0,
                        help="flag scenes shorter than this (default: 1)")
    parser.add_argument("--max-clip", type=float, default=8.0,
                        help="longest clip the generator can make (default: 8)")
    parser.add_argument("--min-clip", type=float, default=4.0,
                        help="shortest sensible generation clip; scenes under this "
                             "count as short (default: 4)")
    parser.add_argument("--group-short-lines", action="store_true",
                        help="pack consecutive short scenes into one generation "
                             "clip up to --max-clip, keeping exact internal boundaries")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        fps = int(args.fps) if float(args.fps).is_integer() else args.fps
        plan = plan_scenes(read_json(args.timeline), fps=fps,
                           max_scene=args.max_scene, very_short=args.very_short,
                           max_clip=args.max_clip, min_clip=args.min_clip,
                           group_short_lines=args.group_short_lines)
        write_json(args.out, plan)
        markdown_path = None
        if not args.no_markdown:
            markdown_path = Path(args.markdown or Path(args.out).with_suffix(".md"))
            markdown_path.parent.mkdir(parents=True, exist_ok=True)
            markdown_path.write_text(render_markdown(plan), encoding="utf-8")
    except SonoramaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    total = plan["metadata"]["total"]
    print(f"{plan['metadata']['scene_count']} scene(s), "
          f"{plan['metadata']['generation_group_count']} generation clip(s); "
          f"{total['nominal_seconds']:.3f}s = {total['frames']} frames at "
          f"{plan['metadata']['fps']} fps = {total['actual_seconds']:.4f}s "
          f"(delta {total['delta_seconds']:+.4f}s) -> {args.out}"
          + (f" + {markdown_path}" if markdown_path else ""))
    for warning in plan["warnings"]:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
