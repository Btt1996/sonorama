#!/usr/bin/env python3
"""Make a contact sheet so a human can actually look at the video.

Generated clips drift: palaces redesign themselves, costumes change, a
camera boom wanders into frame.  Durations and frame counts never catch
that -- eyes do.  This extracts evenly spaced frames (or frames at given
times, e.g. every scene boundary) and tiles them into one image.

* one video: ``--count`` frames in a grid of ``--cols`` columns
* several clips: one row per clip, ``--count`` frames each -- the quickest
  way to compare character/location continuity across takes

Frames are sampled at the centre of each equal slice, never at 0.000 s or
the very last frame (both are often black or half-decoded).  The exact time
of every tile is printed, row by row, so a bad tile maps back to a scene.

Examples:
    qc_contact_sheet.py part1.mp4 --count 24 --cols 6 --out qc.jpg
    qc_contact_sheet.py clips/a.mp4 clips/b.mp4 --count 5 --out takes.jpg
    qc_contact_sheet.py part1.mp4 --times 0.5,3.34,5.36,7.78 --out bounds.jpg
"""

from __future__ import annotations

import argparse
import json
import math
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assemble import require_tools  # noqa: E402
from sonorama_common import SonoramaError, parse_time  # noqa: E402


def sample_times(duration, count):
    """Centre of each of ``count`` equal slices of ``duration``."""
    if duration <= 0:
        raise SonoramaError(f"video duration must be positive, got {duration}")
    if count < 1:
        raise SonoramaError("--count must be at least 1")
    return [(i + 0.5) * duration / count for i in range(count)]


def parse_times(text):
    """``"0.5,1:03.2,90"`` -> [0.5, 63.2, 90.0] (seconds or m:ss.xx)."""
    times = [parse_time(part) for part in str(text).split(",") if part.strip()]
    if not times:
        raise SonoramaError("--times needs at least one time")
    return times


def grid_for(clip_count, per_clip, cols=None):
    """(cols, rows): several clips always mean one row per clip."""
    if clip_count > 1:
        if cols is not None and cols != per_clip:
            raise SonoramaError(
                "with several clips each row is one clip, so --cols must "
                f"equal the frames per clip ({per_clip}); drop --cols")
        return per_clip, clip_count
    cols = cols or min(4, per_clip)
    if cols < 1:
        raise SonoramaError("--cols must be at least 1")
    return cols, math.ceil(per_clip / cols)


def probe_video(path, ffprobe="ffprobe"):
    """{'duration', 'width', 'height'} for the first video stream."""
    result = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
         "format=duration:stream=width,height", "-of", "json", str(path)],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise SonoramaError(f"ffprobe failed on {path}: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    if not data.get("streams"):
        raise SonoramaError(f"no video stream in {path}")
    stream = data["streams"][0]
    return {"duration": float(data["format"]["duration"]),
            "width": int(stream["width"]), "height": int(stream["height"])}


def _run(command, what):
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise SonoramaError(f"{what} failed:\n{result.stderr.strip()[-2000:]}")


def frame_command(video, time, width, height, out, ffmpeg="ffmpeg"):
    """ffmpeg argv extracting one padded thumbnail at ``time`` (pure)."""
    return [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{time:.6f}", "-i", str(video), "-frames:v", "1",
            "-vf", (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                    f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"),
            str(out)]


def tile_command(pattern, cols, rows, out, padding=4, ffmpeg="ffmpeg"):
    """ffmpeg argv tiling a numbered frame sequence (pure)."""
    return [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-framerate", "1", "-i", str(pattern),
            "-vf", f"tile={cols}x{rows}:margin={padding}:padding={padding}",
            "-frames:v", "1", str(out)]


def make_contact_sheet(videos, out, count=12, cols=None, width=320,
                       thumb_height=None, times=None, padding=4, dry_run=False):
    """Build the sheet; returns (out path, [[times per clip]], commands)."""
    videos = [Path(v) for v in videos]
    if not videos:
        raise SonoramaError("give at least one video")
    if width <= 0 or padding < 0:
        raise SonoramaError("--width must be positive and --padding non-negative")
    if not dry_run:
        require_tools("ffmpeg", "ffprobe")
        for video in videos:
            if not video.is_file():
                raise SonoramaError(f"video not found: {video}")

    infos = [None] * len(videos) if dry_run else [probe_video(v) for v in videos]
    per_clip_times = []
    for video, info in zip(videos, infos):
        if times is not None:
            chosen = list(times)
            if info and max(chosen) >= info["duration"]:
                raise SonoramaError(
                    f"--times goes past the end of {video} "
                    f"({info['duration']:.3f}s)")
        elif info:
            chosen = sample_times(info["duration"], count)
        else:  # dry run without probing: symbolic evenly spaced times
            chosen = [float(i) for i in range(count)]
        per_clip_times.append(chosen)

    per_clip = len(per_clip_times[0])
    cols, rows = grid_for(len(videos), per_clip, cols)
    if thumb_height is None:
        if infos[0]:
            thumb_height = max(2, round(width * infos[0]["height"]
                                        / infos[0]["width"] / 2) * 2)
        else:
            thumb_height = round(width * 16 / 9 / 2) * 2  # dry-run placeholder

    commands = []
    with tempfile.TemporaryDirectory(prefix="sonorama-qc-") as tmp:
        tmp = Path(tmp)
        index = 0
        for video, chosen in zip(videos, per_clip_times):
            for time in chosen:
                command = frame_command(video, time, width, thumb_height,
                                        tmp / f"frame{index:04d}.png")
                commands.append(command)
                if not dry_run:
                    _run(command, f"frame extraction at {time:.3f}s from {video}")
                index += 1
        while index < cols * rows:  # blank tiles so the grid is complete
            command = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                       "-f", "lavfi", "-i",
                       f"color=c=black:s={width}x{thumb_height}",
                       "-frames:v", "1", str(tmp / f"frame{index:04d}.png")]
            commands.append(command)
            if not dry_run:
                _run(command, "blank tile")
            index += 1
        command = tile_command(tmp / "frame%04d.png", cols, rows, out, padding)
        commands.append(command)
        if not dry_run:
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            _run(command, "contact-sheet tiling")
    return Path(out), per_clip_times, commands


def build_parser():
    parser = argparse.ArgumentParser(
        description="Tile evenly spaced (or chosen) frames into a contact "
                    "sheet; several clips give one row per clip.")
    parser.add_argument("videos", nargs="+", help="video file(s)")
    parser.add_argument("--out", default="contact-sheet.jpg",
                        help="output image (default: contact-sheet.jpg)")
    parser.add_argument("--count", type=int, default=12,
                        help="frames per clip (default: 12)")
    parser.add_argument("--cols", type=int, default=None,
                        help="grid columns for a single video (default: 4); "
                             "with several clips, one row per clip")
    parser.add_argument("--width", type=int, default=320,
                        help="thumbnail width in pixels (default: 320)")
    parser.add_argument("--thumb-height", type=int, default=None,
                        help="thumbnail height (default: from the first "
                             "video's aspect ratio)")
    parser.add_argument("--times", default=None,
                        help="comma-separated times instead of --count, "
                             "e.g. 0.5,3.34,1:03.2 (applied to every clip)")
    parser.add_argument("--padding", type=int, default=4,
                        help="pixels between tiles (default: 4)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print commands and run nothing (times are "
                             "placeholders unless --times is given)")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        out, per_clip_times, commands = make_contact_sheet(
            args.videos, args.out, count=args.count, cols=args.cols,
            width=args.width, thumb_height=args.thumb_height,
            times=parse_times(args.times) if args.times else None,
            padding=args.padding, dry_run=args.dry_run)
    except SonoramaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.dry_run:
        for command in commands:
            print(shlex.join(command))
        return 0
    for video, chosen in zip(args.videos, per_clip_times):
        print(f"{video}: " + ", ".join(f"{t:.3f}s" for t in chosen))
    print(f"contact sheet -> {out}  (now look at it: drift is invisible to ffprobe)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
