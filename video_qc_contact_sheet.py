#!/usr/bin/env python3
"""Build a QC contact sheet from a video file.

Extracts evenly spaced frames with ffmpeg and tiles them into a single
image, so a whole clip can be eyeballed at a glance: black frames,
frozen sections, framing problems and obvious generation artifacts
show up without scrubbing through the video.

Only the Python standard library is used; ffmpeg and ffprobe must be
on PATH.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path


def frame_timestamps(duration: float, count: int) -> list[float]:
    """Return ``count`` timestamps spread evenly over ``duration``.

    The first and last instants of a clip are often black or a fade,
    so samples sit at the centre of each of ``count`` equal slices
    instead of on the edges.
    """
    if duration <= 0:
        raise ValueError("duration must be positive")
    if count < 1:
        raise ValueError("count must be at least 1")
    step = duration / count
    return [step * (i + 0.5) for i in range(count)]


def grid_shape(count: int, cols: int | None) -> tuple[int, int]:
    """Return (columns, rows) for tiling ``count`` frames."""
    if count < 1:
        raise ValueError("count must be at least 1")
    if cols is None:
        cols = math.ceil(math.sqrt(count))
    if cols < 1:
        raise ValueError("cols must be at least 1")
    rows = math.ceil(count / cols)
    return cols, rows


def probe(path: Path) -> dict:
    """Return basic stream info for ``path`` via ffprobe."""
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,avg_frame_rate,codec_name",
        "-show_entries", "format=duration",
        "-of", "json",
        str(path),
    ]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {out.stderr.strip()}")
    data = json.loads(out.stdout)
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError(f"no video stream found in {path}")
    stream = streams[0]
    duration = float(data.get("format", {}).get("duration") or 0)
    if duration <= 0:
        raise RuntimeError(f"could not determine duration of {path}")
    rate = stream.get("avg_frame_rate") or "0/1"
    num, _, den = rate.partition("/")
    fps = float(num) / float(den) if float(den or 1) else 0.0
    return {
        "codec": stream.get("codec_name"),
        "width": stream.get("width"),
        "height": stream.get("height"),
        "fps": round(fps, 3),
        "duration": round(duration, 3),
    }


def build_contact_sheet(
    src: Path,
    dst: Path,
    count: int = 12,
    cols: int | None = None,
    thumb_width: int = 320,
    padding: int = 4,
) -> dict:
    """Create the contact sheet at ``dst`` and return a report dict."""
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} not found on PATH")
    if not src.is_file():
        raise RuntimeError(f"input file not found: {src}")

    info = probe(src)
    stamps = frame_timestamps(info["duration"], count)
    cols, rows = grid_shape(count, cols)

    # Sample one frame per slice with the fps filter, shrink each frame,
    # then tile them. initial_duration offsets sampling to slice centres.
    fps = count / info["duration"]
    vf = (
        f"fps={fps:.6f}:start_time={stamps[0]:.3f},"
        f"scale={thumb_width}:-2,"
        f"tile={cols}x{rows}:padding={padding}:margin={padding}"
    )
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-i", str(src),
        "-vf", vf,
        "-frames:v", "1",
        str(dst),
    ]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0 or not dst.is_file():
        raise RuntimeError(f"ffmpeg failed: {out.stderr.strip()}")

    return {
        "input": str(src),
        "output": str(dst),
        "video": info,
        "frames": count,
        "grid": {"cols": cols, "rows": rows},
        "timestamps": [round(t, 3) for t in stamps],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Tile evenly spaced frames of a video into one QC image."
    )
    parser.add_argument("input", type=Path, help="input video file")
    parser.add_argument("-o", "--output", type=Path,
                        help="output image (default: <input>.contact.jpg)")
    parser.add_argument("-n", "--frames", type=int, default=12,
                        help="number of frames to sample (default: 12)")
    parser.add_argument("--cols", type=int, default=None,
                        help="grid columns (default: near-square)")
    parser.add_argument("--width", type=int, default=320,
                        help="thumbnail width in px (default: 320)")
    parser.add_argument("--report", type=Path, default=None,
                        help="also write a JSON report to this path")
    args = parser.parse_args(argv)

    dst = args.output or args.input.with_suffix(".contact.jpg")
    try:
        report = build_contact_sheet(
            args.input, dst,
            count=args.frames, cols=args.cols, thumb_width=args.width,
        )
    except (RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.report:
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    v = report["video"]
    print(
        f"{dst}  ({report['frames']} frames, "
        f"{report['grid']['cols']}x{report['grid']['rows']}, "
        f"source {v['width']}x{v['height']} {v['duration']}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
