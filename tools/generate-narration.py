#!/usr/bin/env python3
"""Generate and resume per-slide Kokoro WAV narration from speaker notes."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import os
import json
import re
from pathlib import Path
from typing import Any

# HF Hub's Xet transfer client can hang on some Windows networks. The normal
# HTTPS downloader is resumable and works with the public model repository.
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "180")
os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "60")

import numpy as np
import soundfile as sf
from kokoro import KPipeline

SAMPLE_RATE = 24000
MODEL_ID = "hexgrad/Kokoro-82M"


def get_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, default=Path("doc/presentation-content.json"))
    parser.add_argument("--output-dir", type=Path, default=Path(".run/narration"))
    parser.add_argument("--voice-a", default="af_heart", help="Kokoro voice for slides through --split-slide")
    parser.add_argument("--voice-b", default="am_michael", help="Kokoro voice for slides after --split-slide")
    parser.add_argument("--split-slide", type=int, default=26)
    parser.add_argument("--speed", type=float, default=1.2)
    parser.add_argument("--from-slide", type=int, default=1)
    parser.add_argument("--to-slide", type=int, default=48)
    parser.add_argument("--overwrite", action="store_true", help="Regenerate even when a matching cached WAV exists")
    return parser.parse_args()


def clean_for_speech(text: str) -> str:
    text = re.sub(
        r"Source: https?://\S+",
        "The official documentation link is listed on the slide.",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"https?://\S+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def to_numpy(audio: Any) -> np.ndarray:
    if hasattr(audio, "detach"):
        audio = audio.detach().cpu().numpy()
    return np.asarray(audio, dtype=np.float32).reshape(-1)


def atomic_json(path: Path, payload: Any) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def cache_key(text: str, voice: str, speed: float, package_version: str) -> str:
    source = json.dumps(
        {"text": text, "voice": voice, "speed": speed, "model": MODEL_ID, "kokoro": package_version},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def cached_entry(wav_path: Path, metadata_path: Path, key: str) -> dict[str, Any] | None:
    if not wav_path.is_file() or not metadata_path.is_file():
        return None
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        info = sf.info(wav_path)
    except (OSError, RuntimeError, json.JSONDecodeError):
        return None
    if metadata.get("cache_key") != key or info.samplerate != SAMPLE_RATE or info.frames <= 0:
        return None
    metadata["audio_seconds"] = round(info.frames / info.samplerate, 2)
    return metadata


def main() -> None:
    args = get_args()
    if args.speed <= 0:
        raise SystemExit("--speed must be greater than zero")
    if not args.voice_a.startswith(("a", "b")) or not args.voice_b.startswith(("a", "b")):
        raise SystemExit("This script is set up for English Kokoro voices (American 'a' or British 'b').")

    deck = json.loads(args.content.read_text(encoding="utf-8-sig"))
    slides = [s for s in deck["slides"] if args.from_slide <= int(s["n"]) <= args.to_slide]
    if not slides:
        raise SystemExit("The selected slide range is empty")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    package_version = importlib.metadata.version("kokoro")
    pipelines: dict[str, KPipeline] = {}
    manifest_path = args.output_dir / "manifest.json"
    manifest: dict[int, dict[str, Any]] = {}
    silence = np.zeros(int(SAMPLE_RATE * 0.1), dtype=np.float32)

    selected_numbers = {int(slide["n"]) for slide in slides}
    for item in deck["slides"]:
        number = int(item["n"])
        if args.overwrite and number in selected_numbers:
            continue
        voice = args.voice_a if number <= args.split_slide else args.voice_b
        spoken_text = clean_for_speech(str(item.get("notes", "")))
        key = cache_key(spoken_text, voice, args.speed, package_version)
        cached = cached_entry(
            args.output_dir / f"slide-{number:02d}.wav",
            args.output_dir / f"slide-{number:02d}.json",
            key,
        )
        if cached:
            manifest[number] = cached

    def save_manifest() -> None:
        atomic_json(manifest_path, [manifest[number] for number in sorted(manifest)])

    # Keep a partial run resumable without dropping valid cache entries for
    # slides outside the requested range.
    save_manifest()

    for slide in slides:
        number = int(slide["n"])
        voice = args.voice_a if number <= args.split_slide else args.voice_b
        language = voice[0]
        wav_path = args.output_dir / f"slide-{number:02d}.wav"
        metadata_path = args.output_dir / f"slide-{number:02d}.json"
        spoken_text = clean_for_speech(str(slide.get("notes", "")))
        key = cache_key(spoken_text, voice, args.speed, package_version)

        if not args.overwrite:
            cached = cached_entry(wav_path, metadata_path, key)
            if cached:
                manifest[number] = cached
                print(f"Slide {number:02d}: cached ({cached['audio_seconds']:.1f}s) {wav_path}")
                save_manifest()
                continue

        if language not in pipelines:
            print(f"Loading Kokoro for language '{language}'...")
            pipelines[language] = KPipeline(lang_code=language)

        chunks: list[np.ndarray] = []
        generator = pipelines[language](
            spoken_text,
            voice=voice,
            speed=args.speed,
            split_pattern=r"(?<=[.!?])\s+",
        )
        for _graphemes, _phonemes, audio in generator:
            segment = to_numpy(audio)
            if segment.size:
                chunks.extend((segment, silence))
        if not chunks:
            raise RuntimeError(f"Kokoro produced no audio for slide {number}")

        waveform = np.concatenate(chunks[:-1])
        temp_wav = wav_path.with_name(wav_path.stem + ".tmp.wav")
        sf.write(temp_wav, waveform, SAMPLE_RATE, subtype="PCM_16")
        temp_wav.replace(wav_path)
        entry = {
            "slide": number,
            "title": slide["title"],
            "target_minutes": slide["minutes"],
            "voice": voice,
            "speed": args.speed,
            "model": MODEL_ID,
            "sample_rate": SAMPLE_RATE,
            "kokoro_version": package_version,
            "cache_key": key,
            "audio_file": str(wav_path),
            "audio_seconds": round(len(waveform) / SAMPLE_RATE, 2),
            "script_words": len(spoken_text.split()),
        }
        atomic_json(metadata_path, entry)
        manifest[number] = entry
        save_manifest()
        print(f"Slide {number:02d}: generated {entry['audio_seconds']:.1f}s with {voice} -> {wav_path}")

    print(f"Processed {len(slides)} slide clips. Manifest contains {len(manifest)} valid clips: {manifest_path}")


if __name__ == "__main__":
    main()
