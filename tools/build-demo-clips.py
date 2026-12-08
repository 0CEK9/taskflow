#!/usr/bin/env python3
"""Assemble narrated demo walkthroughs from captured local screens and Kokoro audio."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_AUDIO = ROOT / ".run" / "demo-narration"
DEFAULT_OUTPUT = ROOT / ".run" / "demo-clips"


def get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "doc/demo-narration.json")
    parser.add_argument("--audio-dir", type=Path, default=DEFAULT_AUDIO)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--ffmpeg", help="FFmpeg executable; defaults to PATH or WinGet installation")
    parser.add_argument("--ffprobe", help="FFprobe executable; defaults to PATH or WinGet installation")
    parser.add_argument("--clip-id", help="Build only one configured demo clip")
    return parser.parse_args()


def executable(explicit: str | None, name: str) -> str:
    candidate = explicit or shutil.which(name)
    if not candidate and os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages"
        matches = sorted(root.glob(f"Gyan.FFmpeg_*/*/bin/{name}.exe")) if root.is_dir() else []
        candidate = str(matches[-1]) if matches else None
    if not candidate:
        raise RuntimeError(f"{name} was not found")
    return candidate


def run(command: list[str], capture: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def media_info(ffprobe: str, path: Path) -> dict[str, Any]:
    result = run(
        [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        capture=True,
    )
    return json.loads(result.stdout)


def duration(ffprobe: str, path: Path) -> float:
    return float(media_info(ffprobe, path)["format"]["duration"])


def cloud_verification_passed() -> bool:
    report_path = ROOT / ".run" / "supabase-rls-verification.json"
    if not report_path.is_file():
        return False
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return bool(
        report.get("passed")
        and report.get("temporary_accounts_deleted")
        and report.get("live_browser_crud_and_rls_capture_passed")
    )


def ffconcat_quote(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/").replace("'", "'\\''")


def encode_scene(
    ffmpeg: str,
    ffprobe: str,
    scene: dict[str, Any],
    audio_path: Path,
    root: Path,
    work_dir: Path,
    output_path: Path,
    tempo: float,
    target_seconds: float,
) -> dict[str, Any]:
    live_video_value = scene.get("live_video")
    if live_video_value:
        live_video = (root / live_video_value).resolve()
        if not live_video.is_file():
            raise RuntimeError(f"Scene {scene['id']} is missing its live recording: {live_video}")
        command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(live_video), "-i", str(audio_path)]
        command.extend(
            [
                "-filter_complex",
                f"[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
                f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,"
                f"tpad=stop_mode=clone:stop_duration={target_seconds:.6f},"
                f"trim=duration={target_seconds:.6f},setpts=PTS-STARTPTS[vout];"
                f"[1:a]atempo={tempo:.8f},aresample=48000:async=1:first_pts=0,apad[aout]",
                "-map",
                "[vout]",
                "-map",
                "[aout]",
                "-t",
                f"{target_seconds:.6f}",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "24",
                "-profile:v",
                "high",
                "-level:v",
                "4.1",
                "-g",
                "60",
                "-keyint_min",
                "60",
                "-sc_threshold",
                "0",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-video_track_timescale",
                "90000",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        )
        run(command)
        actual = duration(ffprobe, output_path)
        return {
            "scene": scene["id"],
            "title": scene["title"],
            "live_video": str(live_video),
            "source_video_seconds": round(duration(ffprobe, live_video), 3),
            "source_audio_seconds": round(duration(ffprobe, audio_path), 3),
            "tempo": round(tempo, 6),
            "target_seconds": round(target_seconds, 3),
            "encoded_seconds": round(actual, 3),
            "file": str(output_path),
        }

    frames = [((root / frame).resolve()) for frame in scene["frames"]]
    missing = [str(frame) for frame in frames if not frame.is_file()]
    if missing:
        raise RuntimeError(f"Scene {scene['id']} is missing frame(s): {', '.join(missing)}")
    if not audio_path.is_file():
        raise RuntimeError(f"Missing generated narration: {audio_path}")
    if not 0.80 <= tempo <= 1.20:
        raise RuntimeError(f"Requested demo narration tempo {tempo:.3f} is outside 0.80–1.20")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    per_frame = target_seconds / len(frames)
    for frame in frames:
        command.extend(["-loop", "1", "-framerate", "30", "-i", str(frame)])
    audio_input = len(frames)
    command.extend(["-i", str(audio_path)])

    filters: list[str] = []
    for index in range(len(frames)):
        filters.append(
            f"[{index}:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
            f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,"
            f"trim=duration={per_frame:.6f},setpts=PTS-STARTPTS[v{index}]"
        )
    concat_inputs = "".join(f"[v{index}]" for index in range(len(frames)))
    filters.append(f"{concat_inputs}concat=n={len(frames)}:v=1:a=0[vout]")
    command.extend(
        [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[vout]",
            "-map",
            f"{audio_input}:a:0",
            "-af",
            f"atempo={tempo:.8f},aresample=48000:async=1:first_pts=0,apad",
            "-t",
            f"{target_seconds:.6f}",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "24",
            "-profile:v",
            "high",
            "-level:v",
            "4.1",
            "-g",
            "60",
            "-keyint_min",
            "60",
            "-sc_threshold",
            "0",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-video_track_timescale",
            "90000",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    )
    run(command)
    actual = duration(ffprobe, output_path)
    return {
        "scene": scene["id"],
        "title": scene["title"],
        "frames": [str(path) for path in frames],
        "source_audio_seconds": round(duration(ffprobe, audio_path), 3),
        "tempo": round(tempo, 6),
        "target_seconds": round(target_seconds, 3),
        "encoded_seconds": round(actual, 3),
        "file": str(output_path),
    }


def main() -> None:
    args = get_args()
    config_path = args.config.resolve()
    root = config_path.parent.parent
    audio_dir = args.audio_dir.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg = executable(args.ffmpeg, "ffmpeg")
    ffprobe = executable(args.ffprobe, "ffprobe")
    config = json.loads(config_path.read_text(encoding="utf-8-sig"))
    audio_manifest_path = audio_dir / "manifest.json"
    if not audio_manifest_path.is_file():
        raise RuntimeError(f"Narration manifest is missing: {audio_manifest_path}")
    audio_manifest = json.loads(audio_manifest_path.read_text(encoding="utf-8-sig"))
    audio_by_scene = {(item["clip"], item["scene"]): item for item in audio_manifest}
    clips = [clip for clip in config["clips"] if not args.clip_id or str(clip["id"]) == args.clip_id]
    if args.clip_id and not clips:
        raise RuntimeError(f"Configured demo clip not found: {args.clip_id}")
    report: list[dict[str, Any]] = []

    for clip in clips:
        clip_id = str(clip["id"])
        expected = float(clip["target_seconds"])
        source_rows = []
        for scene in clip["scenes"]:
            row = audio_by_scene.get((clip_id, str(scene["id"])))
            if not row:
                raise RuntimeError(f"Missing narration manifest entry for {clip_id}/{scene['id']}")
            audio_path = (ROOT / row["audio_file"]).resolve()
            source_rows.append((scene, audio_path, duration(ffprobe, audio_path)))
        raw_total = sum(seconds for _scene, _path, seconds in source_rows)
        tempo = raw_total / expected
        if not 0.80 <= tempo <= 1.20:
            raise RuntimeError(
                f"{clip_id} has {raw_total / 60:.2f} min of speech for a {expected / 60:.2f} min target; "
                f"adjust narration length rather than using an unnatural tempo"
            )

        work_dir = output_dir / "segments" / clip_id
        work_dir.mkdir(parents=True, exist_ok=True)
        scene_reports = []
        segment_paths: list[Path] = []
        for scene, audio_path, raw_seconds in source_rows:
            scene_target = raw_seconds / tempo
            segment_path = work_dir / f"{scene['id']}.mp4"
            scene_reports.append(
                encode_scene(
                    ffmpeg,
                    ffprobe,
                    scene,
                    audio_path,
                    root,
                    work_dir,
                    segment_path,
                    tempo,
                    scene_target,
                )
            )
            segment_paths.append(segment_path)

        concat_path = work_dir / "scenes.ffconcat"
        concat_path.write_text(
            "ffconcat version 1.0\n" + "".join(f"file '{ffconcat_quote(path)}'\n" for path in segment_paths),
            encoding="utf-8",
        )
        destination = output_dir / f"{clip_id}.mp4"
        live_preview = ROOT / ".run" / "playwright-recordings" / "taskflow-ui-crud.mp4"
        screen_only = output_dir / f"{clip_id}-screen-walkthrough.mp4"
        scene_output = screen_only if clip_id == "01-taskflow-ui-crud" and live_preview.is_file() else destination
        run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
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
                "-movflags",
                "+faststart",
                str(scene_output),
            ]
        )
        screen_seconds = duration(ffprobe, scene_output)
        live_seconds = sum(float(scene.get("source_video_seconds", 0.0)) for scene in scene_reports)
        if clip_id == "01-taskflow-ui-crud" and live_preview.is_file():
            live_seconds = duration(ffprobe, live_preview)
            live_list = work_dir / "with-live-preview.ffconcat"
            live_list.write_text(
                "ffconcat version 1.0\n"
                f"file '{ffconcat_quote(live_preview)}'\n"
                f"file '{ffconcat_quote(scene_output)}'\n",
                encoding="utf-8",
            )
            temp_destination = destination.with_name(destination.stem + ".tmp.mp4")
            run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-fflags",
                    "+genpts",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(live_list),
                    "-c",
                    "copy",
                    "-movflags",
                    "+faststart",
                    str(temp_destination),
                ]
            )
            temp_destination.replace(destination)
        else:
            if scene_output != destination:
                scene_output.replace(destination)
        clip_seconds = duration(ffprobe, destination)
        report.append(
            {
                "clip": clip_id,
                "title": clip["title"],
                "target_seconds": expected,
                "source_speech_seconds": round(raw_total, 3),
                "tempo_applied": round(tempo, 6),
                "actual_seconds": round(clip_seconds, 3),
                "actual_minutes": round(clip_seconds / 60, 3),
                "screen_walkthrough_seconds": round(screen_seconds, 3),
                "live_playwright_capture_seconds": round(live_seconds, 3),
                "voice": clip["voice"],
                "scenes": scene_reports,
                "file": str(destination),
                "cloud_verification_performed": cloud_verification_passed() if clip_id == "03-supabase-rls-deployment" else None,
            }
        )
        print(
            f"{clip_id}: {clip_seconds / 60:.2f} min (narrated target {expected / 60:.2f}; "
            f"live footage {live_seconds:.2f}s) -> {destination}",
            flush=True,
        )

    report_path = output_dir / "demo-clips-report.json"
    if args.clip_id and report_path.is_file():
        previous = json.loads(report_path.read_text(encoding="utf-8-sig"))
        report = [item for item in previous if item.get("clip") != args.clip_id] + report
        order = {str(clip["id"]): index for index, clip in enumerate(config["clips"])}
        report.sort(key=lambda item: order.get(str(item.get("clip")), len(order)))
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Demo clip report: {report_path}")


if __name__ == "__main__":
    main()
