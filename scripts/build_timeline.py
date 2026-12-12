#!/usr/bin/env python3
"""Turn an LRC file into an exact, honest timeline JSON (plus optional CSV).

Selections (choose one):

* whole song (default): from 0:00 -- or the first lyric with
  ``--start-at-first-line`` -- to ``--duration`` / the ``[length:]`` tag /
  a trailing empty marker
* lines: ``--from-line N --to-line M`` (1-based, inclusive, counting
  non-empty lyric lines only), optionally with ``--lead-in S`` seconds of
  video before the first selected line
* timestamps: ``--start T --end T`` (seconds or ``m:ss.xx``).  The window
  is kept exactly as given; lines overlapping it are included and clipped
  to it (flagged ``clipped``), and silence/instrumental stretches stay as
  real gaps between lines.

Line ends are inferred: the next timed entry (lyric or empty-text marker),
else the song duration.  If the last selected line has no knowable end this
script stops and asks for ``--duration`` rather than inventing one.  Empty
timed lines are instrumental/end markers: they end the previous line and
the stretch until the next lyric remains a gap in the timeline.

Flags per line: ``long_gap_likely_instrumental`` (span >= --long-gap,
default 8 s -- singing probably stops well before the end), ``very_short``
(< --very-short, default 1 s), ``clipped``, ``ends_at_marker``,
``ends_at_song_duration``.

Example:
    build_timeline.py song.lrc --from-line 1 --to-line 14 --lead-in 1.3 \\
        --duration 208 --out timeline.json --csv timeline.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sonorama_common import (  # noqa: E402
    TIMING_HONESTY_NOTE, SonoramaError, format_time, parse_lrc, parse_time,
    round_floats, write_json,
)

EPS = 1e-9


def lyric_lines(entries, duration=None):
    """Non-empty entries with inferred ends and 1-based indexes.

    A line's end is the next timed entry's start (lyric or empty marker),
    else ``duration``, else ``None`` (unknown -- never guessed).
    """
    lines = []
    for i, entry in enumerate(entries):
        if not entry["text"]:
            continue
        end, end_source = None, None
        if i + 1 < len(entries):
            end = entries[i + 1]["start"]
            end_source = "marker" if not entries[i + 1]["text"] else "next_line"
        elif duration is not None:
            end, end_source = float(duration), "song_duration"
        lines.append({
            "index": len(lines) + 1,
            "text": entry["text"],
            "start": entry["start"],
            "end": end,
            "end_source": end_source,
            "words": [dict(w) for w in entry.get("words", [])],
            "source_line": entry.get("source_line"),
        })
    return lines


def _require_end(line):
    if line["end"] is None:
        raise SonoramaError(
            f"line {line['index']} ({format_time(line['start'])}) has no knowable "
            "end: no following timed entry and no song duration. Pass "
            "--duration SECONDS (or add a [length:] tag / trailing empty marker)."
        )
    return line["end"]


def select_lines(lines, duration=None, from_line=None, to_line=None,
                 start=None, end=None, lead_in=0.0, start_at_first_line=False):
    """Resolve a selection into ``(window_start, window_end, chosen, info)``.

    ``chosen`` lines keep their original indexes; in timestamp mode their
    start/end are clipped to the window and ``clipped`` is set on the copy.
    """
    if not lines:
        raise SonoramaError("no lyric lines found (only metadata/markers?)")
    if lead_in < 0:
        raise SonoramaError("--lead-in must be non-negative")
    line_mode = from_line is not None or to_line is not None
    time_mode = start is not None or end is not None
    if line_mode and time_mode:
        raise SonoramaError("choose either --from-line/--to-line or --start/--end, not both")

    if line_mode:
        first = 1 if from_line is None else from_line
        last = len(lines) if to_line is None else to_line
        if first < 1 or last > len(lines) or first > last:
            raise SonoramaError(
                f"line range {first}..{last} invalid: the song has "
                f"{len(lines)} lyric line(s), 1-based")
        chosen = [dict(line) for line in lines[first - 1:last]]
        window_start = max(0.0, chosen[0]["start"] - lead_in)
        window_end = _require_end(chosen[-1])
        info = {"mode": "lines", "from_line": first, "to_line": last,
                "lead_in_seconds": lead_in}
    elif time_mode:
        if start is None or end is None:
            raise SonoramaError("timestamp selection needs both --start and --end")
        window_start, window_end = float(start), float(end)
        if window_end <= window_start:
            raise SonoramaError("--end must be after --start")
        if lead_in:
            raise SonoramaError("--lead-in only applies to line selection; "
                                "move --start earlier instead")
        chosen = []
        for line in lines:
            line_end = line["end"] if line["end"] is not None else window_end
            if line["start"] < window_end - EPS and line_end > window_start + EPS:
                copy = dict(line)
                copy["clipped"] = (line["start"] < window_start - EPS
                                   or line_end > window_end + EPS
                                   or line["end"] is None)
                copy["start"] = max(line["start"], window_start)
                copy["end"] = min(line_end, window_end)
                chosen.append(copy)
        if not chosen:
            raise SonoramaError(
                f"no lyric lines overlap {format_time(window_start)}.."
                f"{format_time(window_end)}")
        info = {"mode": "timestamps"}
    else:
        if lead_in and not start_at_first_line:
            raise SonoramaError("--lead-in needs line selection or "
                                "--start-at-first-line (whole song starts at 0:00)")
        chosen = [dict(line) for line in lines]
        window_start = chosen[0]["start"] if start_at_first_line else 0.0
        window_start = max(0.0, window_start - lead_in) if start_at_first_line else 0.0
        window_end = float(duration) if duration is not None else _require_end(chosen[-1])
        # A duration shorter than a trailing marker clips lines below,
        # and the clipped flag says so.
        for line in chosen:
            if line["end"] is not None and line["end"] > window_end + EPS:
                line["end"] = window_end
                line["clipped"] = True
        chosen = [l for l in chosen if l["start"] < window_end - EPS]
        if not chosen:
            raise SonoramaError("song duration ends before the first lyric line")
        info = {"mode": "whole_song", "start_at_first_line": bool(start_at_first_line)}

    if window_end <= window_start:
        raise SonoramaError("selection window is empty or backwards")
    info.update({"song_start": window_start, "song_end": window_end,
                 "total_duration": window_end - window_start})
    return window_start, window_end, chosen, info


def build_timeline(lrc_text, duration=None, from_line=None, to_line=None,
                   start=None, end=None, lead_in=0.0, start_at_first_line=False,
                   long_gap=8.0, very_short=1.0, apply_offset=True, source=None):
    """Full timeline dict from LRC text.  See module docstring for rules."""
    if long_gap <= 0 or very_short < 0:
        raise SonoramaError("--long-gap must be positive and --very-short non-negative")
    parsed = parse_lrc(lrc_text, apply_offset=apply_offset)
    metadata = parsed["metadata"]
    if duration is None:
        duration = metadata.get("length_seconds")
    if duration is not None and duration <= 0:
        raise SonoramaError("--duration must be positive")
    lines = lyric_lines(parsed["entries"], duration=duration)
    window_start, window_end, chosen, info = select_lines(
        lines, duration=duration, from_line=from_line, to_line=to_line,
        start=start, end=end, lead_in=lead_in,
        start_at_first_line=start_at_first_line)

    out_lines = []
    for pos, line in enumerate(chosen):
        line_end = _require_end(line)
        span = line_end - line["start"]
        flags = []
        if span >= long_gap:
            flags.append("long_gap_likely_instrumental")
        if span < very_short:
            flags.append("very_short")
        if line.get("clipped"):
            flags.append("clipped")
        if line.get("end_source") == "marker":
            flags.append("ends_at_marker")
        if line.get("end_source") == "song_duration":
            flags.append("ends_at_song_duration")
        gap_after = (chosen[pos + 1]["start"] - line_end
                     if pos + 1 < len(chosen) else window_end - line_end)
        words = []
        raw_words = [w for w in line.get("words", [])
                     if line["start"] - EPS <= w["start"] < line_end - EPS]
        for i, word in enumerate(raw_words):
            word_end = raw_words[i + 1]["start"] if i + 1 < len(raw_words) else line_end
            words.append({
                "text": word["text"],
                "song_start": word["start"], "song_end": word_end,
                "relative_start": word["start"] - window_start,
                "relative_end": word_end - window_start,
                "duration": word_end - word["start"],
            })
        out_lines.append({
            "index": line["index"],
            "text": line["text"],
            "song_start": line["start"],
            "song_end": line_end,
            "duration": span,
            "relative_start": line["start"] - window_start,
            "relative_end": line_end - window_start,
            "gap_after_seconds": max(0.0, gap_after),
            "end_source": line.get("end_source"),
            "flags": flags,
            "words": words,
        })

    return round_floats({
        "format": "sonorama-timeline/1",
        "source": source,
        "metadata": {
            "title": metadata.get("title"),
            "artist": metadata.get("artist"),
            "album": metadata.get("album"),
            "lrc_metadata": metadata,
            "song_duration": duration,
            "lyric_line_count": len(lines),
            "selection": info,
            "total_duration": window_end - window_start,
            "long_gap_threshold_seconds": long_gap,
            "very_short_threshold_seconds": very_short,
            "timing_source": "LRC line starts; ends inferred",
            "timing_honesty_note": TIMING_HONESTY_NOTE,
        },
        "lines": out_lines,
    })


def write_csv(path, timeline):
    """Flat CSV view (words stay in the JSON; flags are ';'-joined)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["index", "text", "song_start", "song_end", "duration",
              "relative_start", "relative_end", "gap_after_seconds",
              "end_source", "flags"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for line in timeline["lines"]:
            row = {k: line.get(k) for k in fields}
            row["flags"] = ";".join(line["flags"])
            writer.writerow(row)
    return path


def build_parser():
    parser = argparse.ArgumentParser(
        description="Build an exact timeline JSON from an LRC file "
                    "(line starts are real; ends are inferred and labelled).")
    parser.add_argument("lrc", help="input .lrc file")
    parser.add_argument("--out", default="timeline.json",
                        help="output timeline JSON (default: timeline.json)")
    parser.add_argument("--csv", help="also write a flat CSV to this path")
    parser.add_argument("--duration", type=parse_time,
                        help="song duration, seconds or m:ss.xx "
                             "(default: [length:] tag if present)")
    parser.add_argument("--from-line", type=int,
                        help="first lyric line, 1-based inclusive")
    parser.add_argument("--to-line", type=int,
                        help="last lyric line, 1-based inclusive")
    parser.add_argument("--start", type=parse_time,
                        help="window start, seconds or m:ss.xx (needs --end)")
    parser.add_argument("--end", type=parse_time,
                        help="window end, seconds or m:ss.xx (needs --start)")
    parser.add_argument("--lead-in", type=float, default=0.0,
                        help="seconds of video before the first selected line "
                             "(line selection or --start-at-first-line; clamped at 0:00)")
    parser.add_argument("--start-at-first-line", action="store_true",
                        help="whole-song mode: start at the first lyric, not 0:00")
    parser.add_argument("--long-gap", type=float, default=8.0,
                        help="flag spans >= this many seconds as "
                             "long_gap_likely_instrumental (default: 8)")
    parser.add_argument("--very-short", type=float, default=1.0,
                        help="flag spans < this many seconds as very_short (default: 1)")
    parser.add_argument("--ignore-offset", action="store_true",
                        help="ignore the LRC [offset:] tag")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        path = Path(args.lrc)
        if not path.is_file():
            raise SonoramaError(f"LRC file not found: {path}")
        timeline = build_timeline(
            path.read_text(encoding="utf-8-sig"), duration=args.duration,
            from_line=args.from_line, to_line=args.to_line,
            start=args.start, end=args.end, lead_in=args.lead_in,
            start_at_first_line=args.start_at_first_line,
            long_gap=args.long_gap, very_short=args.very_short,
            apply_offset=not args.ignore_offset, source=path.name)
        write_json(args.out, timeline)
        if args.csv:
            write_csv(args.csv, timeline)
    except SonoramaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    meta = timeline["metadata"]
    print(f"{len(timeline['lines'])} line(s), "
          f"{format_time(meta['selection']['song_start'])}.."
          f"{format_time(meta['selection']['song_end'])} of the song, "
          f"total {meta['total_duration']:.3f}s -> {args.out}"
          + (f" + {args.csv}" if args.csv else ""))
    for line in timeline["lines"]:
        flags = f"  [{', '.join(line['flags'])}]" if line["flags"] else ""
        print(f"  {line['index']:>3}  {format_time(line['song_start'])}"
              f"  {line['duration']:6.2f}s  {line['text']}{flags}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
