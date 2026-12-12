"""Shared helpers for Sonorama: LRC parsing, time parsing, frame math.

Timing honesty
--------------
Standard LRC (and LRCLIB synced lyrics) gives *line starts only*.  A line's
end is inferred from the next timed entry or the song duration, so a long
"line" usually means singing plus instrumental tail, not singing for the
whole span.  Enhanced LRC adds ``<mm:ss.xx>`` word starts, which are still
starts only.  Nothing in this module invents timing it was not given: when
an end is unknown it is reported as ``None`` / an error at the CLI layer,
never guessed.

Python 3 standard library only.  No network access in this module.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

__all__ = [
    "SonoramaError",
    "parse_time",
    "format_time",
    "round_half_up",
    "frame_math",
    "boundary_frame",
    "parse_lrc",
    "read_json",
    "write_json",
    "round_floats",
    "TIMING_HONESTY_NOTE",
]

TIMING_HONESTY_NOTE = (
    "Line starts come from the LRC file. Line ends are inferred from the "
    "next timed entry (lyric or empty marker) or the supplied song "
    "duration; LRC/LRCLIB does not record when singing actually stops, "
    "so long spans likely include instrumental music."
)


class SonoramaError(ValueError):
    """A user-facing error: bad input, missing timing, invalid options."""


# ---------------------------------------------------------------------------
# Time parsing / formatting
# ---------------------------------------------------------------------------

_TIME_RE = re.compile(
    r"^(?:(?P<h>\d+):)?(?P<m>\d+):(?P<s>\d+(?:[.,]\d+)?)$"
)


def parse_time(value):
    """Parse a time into seconds (float).

    Accepts a number, a plain seconds string (``"81.21"``), ``m:ss``,
    ``m:ss.xx`` / ``m:ss,xx`` and ``h:mm:ss.xx``.  Raises
    :class:`SonoramaError` on anything else.
    """
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        seconds = float(value)
    elif isinstance(value, str):
        text = value.strip()
        if not text:
            raise SonoramaError("empty time value")
        match = _TIME_RE.match(text)
        if match:
            hours = int(match.group("h") or 0)
            minutes = int(match.group("m"))
            secs = float(match.group("s").replace(",", "."))
            if secs >= 60:
                raise SonoramaError(f"seconds part out of range in time {value!r}")
            seconds = hours * 3600 + minutes * 60 + secs
        else:
            try:
                seconds = float(text)
            except ValueError:
                raise SonoramaError(
                    f"cannot parse time {value!r}; use seconds or m:ss.xx"
                ) from None
    else:
        raise SonoramaError(f"cannot parse time {value!r}")
    if not math.isfinite(seconds) or seconds < 0:
        raise SonoramaError(f"time must be a finite, non-negative number: {value!r}")
    return seconds


def format_time(seconds):
    """Format seconds as ``m:ss.xx`` (``h:mm:ss.xx`` past one hour)."""
    if seconds is None:
        return ""
    total = round(float(seconds), 2)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{int(hours)}:{int(minutes):02d}:{secs:05.2f}"
    return f"{int(minutes)}:{secs:05.2f}"


# ---------------------------------------------------------------------------
# Frame math
# ---------------------------------------------------------------------------

def round_half_up(value):
    """Round to the nearest integer, halves away from zero for positives.

    Python's built-in ``round`` uses banker's rounding (round(2.5) == 2),
    which surprises people doing frame math by hand, so boundaries use
    the conventional half-up rule instead.
    """
    return int(math.floor(float(value) + 0.5))


def boundary_frame(seconds, fps):
    """Frame number nearest to ``seconds`` at ``fps`` (round half up)."""
    if fps <= 0:
        raise SonoramaError(f"fps must be positive, got {fps}")
    return round_half_up(float(seconds) * fps)


def frame_math(seconds, fps):
    """Honest frame accounting for a nominal duration.

    Returns a dict with the nominal seconds, the whole-frame count nearest
    to it, the actual duration those frames last at ``fps``, and the delta
    (actual - nominal).  Example: 81.21 s at 24 fps is 1949.04 frames, so
    1949 frames = 81.208333... s, delta about -0.0017 s.  A video cannot
    last exactly 81.21 s at 24 fps, and this function says so.
    """
    if fps <= 0:
        raise SonoramaError(f"fps must be positive, got {fps}")
    frames = boundary_frame(seconds, fps)
    actual = frames / fps
    return {
        "nominal_seconds": float(seconds),
        "fps": fps,
        "frames": frames,
        "actual_seconds": actual,
        "delta_seconds": actual - float(seconds),
    }


# ---------------------------------------------------------------------------
# LRC parsing
# ---------------------------------------------------------------------------

# [mm:ss.xx] / [mm:ss] / [mm:ss,xxx]  (minutes may exceed 59)
_TIMESTAMP = r"\d+:\d{1,2}(?:[.,]\d+)?"
_LINE_TAG_RE = re.compile(rf"\[({_TIMESTAMP})\]")
_WORD_TAG_RE = re.compile(rf"<({_TIMESTAMP})>")
_META_RE = re.compile(r"\[([A-Za-z#][A-Za-z0-9#_-]*):([^\]]*)\]")

# Metadata tags that are not lyric timestamps.  Unknown [key:value] tags on
# a line with no timestamp are kept in metadata too, under their own key.
_KNOWN_META = {
    "ti": "title",
    "ar": "artist",
    "al": "album",
    "au": "author",
    "by": "lrc_author",
    "length": "length",
    "offset": "offset",
    "re": "editor",
    "ve": "version",
    "la": "language",
}


def _parse_words(text, shift):
    """Extract enhanced-LRC ``<mm:ss.xx> word`` tags.

    Returns ``(clean_text, words)`` where words is a list of
    ``{"start": float, "text": str}`` (starts only; ends are inferred
    later).  ``shift`` is added to every word start.
    """
    matches = list(_WORD_TAG_RE.finditer(text))
    if not matches:
        return text.strip(), []
    words = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        word_text = text[match.end():end].strip()
        if word_text:
            words.append(
                {"start": max(0.0, parse_time(match.group(1)) + shift),
                 "text": word_text}
            )
    clean = _WORD_TAG_RE.sub(" ", text)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean, words


def parse_lrc(text, apply_offset=True):
    """Parse LRC text into ``{"metadata": {...}, "entries": [...]}``.

    Supported:

    * standard lines ``[mm:ss.xx] lyric``
    * several timestamps on one line (repeated lyric) -- expanded into one
      entry per timestamp; word tags, if any, are shifted by the same
      amount as the line
    * enhanced word tags ``<mm:ss.xx> word``
    * metadata tags ``[ti:] [ar:] [al:] [length:] [offset:]`` etc.
    * empty-text timed lines, kept as entries with ``text == ""`` so callers
      can treat them as instrumental / end markers

    ``[offset:+500]`` is milliseconds.  Convention used here (players
    disagree, so it is stated plainly): the offset is *added* to every
    timestamp, i.e. a positive offset moves lyrics later.  Pass
    ``apply_offset=False`` to ignore it.  Timestamps are clamped at 0.

    Entries are sorted by start; equal starts keep file order.  Each entry:
    ``{"start": float, "text": str, "words": [...], "source_line": int}``.
    """
    if not isinstance(text, str):
        raise SonoramaError("LRC input must be text")
    metadata = {}
    raw_entries = []
    offset_ms = 0.0

    # First pass: metadata (offset must be known before shifting times).
    lines = text.lstrip("\ufeff").splitlines()
    for line in lines:
        if _LINE_TAG_RE.search(line):
            continue
        for key, value in _META_RE.findall(line):
            key = key.strip().lower()
            value = value.strip()
            metadata[_KNOWN_META.get(key, key)] = value
            if key == "offset":
                try:
                    offset_ms = float(value)
                except ValueError:
                    raise SonoramaError(f"bad [offset:] value {value!r}") from None
    if "length" in metadata:
        try:
            metadata["length_seconds"] = parse_time(metadata["length"])
        except SonoramaError:
            pass  # keep the raw string; do not fail the whole file
    metadata["offset_ms"] = offset_ms
    shift = offset_ms / 1000.0 if apply_offset else 0.0

    for lineno, line in enumerate(lines, start=1):
        tags = list(_LINE_TAG_RE.finditer(line))
        if not tags:
            continue
        # Lyric text is whatever follows the last leading timestamp tag.
        # Tags are normally all at the start; be forgiving and strip every
        # [mm:ss] tag from the text.
        body = _LINE_TAG_RE.sub("", line)
        starts = [parse_time(t.group(1)) for t in tags]
        clean, words = _parse_words(body, shift)
        for start in starts:
            delta = start - starts[0]
            raw_entries.append(
                {
                    "start": max(0.0, start + shift),
                    "text": clean,
                    "words": [
                        {"start": max(0.0, w["start"] + delta), "text": w["text"]}
                        for w in words
                    ],
                    "source_line": lineno,
                }
            )

    # Stable sort: equal timestamps keep file order.
    raw_entries.sort(key=lambda e: e["start"])
    return {"metadata": metadata, "entries": raw_entries}


# ---------------------------------------------------------------------------
# JSON I/O
# ---------------------------------------------------------------------------

def read_json(path):
    """Read a JSON file, raising SonoramaError with the path on failure."""
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SonoramaError(f"file not found: {path}") from None
    except json.JSONDecodeError as exc:
        raise SonoramaError(f"invalid JSON in {path}: {exc}") from None


def round_floats(data, places=6):
    """Recursively round floats for output (0.6999999999999993 -> 0.7).

    Six places is far finer than a frame at any sane fps, so no boundary
    moves; it only stops binary-float noise reaching JSON/CSV.
    """
    if isinstance(data, float):
        return round(data, places)
    if isinstance(data, dict):
        return {k: round_floats(v, places) for k, v in data.items()}
    if isinstance(data, list):
        return [round_floats(v, places) for v in data]
    return data


def write_json(path, data):
    """Write pretty UTF-8 JSON (lyrics may be non-ASCII), making parents."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return path
