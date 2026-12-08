#!/usr/bin/env python3
"""Capture real public TaskFlow deployment pages with Playwright.

This intentionally records only public, unauthenticated surfaces. It does not
enter credentials or claim to verify Supabase Auth/RLS behavior.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".run" / "live-cloud-evidence"
RAW = OUT / "raw"
SHOTS = OUT / "screenshots"
PAGES_URL = "https://73454tughan.github.io/taskflow/"
RENDER_URL = "https://taskflow-demo-okrv.onrender.com/"
HEALTH_URL = RENDER_URL.rstrip("/") + "/actuator/health"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    SHOTS.mkdir(parents=True, exist_ok=True)

    results: dict[str, object] = {"recorded_urls": [PAGES_URL, RENDER_URL, HEALTH_URL]}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=str(RAW),
            record_video_size={"width": 1920, "height": 1080},
        )
        page = context.new_page()

        response = page.goto(PAGES_URL, wait_until="domcontentloaded", timeout=60_000)
        if response is None:
            raise RuntimeError("GitHub Pages navigation returned no HTTP response")
        results["pages_http_status"] = response.status
        page.wait_for_timeout(3_000)
        page.screenshot(path=str(SHOTS / "supabase-pages-public-setup.png"), full_page=True)

        response = None
        health = None
        for attempt in range(3):
            response = page.goto(HEALTH_URL, wait_until="domcontentloaded", timeout=90_000)
            if response is not None and response.status == 200:
                try:
                    health = response.json()
                    break
                except Exception:  # noqa: BLE001 - retry a cold-start/proxy response
                    pass
            page.wait_for_timeout(5_000 * (attempt + 1))
        if response is None:
            raise RuntimeError("Render health navigation returned no HTTP response after retries")
        results["render_health_http_status"] = response.status
        if not isinstance(health, dict):
            raise RuntimeError(f"Render health response was not JSON after retries (HTTP {response.status})")
        results["render_health"] = health
        page.wait_for_timeout(3_000)
        page.screenshot(path=str(SHOTS / "render-actuator-health.png"), full_page=True)

        response = page.goto(RENDER_URL, wait_until="domcontentloaded", timeout=60_000)
        if response is None:
            raise RuntimeError("Render app navigation returned no HTTP response")
        results["render_app_http_status"] = response.status
        page.wait_for_timeout(3_000)
        page.screenshot(path=str(SHOTS / "render-app-signin.png"), full_page=True)

        video = page.video
        context.close()
        raw_video = Path(video.path())
        browser.close()

    webm_path = OUT / "live-cloud-public-surfaces.webm"
    shutil.copy2(raw_video, webm_path)

    mp4_path = OUT / "live-cloud-public-surfaces.mp4"
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(webm_path),
            "-an",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            str(mp4_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    results["mp4"] = str(mp4_path.relative_to(ROOT))
    results["screenshots"] = str(SHOTS.relative_to(ROOT))
    results["authenticated_supabase_test"] = False
    results["note"] = (
        "This clip is public-page and Render-health footage only. The signed-in Supabase CRUD, persistence and RLS proof "
        "is captured separately in live-supabase-crud-rls.mp4 and its sanitized reports."
    )
    (OUT / "results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    if results["pages_http_status"] != 200:
        raise RuntimeError(f"GitHub Pages returned HTTP {results['pages_http_status']}")
    if results["render_app_http_status"] != 200:
        raise RuntimeError(f"Render app returned HTTP {results['render_app_http_status']}")
    if results["render_health_http_status"] != 200 or health.get("status") != "UP":
        raise RuntimeError(f"Render health was not UP: {health}")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
