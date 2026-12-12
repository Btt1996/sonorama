#!/usr/bin/env python3
"""Assemble generated clips into one exact-timing video with ffmpeg.

Input is a manifest JSON -- the manifest is the contract, and this script
trims/retimes *only* what it says, never "fixing" a clip on its own:

    {
      "fps": 24, "width": 720, "height": 1280,
      "output": "part1-muted.mp4",
      "fit": "pad",                       // optional: "pad" (default) or "crop"
      "segments": [
        {"clip": "clips/a.mp4", "duration": 2.84, "label": "line 6"},
        {"clip": "clips/b.mp4", "duration": 2.02, "source_start": 1.5},
        {"clip": "clips/c.mp4", "duration": 2.42, "source_duration": 3.0},
        {"clip": "clips/d.mp4", "duration": 4.0,  "speed": 1.25}
      ]
    }

Per segment: ``duration`` is the exact span it must occupy in the finished
video; ``source_start`` (default 0) is where to start inside the clip;
``source_duration`` retimes that much source into ``duration`` (the usual
"the model drifted, squeeze it back onto the lyric" fix), or ``speed``
says the same thing as a playback rate.  Give at most one of the two.
Relative clip/output paths resolve against the manifest's directory.

Each segment is normalised to the manifest fps/resolution (scale + pad, or
scale + centre-crop with ``--fit crop``), cut to its whole-frame count
(nearest frame), and concatenated by re-encoding -- slower than stream
copy, but frame-exact across mixed sources.  Audio is stripped by default:
the song belongs to the platform's own library at publish time, not baked
into the file.  ``--keep-audio`` keeps clip audio (every clip must then
have an audio stream; retimes use atempo).

After encoding, ffprobe verifies duration, counted frames and streams, and
the report warns when the result differs from the frame-rounded manifest
total by more than one frame.  ``--dry-run`` prints the commands and runs
nothing (clip files need not exist).
"""

from __future__ import annotations

import argparse
import json
import math
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sonorama_common import SonoramaError, boundary_frame, read_json  # noqa: E402

EPS = 1e-9


def _positive(value, name):
    if not isinstance(value, (int, float)) or isinstance(value, bool) \
            or not math.isfinite(value) or value <= 0:
        raise SonoramaError(f"{name} must be a positive number, got {value!r}")
    return float(value)


def validate_manifest(manifest, base_dir=".", check_files=True, fit=None):
    """Validate + normalise a manifest dict.  Raises SonoramaError early.

    Returns a new dict with resolved paths and, per segment, the derived
    ``speed``, ``source_span`` and whole-``frames`` count, so command
    construction (and its tests) need no further guessing.
    """
    if not isinstance(manifest, dict):
        raise SonoramaError("manifest must be a JSON object")
    for key in ("fps", "width", "height", "output", "segments"):
        if key not in manifest:
            raise SonoramaError(f"manifest is missing required key {key!r}")
    fps = _positive(manifest["fps"], "fps")
    width, height = manifest["width"], manifest["height"]
    for name, value in (("width", width), ("height", height)):
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise SonoramaError(f"{name} must be a positive integer, got {value!r}")
    fit = fit or manifest.get("fit", "pad")
    if fit not in ("pad", "crop"):
        raise SonoramaError(f'fit must be "pad" or "crop", got {fit!r}')
    raw_segments = manifest["segments"]
    if not isinstance(raw_segments, list) or not raw_segments:
        raise SonoramaError("manifest segments must be a non-empty list")
    base = Path(base_dir)

    segments = []
    for i, raw in enumerate(raw_segments, start=1):
        where = f"segment {i}" + (f" ({raw.get('label')})" if isinstance(raw, dict)
                                  and raw.get("label") else "")
        if not isinstance(raw, dict) or "clip" not in raw or "duration" not in raw:
            raise SonoramaError(f"{where}: each segment needs 'clip' and 'duration'")
        unknown = set(raw) - {"clip", "duration", "source_start", "speed",
                              "source_duration", "label"}
        if unknown:
            raise SonoramaError(f"{where}: unknown key(s) {sorted(unknown)} "
                                "(typo? refusing to guess)")
        duration = _positive(raw["duration"], f"{where} duration")
        source_start = raw.get("source_start", 0.0)
        if not isinstance(source_start, (int, float)) or source_start < 0:
            raise SonoramaError(f"{where}: source_start must be >= 0")
        if "speed" in raw and "source_duration" in raw:
            raise SonoramaError(f"{where}: give speed OR source_duration, not both")
        if "source_duration" in raw:
            source_span = _positive(raw["source_duration"], f"{where} source_duration")
            speed = source_span / duration
        else:
            speed = _positive(raw.get("speed", 1.0), f"{where} speed")
            source_span = duration * speed
        frames = boundary_frame(duration, fps)
        if frames <= 0:
            raise SonoramaError(f"{where}: {duration}s rounds to zero frames at {fps} fps")
        clip = Path(raw["clip"])
        if not clip.is_absolute():
            clip = base / clip
        if check_files and not clip.is_file():
            raise SonoramaError(f"{where}: clip not found: {clip}")
        segments.append({
            "clip": str(clip), "duration": duration,
            "source_start": float(source_start), "speed": speed,
            "source_span": source_span, "frames": frames,
            "label": raw.get("label", f"segment {i}"),
        })

    output = Path(manifest["output"])
    if not output.is_absolute():
        output = base / output
    return {
        "fps": int(fps) if float(fps).is_integer() else fps,
        "width": width, "height": height, "fit": fit,
        "output": str(output), "segments": segments,
        "manifest_total_seconds": sum(s["duration"] for s in segments),
        "expected_frames": sum(s["frames"] for s in segments),
    }


def _fit_filter(width, height, fit):
    if fit == "crop":
        return (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                f"crop={width}:{height}")
    return (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2")


def build_ffmpeg_command(plan, keep_audio=False, crf=18, preset="medium",
                         codec="libx264", pix_fmt="yuv420p", ffmpeg="ffmpeg"):
    """The full ffmpeg argv for a validated manifest (pure; unit tested)."""
    command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    for seg in plan["segments"]:
        # Input seeking + a hard input length: only the manifest's span of
        # source is even decoded.  A hair of extra source avoids losing the
        # last frame to rounding; the frame trim below is what decides.
        command += ["-ss", f"{seg['source_start']:.6f}",
                    "-t", f"{seg['source_span'] + 0.5:.6f}", "-i", seg["clip"]]
    filters, labels = [], []
    for i, seg in enumerate(plan["segments"]):
        video = f"[{i}:v]setpts=(PTS-STARTPTS)/{seg['speed']:.9f},"
        video += f"fps={plan['fps']},"
        video += _fit_filter(plan["width"], plan["height"], plan["fit"])
        video += (f",setsar=1,trim=end_frame={seg['frames']},"
                  f"setpts=PTS-STARTPTS,format={pix_fmt}[v{i}]")
        filters.append(video)
        labels.append(f"[v{i}]")
        if keep_audio:
            filters.append(
                f"[{i}:a]asetpts=PTS-STARTPTS,atempo={seg['speed']:.9f},"
                f"aresample=48000,apad,atrim=0:{seg['frames'] / plan['fps']:.6f},"
                f"asetpts=PTS-STARTPTS[a{i}]")
            labels.append(f"[a{i}]")
    count = len(plan["segments"])
    if keep_audio:
        filters.append("".join(labels) + f"concat=n={count}:v=1:a=1[v][a]")
    else:
        filters.append("".join(labels) + f"concat=n={count}:v=1:a=0[v]")
    command += ["-filter_complex", ";".join(filters), "-map", "[v]"]
    if keep_audio:
        command += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    else:
        command += ["-an"]
    command += ["-c:v", codec, "-preset", preset, "-crf", str(crf),
                "-r", str(plan["fps"]), plan["output"]]
    return command


def build_probe_command(path, ffprobe="ffprobe"):
    """ffprobe argv that counts real frames, not header claims."""
    return [ffprobe, "-v", "error", "-count_frames", "-show_entries",
            "format=duration:stream=codec_type,codec_name,width,height,"
            "avg_frame_rate,nb_read_frames,duration",
            "-of", "json", str(path)]


def require_tools(*names):
    missing = [n for n in names if shutil.which(n) is None]
    if missing:
        raise SonoramaError(
            f"required tool(s) not on PATH: {', '.join(missing)}. "
            "Install ffmpeg (it provides ffmpeg and ffprobe), then re-run.")


def verify_output(plan, ffprobe="ffprobe"):
    """Probe the output; return (report dict, warning string or None)."""
    result = subprocess.run(build_probe_command(plan["output"], ffprobe),
                            capture_output=True, text=True)
    if result.returncode != 0:
        raise SonoramaError(f"ffprobe failed on {plan['output']}: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    frames = int(video.get("nb_read_frames") or 0)
    duration = float(data.get("format", {}).get("duration") or 0.0)
    expected_seconds = plan["expected_frames"] / plan["fps"]
    report = {
        "output": plan["output"],
        "manifest_total_seconds": plan["manifest_total_seconds"],
        "expected_frames": plan["expected_frames"],
        "expected_seconds_at_fps": expected_seconds,
        "actual_frames": frames,
        "actual_duration_seconds": duration,
        "frame_difference": frames - plan["expected_frames"],
        "streams": [
            {k: s.get(k) for k in ("codec_type", "codec_name", "width",
                                   "height", "avg_frame_rate") if s.get(k)}
            for s in streams],
    }
    warning = None
    if abs(frames - plan["expected_frames"]) > 1 or \
            abs(duration - expected_seconds) > 1.0 / plan["fps"] + EPS:
        warning = (
            f"output differs from the manifest by more than one frame: "
            f"expected {plan['expected_frames']} frames / {expected_seconds:.4f}s, "
            f"got {frames} frames / {duration:.4f}s. A clip was probably "
            "shorter than its manifest span (check source_start + span).")
    return report, warning


def build_parser():
    parser = argparse.ArgumentParser(
        description="Assemble clips per a manifest JSON into one frame-exact "
                    "video (muted by default), then verify with ffprobe.")
    parser.add_argument("manifest", help="manifest JSON (see module docstring)")
    parser.add_argument("--fit", choices=("pad", "crop"),
                        help="resolution fit, overriding the manifest (default: pad)")
    parser.add_argument("--keep-audio", action="store_true",
                        help="keep clip audio (every clip must have an audio "
                             "stream); default strips audio entirely")
    parser.add_argument("--crf", type=int, default=18, help="x264 CRF (default: 18)")
    parser.add_argument("--preset", default="medium", help="encoder preset (default: medium)")
    parser.add_argument("--codec", default="libx264", help="video codec (default: libx264)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the ffmpeg/ffprobe commands and run nothing")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        manifest_path = Path(args.manifest)
        plan = validate_manifest(read_json(manifest_path),
                                 base_dir=manifest_path.resolve().parent,
                                 check_files=not args.dry_run, fit=args.fit)
        command = build_ffmpeg_command(plan, keep_audio=args.keep_audio,
                                       crf=args.crf, preset=args.preset,
                                       codec=args.codec)
        if args.dry_run:
            print("# segments (label: frames, speed, source span)")
            for seg in plan["segments"]:
                print(f"#   {seg['label']}: {seg['frames']} frames, "
                      f"speed {seg['speed']:.6f}, source {seg['source_span']:.3f}s "
                      f"from {seg['source_start']:.3f}s")
            print(shlex.join(command))
            print(shlex.join(build_probe_command(plan["output"])))
            return 0
        require_tools("ffmpeg", "ffprobe")
        Path(plan["output"]).parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise SonoramaError("ffmpeg failed:\n" + result.stderr.strip()[-3000:])
        report, warning = verify_output(plan)
    except SonoramaError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    if warning:
        print(f"WARNING: {warning}", file=sys.stderr)
        return 2
    print("OK: output matches the manifest within one frame.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
