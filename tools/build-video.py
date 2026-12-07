#!/usr/bin/env python3
"""Assemble rendered slides, per-slide Kokoro WAVs and real demo clips with FFmpeg."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ENCODER_VERSION = "taskflow-ffmpeg-assembly-v1"
SLIDE_TAIL_SECONDS = 0.35


def get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "doc/video-assembly.json")
    parser.add_argument("--ffmpeg", help="FFmpeg executable; defaults to PATH")
    parser.add_argument("--ffprobe", help="FFprobe executable; defaults to PATH")
    parser.add_argument("--pdftoppm", help="Poppler renderer; defaults to PATH")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and print the assembly plan")
    return parser.parse_args()


def resolve_path(value: str | Path, relative_to: Path = ROOT) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (relative_to / path).resolve()


def find_executable(explicit: str | None, name: str) -> str:
    candidate = explicit or shutil.which(name)
    if not candidate and name in {"ffmpeg", "ffprobe"} and os.name == "nt":
        winget_packages = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages"
        matches = sorted(winget_packages.glob(f"Gyan.FFmpeg_*/*/bin/{name}.exe")) if winget_packages.is_dir() else []
        candidate = str(matches[-1]) if matches else None
    if not candidate:
        raise RuntimeError(f"{name} was not found. Install FFmpeg/Poppler or pass its executable path.")
    return str(Path(candidate).resolve()) if Path(candidate).exists() else candidate


def run(command: list[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def digest_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_json(path: Path, payload: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def probe_json(ffprobe: str, path: Path) -> dict[str, Any]:
    result = run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_format",
            "-show_streams",
            "-of",
            "json",
            str(path),
        ],
        capture=True,
    )
    return json.loads(result.stdout)


def duration_seconds(ffprobe: str, path: Path) -> float:
    data = probe_json(ffprobe, path)
    try:
        value = float(data["format"]["duration"])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError(f"FFprobe could not determine a duration for {path}") from exc
    if value <= 0:
        raise RuntimeError(f"Invalid media duration for {path}: {value}")
    return value


def has_audio(ffprobe: str, path: Path) -> bool:
    return any(s.get("codec_type") == "audio" for s in probe_json(ffprobe, path).get("streams", []))


def render_slides(pdf: Path, output_dir: Path, pdftoppm: str, slide_count: int) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    slides = [output_dir / f"slide-{i:02d}.png" for i in range(1, slide_count + 1)]
    if all(path.is_file() for path in slides) and max(p.stat().st_mtime for p in slides) >= pdf.stat().st_mtime:
        return slides

    for path in output_dir.glob("slide-*.png"):
        path.unlink()
    run([pdftoppm, "-png", "-scale-to", "1920", "-f", "1", "-l", str(slide_count), str(pdf), str(output_dir / "slide")])
    missing = [str(p) for p in slides if not p.is_file()]
    if missing:
        raise RuntimeError(f"Poppler did not render every slide. Missing: {', '.join(missing[:5])}")
    return slides


def cache_is_valid(media: Path, metadata: Path, key: str) -> bool:
    if not media.is_file() or not metadata.is_file():
        return False
    try:
        return json.loads(metadata.read_text(encoding="utf-8")).get("cache_key") == key
    except (OSError, json.JSONDecodeError):
        return False


def ffmpeg_version(ffmpeg: str) -> str:
    result = run([ffmpeg, "-version"], capture=True)
    return result.stdout.splitlines()[0] if result.stdout else "unknown"


def normalize_demo(
    ffmpeg: str,
    ffprobe: str,
    source: Path,
    destination: Path,
    metadata_path: Path,
    settings: dict[str, Any],
    version: str,
) -> dict[str, Any]:
    if not has_audio(ffprobe, source):
        raise RuntimeError(f"Demo recording has no audio stream: {source}")
    key = hashlib.sha256(
        json.dumps(
            {"source": digest_file(source), "settings": settings, "ffmpeg": version, "pipeline": ENCODER_VERSION},
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    if cache_is_valid(destination, metadata_path, key):
        seconds = duration_seconds(ffprobe, destination)
        return {"file": str(source), "normalized_file": str(destination), "duration_seconds": seconds, "cached": True}

    width = int(settings["width"])
    height = int(settings["height"])
    fps = int(settings["fps"])
    rate = int(settings["audio_rate"])
    video_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p"
    )
    temp = destination.with_name(destination.stem + ".tmp.mp4")
    command = [
        ffmpeg,
        "-y",
        "-i",
        str(source),
        "-map",
        "0:v:0",
        "-map",
        "0:a:0",
        "-vf",
        video_filter,
        "-af",
        f"aresample={rate}:async=1:first_pts=0",
        "-c:v",
        str(settings["video_codec"]),
        "-preset",
        str(settings["preset"]),
        "-crf",
        str(settings["crf"]),
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-g",
        str(fps * 2),
        "-keyint_min",
        str(fps * 2),
        "-sc_threshold",
        "0",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(fps),
        "-c:a",
        str(settings["audio_codec"]),
        "-b:a",
        str(settings["audio_bitrate"]),
        "-ar",
        str(rate),
        "-ac",
        "2",
        "-video_track_timescale",
        "90000",
        "-movflags",
        "+faststart",
        str(temp),
    ]
    run(command)
    temp.replace(destination)
    seconds = duration_seconds(ffprobe, destination)
    atomic_json(metadata_path, {"cache_key": key, "duration_seconds": seconds, "source": str(source)})
    return {"file": str(source), "normalized_file": str(destination), "duration_seconds": seconds, "cached": False}


def encode_slide(
    ffmpeg: str,
    ffprobe: str,
    image: Path,
    audio: Path,
    destination: Path,
    metadata_path: Path,
    settings: dict[str, Any],
    version: str,
    slide_number: int,
) -> dict[str, Any]:
    duration = duration_seconds(ffprobe, audio)
    key = hashlib.sha256(
        json.dumps(
            {
                "image": digest_file(image),
                "audio": digest_file(audio),
                "settings": settings,
                "ffmpeg": version,
                "pipeline": ENCODER_VERSION,
                "tail": SLIDE_TAIL_SECONDS,
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    if cache_is_valid(destination, metadata_path, key):
        seconds = duration_seconds(ffprobe, destination)
        return {"type": "slide", "slide": slide_number, "duration_seconds": seconds, "file": str(destination), "cached": True}

    width = int(settings["width"])
    height = int(settings["height"])
    fps = int(settings["fps"])
    rate = int(settings["audio_rate"])
    video_filter = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p"
    )
    temp = destination.with_name(destination.stem + ".tmp.mp4")
    command = [
        ffmpeg,
        "-y",
        "-loop",
        "1",
        "-framerate",
        str(fps),
        "-i",
        str(image),
        "-i",
        str(audio),
        "-vf",
        video_filter,
        "-af",
        f"aresample={rate}:async=1:first_pts=0,apad=pad_dur={SLIDE_TAIL_SECONDS}",
        "-t",
        f"{duration + SLIDE_TAIL_SECONDS:.3f}",
        "-c:v",
        str(settings["video_codec"]),
        "-preset",
        str(settings["preset"]),
        "-tune",
        "stillimage",
        "-crf",
        str(settings["crf"]),
        "-profile:v",
        "high",
        "-level:v",
        "4.1",
        "-g",
        str(fps * 2),
        "-keyint_min",
        str(fps * 2),
        "-sc_threshold",
        "0",
        "-pix_fmt",
        "yuv420p",
        "-r",
        str(fps),
        "-c:a",
        str(settings["audio_codec"]),
        "-b:a",
        str(settings["audio_bitrate"]),
        "-ar",
        str(rate),
        "-ac",
        "2",
        "-video_track_timescale",
        "90000",
        "-movflags",
        "+faststart",
        str(temp),
    ]
    run(command)
    temp.replace(destination)
    seconds = duration_seconds(ffprobe, destination)
    atomic_json(
        metadata_path,
        {"cache_key": key, "duration_seconds": seconds, "audio_file": str(audio), "slide_image": str(image)},
    )
    return {"type": "slide", "slide": slide_number, "duration_seconds": seconds, "file": str(destination), "cached": False}


def ffconcat_quote(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/").replace("'", "'\\''")


def main() -> int:
    args = get_args()
    config_path = resolve_path(args.config)
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    pdf = resolve_path(config["pdf"])
    audio_dir = resolve_path(config["narration_dir"])
    manifest_path = resolve_path(config["audio_manifest"])
    render_dir = resolve_path(config["rendered_slides_dir"])
    demo_dir = resolve_path(config["demo_dir"])
    output = resolve_path(config["output"])

    ffmpeg = find_executable(args.ffmpeg, "ffmpeg")
    ffprobe = find_executable(args.ffprobe, "ffprobe")
    pdftoppm = find_executable(args.pdftoppm, "pdftoppm")
    if not pdf.is_file():
        raise RuntimeError(f"Presentation PDF is missing: {pdf}")
    if not manifest_path.is_file():
        raise RuntimeError(f"Narration manifest is missing: {manifest_path}. Generate all 48 Kokoro WAVs first.")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    by_slide = {int(row["slide"]): row for row in manifest}
    if set(by_slide) != set(range(1, 49)):
        raise RuntimeError(f"Narration manifest must contain slides 1–48; found {len(by_slide)} entries.")
    missing_audio = [str(audio_dir / f"slide-{n:02d}.wav") for n in range(1, 49) if not (audio_dir / f"slide-{n:02d}.wav").is_file()]
    if missing_audio:
        raise RuntimeError("Missing narration WAVs:\n  " + "\n  ".join(missing_audio))
    distinct_voices = {str(row.get("voice", "")) for row in by_slide.values()}
    if len(distinct_voices) < 2:
        raise RuntimeError("Narration manifest must contain two distinct voices. Generate slides with voice-a and voice-b.")

    slots = sorted(config["demo_slots"], key=lambda slot: int(slot["after_slide"]))
    missing_demos = [str(demo_dir / slot["filename"]) for slot in slots if not (demo_dir / slot["filename"]).is_file()]
    if missing_demos:
        raise RuntimeError(
            "Real demonstration recordings are required; no final video was built. Missing files:\n  "
            + "\n  ".join(missing_demos)
            + "\nFollow doc/demo-recording-script.md and save each recording to this path."
        )

    if args.dry_run:
        print("Validated 48 narration clips and 3 real demonstration recordings.")
        print(f"Demo target: {sum(int(s['target_seconds']) for s in slots) / 60:.1f} minutes")
        print("Planned order: slides 1–32, demo 1, slides 33–38, demo 2, slides 39–45, demo 3, slides 46–48.")
        return 0

    slide_images = render_slides(pdf, render_dir, pdftoppm, 48)
    settings = dict(config["video"])
    work_dir = output.parent / "segments"
    work_dir.mkdir(parents=True, exist_ok=True)
    version = ffmpeg_version(ffmpeg)
    segments: list[dict[str, Any]] = []
    demo_after = {int(s["after_slide"]): s for s in slots}
    segment_paths: list[Path] = []

    for n in range(1, 49):
        segment_path = work_dir / f"slide-{n:02d}.mp4"
        metadata_path = work_dir / f"slide-{n:02d}.json"
        item = encode_slide(
            ffmpeg,
            ffprobe,
            slide_images[n - 1],
            audio_dir / f"slide-{n:02d}.wav",
            segment_path,
            metadata_path,
            settings,
            version,
            n,
        )
        item["title"] = by_slide[n].get("title", f"Slide {n}")
        segments.append(item)
        segment_paths.append(segment_path)
        print(f"Slide {n:02d}/48: {item['duration_seconds'] / 60:.2f} min" + (" (cached)" if item["cached"] else ""))

        if n in demo_after:
            slot = demo_after[n]
            source = demo_dir / slot["filename"]
            normalized = work_dir / f"demo-after-{n:02d}.mp4"
            metadata = work_dir / f"demo-after-{n:02d}.json"
            item = normalize_demo(ffmpeg, ffprobe, source, normalized, metadata, settings, version)
            item.update({"type": "demo", "after_slide": n, "title": slot["title"], "target_seconds": slot["target_seconds"]})
            segments.append(item)
            segment_paths.append(normalized)
            print(f"Demo after slide {n}: {item['duration_seconds'] / 60:.2f} min" + (" (cached)" if item["cached"] else ""))

    concat_path = work_dir / "timeline.ffconcat"
    concat_text = "ffconcat version 1.0\n" + "".join(f"file '{ffconcat_quote(path)}'\n" for path in segment_paths)
    concat_path.write_text(concat_text, encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            ffmpeg,
            "-y",
            "-fflags",
            "+genpts",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-c",
            "copy",
            "-avoid_negative_ts",
            "make_zero",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )

    actual_seconds = duration_seconds(ffprobe, output)
    minimum = float(config["minimum_seconds"])
    target_min = float(config["target_min_seconds"])
    target_max = float(config["target_max_seconds"])
    report = {
        "output": str(output),
        "duration_seconds": round(actual_seconds, 2),
        "duration_minutes": round(actual_seconds / 60, 2),
        "more_than_120_minutes_met": actual_seconds > minimum,
        "target_125_to_130_minutes_met": target_min <= actual_seconds <= target_max,
        "narration_voice_ids": sorted(distinct_voices),
        "narration_speed_values": sorted({float(row["speed"]) for row in by_slide.values() if "speed" in row}),
        "demo_recordings": [s for s in segments if s["type"] == "demo"],
        "segments": segments,
        "ffmpeg_version": version,
    }
    atomic_json(output.with_suffix(".build-report.json"), report)
    print(f"Final runtime: {actual_seconds / 60:.2f} minutes")
    print(f"More than 120 minutes: {'PASS' if report['more_than_120_minutes_met'] else 'FAIL'}")
    print(f"125–130 minute target: {'PASS' if report['target_125_to_130_minutes_met'] else 'OUTSIDE TARGET'}")
    if not report["more_than_120_minutes_met"]:
        return 2
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        print(f"Video assembly stopped: {exc}", file=sys.stderr)
        raise SystemExit(1)
