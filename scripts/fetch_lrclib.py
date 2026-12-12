#!/usr/bin/env python3
"""Fetch synced lyrics for one song from LRCLIB and save them locally.

LRCLIB (https://lrclib.net) is a free, key-less lyrics database.  Endpoints
used here:

* ``GET https://lrclib.net/api/search?track_name=..&artist_name=..``
  (``album_name`` may be added) -- returns a list of records
* ``GET https://lrclib.net/api/get?track_name=..&artist_name=..&album_name=..&duration=..``
  -- one exact match; used automatically when track, artist, album and
  duration are all supplied and neither ``--list`` nor ``--index`` is given
* ``GET https://lrclib.net/api/get/{id}`` -- one record by id

Record fields include ``id``, ``trackName``, ``artistName``, ``albumName``,
``duration``, ``instrumental``, ``plainLyrics`` and ``syncedLyrics``.

Important timing limitation: LRCLIB synced lyrics are **line starts only**.
They do not say when a line stops being sung, so the gap before the next
line may be mostly instrumental.  Downstream Sonorama scripts keep that
distinction explicit instead of pretending otherwise.

The network is touched only when this script is actually run; importing it
does nothing, and the unit tests exercise URL building and record selection
with fake data.  Check the lyrics' licence / your rights before publishing
anything derived from them; this tool only saves a local copy for timing.

Examples:
    fetch_lrclib.py --track "Paper Boat" --artist "Example Singer" --list
    fetch_lrclib.py --track "Paper Boat" --artist "Example Singer" --index 1
    fetch_lrclib.py --id 12345 --out-dir ./lyrics
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sonorama_common import SonoramaError, write_json  # noqa: E402

API_BASE = "https://lrclib.net/api"
USER_AGENT = "Sonorama/0.1 (local song-timeline tool; https://lrclib.net)"


# ---------------------------------------------------------------------------
# URL building (pure functions -- unit tested without network)
# ---------------------------------------------------------------------------

def _query(params):
    """URL-encode params, dropping None / empty values, keeping order."""
    items = [(k, v) for k, v in params if v is not None and v != ""]
    return urllib.parse.urlencode(items)


def build_search_url(track=None, artist=None, album=None, base=API_BASE):
    """URL for /api/search.  At least one of track/artist is required."""
    if not track and not artist:
        raise SonoramaError("search needs --track and/or --artist")
    query = _query([
        ("track_name", track),
        ("artist_name", artist),
        ("album_name", album),
    ])
    return f"{base}/search?{query}"


def build_get_url(track, artist, album, duration, base=API_BASE):
    """URL for the exact-match /api/get (all four fields required).

    ``duration`` is the track length in seconds; LRCLIB matches within a
    small tolerance, so it is rounded to a whole second here.
    """
    missing = [n for n, v in
               (("track", track), ("artist", artist),
                ("album", album), ("duration", duration)) if not v]
    if missing:
        raise SonoramaError(
            "exact LRCLIB lookup needs track, artist, album and duration; "
            f"missing: {', '.join(missing)}"
        )
    query = _query([
        ("track_name", track),
        ("artist_name", artist),
        ("album_name", album),
        ("duration", int(round(float(duration)))),
    ])
    return f"{base}/get?{query}"


def build_id_url(record_id, base=API_BASE):
    """URL for /api/get/{id}.  The id must be a non-negative integer."""
    try:
        number = int(record_id)
    except (TypeError, ValueError):
        raise SonoramaError(f"LRCLIB id must be an integer, got {record_id!r}") from None
    if number < 0:
        raise SonoramaError(f"LRCLIB id must be non-negative, got {number}")
    return f"{base}/get/{number}"


# ---------------------------------------------------------------------------
# Record handling (pure functions)
# ---------------------------------------------------------------------------

def select_record(records, index=0):
    """Pick ``records[index]`` (0-based, as printed by --list).

    Raises SonoramaError for an empty result or an out-of-range index
    instead of silently returning a different song.
    """
    if not isinstance(records, list):
        raise SonoramaError("expected a list of LRCLIB records")
    if not records:
        raise SonoramaError("LRCLIB returned no records for this search")
    if not isinstance(index, int) or isinstance(index, bool):
        raise SonoramaError(f"--index must be an integer, got {index!r}")
    if index < 0 or index >= len(records):
        raise SonoramaError(
            f"--index {index} out of range: {len(records)} record(s), "
            f"valid indexes 0..{len(records) - 1}"
        )
    return records[index]


def describe_record(record, index=None):
    """One human-readable line describing a record (no lyric text)."""
    prefix = f"[{index}] " if index is not None else ""
    duration = record.get("duration")
    duration_text = f"{duration}s" if duration is not None else "duration ?"
    if record.get("instrumental"):
        lyrics = "instrumental"
    elif record.get("syncedLyrics"):
        lyrics = "synced"
    elif record.get("plainLyrics"):
        lyrics = "plain only"
    else:
        lyrics = "no lyrics"
    return (
        f"{prefix}id={record.get('id')}  {record.get('artistName', '?')} - "
        f"{record.get('trackName', '?')}  ({record.get('albumName') or 'no album'}, "
        f"{duration_text}, {lyrics})"
    )


def slugify(text, fallback="track"):
    """Filesystem-safe slug; keeps non-ASCII letters, drops path tricks."""
    slug = re.sub(r"[^\w]+", "-", str(text or ""), flags=re.UNICODE).strip("-_")
    slug = slug.lower()[:80].strip("-")
    return slug or fallback


def record_basename(record):
    """e.g. ``example-singer-paper-boat-12345`` (id keeps names unique)."""
    parts = [slugify(record.get("artistName"), "unknown-artist"),
             slugify(record.get("trackName"))]
    if record.get("id") is not None:
        parts.append(str(record["id"]))
    return "-".join(parts)


def save_record(record, out_dir):
    """Save ``<name>.json`` plus ``<name>.lrc`` (or ``.txt`` if plain only).

    Returns a dict of written paths.  An instrumental / lyric-less record
    still gets its JSON; no lyric file is fabricated.
    """
    if not isinstance(record, dict):
        raise SonoramaError("LRCLIB record is not a JSON object")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_dir / record_basename(record)
    written = {"json": write_json(base.with_suffix(".json"), record)}
    synced = record.get("syncedLyrics")
    plain = record.get("plainLyrics")
    if synced:
        path = base.with_suffix(".lrc")
        path.write_text(synced.rstrip() + "\n", encoding="utf-8")
        written["lrc"] = path
    elif plain:
        path = base.with_suffix(".txt")
        path.write_text(plain.rstrip() + "\n", encoding="utf-8")
        written["plain"] = path
    return written


# ---------------------------------------------------------------------------
# Network (only when run)
# ---------------------------------------------------------------------------

def fetch_json(url, timeout=20.0, opener=None):
    """GET ``url`` and decode JSON.  ``opener`` is injectable for tests."""
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"}
    )
    open_url = opener or urllib.request.urlopen
    try:
        with open_url(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise SonoramaError(f"LRCLIB found nothing for this query (404): {url}") from None
        raise SonoramaError(f"LRCLIB request failed: HTTP {exc.code} for {url}") from None
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SonoramaError(f"could not reach LRCLIB ({exc}): {url}") from None
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SonoramaError(f"LRCLIB returned non-JSON data: {exc}") from None


def build_parser():
    parser = argparse.ArgumentParser(
        description="Fetch one song's synced lyrics from LRCLIB (line starts only) "
                    "and save JSON + .lrc locally.")
    parser.add_argument("--track", help="track / song name")
    parser.add_argument("--artist", help="artist name")
    parser.add_argument("--album", help="album name (narrows search; required for exact lookup)")
    parser.add_argument("--duration", type=float,
                        help="track duration in seconds (with track+artist+album, "
                             "uses the exact /api/get lookup)")
    parser.add_argument("--id", type=int, dest="record_id",
                        help="LRCLIB record id; skips searching")
    parser.add_argument("--list", action="store_true", dest="list_only",
                        help="print search results with 0-based indexes and save nothing")
    parser.add_argument("--index", type=int, default=None,
                        help="0-based search result to save (default: 0, with a note "
                             "when several records match)")
    parser.add_argument("--out-dir", default=".",
                        help="directory for the .json/.lrc files (default: .)")
    parser.add_argument("--timeout", type=float, default=20.0,
                        help="network timeout in seconds (default: 20)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.record_id is not None:
            if args.list_only:
                raise SonoramaError("--list does not apply with --id")
            record = fetch_json(build_id_url(args.record_id), timeout=args.timeout)
        elif (args.track and args.artist and args.album and args.duration
              and not args.list_only and args.index is None):
            record = fetch_json(
                build_get_url(args.track, args.artist, args.album, args.duration),
                timeout=args.timeout)
        else:
            records = fetch_json(
                build_search_url(args.track, args.artist, args.album),
                timeout=args.timeout)
            if not isinstance(records, list):
                raise SonoramaError("unexpected LRCLIB search response (not a list)")
            if args.list_only:
                if not records:
                    print("No LRCLIB records found.")
                    return 1
                for i, item in enumerate(records):
                    print(describe_record(item, i))
                print("\nRe-run with --index N to save one record.")
                return 0
            record = select_record(records, 0 if args.index is None else args.index)
            if args.index is None and len(records) > 1:
                print(f"Note: {len(records)} records matched; saved index 0. "
                      "Use --list, then --index N, if this is the wrong version.",
                      file=sys.stderr)
        if not isinstance(record, dict):
            raise SonoramaError("unexpected LRCLIB response (not a record object)")
        written = save_record(record, args.out_dir)
    except SonoramaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(describe_record(record))
    for kind, path in written.items():
        print(f"  {kind}: {path}")
    if "lrc" not in written:
        reason = "instrumental" if record.get("instrumental") else "no synced lyrics"
        print(f"warning: {reason}; no .lrc written, so there is no line timing "
              "to build a timeline from.", file=sys.stderr)
    else:
        print("Reminder: synced lyrics are line starts only; line ends are inferred.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
