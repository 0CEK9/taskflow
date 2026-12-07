#!/usr/bin/env python3
"""Generate resumable, per-scene Kokoro narration for the demo clips."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import re
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "180")
os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "60")

import numpy as np
import soundfile as sf
from kokoro import KPipeline

ROOT = Path(__file__).resolve().parents[1]
MODEL_ID = "hexgrad/Kokoro-82M"
SAMPLE_RATE = 24000


def get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "doc/demo-narration.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / ".run/demo-narration")
    parser.add_argument("--speed", type=float, help="Override the configured Kokoro speed")
    parser.add_argument("--overwrite", action="store_true")
    return parser.parse_args()


def atomic_json(path: Path, payload: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def cache_key(text: str, voice: str, speed: float, version: str) -> str:
    value = json.dumps(
        {"text": text, "voice": voice, "speed": speed, "model": MODEL_ID, "kokoro": version},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def valid_cache(audio_path: Path, metadata_path: Path, key: str) -> dict[str, Any] | None:
    if not audio_path.is_file() or not metadata_path.is_file():
        return None
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        info = sf.info(audio_path)
    except (OSError, RuntimeError, json.JSONDecodeError):
        return None
    if metadata.get("cache_key") != key or info.samplerate != SAMPLE_RATE or info.frames < 1:
        return None
    metadata["audio_seconds"] = round(info.frames / info.samplerate, 3)
    return metadata


def main() -> None:
    args = get_args()
    if args.speed is not None and args.speed <= 0:
        raise SystemExit("--speed must be greater than zero")
    config = json.loads(args.config.read_text(encoding="utf-8-sig"))
    speed = args.speed if args.speed is not None else float(config.get("speed", 1.2))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    package_version = importlib.metadata.version("kokoro")
    pipelines: dict[str, KPipeline] = {}
    manifest_path = args.output_dir / "manifest.json"
    manifest: list[dict[str, Any]] = []
    silence = np.zeros(int(SAMPLE_RATE * 0.1), dtype=np.float32)

    for clip in config["clips"]:
        clip_id = str(clip["id"])
        voice = str(clip["voice"])
        if not voice.startswith(("a", "b")):
            raise SystemExit(f"Unsupported English voice code: {voice}")
        lang = voice[0]
        for scene in clip["scenes"]:
            scene_id = str(scene["id"])
            spoken_text = re.sub(r"\s+", " ", str(scene["text"])).strip()
            audio_path = args.output_dir / clip_id / f"{scene_id}.wav"
            metadata_path = audio_path.with_suffix(".json")
            audio_path.parent.mkdir(parents=True, exist_ok=True)
            key = cache_key(spoken_text, voice, speed, package_version)
            if not args.overwrite:
                cached = valid_cache(audio_path, metadata_path, key)
                if cached:
                    cached.update({"clip": clip_id, "scene": scene_id})
                    manifest.append(cached)
                    print(f"{clip_id}/{scene_id}: cached ({cached['audio_seconds']:.1f}s)", flush=True)
                    atomic_json(manifest_path, manifest)
                    continue

            if lang not in pipelines:
                print(f"Loading Kokoro for language '{lang}'...", flush=True)
                pipelines[lang] = KPipeline(lang_code=lang)
            chunks: list[np.ndarray] = []
            generated = pipelines[lang](
                spoken_text,
                voice=voice,
                speed=speed,
                split_pattern=r"(?<=[.!?])\s+",
            )
            for _graphemes, _phonemes, audio in generated:
                if hasattr(audio, "detach"):
                    audio = audio.detach().cpu().numpy()
                segment = np.asarray(audio, dtype=np.float32).reshape(-1)
                if segment.size:
                    chunks.extend((segment, silence))
            if not chunks:
                raise RuntimeError(f"Kokoro produced no audio for {clip_id}/{scene_id}")
            waveform = np.concatenate(chunks[:-1])
            temporary = audio_path.with_name(audio_path.stem + ".tmp.wav")
            sf.write(temporary, waveform, SAMPLE_RATE, subtype="PCM_16")
            temporary.replace(audio_path)
            entry = {
                "clip": clip_id,
                "scene": scene_id,
                "title": scene["title"],
                "voice": voice,
                "speed": speed,
                "model": MODEL_ID,
                "kokoro_version": package_version,
                "sample_rate": SAMPLE_RATE,
                "script_words": len(spoken_text.split()),
                "audio_seconds": round(len(waveform) / SAMPLE_RATE, 3),
                "audio_file": str(audio_path),
                "cache_key": key,
            }
            atomic_json(metadata_path, entry)
            manifest.append(entry)
            atomic_json(manifest_path, manifest)
            print(
                f"{clip_id}/{scene_id}: generated {entry['audio_seconds']:.1f}s, "
                f"{entry['script_words']} words, {voice}",
                flush=True,
            )

    totals: dict[str, float] = {}
    for row in manifest:
        totals[row["clip"]] = totals.get(row["clip"], 0.0) + float(row["audio_seconds"])
    print("Clip narration seconds:")
    for clip, seconds in totals.items():
        print(f"  {clip}: {seconds:.1f}s ({seconds / 60:.2f} min)")
    print(f"Processed {len(manifest)} scenes. Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
